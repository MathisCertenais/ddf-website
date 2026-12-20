---
title: "How killMS predicts the model"
---

*Explanation · [All explanations](/killms/explanation) · [killMS documentation](/killms)*

A solver compares data with the *model* of the sky. This page follows it from
catalogue, image or column to the kernels $`K_{pq}^{(d)}`$ of
[the calibration equation](/killms/explanation/calibration-problem). With a large model,
prediction dominates runtime, and what it omits is what gains absorb.

## Kernels

For station $`p`$, direction $`d`$ and each visibility in an interval,
$`K_{pq}^{(d)}`$ is what baseline $`pq`$ records from direction $`d`$ alone
with gains 1. `ClassJacobianAntenna.CalcKernelMatrix` computes them once per
interval; they are stored in shared memory and reused by every iteration and
block. Each antenna job `_worker_initJM` computes kernels of one station, one
direction at a time, all channels; each baseline is predicted twice (once per
station). `KernelMat_AllChan` has axes [correlation block, direction, row,
channel] with 16-byte complex values. Prediction returns four correlations;
killMS keeps XX and YY (averaged in `Scalar` mode).

## Catalogue

With `--SkyModel` or `--FITSSkyModel`, `ClassSM` from DDFacet's `SkyModel`
package reads the source list. `Cluster` assigns sources to directions; empty
directions are removed by `CutEmptyDirs`. For one direction,
`predictKernelPolClusterCatalog` calls `predictJones2_Gauss` in
`Predict/predict.c`. Each source $`s`$ adds

```math
K_s = S(\nu) \; f(u,v,\lambda) \; \exp\!\left( \frac{2 \pi i}{\lambda} \big( u l + v m + w (n-1) \big) \right) \; D
```

- $`u,v,w`$: baseline coordinates (m) from `UVW`;
- $`l,m`$: direction cosines; $`n = \sqrt{1-l^2-m^2}`$;
- $`\lambda,\nu`$: channel wavelength and frequency;
- $`S(\nu)`$: flux density; $`f`$: source shape (1 = point);
- $`D`$: channel/time averaging factor (1 unless correction on).

XX and YY receive equal values; a 1 Jy Stokes I source adds 1 Jy to each. A
kernel is the sum over sources of its direction.

**Sign.** Positive exponent here, where
[Tasse (2014a)](https://arxiv.org/abs/1410.8706) writes minus, from the
baseline-vector convention: on the simulated observation the positive sign
leaves a 1.41 Jy residual (the noise), the negative sign 4.40 Jy.

**Spectrum.** $`S(\nu) = I(\nu/\nu_0)^\alpha`$ from `I`, `alpha`, `RefFreq`;
$`\nu_0`$ comes from the first source of the direction, so several reference
frequencies in one direction are misread.

**Shape.** `Type`:

| `Type` | Source | $`f`$ |
|---|---|---|
| 0 | point | 1 |
| 1 | Gaussian (`Gmin`, `Gmaj`, `Gangle`) | $`\exp\big(-2 \pi^2 (G_0^2 + G_1^2) / \lambda^2\big)`$ |
| 2 | uniform disc of size `Gmaj` (log calls it `BOX`) | $`2 J_1(x)/x`$, $`x = \pi \sqrt{u^2+v^2} \, G_{\mathrm{maj}}/\lambda`$ |

$`G_0,G_1`$ are $`u,v`$ rotated by `Gangle` and scaled by the widths; $`J_1`$
is a Bessel function; tables are built at startup.

**Smearing.** `--Decorrelation` (DDFacet `--RIME-DecorrMode` syntax: `F`, `T`,
`FT`, `O`=`T@AzEl`, or terms like `F@Phase,T@AzEl`) multiplies the kernel by
$`\sin\phi/\phi`$:

```math
\phi_F = \frac{\pi \, \Delta\nu}{c} \big( ul + vm + w(n-1) \big), \qquad
\phi_T = \frac{\pi \, \nu}{c} \, \frac{\mathrm d}{\mathrm d t}\big( ul + vm + w(n-1) \big) \, \Delta t
```

**Evenly spaced channels** advance the phase by a constant: one complex
exponential per row plus one product per channel (log: `Channels are
equidistant, can go fast`).

## Image model

With `--BaseImageName`, the model is a DDFacet `DicoModel` of deconvolution
components. `ClassPreparePredict` (`Predict/ClassImageSM2.py`) inherits from
DDFacet's imager, builds a model image at solution-band frequencies, cuts it
into facets and transforms each facet; each solve direction owns facets in
`DicoJonesDirToFacet` (see
[Facets](/ddfacet/explanation/facets)).
`predictKernelPolClusterImage` degrids facets with DDFacet's `GridMachine.get`
and sums them per direction.

- `--NodesFile` replaces the model tessellation with a direction catalogue.
- `--ThSolve` drops directions below a fraction of brightest apparent flux;
  `--ClusterAngularCutDeg` drops directions far from the MS phase centre. Both
  keep identity solutions.
- `--wmax` flags rows beyond largest w, possibly leaving stations unsolved.
- `--NChanPredictPerMS` sets prediction bands (0 takes `--NChanSols`); each
  channel takes its band's value.
- Prediction products use `<MS or list without .txt>.<OutSolsName or kMS>.kMS.*`,
  not `BaseImageName`.

On the simulated observation an image model (729² pixels, 5 facets) took 43 s,
about as long as a 30-source catalogue. [Tasse
(2014b)](https://doi.org/10.1051/0004-6361/201423503) notes model application
usually dominates calibration cost for large images.

## Column model

With `--SkyModelCol`, the model is already in a Measurement Set column;
`CalcKernelMatrix` reads it without prediction. A column holds the whole sky,
so there is one direction at the phase centre: direction-independent
calibration.

## Beams and earlier solutions

A *beam* is the station sensitivity pattern. With `--BeamModel`, the beam is
multiplied into kernels; `--PreApplySols` adds earlier solutions.
`_workerLoadNextVisChunk` gathers them once per chunk, `ClassJonesDomains`
merges them on a common grid, and `ApplyJones` (in `predict.c`) applies them.

| `--BeamAt` | Evaluated at | Models |
|---|---|---|
| `facet` | facet centre (default) | image; catalogue from an image |
| `tessel` | direction centre | all |
| `meansource` | mean source position | catalogue |
| `preapply` | directions of first `--PreApplySols` | image |

With no beam model, `BeamAt` is set to `tessel`. In FITS tests `meansource`
failed with both model types and `facet`/`tessel` with a catalogue: a beam
needs an image model. Solutions after a pre-applied beam are relative to it;
the imager must apply the same beam. `--BeamCutoffFactor` sets beam to
$`10^{-6} I`$ beyond `Factor*lambda/D` from pointing centre (0 off).

## Compression

`--CompressionMode auto` averages each baseline into a few numbers per
interval: `ClassAverageMachine` phase-shifts towards each compression direction
(default solve directions) and averages over interval and frequency block,
for data and kernels. Needs `--PolMode Scalar`; `--MergeStations` merges
listed stations. Simulated CohJones: 1.07° phase error vs 0.88° without, 1.15°
with `--MergeStations [s000]`; KAFCA fails with `IndexError`. Compression
disables free-predict options and `--ClipTh`.

## What prediction leaves out

- Catalogue prediction reads Stokes I only (`Q`, `U`, `V` unused).
- Cross hands are dropped: model matrix is diagonal.
- Missing sky is absorbed by gains, suppressing real flux
  ([Regularisation](/killms/explanation/regularisation)).
- One gain per direction corrects well only near its centre.
- Without `--Decorrelation`, far sources on long baselines are too bright.

## Code map

| Part | Code |
|---|---|
| direction loop | `ClassJacobianAntenna.CalcKernelMatrix` |
| dispatch | `ClassPredict.predictKernelPolCluster` |
| catalogue | `predictKernelPolClusterCatalog`, `predictJones2_Gauss` in `predict.c` |
| image | `predictKernelPolClusterImage`, `ClassPreparePredict` |
| column | `SM.Type=="Column"` branch of `CalcKernelMatrix` |
| pre-applied | `ClassChunkServer._workerLoadNextVisChunk`, `ClassJonesDomains`, `ApplyJones` |
| compression | `ClassAverageMachine` |
| beam | `ClassBeamMachine` |

## Related

- [The direction-dependent calibration problem](/killms/explanation/calibration-problem)
- [How a run is organised](/killms/explanation/how-a-run-is-organised)
- [`kMS.py` options](/killms/reference/kms-options)
