---
title: "Facets and tessellation"
---

*Explanation · [All explanations](/ddfacet/explanation) · [DDFacet](/ddfacet)*

A *facet* is a part of the image that DDFacet treats as one unit: it has its own centre, Fourier grid and
point spread function. Calibration is applied per facet, a PSF is computed per facet, and each worker
process handles one facet at a time.

[Imaging and
deconvolution](/foundations/imaging-and-deconvolution)
explains visibilities and dirty images; [The imaging run from start to end](/ddfacet/explanation/imaging-run) shows where
facets fit. Tasse et al. (2018) describe the design, [Faceting for direction-dependent spectral
deconvolution](https://doi.org/10.1051/0004-6361/201731474); the code of this version differs from the paper
in places, and the page says where.

## What a facet is for

Two reasons make the cutting worthwhile. Errors first: between a source and a station the radio signal is
disturbed in a way that depends on the direction of the source. Such a *direction-dependent* error is a
*Jones matrix*, a 2×2 complex matrix per station, per time and per direction. An ordinary imager applies one
correction to a visibility, which cannot work here: one visibility holds the signal of the whole sky, and
each part of that sky needs its own correction. DDFacet makes one image per facet, each with the data
corrected for the direction of that facet; inside a facet the correction is constant.

Geometry second: the sky is on a sphere and the image on a plane, and the mismatch grows with the distance
from the centre; a facet small enough suffers little from it. So a facet must be small enough for its sky to
share one correction, and hold enough pixels for its Fourier transform to be worth doing. These two
pressures set the number of facets.

## How the sky is cut

DDFacet needs a list of points on the sky, called *nodes* in the code, and gives each point the region of
the image nearest to it: a *Voronoi tessellation*, each region a *tessel*. The nodes come from the first of
these sources that is set.

| Source | Option | Nodes |
|---|---|---|
| a catalogue of directions | `--Facets-CatNodes` | the catalogue's positions, or one node at the centre with the value `Single` |
| calibration solutions | `--DDESolutions-DDSols` | the directions that the solutions were computed for |
| a regular grid | `--Facets-NFacets` | N×N points, evenly spaced over the image |

`--Facets-NFacets=3` gives nine facets: the option counts them along one side. With both a catalogue and
solutions the catalogue wins and DDFacet prints a warning, since each facet then takes the solution of its
nearest direction, which may not be the direction it was cut for. With calibration solutions the facets
follow the directions the calibration computed corrections for. The shared observation has five directions,
and its parset names their catalogue, so the run below has five facets:

![A square image of about six degrees, cut into five polygons by straight black lines: a small central polygon, labelled 4, and four larger ones around it, labelled 0 to 3. A cross marks the centre of each. Dashed grey rectangles around each facet show its padded grid, which extends well past the polygon and in places past the image.](/images/ddfacet/images/facets-tessellation.png)

The black lines are the facet borders, the crosses their centres, and the dashed rectangles the padded
grids, each much larger than its polygon. `--Facets-DiamMax` splits a polygon wider than that many degrees,
and `--Facets-DiamMin` merges one narrower; both are off by default.

## How one facet is imaged

Each facet has a centre, and its data is imaged as if the telescope had been pointing there. First the
visibilities are *phase-rotated*: each is multiplied by a complex number that moves the origin of the image
to the facet centre, with phase $`-2\pi(u l_0 + v m_0 + w n_0)\nu/c`$, where $`(l_0,m_0)`$ are the centre
coordinates on the image plane and $`n_0=\sqrt{1-l_0^2-m_0^2}-1`$. This runs in the gridder for every
visibility, channel and facet; its cost is why the gridder is written in C++. Second, the visibilities are
placed on a grid of the facet with convolution functions specific to the facet ([W-projection and the
convolution functions](/ddfacet/explanation/w-projection)). Third, the grid is Fourier-transformed, giving the facet image.

All facets are imaged on one common plane, tangent to the sky at the centre of the image. Tasse et al.
(2018, section 2) call this *co-planar* faceting, building on [Kogan and Greisen
(2009)](http://www.aips.nrao.edu/TEXT/PUBL/AIPSMEM113.PDF). A deconvolution then works on a single stitched
image and needs no reprojection between facets; the price is a correction that depends on the facet, in
[W-projection and the convolution functions](/ddfacet/explanation/w-projection).

## Padding and the taper

A facet's image is computed on a grid larger than the facet. The ratio of the sizes is the *padding* factor,
`--Facets-Padding`, 1.7 by default. A convolution on the grid becomes a multiplication in the image, which
must be undone; near the edge of the padded image the function to undo is small and the correction is poor,
so padding moves the facet away from that edge.

The sizes are then moved to values that suit the Fourier transform: `EstimateNpix()` picks the nearest odd
size from a table of fast sizes, and never gives a padded grid under 513 pixels. The floor avoids *spectral
leakage*, the spreading of a signal over neighbouring Fourier components, which is worse in a short
transform, so a small facet is padded by more than the factor asks.

In the run on the shared observation the image asked for 720 pixels and the table moved it to 729. A facet
is not a square, since a Voronoi polygon is not, so DDFacet takes the box that holds the polygon; these
numbers come from the file `<name>.DicoFacet` of that run.

| Facet | Centre (pixel) | Facet size | Padded grid | Actual padding |
|---|---|---|---|---|
| 0 | 588, 514 | 375 × 539 | 637 × 891 | 1.70, 1.65 |
| 1 | 514, 140 | 495 × 375 | 825 × 637 | 1.67, 1.70 |
| 2 | 207, 582 | 495 × 375 | 825 × 637 | 1.67, 1.70 |
| 3 | 142, 206 | 375 × 495 | 637 × 825 | 1.70, 1.67 |
| 4 | 366, 367 | 273 × 273 | 525 × 525 | 1.92, 1.92 |

Facet 4, in the centre, is the small one, and the floor of 513 pixels lifted its padding to 1.92. In a run
with many facets the floor matters: all facets may sit on it, and the padding option then changes nothing.
Memory follows the padded sizes, not the image: one complex number of 8 bytes per grid cell, per band and
per polarisation gives 18.5 MiB for the five grids of this run, twice over, since the PSF has its own
grids.

## How facets are glued together

Facets overlap, since each is a box around a polygon, so the stitching step in `FacetsToIm_Channel()` must
give each pixel one value. It works with a spatial weight per facet, called `SW` in the code.

1. `_initcf_worker()` draws the polygon as a mask of ones on the padded grid of the facet, and clips it to the edges of the image.
2. It smooths this mask with a Gaussian of sigma `--Facets-MixingWidth` pixels, 10 by default, and normalises it to a peak of 1.
3. It sets to zero every value under 0.001, which spares work in the degridder.

Each facet's image is then divided by its sum of weights and by the taper, multiplied by this `SW`, and
added to the large image. The sum of all the `SW` is an image called `FacetNorm`, by which the large image
is divided at the end.

```math
I(x,y)=\frac{\sum_{\phi} I_\phi(x,y)\,\mathrm{SW}_\phi(x,y)}{\sum_{\phi}\mathrm{SW}_\phi(x,y)}
```

Here $`\phi`$ runs over the facets, and $`I_\phi`$ is the image of facet $`\phi`$ after the weights and the
taper are corrected. The result is a smooth blend, about 20 pixels wide, along each border: a source on a
border is seen by two facets, each with its own correction, and the blend avoids a hard step. It does not
make the two corrections agree; if they differ, a source on the border remains an average of two slightly
different views. Tasse et al. (2018) name this as the known weakness of facets, and note the alternative,
A-projection, which gives a smooth correction but needs the errors at every point of the sky, while
calibration provides them in a few directions.

The way back, from a model to the visibilities, mirrors this: `GiveModelTessel()` in
`DDFacet/Imager/ClassImToGrid.py` divides the model by `FacetNorm`, multiplies it by `SW` and divides it by
the taper before the Fourier transform.

## One point spread function per facet

The *point spread function* (PSF) is the image that the telescope makes of a single point. It changes across
the field: in a wide field the geometry of the array changes from one direction to the next, and with
direction-dependent corrections each facet sees the data through other Jones matrices, so each facet's
pattern differs. DDFacet computes one PSF per facet. A second facet machine, `FMPSF`, grids the data once
more, with each visibility replaced by 1 and the same Jones matrices, which gives an image of a point of
1 Jy at the centre of each facet. The log then says:

```text
ClassFacetMachine         | cutting PSF facet-slices of shape 309x309
```

All the PSFs are cut to one size so that they fit in one array: the smallest padded grid divided by the
padding factor, 525 / 1.7 giving 308, rounded up to an odd 309 here. The minor cycle uses the PSF of the
facet that holds each pixel; `ClassPSFServer` finds that facet with a point-in-polygon test.

`--Facets-PSFOversize` makes the PSF facets larger than the image facets, for a more accurate PSF at a cost
in time and memory. `--Facets-SinglePSF` uses one PSF for the whole field. Two other options do not do what
their names promise in this version: `--Facets-Circumcision` is meant to set the size of the cut, and any
value other than 0 stops the run with an `UnboundLocalError`; `--Facets-PSFFacets` is accepted, and the
code reports that it is unsupported and uses the facets of the image.

## What the choices cost

The number of facets trades accuracy of the corrections against time. Each facet costs a Fourier transform
and its grids, and each block of averaged visibilities is gridded once per facet, so the time of a major
cycle grows about linearly with the number of facets. Averaging also works per facet and offsets part of
the growth: a smaller facet tolerates more averaging ([Smearing and baseline-dependent
averaging](/ddfacet/explanation/smearing)).

Measured on the shared observation, with four cores, on column `DATA_NOGAIN`, which holds no errors:

| Facets | Cut | Time | Peak of `/dev/shm` | Noise (mJy/beam) | Compression of the gridder |
|---|---|---|---|---|---|
| 1 | `--Facets-NFacets=1` | 71 s | 285 MiB | 1.00 | 86.84 % |
| 5 | catalogue of directions | 42 s | 345 MiB | 1.00 | 92.64 % |
| 9 | `--Facets-NFacets=3` | 62 s | 309 MiB | 1.20 | 98.10 % |

The machine was shared with other work during these runs, so take the times as an order of magnitude. One
facet is not the fastest here: its kernels are larger and it averages less, so each block costs more. The
regular cut of nine facets gave a higher noise than the catalogue of five; its excess is spread over the
image, and does not gather along the borders of facets. Facets do not stop costing as they shrink, because
of the floor of 513 pixels; the table in [W-projection and the convolution
functions](/ddfacet/explanation/w-projection#what-the-settings-cost) goes up to 225 facets, where shared memory reaches
2.4 GiB for an image of 729 pixels.

The padding factor trades accuracy of the taper against memory and time, and the memory of a grid grows as
the square of the factor.

| `--Facets-Padding` | Time | Peak of `/dev/shm` | Time per kernel job | Noise (mJy/beam) |
|---|---|---|---|---|
| 1.2 | 56 s | 259 MiB | 0.97 s | 0.94 |
| 1.7 | 42 s | 345 MiB | 1.77 s | 1.00 |
| 3 | 124 s | 1,308 MiB | 8.90 s | 1.03 |

On this sky the lowest padding gave no measurable loss. That is what a sky with no bright source near the
edge of a facet should give, and does not show that 1.2 is safe for your data. The rule is to choose the
number of facets from the sky and the calibration, never from speed: with solutions the solutions make the
choice, and without them the facets only have to keep the geometry under control, which
[W-projection](/ddfacet/explanation/w-projection) mostly does, so a few facets suffice. Reduce padding only after a test on
your own data: the error it causes is small, and hides near the edges of facets.

## Related

[The imaging run from start to end](/ddfacet/explanation/imaging-run) · [W-projection and the convolution functions](/ddfacet/explanation/w-projection) · [Applying direction-dependent corrections](/ddfacet/explanation/applying-corrections) · [The options of `DDF.py`](/ddfacet/reference/ddf-options), section `Facets` · Tasse et al. (2018), [A&A 611, A87](https://doi.org/10.1051/0004-6361/201731474)
