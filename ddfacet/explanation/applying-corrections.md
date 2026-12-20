---
title: "Applying direction-dependent corrections"
---

*Explanation · [All explanations](/ddfacet/explanation) · [DDFacet](/ddfacet)*

This page explains what DDFacet does with a calibration solution or a beam model: at which point of a run a
correction enters, in which line of the gridder it is applied, and how the image is normalised afterwards.
Direction-dependent correction is why DDFacet exists, and the details have direct consequences: they explain
why a residual image and a final image can have different flux scales, and why a correction changes the point
spread function. [The measurement equation](/foundations/measurement-equation)
introduces Jones matrices, and [Facets and tessellation](/ddfacet/explanation/facets) says how the sky is cut.

## The problem

Each station $`p`$ sees the sky in direction $`s`$ through a *Jones matrix* $`J_{p,s}`$, a 2×2 complex matrix
that depends on time and frequency. It contains the errors that a calibration measures, called *solutions*
here, and the *station beam*, or primary beam, the sensitivity of the station across the sky. (The word *beam*
also names the synthesised beam, the point spread function of an image; this page uses *PSF* for that.)

For a sky made of a single source in direction $`s`$ with brightness matrix $`B`$, a 2×2 matrix that describes
the source in each polarisation, the visibility of the baseline between stations $`p`$ and $`q`$ is

```math
V_{pq}=J_{p,s}\,B\,J_{q,s}^{H}\;e^{-2i\pi(ul+vm+w(n-1))/\lambda}
```

A real visibility sums this over all directions, each with its own matrices, so a correction cannot be
applied to a visibility as a whole. DDFacet's answer is one image per [facet](/ddfacet/explanation/facets), applying to all the
data, for that facet, the correction of the facet's direction.

## Where the matrices come from

The matrices are prepared in the input/output job that reads a chunk of data, by `ClassJones.InitDDESols()`
in `DDFacet/Data/ClassJones.py`. Two independent sources feed it.

**Calibration solutions** are named by `--DDESolutions-DDSols`: a file of killMS solutions, given by name or
as a path, an H5parm file, or a list of several. With a list, `MergeJones()` multiplies them together on a
common set of time intervals. The solutions have their own directions.

**A beam model** is named by `--Beam-Model`; `InitBeamMachine()` creates one of `ClassLOFARBeam`,
`ClassFITSBeam`, `ClassGMRTBeam`, `ClassATCABeam`, `ClassNenuBeam` or `ClassEveryBeam`. The beam is evaluated
at the centre of each facet, or of each calibration direction with `--Beam-At=tessel`, every `--Beam-DtBeamMin`
minutes. With solutions, the beam takes the time intervals of the solutions.

Both give an array of six dimensions: time, direction, station, frequency band, and the two axes of the
matrix. Two mapping tables go with each array: one gives, for each row of data, the time interval of its
matrix, and the other gives, for each channel, the frequency band of its matrix. All this is stored in the
data chunk in shared memory, as `DATA["killMS"]` and `DATA["Beam"]`, and cached per chunk as `JonesNorm_killMS`
and `JonesNorm_Beam`. Each facet uses the direction nearest to its centre, a choice made in
`GiveParamJonesList()` in `DDFacet/Imager/ClassDDEGridMachine.py`.

## What the gridder does to one visibility

The correction is applied in `gridder.h`, inside the loop over the visibilities of a block, before averaging.
This is the central line of the method:

```c
VisMeas = (JS.J0H.times(VisMeas)).times(JS.J1);
```

For a visibility of the baseline $`(p,q)`$ in facet $`\phi`$, the gridder computes

```math
\tilde{V}_{pq}=J_{p,\phi}^{H}\;V_{pq}\;J_{q,\phi}
```

$`H`$ stands for the *adjoint*, the conjugate transpose of a matrix. This is the adjoint of the Jones matrix,
not its inverse: a dirty image is the adjoint of the measurement operator applied to the data, as Tasse et al.
(2018, section 3) write it. An inverse would multiply the noise wherever a matrix is small, for example far
out in the beam; the adjoint gives those visibilities a low influence instead. The price is that the flux
scale must be restored afterwards, which the next section describes.

The matrices themselves are computed by `JonesServer::updateJones()` in `DDFacet/Gridder/JonesServer.cc`. It
looks up the time interval and the band of the current row and channel, recomputes the matrices only if the
baseline, the time or the band has changed, and takes $`J=J_{\mathrm{sol}}\,J_{\mathrm{beam}}`$ when both
sources are present.

Order matters: for each visibility of a block the loop runs phase rotation to the facet, then the Jones
correction, then the accumulation in the sum of the block. The average of the block is thus an average of
corrected visibilities, which is why long averages are allowed ([Smearing and baseline-dependent
averaging](/ddfacet/explanation/smearing)). `--Comp-BDAJones`, set to `grid` or `both`, changes this order: the matrix is applied
once to the sum of the block, using the matrix of its middle row. This is faster, and inaccurate if the
matrices vary within a block.

## How the image is normalised

The adjoint leaves its mark on the amplitude. In a facet, a source of true flux $`S`$ ends up in the image with
about the weighted mean of $`J^H J`$ as a factor. For each block, the gridder adds up a scalar measure of this
factor, with the weight of each visibility:

```c
BB=(abs(J0[0])*abs(J1[0])+abs(J0[3])*abs(J1[3]))/2.;
BB*=BB;
```

This uses the diagonal terms of the matrices only, the same reduction as Tasse et al. (2018, section 3.5). A
*Mueller matrix* is the 4×4 matrix that combines the Jones matrices of the two stations of a baseline; they
treat these matrices as diagonally dominant and reduce them to scalars. The sum, divided by the sum of
weights, gives one number per facet and per band, written $`N_\phi`$ here and kept as `SumJonesNorm` in the
code. It corresponds to the square of the correction $`\tilde{M}_\nu`$ of their equation 34; `BB` is a scalar,
while their $`\tilde{M}_\nu`$ is a matrix. The matrix form is available with `--RIME-FullMTilde`, for
`--RIME-PolMode=IQUV` only.

When facets are stitched, the image of a facet is divided by the sum of weights and by $`\sqrt{N_\phi}`$. A
source of true flux $`S`$ then appears with a value of about $`S\sqrt{N_\phi}`$. This choice has one important
property, shown by Tasse et al. (2018, equation 35): the noise of the image becomes uniform across facets, so
a single threshold applies to all of them. The values of all the facets are stitched into an image with the
same spatial weights as the data. This is the `JonesNorm` image; its square root says, at each pixel, how much
of the true flux the image shows.

## What happens to the point spread function

A correction changes the PSF, because it changes how each visibility contributes, so the facet machine of the
PSF applies the matrices too. Each unit visibility is replaced by $`J_p J_q^{H}`$, which is what a point of
1 Jy at the facet's centre would produce, and the gridder then applies the same adjoints. The result is
normalised like the image, then scaled to a peak of 1 for the minor cycle. This is why each facet has its own
PSF: the PSF of a facet with strong errors has the correct shape for that facet, and the deconvolution of
that facet stays consistent with the data. Tasse et al. (2018, section 3.6) note the limit: DDFacet computes
the Stokes I PSF and assumes it for all Stokes parameters, which treats polarisation leakage as negligible.

## Two flux scales

The residual image, the dirty image and the model subtracted in the minor cycle live on the scale of the
normalised image. This is the *apparent* scale: fluxes as the telescope sees them, attenuated by the beam. The
true scale of the sky is *intrinsic*, and the two are related by

```math
I_{\mathrm{intrinsic}}=\frac{I_{\mathrm{apparent}}}{\sqrt{\mathrm{JonesNorm}}}
```

The files follow this: `<name>.dirty.fits` and `<name>.app.restored.fits` are apparent, and
`<name>.dirty.corr.fits` and `<name>.int.restored.fits` are intrinsic. The model itself is kept on the
intrinsic scale: a minor cycle divides each peak by $`\sqrt{\mathrm{JonesNorm}}`$ before it stores a
component, and subtracts the PSF on the apparent scale. Noise on the apparent image is uniform, while noise
on the intrinsic image rises towards the edges of the beam, so judge an apparent image by eye and measure
fluxes on an intrinsic one.

## The way back through the degridder

To predict visibilities from a model the degridder reverses the order: it reads the grid once for a block,
which gives a model visibility $`\hat{V}`$ on the intrinsic scale, and then for each visibility of the block
applies the matrices in the forward direction and rotates the phase back:

```c
visBuff = JS.J0.times(corr_vis);
visBuff = visBuff.times(JS.J1H);
visBuff.scale(corr);
```

This is $`J_p\,\hat{V}\,J_q^{H}`$, the true measurement equation. A major cycle therefore compares the data
with what the corrected model would really produce, with all the time and frequency dependence of the Jones
matrices, which makes the loop consistent even if the normalised image and the local PSF are approximations.

## The limit of a constant correction

Inside a facet the correction is constant, while the true error varies; for a beam the correction is exact at
the centre of a facet and in error elsewhere. The error appears as a step in the flux scale between facets.
Tasse et al. (2018, section 3.7) work this out, and note that a smooth correction in the image plane can
repair the flux scale when no direction-dependent correction is applied. DDFacet has this as an option:
`--Beam-Smooth=1` computes an average beam on a coarse grid of `--Beam-SmoothNPix` pixels by side, with
`ClassBeamMean`, writes a `SmoothNorm` image and uses it to correct the flux scale of the output. In a real
data set the errors of the ionosphere vary on smaller scales than the facets, and only more facets can improve
this; [Facets and tessellation](/ddfacet/explanation/facets#what-the-choices-cost) gives the cost.

## What the options change

| Option | Effect |
|---|---|
| `--DDESolutions-DDModeGrid`, `--DDESolutions-DDModeDeGrid` | apply the amplitude (`A`), the phase (`P`) or both (`AP`) of the solutions, in the gridder or the degridder |
| `--DDESolutions-GlobalNorm` | divides the solutions by a mean, by station or by baseline, to remove a global amplitude |
| `--DDESolutions-JonesNormList` | one of `A`, `P` or `AP` per solution file, applied when the file is read |
| `--Beam-At` | evaluates the beam per facet, or per calibration direction |
| `--Beam-DtBeamMin` | sets how often the beam is evaluated |
| `--Beam-NBand` | sets over how many bands the beam is evaluated, 0 for one per channel |
| `--Facets-SkipTh` | skips the gridding of a facet whose mean Jones power is below this value, for mosaics |
| `--Data-ApplyJonesCorr` | applies the inverse of a solution to the visibilities as they are read, for all facets alike |

`--DDESolutions-JonesMode` chooses a shorter matrix product in the older routines in C, those of
`--RIME-BackwardMode=BDA-grid-classic` and `--RIME-ForwardMode=BDA-degrid-classic`; the default gridder and
degridder ignore it and always apply a matrix in full.

Measured on the shared observation, with the five directions of the first journey and solutions from killMS,
on column `DATA`:

| Run | Peak (Jy/beam) | Noise (mJy/beam) | Dynamic range | Major cycles |
|---|---|---|---|---|
| no solutions | 1.737 | 33.19 | 52 | 2 |
| solutions, amplitude and phase, the default | 2.960 | 1.08 | 2,744 | 3 |
| phase only, `DDModeGrid=P` and `DDModeDeGrid=P` | 2.925 | 5.86 | 500 | 2 |
| `--Comp-BDAJones=both` | 2.960 | 1.13 | 2,630 | 3 |

The errors of this observation have an amplitude of 11 %, and ignoring it leaves the noise more than five
times higher. Applying the matrices per block lowers the dynamic range by 4 %: that run took 59 s instead of
76 s, on a machine shared with other work, so read the times as an order of magnitude. Its use is for a run
in which the cost of a matrix product per visibility dominates.

## Related

[The measurement equation](/foundations/measurement-equation) · [Calibration](/foundations/calibration) · [Facets and tessellation](/ddfacet/explanation/facets) · [Add a beam model](/ddfacet/how-to/develop/add-a-beam-model) · Tasse et al. (2018), [A&A 611, A87](https://doi.org/10.1051/0004-6361/201731474)
