---
title: "Smearing and baseline-dependent averaging"
---

*Explanation · [All explanations](/ddfacet/explanation) · [DDFacet](/ddfacet)*

This page explains how DDFacet averages visibilities while it images, why that is safe within limits, and
how the limits are computed. A run spends most of its time on gridding and degridding, and this averaging
keeps that time reasonable: on the shared observation it removes over 90 % of the gridding work. The same
mechanism explains sparsification, and how much accuracy each compression level gives away. The page assumes
[Facets and tessellation](/ddfacet/explanation/facets).

## What smearing is

A visibility is an average over a short time and a narrow band of frequencies, and over that time and band
the phase of the signal from a source changes. Averaging over a changing phase lowers the amplitude: this
loss is *decorrelation*, and in an image it appears as *smearing*, the blurring of a source along a direction
that depends on the baseline. It grows with three things: the distance of the source from the phase centre,
the length of the baseline, and the width of the average.

Suppose the phase runs linearly through a range of $`2\varphi`$ across the average. The amplitude is then
multiplied by $`\sin(\varphi)/\varphi`$, close to $`1-\varphi^2/6`$ for a small $`\varphi`$, so a loss of a
fraction $`\epsilon`$ of the amplitude corresponds to

```math
\varphi=\sqrt{6\,\epsilon}
```

The loss itself is the sinc function of Tasse et al. (2018, equations 61 and 62), and the code adds the
small-angle approximation above: the line `dPhi = np.sqrt(6. * (1. - Decorr))` of
`DDFacet/Data/ClassSmearMapping.py`, where `Decorr` is one minus the option. The default
`--Comp-GridDecorr=0.02` gives 0.346 radian.

## What DDFacet averages, and when

The data in a Measurement Set is left untouched on disk; DDFacet averages *while it grids*, inside each
facet. This is *baseline-dependent averaging*, or BDA. After the visibilities have been phase-rotated to the
centre of a facet and corrected with the Jones matrices of that facet, a source at the centre has a constant
phase and can be averaged over any span: only the distance from that centre matters. So the limit on
averaging comes from the size of a facet, not from the size of the field (Tasse et al. 2018, section 5.2),
and the saving is computational: the stored data stays as it was, and Jones matrices are still applied to
each individual visibility. Short baselines change slowly across the sky and tolerate long averages; long
baselines tolerate short ones. Hence the name.

## How a block is formed

A *block* is a set of visibilities that the gridder treats as one. All of its rows belong to one baseline
and form a run in time, and all of its channels form a run in frequency. The list of blocks is a *BDA
mapping*. The I/O job of a chunk computes two, for gridding and for degridding, called `BDA.Grid` and
`BDA.Degrid`; the work is spread over as many jobs as there are CPUs, each handling a slice of the list of
baselines, in `SmearMappingMachine`. Both mappings are cached, and [the cache](/ddfacet/explanation/process-pool-and-shared-memory#the-cache-on-disk)
has a trap: a change of the image size does not invalidate them.

Each mapping needs a radius, the distance from the centre of a facet at which the loss must stay under the
limit. With the default `--Comp-GridFoV=Facet`, that radius is half the diagonal of the largest facet and all
facets share one mapping; with `--Comp-GridFoV=Full` it is half the diagonal of the whole image.

`--Comp-BDAMode` selects how to cut. The default mode 1, `GiveBlocksRowsListBL_old()`, walks along the rows
of a baseline and adds up how far the baseline moves in $`(u,v,w)`$; it closes a block when that distance
passes $`c\,\varphi/(\pi\,l\,\nu_0)`$, with $`l`$ the radius above and $`\nu_0`$ the highest frequency. For
the block it closes it computes how many channels can be averaged, from the longest baseline length in the
block:

```math
\Delta\nu=\frac{c\,\varphi}{\pi\,|uvw|\,l}
```

Channels are cut wherever this width is reached, and also wherever the image band changes, since a block
must not straddle two [bands](/ddfacet/explanation/wideband-imaging). The limit applies to time and to frequency separately,
each with the whole of $`\varphi`$; the two losses multiply, as in equation 36 of Tasse et al. (2018), so a
block that reaches both limits loses about twice the value of the option. Mode 2, `GiveBlocksRowsListBL()`,
is a vectorised variant that computes the phase change per row directly; its help says it is faster and
refers to an issue in the project's tracker for its limits.

The log gives the result as a fraction of visibilities removed:

```text
ClassVisServer            |   Effective compression [grid]  :   92.64%
ClassVisServer            |   Effective compression [degrid]:   87.14%
```

The shared observation has 187,200 rows and 8 channels, about 1.5 million visibilities per correlation; a
compression of 92.64 % leaves about 110,000 blocks. The degridder saves less because, with the default
`--Freq-NDegridBand=0`, it keeps every channel apart, so a block cannot span two channels.

## What the gridder does with a block

For each block and each facet, the loop in `gridder.h` does the following.

1. For each visibility of the block, it computes the phase rotation to the centre of the facet, applies the Jones matrices of the facet ([Applying direction-dependent corrections](/ddfacet/explanation/applying-corrections)), and adds the result, with its weight, to a running sum.
2. It adds up the coordinates as well, each one sheared as [W-projection and the convolution functions](/ddfacet/explanation/w-projection#the-shear-that-makes-kernels-smaller) explains.
3. At the end of the block it divides the coordinates by the number of visibilities, giving one mean $`(u,v,w)`$ and one mean frequency.
4. It converts the sum to the Stokes parameters that are imaged, which describe total intensity and polarisation.
5. It selects one kernel from the mean $`w`$ and spreads the sum on the grid once.

The saving is in step 5, the costly one, which happens once per block; steps 1 and 2 happen for every
visibility and cost the same as before, so the speedup is smaller than the compression suggests. Tasse et
al. (2018, section 5.2) report a gridding speedup that flattens out at about a factor of 4, and presume the
gridder is then limited by memory access.

## What the degridder does

For a block, `degridder.h` reads the grid once at the mean coordinates of the block, gives this one value to
every row and channel of the block, each with its own phase rotation and Jones matrices, and subtracts the
result from the visibilities in shared memory. Several facets subtract from the same visibilities at the
same time, in separate processes, so the subtraction is protected by named semaphores, locks that work across
processes: DDFacet creates 3,373 of them, and a row uses the semaphore of its number modulo 3,373. The number
is a prime, which spreads the rows evenly.

## Correcting smearing

The raw data already holds a loss of the same kind, from the averaging done by the correlator.
`--RIME-DecorrMode` accounts for it: set to `F`, `T` or `FT`, it applies the sinc-function loss in frequency,
in time, or both, while computing the point spread function (PSF) and in the degridder, as Tasse et al.
(2018, section 3.6) describe. The factor is computed once per block, in `DecorrelationHelper.cc`, from the
rate of change of $`(u,v,w)`$ with time. With `--RIME-DecorrLocation=Edge`, the default, it is computed at
the point of each facet nearest to the phase centre; with `Center`, at the centre of the facet.

The mode is empty by default, so nothing is corrected. Setting it makes the PSF of each facet closer to what
a smeared source really looks like; it costs a little time, and it requires the rate of change of $`(u,v,w)`$
to be computed for each chunk.

## Sparsification

*Sparsification* drops a random part of the blocks in the early major cycles, relying on an observation of
Tasse et al. (2018, section 5.3): the first cycles only need to find the brightest sources, which stand far
above the noise even with part of the data. Blocks are chosen at random so that the relative density of the
$`(u,v)`$ coverage is unchanged. `--Comp-Sparsification=100,30,10` grids one block in 100 in the first major
cycle, one in 30 in the second and one in 10 in the third; the fourth cycle and all later ones use all the
data, as does the last cycle whatever its number.

`applySparsification()` in `ClassFacetMachine.py` draws the blocks. Three details follow from the code. Only
the gridding is sparsified: the degridder predicts all visibilities in every cycle. The PSF is recomputed
every cycle while sparsification is active, and once more in the first cycle at full precision, since it has
to match the data that was gridded. And `--Deconv-ApproximatePSF` allows the PSF of the central facet to
stand in for all the others while the factor is above a given value, to save the start-up work of the minor
cycle.

## What the settings cost

Measured on the shared observation, with four cores and five facets:

| Setting | Compression, grid | Compression, degrid | Grid, per job | Degrid, per job | Noise (mJy/beam) | Dynamic range |
|---|---|---|---|---|---|---|
| decorrelation 0.001 | 54.86 % | 54.07 % | 2.46 s | 2.95 s | 0.99 | 3,023 |
| decorrelation 0.02, the default | 92.64 % | 87.14 % | 0.48 s | 1.61 s | 1.00 | 2,990 |
| decorrelation 0.1 | 98.25 % | 93.93 % | 0.27 s | 1.82 s | 1.09 | 2,756 |
| 0.02 and `--Comp-GridFoV=Full` | 86.84 % | 82.53 % | 1.06 s | 2.90 s | 1.00 | 3,008 |

The options in the first and third rows are `--Comp-GridDecorr` and `--Comp-DegridDecorr` together, and the
last row sets `--Comp-DegridFoV=Full` as well. The times are per facet, for the first major cycle, on a
machine shared with other work.

A run with `--Comp-Sparsification=10,3` cut the first gridding job from 0.48 to 0.05 s. It reached the same
absolute threshold, in its third major cycle of the four allowed, with a noise of 1.49 mJy/beam instead of
1.00. So sparsification saves time where gridding dominates, and on an observation this small it costs some
quality. The run does not show why; the first components are chosen on an image of few visibilities, and
they stay in the model, which is the likely cause.

The limit of 2 % is a compromise. Lowering it spends more time for a gain hard to see in a short observation
like this one, where the field and the baselines are small. Raising it saves time, and the loss falls on
sources far from the centre of a facet on the longest baselines. Compare the loss at the edge of a facet with
the dynamic range you aim for.

`--Comp-GridFoV=Full` takes the limit from the whole image. This removes the assumption about facets, and
matters in one case: when a facet holds a bright source far from its centre, and the facets are larger than
the *isoplanatic patch*, the region of sky over which the ionosphere disturbs the signal in about the same
way. It costs the compression shown in the table. `--Comp-BDAJones` moves the application of Jones matrices
from each visibility to each block, for the gridder (`grid`) or for both (`both`); this trades accuracy for
speed if the Jones matrices change quickly, since the matrix applied is the one at the middle of the block.

## Related

[Facets and tessellation](/ddfacet/explanation/facets) · [Applying direction-dependent corrections](/ddfacet/explanation/applying-corrections) · [Major and minor cycles](/ddfacet/explanation/major-and-minor-cycles) · [The options of `DDF.py`](/ddfacet/reference/ddf-options), section `Comp` · Tasse et al. (2018), [A&A 611, A87](https://doi.org/10.1051/0004-6361/201731474)
