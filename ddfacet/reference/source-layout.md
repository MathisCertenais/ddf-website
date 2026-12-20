---
title: "Source layout"
---

*Reference · [DDFacet reference](/ddfacet/reference) · [DDFacet](/ddfacet)*

A map of the DDFacet source tree: what each directory and main file holds, and where a piece of the work happens. Paths start at the root of the tree, which holds two Python packages, `DDFacet` (the imager) and `SkyModel` (catalogues, masks and sky models), installed together. For a guided visit, see the [developer guides](/ddfacet/how-to/develop). The compiled part goes to `DDFacet/cbuild/` during the build; that directory is not in the source tree.

## The root of the tree

| Path | Holds |
|---|---|
| `pyproject.toml`, `uv.lock` | package metadata, dependencies, installed commands and build settings; a frozen dependency set for the `uv` tool |
| `README.rst`, `LICENSE.md` | the short project description; the licence, the GNU General Public License version 2 |
| `DDFacet/`, `SkyModel/` | the imager package; the sky model package |
| `docker.2404`, `apt.sources.list` | a recipe for a Docker image on Ubuntu 24.04 |
| `Jenkinsfile.sh`, `migratenumpy.sh` | the continuous integration script; a helper that rewrites old NumPy type names |
| `.gitignore`, `.gitmodules` | Git settings |

## The package `DDFacet`

### Programs at the top of the package

| File | What it is |
|---|---|
| `DDF.py`, `__main__.py` | the imager: reads options, starts logging, checks the system, runs a mode; entry points of the installed commands |
| `Restore.py`, `CleanSHM.py`, `MemMonitor.py`, `IOMonitor.py`, `MultiFieldView.py` | installed commands: restore images, clean shared memory, monitor memory, record disk I/O, browse FITS images |
| `MakeMovie.py`, `PlotMS.py`, `SplitMS.py`, `FindDiffsCache.py`, `CompareImages.py`, `fits2png.py`, `plot_clean_logs.py` | helper scripts not installed as commands |
| `SelfCal.py`, `TensorFlowServerFork.py` | an example with fixed file names and option names that `DDF.py` does not accept; a function that starts a TensorFlow server, for the Montblanc route |
| `report_version.py`, `compatibility.py`, `__init__.py` | the version string, a Python 2/3 layer, the package version |

[Helper commands](/ddfacet/reference/helper-commands) describes these commands and scripts.

### `DDFacet/Parset`: options

| File | Holds |
|---|---|
| `DefaultParset.cfg`, `ReadCFG.py`, `MyOptParse.py`, `ParsetChanges` | every option with defaults and help text; the parser, value conversion and migration; command-line options, printed options and `<name>.parset`; notes on renamed options |
| `generate_stimela_schema.py`, `ddfacet_stimela_inputs_schema.yaml`, `ddfacet_stimela_inputs_tweaks.yaml`, `test_recipe.yaml` | a description of the options for the Stimela workflow tool, with a generator |

### `DDFacet/Data`: from the Measurement Set to memory

| File | Holds |
|---|---|
| `ClassMS.py`, `ClassDaskMS.py`, `ClassVisServer.py` | one Measurement Set: chunks, selection and flagging, columns, lists of MSs; the same through dask-ms; serving chunks to the imager and mapping channels to bands |
| `ClassWeightMachine.py`, `ClassSmearMapping.py`, `ClassStokes.py` | imaging weights and the largest $`u,v,w`$; baseline-dependent averaging maps; conversions between correlations and Stokes parameters |
| `ClassJones.py`, `ClassApplyJones.py`, `ClassZarrCol.py`, `ClassData.py`, `ClassSmoothJones.py`, `sidereal.py` | solutions and beams per facet; applying solutions (`--Data-ApplyJonesCorr`); `.zarr` columns; small helpers |
| `ClassBeamMean.py`, `SmoothBeamFacets.py`, `ClassBeamCutoff.py`, `TelescopeDiameters.py` | the smooth beam and its grid and facet modes; the beam cutoff; dish or station diameters by telescope |
| `ClassLOFARBeam.py`, `ClassFITSBeam.py`, `ClassGMRTBeam.py`, `ClassATCABeam.py`, `ClassNenuBeam.py`, `ClassEveryBeam.py` | one class per beam model |
| `DecorrMode.py`, `PhaseCenterAuto.py`, `SelectMSInImage.py`, `MSListSummary.py`, `PointingTrack.py`, `PointingProvider.py` | `--RIME-DecorrMode`; automatic phase centre, MS selection for the image, MS table, pointing track; pointing solutions for Montblanc |

### `DDFacet/Imager`: the imaging and the deconvolution

| File | Holds |
|---|---|
| `ClassDeconvMachine.py` | the main object of a run: major cycles, caching, saving images |
| `ClassFacetMachine.py`, `ClassFacetMachineTessel.py`, `ClassDDEGridMachine.py` | facets gridded, degridded and stitched over workers; tessellation and region files; one facet's gridder, degridder and call into compiled code |
| `ModCF.py`, `ClassImToGrid.py`, `ClassCasaImage.py` | convolution functions; model image to grid for the degridder; writing FITS (Flexible Image Transport System) images |
| `ClassModelMachine.py`, `ModModelMachine.py`, `ClassFrequencyMachine.py`, `ClassGainMachine.py` | model machines and the choice of one; fitting of spectra; the loop gain |
| `ClassPSFServer.py`, `ClassMaskMachine.py`, `ClassImageNoiseMachine.py`, `ClassMontblancMachine.py`, `ClassSkipMachine.py` | PSF for the deconvolution, masks and interference filter, noise map; link to Montblanc; skip decisions per facet and MS chunk |

Each deconvolution algorithm has a subdirectory, with an *image deconvolution machine* for the minor cycle and a *model machine* that holds the model and writes the DicoModel.

| Directory | Algorithm | Selected by `--Deconv-Mode` |
|---|---|---|
| `MSMF/`, `HOGBOM/` | hybrid matching pursuit; Högbom CLEAN | `HMP`, `Hogbom` |
| `SSD/`, `SSD2/`, `SSD3/` | SSD with `GA/` for the genetic algorithm and `MCMC/` for sampling; SSD with polynomial spectra; a further form with `MultiNest/` | `SSD`, `SSD2`, `SSD3` |
| `WSCMS/`, `WSCMS2/` | multi-scale CLEAN, and a second form | `WSCMS`, `WSCMS2` |
| `MultiSliceDeconv/` | one deconvolution per band, with `MORESANE/` and `Orieux/` | `MultiSlice` |
| `MultiFields/`, `GA/`, `SASIR/` | versions of the classes for `--Image-MultiFieldFile`; a genetic algorithm no program reaches; an experimental algorithm not reachable from `--Deconv-Mode` | |

`ClassImageDeconvMachine.py` and `ClassWeighting.py` are not imported by any program.

### `DDFacet/Gridder`: compiled code

This directory holds the C++ part, compiled to Python extensions.

| File | Holds |
|---|---|
| `GridderSmearPols.cc`, `gridder.h`, `degridder.h` | the Python interface of the gridder; the gridding and degridding loops |
| `JonesServer.cc`, `JonesServer.h` | Jones matrices during gridding |
| `DecorrelationHelper.cc`, `DecorrelationHelper.h`, `DecorrelationFactor.h` | the correction for decorrelation |
| `CorrelationCalculator.h`, `Stokes.h`, `Arrays.cc`, `common.h`, `CMakeLists.txt` | conversions between correlations and Stokes parameters; parallel array operations `_pyArrays`; shared definitions; the build of the extension |
| `Semaphores.cc`, `Semaphores.h` | the locks on the shared grids |
| `old_c_gridder/` | C gridders behind `--RIME-ForwardMode=Classic` and the values `BDA-grid-classic` and `BDA-degrid-classic` |

### `DDFacet/Array`: arrays and shared memory

| File | Holds |
|---|---|
| `shared_dict.py`, `NpShared.py` | dictionaries and single arrays in shared memory |
| `NpParallel.py`, `ModLinAlg.py`, `lsqnonneg.py` | parallel array operations through compiled code, batched linear algebra, non-negative least squares |
| `PrintRecArray.py`, `ModSharedArray.py` | printing of record arrays; a module not imported by any program |

### `DDFacet/Other`: infrastructure

| File | Holds |
|---|---|
| `AsyncProcessPool.py`, `Multiprocessing.py`, `MPIManager.py` | the pool of worker processes and core pinning; naming and cleaning of shared memory; the state of a process under MPI |
| `CacheManager.py` | [the cache](/ddfacet/reference/cache) |
| `logger.py`, `TaskLogger.py`, `PerMSLog.py`, `Verbose.py` | [the log](/ddfacet/reference/log-format), the task log, compact logging for runs on many MSs, a verbose flag |
| `MonitorDir.py`, `ModCheckEnvironment.py`, `ModAtomicSave.py` | directory of monitor CSV files; runtime environment checks; atomic saves for files several MPI processes write |
| `ClassGiveSolsFile.py`, `JonesZarrIO.py`, `ClassJonesDomains.py`, `AsciiReader.py`, `MyPickle.py`, `Exceptions.py` | solution files and `.zarr` solutions; multi-field lists and MS tables; Python object I/O; error types and debugger |
| `ModColor.py`, `terminal.py`, `progressbar.py`, `logo.py`, `ClassPrint.py`, `PrintList.py`, `ClassTimeIt.py`, `reformat.py`, `ModProbeCPU.py`, `grepall.py`, `README-APP.md` | terminal output, timing, small helpers; a note on the process pool |

`AsyncProcessPool_withParentAffinity.py`, `MyLogger.py`, `MyImshow.py` and `PrintOptParse.py` are not imported by any program.

### `DDFacet/ToolsDir`: numerical tools

| File | Holds |
|---|---|
| `ModFFTW.py`, `ModToolBox.py` | Fourier transforms, FFTW wisdom and Gaussian convolution; image size rounding and fast Fourier transform (FFT) helpers |
| `ModTaper.py`, `ModCoord.py` | tapers and spheroidal functions; conversions between right ascension and declination, and $`l,m`$ |
| `ModFitPSF.py`, `ModFitPoly2D.py`, `Gaussian.py`, `gaussfitter2.py`, `GiveEdges.py`, `ClassSpectralFunctions.py`, `ClassAdaptShape.py` | fits of the PSF and polynomials; Gaussian functions and fits; overlapping image ranges; spectral functions; image size changes |
| `ClassMovieMachine.py`, `ClassFitLevels.py`, `GeneDist.py`, `findrms.py`, `rad2hmsdms.py`, `ModRotate.py` | small helpers |
| `ModParset.py`, `fft_comparison.py`, `GiveMDC.py`, `ModMosaic.py`, `casapy2bbs.py`, `CatToFreqs.py` | modules that no program imports in normal use |

### Other directories

| Directory | Holds |
|---|---|
| `DDFacet/Tests/` | the test suite: `FastUnitTests/`, `ShortAcceptanceTests/`, `VeryLongAcceptanceTests/`, and sample parsets in `DebugParsets/` |
| `DDFacet/cmake/`, `DDFacet/CMakeLists.txt` | CMake modules that find Casacore, CFITSIO, NumPy, pybind11, RT and WCSLib; the top of the build of the compiled code |

## The package `SkyModel`

| File | What it is |
|---|---|
| `__main__.py`, `PEX.py` | entry points of the installed commands; a further script, not installed |
| `ClusterCat.py`, `dsm.py`, `dsreg.py`, `ExtractPSources.py`, `Gaussify.py`, `MakeCatalog.py`, `MakeMask.py`, `MakeModel.py`, `MaskDicoModel.py`, `MyCasapy2bbs.py` | the commands, in [SkyModel commands](/ddfacet/reference/skymodel-commands) |

| Directory | Holds |
|---|---|
| `Sky/` | sky model reading and writing (`ClassSM.py`), region files, clustering, and the source catalogues of `Models/` |
| `PSourceExtract/`, `Mask/` | source finding and fitting; bright and faint separation for `MakeMask.py` |
| `Array/`, `Tools/`, `Other/`, `Test/` | record array helpers; polygon tools and an FFT module; general helpers close to `DDFacet/Other`; a sample sky model |

## Where to find a behaviour

| Question | Start at |
|---|---|
| How does a mode run? How is a major cycle organised? | `DDFacet/DDF.py` function `main`; `ClassDeconvMachine.main` |
| What does an option do? How is data selected? | a search for `["Section"]["Option"]`, and for deconvolution options the argument name in the constructors; `DDFacet/Data/ClassMS.py` method `UpdateFlags`, and `ClassVisServer.Init` |
| How are images named and written? How is a DicoModel written? | `DDFacet/Imager/ClassDeconvMachine.py` methods `SaveDirtyProducts` and `Restore`; the method `ToFile` of a model machine |
| How is the cache keyed? How is a process pool job run? | a search for `checkCache`; `DDFacet/Other/AsyncProcessPool.py`, and its note `README-APP.md` |

## See also

[Developer guides](/ddfacet/how-to/develop) for building, the source tour and extending the code; [The imaging run](/ddfacet/explanation/imaging-run) for the order of the work; [Helper commands](/ddfacet/reference/helper-commands) for the programs of `DDFacet/`; [SkyModel commands](/ddfacet/reference/skymodel-commands) for the programs of `SkyModel/`.
