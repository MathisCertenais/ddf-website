---
title: "Deconvolution algorithms"
---

*Explanation · [All explanations](/ddfacet/explanation) · [DDFacet](/ddfacet)*

This page explains the deconvolution algorithms that the tree holds: what each one assumes about the sky, how
it searches, and what it costs. All of them solve one problem and differ in what they take a source to be;
choosing among them is a choice between speed, flexibility and the kind of sky at hand. Each algorithm here is
a minor cycle, so the page assumes [Major and minor cycles](/ddfacet/explanation/major-and-minor-cycles). Tasse et al. (2018,
section 4) describe HMP and SSD; the paper does not describe the other algorithms, so for those this page
rests on the code.

## The common problem

The problem, as Tasse et al. (2018, section 4) set it out, is to estimate a sky from a residual image, given a
local point spread function (PSF). The normalised image is the sky convolved by a PSF that varies from one
[facet](/ddfacet/explanation/facets#one-point-spread-function-per-facet) to the next. Each algorithm chooses a set of building
blocks, called a *dictionary* or a *basis*, and looks for the combination that explains the image. Two choices
separate them: the shape of the blocks (points, Gaussians, or free pixels), and the size of the search (one
block at a time, or many together). One block at a time is fast, and a sum of such choices can be a poor
description of extended emission; solving many pixels jointly gives better extended emission and costs more,
roughly as a power of the number of pixels.

## The list of algorithms

`--Deconv-Mode` selects one, in `ClassImagerDeconv.Init()`. The help of the option lists five; the code
accepts three more, shown below, and the option's list is not enforced on the command line.

| `--Deconv-Mode` | Directory | Components | Search | Mask needed | Polarisation |
|---|---|---|---|---|---|
| `Hogbom` | `HOGBOM/` | points | one peak at a time | no | I, Q, U, V |
| `HMP` | `MSMF/` | points and optional Gaussians | one local fit at a time | no | I only |
| `SSD` | `SSD/` | pixels of an island | joint per island, by genetic algorithm | yes | I only |
| `SSD2` | `SSD2/` | pixels, with a polynomial spectrum | joint per island | yes | I only |
| `SSD3` | `SSD3/` | pixels, with a polynomial spectrum | joint per island | yes | I only |
| `WSCMS` | `WSCMS/` | points and Gaussians of a set of scales | best scale, then a loop on it | no | I only |
| `WSCMS2` | `WSCMS2/` | same | same | no | I only |
| `MultiSlice` | `MultiSliceDeconv/` | an image per band | one image at a time, with an external solver | no | I only |

*Mask needed* means the run stops without one. Automatic masks are available to HMP and the SSD family alone,
so WSCMS and Hogbom take an external mask, or none.

## Hogbom CLEAN

`--Deconv-Mode=Hogbom` is the classical method of Högbom, known as CLEAN. At each iteration it finds the
brightest pixel of the mean residual, and subtracts the PSF of its facet, scaled by `--Deconv-Gain`, from each
band. `DDFacet/Imager/HOGBOM/ClassImageDeconvMachineHogbom.py` describes itself as a minimal reference for the
interface of a deconvolution algorithm. With several bands it fits a polynomial in frequency to the fluxes at
the peak, with `--Hogbom-PolyFitOrder` terms, and stores the coefficients.

It is the only algorithm here that deconvolves polarisation: Stokes I and V are cleaned separately, and Q and U
jointly by default (`--Hogbom-LinearPeakfinding=Joint`), by searching in the map of their total intensity, the
method of Pratley and Johnston-Hollitt, as the help says. A point model suits a field of point sources.
Extended emission becomes a large number of small components, which is slow, and takes the shape of the PSF at
the end.

## Hybrid matching pursuit

*Hybrid matching pursuit* (HMP) is the default and the closest to CLEAN. Tasse et al. (2018, section 4.1)
describe it as similar to multi-term multi-scale CLEAN (MTMS-CLEAN), a method of the same family that fits
several scales and a Taylor series in frequency; three differences: the data is gridded only once, a set of
pixels is used rather than only the brightest, and all the coefficients of the basis are estimated at each
iteration. The code is in `DDFacet/Imager/MSMF/`, multi-scale, multi-frequency.

**The basis.** `ClassMultiScaleMachine.MakeListScales()` builds a list of functions, each a shape with a
spectrum. Shapes come from `--HMP-Scales`, a list of widths in pixels, with `--HMP-Ratios` and `--HMP-NTheta`
for elongated Gaussians; the value 0 stands for a point. Spectra are power laws with indices from
`--HMP-Alpha`, by default 11 values from −1 to 1; the value 0 always comes first. With a single band the
spectra are dropped, so the default run has one function in its basis and HMP behaves as CLEAN. The list has
one entry per pair of shape and spectrum: 4 scales and 11 spectra hold 44 entries.

**What is precomputed.** Each function is convolved with the PSF of a facet, in each band, and stored. This is
done once per facet: the central facet first, in the main process, and each of the others in a job called
`InitHMP`. The cube is then multiplied by a taper, the weight function of the local fit, and its
pseudo-inverse is computed. Start-up of HMP therefore grows with facets, scales and spectra, and
`--Cache-HMP=1` can store the result.

**One iteration.** `Deconvolve()` finds the brightest pixel; `GiveLocalSM()` takes the cutout of the image cube
around it and solves for the coefficients of all the basis functions in that region. With the default
`--HMP-SolverMode=PI` this is a linear least-squares fit using the stored pseudo-inverse, equation 52 of the
paper; the solution is a local sky model, and a fraction `--Deconv-Gain` of it, convolved with the PSF, is
subtracted from the cube. `--HMP-SolverMode=NNLS` replaces the pseudo-inverse by non-negative least squares,
which costs more per iteration; Tasse et al. report that in their experience it gives the best results on
extended emission.

**Regularisation.** A fit of many functions to one small region can give large coefficients of opposite signs.
The value `coef1` shrinks the solution when its sum disagrees with the flux at the peak; with `--HMP-Kappa`,
`coef2` shrinks it when the spread of the coefficients is large; the result is then blended with a single point
at that pixel. The cost per iteration is small and constant, since it depends on the size of the cutout and of
the basis. HMP has one weakness: it still takes one local decision at a time, in a fixed dictionary, so an
extended source that no combination of the dictionary matches ends up as many small corrections.

## SSD and its genetic algorithm

*Sub-space deconvolution* (SSD) works with regions of the image. Tasse et al. (2018, section 4.2) start from
an observation: joint deconvolution of all pixels is stable and cannot be afforded on a large image, while
matching pursuit is cheap and less stable on extended emission. SSD solves jointly, in each bright region, an
*island*.

**The islands.** `ClassIslandDistanceMachine` finds the connected groups of pixels of the mask, keeps those
whose peak exceeds the threshold of this cycle, and makes them convex. Two islands are merged if they are
closer than the first value of `--SSDClean-MinMaxGroupDistance`, in pixels, or if the PSF, taken at the
distance between them, exceeds 5 % of its peak; in both cases they must be closer than the second value. This
is why SSD requires a mask.

**The initial model.** Each island with at least `--GAClean-MinSizeInit` pixels is first deconvolved by a
small HMP, with the scales of `--GAClean-ScalesInitHMP`, or by MORESANE with `--SSDClean-InitType=MORESANE`,
which gives a good starting point and saves generations.

**The genetic algorithm.** A *genetic algorithm* keeps a population of candidate solutions and, in each
generation, selects the better ones, mixes them and alters them at random. The code uses the library DEAP, in
`SSD/GA/ClassEvolveGA.py`, and the paper calls one candidate a *sourcekin*, giving the principle and leaving
out the numbers, which are these.

| Element | Value | Source |
|---|---|---|
| individual | the flux and the spectral index of each pixel of the island | `--SSDClean-SSDSolvePars` |
| population | 50 | `--GAClean-NSourceKin` |
| generations | 50 | `--GAClean-NMaxGen` |
| selection | tournament between 3 individuals | `tools.selTournament` |
| crossover | uniform, each gene swapped with probability 0.5, for pairs chosen with probability 0.3 | `tools.cxUniform`, `cxpb` |
| mutation | an individual is mutated with probability 0.5, in one of five ways | `mutGaussian`, `mutpb` |
| best individual | always kept in the next generation | `eaSimple()` in `SSD/GA/algorithms.py` |

The five kinds of mutation, in `ClassMutate.py`: add Gaussian noise to a few pixels; set a tenth of the
non-zero pixels to zero, which favours sparse models; move part of the flux of a few pixels to a neighbouring
pixel; scale all fluxes by a factor near 1; add a small offset to all of them. The weights of the five in the
call are 0.2, 0.5, 0.2, 0.2 and 0.2, so the second kind is picked more than twice as often as any other.

The *fitness*, the score of an individual, is computed in `GiveFitness()` of `SSD/ClassArrayMethodSSD.py`: it
takes the model of that individual, convolves it with the PSF, subtracts it from the data of the island, and
sums the squares divided by the noise variance, the term `Chi2`. The term `MinFlux` adds a penalty for
negative fluxes. These are the default entries of `--SSDClean-SSDCostFunc`; other entries exist in the code,
such as `BIC`, which penalises each non-zero pixel. The first generation is built from the previous best model
of the island and the HMP model, plus noise of 0.1 % of the peak, so evolution starts near a good solution.

**Parallelism.** Islands are independent, so the time goes to whichever island has the most pixels. Islands up
to `--SSDClean-ConvFFTSwitch` pixels, 1,000 by default, are handled by one process each, and their convolution
uses a matrix; larger ones are handled one at a time, with their population spread over the processes, and
their convolution uses a Fourier transform.

**Convergence.** A joint fit inside an island ignores what neighbouring islands leak into it through the PSF
sidelobes. Tasse et al. (2018, section 4.2) show, on a simple model with two islands of one pixel, that this
bias shrinks at each major cycle, as a power of the sidelobe level, so SSD converges through its major cycles.

## SSD2 and SSD3

These are variants of the same idea, in separate directories; the paper does not describe them.

**SSD2** has a polynomial spectrum per pixel, of order `--SSD2-PolyFreqOrder`, instead of a spectral index. Its
`--SSD2-InitType` can chain several initial models, by default HMP and then `MultiSlice:Orieux`. It
re-estimates only the islands that matter until the last cycles, and `--SSD2-NLastCyclesDeconvAll` sets how
many final cycles treat all islands. It prints a warning if `--Deconv-MaxMajorIter` is above 3, and advises at
most three major cycles.

**SSD3** continues along this line with more options. Its `--SSD3-InitType` accepts size limits, as in
`HMP_0-50`, for islands of up to 50 pixels; `--SSD3-GAIslSize` limits the genetic algorithm to a range of
sizes; `--SSD3-RunSimpleClean` handles the islands that neither initial model covered. It is the only
algorithm that runs its minor cycle on all MPI ranks. The help describes `--SSD3-Posterior`, an estimate of
the posterior distribution by Stein variational methods, as not ready. Both give a *best model* per island,
with a cost per cycle far above that of HMP, and suit a final deep image after a cheaper start.

## WSCMS

`--Deconv-Mode=WSCMS` implements the multi-scale algorithm of the WSClean imager ([Offringa and Smirnov
2017](https://doi.org/10.1093/mnras/stx1547)), as the header of its file says. The minor cycle chooses a scale
first and then works at that scale for a while: `ClassScaleMachine` keeps a set of Gaussian scales, from
`--WSCMS-Scales` or chosen from the PSF up to `--WSCMS-MaxScale` pixels. At each pass it finds the scale whose
convolved residual has the highest peak, with a bias `--WSCMS-MultiScaleBias` that controls the preference
between scales; it then runs a *sub-minor loop* of up to `--WSCMS-NSubMinorIter` iterations at that scale, on a
subset of pixels, down to `--WSCMS-SubMinorPeakFact` of the peak. A spectrum is fitted with
`--WSCMS-NumFreqBasisFuncs` polynomial terms.

Compared with HMP the search is global per scale, and needs no pre-computed cutout for each scale and
spectrum, which saves start-up time when many scales are in use. It stops on the thresholds of [Major and
minor cycles](/ddfacet/explanation/major-and-minor-cycles) and on its own limits, `--WSCMS-MinorStallThreshold` and
`--WSCMS-MinorDivergenceFactor`. `WSCMS2` is a second version, in `DDFacet/Imager/WSCMS2/`, with the sub-minor
loop moved to `ClassWSCMS_MinorLoop.py`; its options are shared with `WSCMS`, and it is absent from the help of
`--Deconv-Mode`.

## MultiSlice

`--Deconv-Mode=MultiSlice` treats each image band as an independent deconvolution problem and fits a polynomial
through the results, as the help of the section `MultiSliceDeconv` says. `--MultiSliceDeconv-Type` chooses
between two solvers. The form `MultiSlice:Orieux` belongs to `--SSD2-InitType`, and as a value of `--Deconv-Mode`
stops the run with `Unknown model type`.

- `MORESANE` is the MORESANE algorithm of [Dabbech et al. (2015)](https://doi.org/10.1051/0004-6361/201424602), through the optional package `pymoresane`. It is the default value of the option. As a `--Deconv-Mode` in this version, it stops with `NameError: name 'psf'`.
- `Orieux` is a convex deconvolution, with an optional positivity constraint and a Huber penalty, which grows as a square for small values and linearly for large ones. It is in `MultiSliceDeconv/Orieux/`, works in the Fourier domain and needs no extra package. It needs a mask: without one, it stops with a `TypeError`.

A third value, `Sara`, imports a package that no dependency group of DDFacet declares. In this tree these
solvers mostly serve as initial models for SSD and SSD2; MORESANE can also initialise SSD, with
`--SSDClean-InitType`.

## A comparison on one observation

These runs use the shared observation, on column `DATA_NOGAIN`, with `--Freq-NBand=2` and at most three major
cycles, on four cores of a shared machine. This sky holds only point sources and is a poor test of extended
emission, so read the tables for cost and behaviour, not as a ranking; its brightest source is 3 Jy. The first
table uses the automatic mask, which only HMP and the SSD family accept.

| `--Deconv-Mode` | Time | Iterations | Peak (Jy/beam) | Noise (mJy/beam) | Dynamic range |
|---|---|---|---|---|---|
| `HMP` | 77 s | 3,146 | 2.995 | 1.05 | 2,840 |
| `HMP`, `--HMP-Scales=[0,2,4,8]` | 513 s | 4,059 | 2.995 | 1.20 | 2,487 |
| `HMP`, the same scales, `--HMP-SolverMode=NNLS` | 446 s | 2,782 | 2.996 | 1.02 | 2,947 |
| `SSD` | 435 s | none | 3.000 | 0.89 | 3,378 |
| `SSD2` | 486 s | none | 3.000 | 0.90 | 3,348 |
| `SSD3` | 481 s | none | 2.998 | 1.00 | 3,011 |

The second table uses one fixed mask for all algorithms, taken from the reference run, with `--Mask-External`.

| `--Deconv-Mode` | Time | Iterations | Peak (Jy/beam) | Noise (mJy/beam) | Dynamic range |
|---|---|---|---|---|---|
| `HMP` | 59 s | 4,762 | 2.995 | 1.19 | 2,513 |
| `Hogbom` | 53 s | 4,316 | 2.996 | 1.22 | 2,462 |
| `WSCMS` | 51 s | 4,684 | 2.996 | 1.23 | 2,439 |
| `WSCMS2` | 103 s | 20,122 | 2.984 | 1.52 | 1,962 |
| `MultiSlice`, type `Orieux` | 84 s | none | 2.932 | 18.86 | 155 |

Four points come out of these runs.

- **SSD gives the lowest noise, at a high cost.** SSD and SSD2 reach the peak of 3 Jy and a noise 15 % lower than plain HMP, in about six times the time; most of that went into the initial models of the islands and the evolution. For this sky the log reports 28 islands, grouped into 13 because of their mutual contamination through the PSF.
- **The cost of HMP follows the size of its basis.** With 4 scales and 11 spectra the local fit has 44 functions, and the run takes more than six times as long. On a sky of points it gives nothing for that.
- **The mask matters as much as the algorithm.** The methods of the second table differ little, apart from the last two. Without any mask, with the settings of this parset, HMP and Hogbom cleaned noise and sidelobes until the total of 20,000 iterations ran out, in the first minor cycle; they ended with a peak of 2 Jy and a noise of 18 mJy/beam, and DDFacet still reported success.
- **An algorithm can be the wrong tool.** The smooth solution of `Orieux` does not suit isolated points, and `WSCMS2` reached the limit of 20,000 iterations after a stall in the minor cycle.

## Related

[Major and minor cycles](/ddfacet/explanation/major-and-minor-cycles) · [Wideband imaging](/ddfacet/explanation/wideband-imaging) · [Add a deconvolution algorithm](/ddfacet/how-to/develop/add-a-deconvolution-algorithm) · Tasse et al. (2018), [A&A 611, A87](https://doi.org/10.1051/0004-6361/201731474)
