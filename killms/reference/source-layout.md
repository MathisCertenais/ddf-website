---
title: "Source layout"
---

*Reference · [All reference pages](/killms/reference) · [killMS documentation](/killms)*

Map of the killMS 3.3.0 tree (commit `eb27de4`). Paths start at the tree
root. Three extensions are in C. *Reached* tells whether a calibration run
uses the file.

## Top level

| Path | Content |
|---|---|
| `killMS/` | package and C sources |
| `TestHarness/` | acceptance test needing real data |
| `pyproject.toml` | metadata, dependencies (`DDFacet[kms-support]`, `toml`), commands, build settings |
| `uv.lock` | dependency lock; its killMS version entry is stale (`3.2.2`) |
| `Dockerfile`, `Jenkinsfile.sh` | image on `bhugo/ddfacet:0.9.0.0` and CI job |
| `README.md`, `LICENSE.md` | short manual and GPL v2 |

## Commands (`killMS/`)

Installed entry points go through `killMS/__main__.py`; see
[Helper commands](/killms/reference/helper-commands) and [`kMS.py`](/killms/reference/kms-options).

| Module | Installed? | Role |
|---|---|---|
| `kMS.py` | yes | calibration |
| `SmoothSols.py`, `MergeSols.py` | yes | smooth phases/amplitudes; merge frequency/time |
| `InterpSols.py` | yes | frequency interpolation; stops at import |
| `ClipCal.py` | yes | clip visibilities via weights or flags |
| `PlotSols.py`, `PlotSolsIm.py`, `MakePlotMovie.py` | yes | plots and animation of solutions |
| `AQWeight.py`, `dsc.py`, `grepall.py` | yes | covariance weights (stops at import); helper tools |
| `Npz2xarray.py`, `BLCal.py`, `TestSpeedNp.py` | no | Zarr store; baseline calibration; NumPy benchmark |

## `killMS/Wirtinger/`: solvers

`ClassWirtingerSolverLoops` derives from `ClassWirtingerSolver`;
`ClassWirtingerSolverMultiChain` holds one `ClassWirtingerSolverLoops` per
chain. `ClassSolverLM` and `ClassSolverEKF` derive from
`ClassJacobianAntenna`.

| Module | Main class | Role |
|---|---|---|
| `ClassWirtingerSolverMultiChain.py` | `ClassWirtingerSolverMultiChain` | pools, chunk-to-chain split, solution gathering |
| `ClassWirtingerSolverLoops.py` | `ClassWirtingerSolverLoops` | interval/iteration/station loops, jobs, `--AsyncPredict` |
| `ClassWirtingerSolver.py` | `ClassWirtingerSolver` | solution arrays, covariances, Tikhonov, solution file |
| `ClassJacobianAntenna.py` | `ClassJacobianAntenna` | station data, kernels, Jacobian products, free predict |
| `ClassSolverLM.py`, `ClassSolverEKF.py` | | CohJones step; KAFCA step |
| `ClassEvolve.py`, `ClassSolPredictMachine.py` | | process covariance evolution; `--EvolutionSolFile` first guess |
| `ClassAverageMachine.py` | `ClassAverageMachine` | data/model averaging for compression |

## `killMS/Data/`

| Module | Main class | Role | Reached |
|---|---|---|---|
| `ClassMS.py` | `ClassMS` | Measurement Set I/O, columns (including `.zarr`) | yes |
| `ClassMSConcat.py` | `ClassMSConcat` | virtual MS over a list for `--ConcatMSs` | with option |
| `ConcatBlocks.py` | functions | split list into time blocks (`--ConcatSplitGap`) | with option |
| `ClassChunkServer.py` | `ClassChunkServer` | time cuts, chunk loading, beams/pre-apply, free-predict arrays | yes |
| `ClassSliceServer.py` | `ClassSliceServer` | one interval, selection, noise estimate | yes |
| `ClassJonesDomains.py` | `ClassJonesDomains` | merge Jones matrices, map visibilities | yes |
| `ClassBeamMachine.py` | `ClassBeamMachine` | DDFacet beams, `--BeamCutoffFactor`, mean beam | with beam |
| `ClassWeighting.py`, `ClassReCluster.py` | | grid weights; re-clustering | imported, not called |
| `sidereal.py` | | time conversions | no |

## `killMS/Predict/`

| Module or file | Role | Reached |
|---|---|---|
| `PredictGaussPoints_NumExpr5.py` | catalogue/image prediction, solution application; `ClassPredict`, `ClassPredictParallel` | yes |
| `predict.c`, `predict.h`, `DecorrelationFactor.h` | C extension `predict3x` | yes |
| `ClassImageSM2.py`, `ClassImageSM2_MultiField.py` | image/multi-field models, `--ThSolve`, `--ClusterAngularCutDeg` | image mode |
| `PredictGaussPoints_NumExpr.py` | older prediction for `Simul/DoSimul.py` | no |

## `killMS/Array/`

| Module or file | Role | Reached |
|---|---|---|
| `ModLinAlg.py` | SVD inversion, batched 2×2 operations | yes |
| `NpShared.py`, `RecArrayOps.py` | shared-memory helpers; record-array field addition | yes; no |
| `Dot/NpDotSSE.py`, `Dot/dotSSE.c`, `Dot/dot0.c`, `Dot/dotSSE.h` | C matrix product `dotSSE` | imported, disabled |
| `Dot/NpCuda.py`, `Dot/TestDotSSE.py` | trials | no |

## `killMS/Parset/`

| File | Role |
|---|---|
| `DefaultParset.cfg` | option defaults |
| `ReadCFG.py` | parset reader and `FormatValue` conversions |
| `MyOptParse.py` | command-line parser and parset writer |
| `ClassPrint.py`, `PrintOptParse.py` | option printing |
| `killms_stimela_schema.yaml`, `test_recipe.yaml` | Stimela description (still carries removed options) and recipe |

## `killMS/Other/`

| Module | Role | Used by |
|---|---|---|
| `ClassGiveSolsFile.py` | solution/weight/parset file names | `kMS.py`, chunk server |
| `ResidClip.py` | `--ClipTh` residual clipping | `kMS.py`, chunk server, Jacobian |
| `Profiler.py` | timings for `--DebugProfile` | solver, prediction |
| `ForkPool.py` | `mapFork` for beam and sub-MS setup | beam machine, chunk server |
| `ClassFitMultiModel.py`, `ClassFitTEC.py`, `ClassFitAmp.py`, `ClassClip.py` | amplitude/phase fits | smoother, `SmoothSols.py`, `InterpSols.py` |
| `ClassFitAmpPerTime.py` | per-time amplitude fit | nothing |
| `ClassTimeIt.py`, `Counter.py` | stopwatch; step counter for `--evPStep` | everywhere; solver |
| `ModChanEquidistant.py`, `findrms.py` | channel spacing; robust RMS | prediction |
| `reformat.py`, `MyPickle.py` | path slashes; pickle wrapper | file names; `kMS.py` |
| `logo.py`, `ModColor.py`, `ClassPrint.py`, `PrintOptParse.py`, `rad2hmsdms.py`, `ModParsetType.py`, `ClassStatusAPP.py` | output and small tools | various |
| `least_squares.py` | least-squares fitter | import commented out |

## Other directories

| Directory | Content | Reached |
|---|---|---|
| `killMS/Weights/` | covariance estimators (`W_AntFull.py`, `W_DiagBL.py`, `W_Imag.py`, `W_ImagCov.py`, `W_TimeCov.py`) | no |
| `killMS/Simul/` | simulation scripts (`CompareSM.py`, `DoSimul.py`, `MakeClusterCat.py`, `MakeModelImage.py`) | no |
| `killMS/Plot/` | panel layouts and `Graph.py` | no |
| `killMS/Gridder/` | C extension `_pyGridder` | loaded, not called |
| `killMS/cmake/` | CMake find modules | build |
| `TestHarness/LongAcceptanceTests/` | `TestLOFAR_J1329_p4729.py` | no |

## DDFacet parts used at run time

| Part | Used for |
|---|---|
| `DDFacet/Other/AsyncProcessPool.py`, `progressbar.py`, `logger.py` | pools, progress bars, log |
| `DDFacet/Array/shared_dict.py` | shared arrays |
| `DDFacet/Imager/`, `DDFacet/Data/` | image prediction; beams; `ClassApplyJones` |
| `SkyModel/Sky/ClassSM.py` | catalogue reading and clustering |

## See also

- [Source tour](/killms/how-to/develop/source-tour)
- [How a run is organised](/killms/explanation/how-a-run-is-organised)
