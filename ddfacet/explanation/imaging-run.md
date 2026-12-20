---
title: "The imaging run from start to end"
---

*Explanation · [All explanations](/ddfacet/explanation) · [DDFacet](/ddfacet)*

This page follows one real run of `DDF.py` from the command line to the final images, stage by stage; the
other explanation pages take one stage in depth. The run uses 40 stations, 187,200
rows, 8 channels, a 729-pixel image, five facets and four CPU cores. The log lines
and numbers below come from this run.

```text
DDF.py tour.parset --Data-ColName=DATA_NOGAIN --Output-Name=out/fullmem --Log-Memory=1
```

Terms: a *visibility* is one measurement of the sky by a pair of stations at one time and one frequency; a
*facet* is a part of the image DDFacet treats as one unit; *gridding* places visibilities on a regular grid
for a Fourier transform and *degridding* predicts them from a sky model; the *point spread function* (PSF)
is the image of a single point; the *dirty image* is the sky blurred by the PSF; a *minor cycle* removes
sources from an image, a *major cycle* returns to the visibilities.

## Overview

```mermaid
flowchart TD
    A["Read the options"] --> B["Create the pool, the visibility server, the facet machines"]
    B --> C["Fork the workers"]
    C --> D["Weights and kernels, in background jobs"]
    D --> E["Load a chunk, compute averaging blocks and Jones matrices"]
    E --> F["Grid each facet, for the image and for the PSF"]
    F --> G["Fourier-transform and stitch: dirty image and PSF"]
    G --> H["Minor cycle: build the sky model"]
    H --> I{"Last cycle?"}
    I -- no --> J["Degrid the model, grid the residual, stitch"]
    J --> H
    I -- yes --> K["Degrid, grid, stitch one last time"]
    K --> L["Restore: write the final images"]
```

## Reading the options

`driver()` in `DDFacet/DDF.py` reads the defaults from `DDFacet/Parset/DefaultParset.cfg`, then the parset
named on the command line, then the command-line options, each overriding the one before. The result is one
dictionary, `GD` in the code, where `GD["Data"]["ColName"]` is `--Data-ColName`.

`main()` checks the system and warns about the size of `/dev/shm`, `vm.max_map_count` (the limit on memory
mappings per process) and locked memory. It calls `cleanupStaleShm()`, meant to remove the shared memory of
dead runs; in this version it finds nothing unless the working directory is `/` ([How a run cleans
up](/ddfacet/explanation/process-pool-and-shared-memory#how-a-run-cleans-up)). It sets the random seed and the thread count of
the numerical libraries, and writes the options it really uses to `<name>.parset`; keep that file to repeat
the run. `--Output-Mode=Clean` creates all the machinery; `Dirty` skips the PSF and the deconvolution;
`Predict` skips reading the visibility column.

## Setting up

`ClassImagerDeconv`, in `DDFacet/Imager/ClassDeconvMachine.py`, runs the show. It creates the process pool,
then the *visibility server*, `ClassVisServer`, which holds the Measurement Sets; the server opens each with
`ClassMS`, reads its metadata and maps channels to image bands. Nothing heavy is read yet.

```text
ClassVisServer            | shape of data/flag buffer will be [187200, 8, 4] (0.01 Gel)
ClassVisServer            | MultiFrequency Mode: OFF
ClassVisServer            | Image band 0: 119.902 to 121.465 MHz contains 8 MS channels from 120 to 121.367 MHz
```

`Gel` is gigaelements, 2³⁰ array elements; this buffer holds 0.01 of them. `Init()` creates the *model
machine* and *deconvolution machine* of the chosen algorithm, the *noise machine*, the *mask machine*, and
two *facet machines*: `FM` for the image and `FMPSF` for the PSF. A facet machine computes its
[tessellation](/ddfacet/explanation/facets) at once, without the data:

```text
ClassFacetMachineTessel   | Taking tessels directions from Nodes catalog: observation/nodes.npy
ClassFacetMachineTessel   |   There are 5 Jones-directions
ClassFacetMachineTessel   |    - Main field :   [729 x 729] pix
ClassFacetMachineTessel   |    - Number of Facets: 5
```

It also plans its Fourier transforms: FFTW measures the fastest transform of each grid size and saves it in
a *wisdom* file under `--Cache-DirWisdomFFTW`, in a directory named after the processor, so each grid size
is measured once per kind of processor.

## Starting the workers

`Init()` calls `APP.startWorkers()` only now, which forks the workers. A worker is a copy of the parent at
fork time, so all these objects exist in all workers ([The process pool and shared
memory](/ddfacet/explanation/process-pool-and-shared-memory)). From here on the main process places jobs on queues and waits.

## Weights and kernels

The I/O worker computes the [imaging weights](/ddfacet/explanation/weighting):

```text
ClassWeightMachine        | Calculating imaging weights on 1 [185,93]x1 grids with cellsize 9.4314,9.4314
```

The compute workers compute the [kernels](/ddfacet/explanation/w-projection), one job per facet, or load them from the cache:

```text
ClassFacetMachine         | max w=3000 as per --CF-wmax setting
AsyncProcessPool          | Init CFs: 5 jobs complete, average single-core time 3.23s per job
```

Only `FM` computes kernels; `FMPSF` reuses them, since it has the same facets, so the five jobs are all of
this step. To reuse them `FMPSF` needs them finished: a run that makes a PSF waits here, at the end of
`Init()`, and for the weights a little later, before the first chunk. With `--Facets-PSFOversize` the PSF
has larger facets and `FMPSF` computes kernels of its own.

## The first chunk

`main()` calls `GiveDirty()`, which starts the data flow. A *chunk* is a span of data read at once (not the
storage chunk of a file format); by default `--Data-ChunkHours=0` makes the whole observation one chunk, as
here. The I/O worker runs `_handler_LoadVisChunk()`, which:

1. reads the visibilities, the flags, the coordinates $`(u,v,w)`$ and the times into a shared dictionary called `DATA`;
2. flags data outside `--Selection-UVRangeKm`, and makes the flags of the four correlations equal;
3. computes the two [averaging mappings](/ddfacet/explanation/smearing), in compute jobs;
4. prepares the [Jones matrices](/ddfacet/explanation/applying-corrections), if a beam model or calibration solutions are in use.

```text
ClassVisServer            |   Effective compression [grid]  :   92.64%
ClassVisServer            |   Effective compression [degrid]:   87.14%
```

`collectLoadedChunk()` hands the chunk to the main process, which can ask for the next one at the same
moment, so reading overlaps with gridding.

## Gridding

`putChunkInBackground()` runs one job per facet for `FM` and one for `FMPSF`, ten in all. Each runs
`_grid_worker()`, which creates a small `ClassDDEGridMachine` and calls the C++ `pyGridderWPol32` in
`DDFacet/Gridder/gridder.h`. For each block of that facet's data the gridder rotates phases, applies Jones
matrices, averages, picks a kernel and adds the block to the grid in shared memory. Each job returns the
sums of weights of its facet by the result queue; the grids are already in shared memory, and only their
names were passed.

## Stitching

`FacetsToIm()` turns grids into images: one job per facet transforms the grid in place, then the main
process divides each facet by the taper and by its weights, multiplies it by its [spatial
weight](/ddfacet/explanation/facets#how-facets-are-glued-together) and adds it to the large image. The dirty image lands in
`AllImages_FM` and in `<name>.dirty.fits` and `<name>.dirty.corr.fits`.

```text
AsyncProcessPool          | FFT: 5 jobs complete, average single-core time 0.58s per job
ClassFacetMachine         | Combining facets to stitched Dirty image
```

The same operations on the grids of `FMPSF` give the PSF of each facet, cut to one size, normalised and
stored in a large array. A Gaussian fitted to the central part of the mean PSF gives the *restoring beam*;
here it is elongated:

```text
ClassImagerDeconv         | 	sigma is 134.305464, 48.607450 (FWHM is 316.265199, 114.461797), PA is -47.446638 deg
ClassImagerDeconv         | 	Secondary sidelobe at the level of   0.2 at a position of 9 from the center
```

## The major cycles

With a dirty image and a PSF, `main()` releases the grids of the PSF and enters the loop of [Major and minor
cycles](/ddfacet/explanation/major-and-minor-cycles). Each cycle updates the [mask](/ddfacet/explanation/major-and-minor-cycles#the-mask), then
calls `Update()` and `Deconvolve()` on the deconvolution machine, which runs in the main process for HMP.

```text
ClassImageDeconvMachineMS |     Dirty image peak           =    3.01682 Jy [(min, max) = (-0.684, 3.02) Jy]
ClassImageDeconvMachineMS |     Stopping flux              =  0.0301682 Jy [0.010 of peak ]
ClassImageDeconvMachineMS |     [iter=736] peak of 0.0301 Jy lower than stopping flux, PNR 1.04
```

`PNR` is the ratio of peak to noise. The brightest source of this sky is 3 Jy and the dirty image finds
3.02. Each iteration takes out a tenth of a peak, so a minor cycle takes many iterations. Back in `main()`,
the model is evaluated at the 8 channel frequencies of this run and written to shared memory; the original
visibilities are copied back from an array kept in memory, since this run has a single chunk. One degrid
job per facet subtracts the model, one grid job per facet grids what is left, and `FacetsToIm()` gives the
new residual.

```text
AsyncProcessPool          | Degrid 1.1: 5 jobs complete, average single-core time 3.03s per job
AsyncProcessPool          | Grid 1.1: 5 jobs complete, average single-core time 0.77s per job
```

The degridder costs more than the gridder here because it keeps every channel apart while the gridder
averages them. In the second minor cycle the residual reaches the absolute threshold of 3 mJy of this
parset and deconvolution ends; one last degrid and grid give the final residual.

## Restoring

`Restore()` convolves the last model with the restoring beam and adds the last residual: the sum is the
*restored image*, `<name>.app.restored.fits`. With a beam or solutions it also writes an intrinsic version,
as [Two flux scales](/ddfacet/explanation/applying-corrections#two-flux-scales) explains. `--Output-Images` decides which
files appear ([Output products](/ddfacet/reference/output-products) lists them); jobs on the I/O queue save
them, so several are written while the next is computed.

## The end of a run

`CleanupAPP()` stops the workers, and `cleanupShm()` removes the directory of the run from `/dev/shm`. The
last line of a log tells how it ended:

```text
DDFacet                   | DDFacet ended successfully after 0m43.8s
```

That line reports that the program finished, and says nothing about the quality of the image: a run on data
full of errors ends with the same line. Measuring the image is a separate step.

## Where the time and the memory go

The log gives the time of each stage, and `--Log-Memory=1` adds a column with the memory. The times are of
one run on four cores of a shared machine, so read them for their proportions.

| Stage | Time | Jobs |
|---|---|---|
| start-up: options, pool, facets, workers | 2 s | none |
| weights and kernels | 5 s | 5 kernel jobs, of 3.23 s each |
| first chunk: read, flags, averaging mappings | 7 s | 1 read job, with 8 mapping jobs |
| gridding, image and PSF | 1 s | 10, of 0.58 s and 0.39 s |
| Fourier transforms, stitching, fit of the PSF, FITS files | 6 s | 25 jobs in 5 groups |
| first minor cycle, with the mask | 3 s | main process |
| degridding, then gridding and stitching | 4 s, then 3 s | 20 jobs in 4 groups |
| second minor cycle, with the mask | 5 s | main process |
| degridding, then gridding and stitching | 4 s, then 2 s | 20 jobs in 4 groups |
| restoring | 1 s | I/O jobs |

Shared memory peaked at 346 MiB; the kernels account for more than half, and the main process held about
0.7 GB of its own at the end.

- Reading the data and preparing the kernels take about a quarter of this run, and a second run reuses
  kernels and mappings from the [cache](/ddfacet/explanation/process-pool-and-shared-memory#the-cache-on-disk).
- Each job takes a few seconds at most, and the wall time of a group is shorter than the sum, since four
  workers run at once.
- The two minor cycles, in one process, take 8 s; degridding, gridding and stitching of the two major
  cycles take 13 s. Even on this small data set the visibilities cost more than the image.

On a large observation the balance moves further: reading data, gridding and degridding scale with the
amount of data and the number of facets, and come to dominate. Tasse et al. (2018, section 5.1) measured
94 % of the serial time in gridding on their test case of 14 hours of observation on 529 facets.

## Related

[Facets and tessellation](/ddfacet/explanation/facets) · [W-projection and the convolution functions](/ddfacet/explanation/w-projection) · [Smearing and baseline-dependent averaging](/ddfacet/explanation/smearing) · [Major and minor cycles](/ddfacet/explanation/major-and-minor-cycles) · [The process pool and shared memory](/ddfacet/explanation/process-pool-and-shared-memory) · [Log format](/ddfacet/reference/log-format) · [Find your way around the source](/ddfacet/how-to/develop/source-tour)
