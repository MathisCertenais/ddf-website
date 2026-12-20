---
title: "Weighting"
---

*Explanation · [All explanations](/ddfacet/explanation) · [DDFacet](/ddfacet)*

This page explains how DDFacet decides how much each visibility counts in an image. The same data can give a
sharp image with high noise, or a smooth image with low noise, and the choice is made by a *weight* on each
visibility. The page says how that weight is computed, in which order and at what cost, and shows the effect
on a real image.

The word *weight* has two meanings here. A *visibility weight*, or data weight, is a statistical quantity
stored with the data: it says how noisy a visibility is. An *imaging weight* is what the imager finally uses:
the visibility weight changed by the choice of a weighting scheme. [Imaging and
deconvolution](/foundations/imaging-and-deconvolution)
explains why weighting exists.

## Where the data weights come from

`--Weight-ColName` names the column that holds the data weights, `WEIGHT_SPECTRUM` by default. It can name
another column of the Measurement Set, and a list of names multiplies them together. `readWeights()` in
`DDFacet/Data/ClassMS.py` also handles two kinds of name that are not columns:

- a name ending in `.zarr`, a column stored as a Zarr array inside the Measurement Set;
- a FITS file holding a dynamic spectrum, for the weighted imaging that the help of the option calls REW.

A third branch for a name ending in `.npy` exists in that method, and stops with a `TypeError` in this
version. A flagged visibility gets a weight of zero, and flags are shared across correlations: if one
correlation is flagged, all four are, so a visibility carries one weight per row and per channel, for all its
correlations. A column that the Measurement Set lacks stops the run; this is why the parset of the first
journey names `WEIGHT` explicitly.

## The three schemes

*Natural* weighting uses the data weights as they are: each visibility counts according to its noise, which
gives the lowest noise in the image. A radio array has many short baselines, so the centre of the $`(u,v)`$
plane receives most of the weight and the point spread function is wide. *Uniform* weighting divides each
weight by the density of data around its $`(u,v)`$ position, so that all regions of the plane count alike;
this gives the sharpest point spread function and the highest noise. *Briggs* weighting, also called
*robust*, lies between the two: with `--Weight-Robust`, written $`R`$, it behaves like uniform weighting at
$`R=-2`$ and like natural weighting at $`R=2`$. `--Weight-Mode=Briggs` and `--Weight-Mode=Robust` are the
same mode, and it is the default, with $`R=0`$.

The computation is short. Let $`D_k`$ be the sum of the data weights that fall in cell $`k`$ of a grid. Then
for a visibility in cell $`k`$:

```math
w_{\mathrm{uniform}}=\frac{w}{D_k},\qquad
w_{\mathrm{Briggs}}=\frac{w}{1+s^2 D_k},\qquad
s^2=\frac{\left(5\cdot 10^{-R}\right)^2}{\sum_k D_k^2\,/\,\sum_k D_k}
```

This is the code of `_CalcWeights_handler()` and `_finalizeWeights_handler()` in
`DDFacet/Data/ClassWeightMachine.py`. The sum in the denominator of $`s^2`$ is a mean density, weighted by
density itself. Where a cell holds far more data than this mean, $`s^2 D_k`$ dominates and the weight is
divided by the density, as in uniform weighting; where it holds far less, the term is small and the weight
stays as it is, as in natural weighting.

## The weighting grid

The grid of $`D_k`$ is separate from the grids of the facets. Its cell is the inverse of the field of view:

```math
\Delta u=\frac{1}{X\cdot\mathrm{FoV}}
```

The field of view is the size of the whole image, and $`X`$ is `--Weight-SuperUniform`, 1 by default; the
option changes the scale over which density is measured, and a value above 1 makes the cells smaller, so the
weighting responds to the density at a finer scale. For the shared observation, the log gives:

```text
ClassWeightMachine        | Calculating imaging weights on 1 [185,93]x1 grids with cellsize 9.4314,9.4314
```

The image is 6.075 degrees wide, which is 0.106 radian, and its inverse is 9.43 wavelengths. The grid covers
the half plane $`v\ge 0`$, since a visibility at $`(u,v)`$ is the complex conjugate of the one at
$`(-u,-v)`$, hence 185 cells along $`u`$ and 93 along $`v`$. DDFacet fills it channel by channel, since one
baseline falls at a different $`(u,v)`$ in each channel, measured in wavelengths.

Each chunk of data adds to this grid in a job of its own. DDFacet looks at the free memory first: if there is
room for one grid per job, the jobs write to separate grids that are summed at the end; otherwise all jobs
write to one grid, protected by semaphores, locks that work between processes. That is slower and uses less
memory.

## The case of several bands

With several [image bands](/ddfacet/explanation/wideband-imaging), `--Weight-MFS` decides how density is counted. With the
default of 1, all bands share one grid, so the weighting of the whole band is uniform or Briggs, and each
band on its own is not. With 0, each band has its own grid. The first choice gives the best point spread
function for the average image, the second keeps the bands comparable with each other.

## When this happens

Weights are computed once, at the start of a run, in a job on the input/output queue started by
`CalcWeightsBackground()`. The main process goes on with its own work and waits for the result before it
schedules the first data chunk. The job also finds the largest $`w`$ and the largest $`(u,v)`$ distance of the
data: the first for the [kernels](/ddfacet/explanation/w-projection), the second by the multi-scale machines.

The result is saved per chunk in the cache, as `ImagingWeights.npy`, and its validity depends on the sections
`Data`, `Selection`, `Freq`, `Image`, `Weight` and `DDESolutions` of the options. A change of the image size,
for example, computes the weights again, since it changes the cell of the grid. Two options add to this:
`--Weight-OutColName` writes the weights back to a column of the Measurement Set, for another program to use,
and the `--Weight-EnableSigmoidTaper` family multiplies the weights by a smooth step in baseline length, with
inner and outer limits in wavelengths, which removes short or long baselines without a hard edge.

## What the choice does to an image

Measured on the shared observation, with the settings of the first journey and column `DATA_NOGAIN`. The
size of the point spread function comes from the header of each `.psf.fits`, the peak and noise from the
restored image.

| Weighting | Restoring beam (arcsec) | Predicted noise | Peak (Jy/beam) | Measured noise (mJy/beam) |
|---|---|---|---|---|
| `Natural` | 390 × 148 | 1.00 | 2.995 | 1.35 |
| `Briggs`, $`R=2`$ | 390 × 148 | 1.00 | 2.994 | 1.35 |
| `Briggs`, $`R=0`$, the default | 316 × 114 | 1.40 | 2.996 | 1.00 |
| `Briggs`, $`R=-2`$ | 308 × 112 | 2.76 | 2.994 | 1.81 |
| `Uniform` | 308 × 112 | 2.76 | 2.994 | 1.81 |

The column *predicted noise* is computed from the weights in the cache, with $`w`$ the imaging weights. It is
the noise relative to natural weighting, for a noise that is the same on all visibilities:

```math
\frac{\sqrt{N\sum w^2}}{\sum w}
```

The table shows the usual trade-off between resolution and noise. The extremes of `Briggs` match `Natural`
and `Uniform`, as the formula says they should. `Briggs` with $`R=0`$ gives almost the resolution of uniform
weighting with half of its predicted noise, which is why it is the default.

The measured noise follows the prediction from $`R=0`$ to uniform, and goes against it at the natural end, so
on this image thermal noise is not the only thing that sets the level of the background. These runs do not
separate the other causes; the likely one is faint structure left by deconvolution, which the wider PSF of
natural weighting spreads further. The prediction applies where thermal noise dominates, and natural
weighting then gives the lowest noise.

Two practical remarks follow. The deconvolution adapts to the PSF that the weights give, so a good choice
depends on what the image is for. And a weighting that sharpens the PSF also raises its sidelobes in a sparse
array, which makes the [minor cycle](/ddfacet/explanation/major-and-minor-cycles) work harder.

## Related

[Imaging and
deconvolution](/foundations/imaging-and-deconvolution) · [Wideband imaging](/ddfacet/explanation/wideband-imaging) · [The options of `DDF.py`](/ddfacet/reference/ddf-options), section `Weight`
