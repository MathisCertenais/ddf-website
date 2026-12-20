---
title: "The options of `kMS.py`"
---

*Reference · [All reference pages](/killms/reference) · [killMS documentation](/killms)*

Every option of `kMS.py` in killMS 3.3.0, commit `eb27de4`, with default,
parser type and what the code does. Where help text differs, this page follows
the code. Sections match `DefaultParset.cfg` and are keys of `GD`, e.g.
`GD["Solvers"]["dt"]`.

## How to give options

Use `--Name value` or `--Name=value`; unique prefixes work. A parset as first
argument replaces the default parset as a whole (it must hold every option or
`KeyError` stops the program); command-line options override it.

```text
kMS.py <parset> --MSName <ms> --dt 2
```

`int`/`float` options are converted by the parser. Other values go through
`ReadCFG.FormatValue`, first match wins: strip from `#`; text containing
`True`/`False`/`None` becomes that value; text containing `[` drops brackets
and splits at commas (numbers if all numeric pieces); text containing a comma
splits the same way; numeric text becomes a number (integer without `.`); else
text without blanks.

Consequences: `--OutSolsName NoneTest` becomes `None` (`TypeError`). A
one-item list needs brackets: `--MergeStations [s000]` is a list, bare text a
string (quote brackets if the shell expands them); `[]` holds one empty string.
`1e-6` without `.` becomes integer 0 in a parset or `str` option: write
`0.000001` (hence `--WeightFlagTh` defaults to 0; on the CLI it is `float`).

## Options with no effect, and paths that fail

| Option | What happens |
|---|---|
| **Ends normally, wrong result** | |
| `--Sequential 0` | gains stay 1, `HasSolved` true everywhere |
| `--SubOnly 1 --ExtSols <name>` without `--kills` | no subtraction, no data or weights; new `--OutCol` holds undefined values |
| **No effect** (gains identical) | |
| `--Weighting`, `--Robust`; `--PrecisionDot` | user code commented out; overwritten to complex128 |
| `--PowerSmooth`, `--NThread`, `--Parallel`, `--ImagePredictParset` | read by nothing or comments |
| `--SmoothInterpLevel Outer`; `--RemoveAmpBias` in `SmoothSols.py` | gains not copied back; read, not passed on |
| **Fails in a job; process hangs** | |
| `--kills` selecting catalogue sources, or `--SubOnly 1` | `NameError: name 'dict_to_shm' is not defined` at subtraction |
| `--ExtSols` with `MergeSols.py` file | `ValueError: no field of name HasSolved` at end, after weights |
| `--PreApplySols` with catalogue | `KeyError: 'DicoFacetDirs'` |
| `--LambdaTk` non-zero; `--InitLM 1` | `KeyError: 'Linv'`; `NameError: name 'GiveNoise' is not defined` |
| `--DoPlot 2` | `ModuleNotFoundError: No module named 'Plot'` |
| `--SmoothEnable 1` with default `--SmoothInterpMode` | `ValueError: Unknown Filter MedianFilter_5_0_7` in smoothing jobs |
| `--CompressionMode auto` with KAFCA; `--ApplyToDir -1` | `IndexError` in step; `ValueError` averaging along wrong axis |
| `--WeightInCol` per-correlation column (`WEIGHT`, `WEIGHT_SPECTRUM`) | `IndexError` / `ValueError: too many values to unpack`; needs one value per row and channel |
| `--dt` not whole seconds (`0.14` on 8 s data) | `ValueError: operands could not be broadcast together` near end |
| **Stops at once, exit status 1** | |
| `--NChains 0`; unknown `--SolverType`; `--MSName MAKE_SCHEMA` | `RuntimeError` for the first two; absent `generate_stimela_schema` for the last |

The first group still prints `Dataset(s) calibrated successfully`; in the
failing-jobs group, workers stay alive, so use a timeout in scripts.

## Data: `VisData`

| Option | Default | Type | What it does |
|---|---|---|---|
| `--MSName` | (empty) | str | Measurement Set, or `.txt` list |
| `--ConcatMSs` | `False` | str | with `.txt` list: solve all sets as one virtually concatenated MS |
| `--ConcatSplitGap` | `1.0` | float | with `--ConcatMSs`: MSs separated by more than this gap (hours) are separate blocks; 0 disables |
| `--TChunk` | `15` | str | chunk length hours; up to two chunks in memory |
| `--InCol` | `DATA` | str | column to calibrate; `A-B` reads `A` minus `B` |
| `--OutCol` | `None` | str | column for data after subtraction/application/free full subtraction |
| `--FreePredictColName` | `None` | str | column for model without gains |
| `--FreePredictGainColName` | `None` | str | column for model with solved gains; `NAME:data-DIR` writes data minus model of directions containing `DIR` |
| `--Parallel` | `1` | int | **not used** |
| `--ApplyJonesCorr` | `None` | str | solution file whose first direction is applied inverted at reading |

A `.txt` list with `--ConcatMSs False` runs one `kMS.py` per set in turn with
`BatchCurrentParset.parset`, then tries to merge solutions by frequency; a
failure logs `Failed saving concatenated solution files` and the run still
prints success.

With `--ConcatMSs True`, sets must share antennas, baselines, integration time
and channels, not overlap in time, and are sorted by start time into one
virtual MS concatenated in time. `--SolsDir` is required (list file cannot hold
files); solutions go to `<SolsDir>/<list name>/`, each set linked to solution
and parset. `--ConcatSplitGap > 0` splits long gaps into `<list>.block<i>.txt`
blocks, each with its own solution file and log; `--SkipExistingSols` applies
per block.

`--TChunk` bounds `--dt` (longer cut to chunk length with a message). `--OutCol`
is created at start if missing, shaped like `DATA`; unwritten it holds
undefined values. `.zarr` names write a Zarr store. With compression,
free-predict options and `--FreeFullSub` are ignored.

## Catalogue sky model: `SkyModel`

| Option | Default | Type | What it does |
|---|---|---|---|
| `--SkyModel` | (empty) | str | catalogue file; empty moves to other model kinds |
| `--kills` | (empty) | str | sources to subtract; catalogue selection leads to subtraction, which fails |
| `--invert` | `False` | str | `True` swaps the `--kills` selection |
| `--Decorrelation` | (empty) | str | DDFacet `--RIME-DecorrMode` syntax: `F`, `T`, `FT`, `O` (`T@AzEl`), or terms such as `F@Phase,T@AzEl` |
| `--FreeFullSub` | `0` | int | 1 subtracts gain-corrupted model from data and writes `--OutCol` |
| `--SkyModelCol` | `None` | str | model column; gives one direction |
| `--AppendCalSource` | `None` | str | bright sources added as directions |

Search order: `--SkyModel`, `--SkyModelCol`, `--FITSSkyModel`,
`--BaseImageName`; first set wins. `--SkyModel` accepts NumPy catalogue
(`.npy`), `.pickle`, FITS catalogue or BBS text catalogue (`ClassSM`).

`--kills` pieces are comma-separated: `NPIXxCELL` (cell arcsec) selects sources
in a square around centre; other pieces select names containing text
(case-sensitive); empty selects nothing. A selection reaches subtraction and
fails with `NameError: name 'dict_to_shm' is not defined`; image/column models
do not enable subtraction from `--kills`.

`--Decorrelation` overrides the DicoModel mode in image mode if non-empty.
`--AppendCalSource`: `All` = `Sun`,`VirA`,`CasA`,`CygA`,`TauA`; `FILE:NAME`
reads a file; other names come from `Sky/Models/LOFAR/`; below horizon
rejected; names let `--StripATeam` remove them. `--FreeFullSub 1` writes
residual data to `--OutCol` (nothing written if `--OutCol` unset).

## FITS sky model: `FITSSkyModel`

| Option | Default | Type | What it does |
|---|---|---|---|
| `--FITSSkyModel` | `None` | str | FITS image to extract catalogue |
| `--FITSNoiseBox` | `300` | int | noise box in pixels |
| `--FITSTh` | `20` | float | detection threshold in noise units |

Extracts sources, clusters with `--NodesFile`, saves a catalogue, then behaves
as `--SkyModel` (from code reading; no run confirms).

## Image sky model: `ImageSkyModel`

| Option | Default | Type | What it does |
|---|---|---|---|
| `--BaseImageName` | (empty) | str | prefix of DDFacet imaging products |
| `--ImagePredictParset` | (empty) | str | **not used** |
| `--DicoModel` | `None` | str | DicoModel file/directory instead of `<BaseImageName>.DicoModel` |
| `--OverS` | `None` | str | convolution-function oversampling |
| `--wmax` | `None` | str | largest w (m); rows beyond flagged |
| `--MaskImage` | `None` | str | FITS mask: outside components removed |
| `--NodesFile` | `None` | str | direction catalogue replacing tessellation |
| `--MaxFacetSize` | `None` | str | largest facet diameter (deg) |
| `--MinFacetSize` | `None` | str | smallest facet diameter (deg) |
| `--DDFCacheDir` | (empty) | str | DDFacet cache directory |
| `--RemoveDDFCache` | `False` | str | batch: delete `<MS>*ddfcache` after each set |
| `--FilterNegComp` | `False` | str | removes negative components near negative model |
| `--NChanPredictPerMS` | `0` | str | prediction bands; 0 takes `--NChanSols` |
| `--ThSolve` | `0.0` | str | directions at/below this fraction of brightest apparent flux stay unsolved (J=1) |
| `--ClusterAngularCutDeg` | `0.0` | str | directions further than this from MS phase centre stay unsolved (J=1); 0 disables |

Override the DicoModel; `None` keeps stored values. `--MaxFacetSize`/
`--MinFacetSize` map to DDFacet `Facets-DiamMax`/`DiamMin`, `--OverS` to
`CF-OverS`, `--wmax` to `CF-wmax`. `--DicoModel` may be a multi-field directory.
`--ThSolve` compares apparent fluxes (flux × mean beam squared);
`--ClusterAngularCutDeg` logs removals and, if all would go, warns and keeps
all. `--FilterNegComp` needs an `SSD`-family model machine. Prediction products
use `<MS or list without .txt>.<OutSolsName or kMS>.kMS.*`.

## Compression: `Compression`

| Option | Default | Type | What it does |
|---|---|---|---|
| `--CompressionMode` | `None` | str | `auto` compresses towards solve directions; KAFCA fails with `IndexError` |
| `--CompressionDirFile` | `None` | str | compression direction catalogue |
| `--MergeStations` | `None` | str | station-name pieces, or `[CS]`, merged into one station |

Needs `--PolMode Scalar`; writes `SM_Compress.npy`; use CohJones. Simulated:
1.07° vs 0.88° without, 1.15° with `--MergeStations [s000]`. Compression
disables free-predict options and `--ClipTh`.

## Data selection: `DataSelection`

| Option | Default | Type | What it does |
|---|---|---|---|
| `--UVMinMax` | `None` | str | `min,max` baseline lengths (km) kept in solve |
| `--ChanSlice` | `None` | str | `[start,stop,step]` channels; solutions cover them |
| `--FlagAnts` | (empty) | str | stations left out, matched by name substring |
| `--DistMaxToCore` | `10000.0` | float | stations further than this (km) from median position left out |
| `--FillFactor` | `1.0` | float | fraction of rows kept at random per interval |
| `--FieldID` | `0` | int | field of the Measurement Set |
| `--DDID` | `0` | int | data description of the Measurement Set |

`--UVMinMax 0.1,100` keeps 100 m–100 km; removed baselines stay in written
data. `--ChanSlice` also sets DDFacet predict selection in image mode.
`--FlagAnts` matches substrings, comma-separated. `--FillFactor` is unseeded.

## Beam: `Beam`

| Option | Default | Type | What it does |
|---|---|---|---|
| `--BeamModel` | `None` | str | `None`, `LOFAR`, `FITS`, `ATCA`, `NENUFAR`, `GMRT`, `EveryBeam` |
| `--BeamAt` | `facet` | str | evaluate at `facet`, `tessel`, `meansource`, `preapply` |
| `--PhasedArrayMode` | `AE` | str | `A` array factor, `AE` with element beam |
| `--DtBeamMin` | `5` | float | minutes between beam evaluations |
| `--CenterNorm` | `True` | str | divide by beam at field centre |
| `--BeamCutoffFactor` | `0` | str | beam = 1e-6·I beyond `Factor*lambda/D` from pointing centre; 0 off |
| `--NChanBeamPerMS` | `1` | int | beam frequency bands; 0 all channels |
| `--FITSParAngleIncDeg` | `5` | float | FITS beam: new evaluation after this parallactic-angle change |
| `--FITSFile` | `beam_$(corr)_$(reim).fits` | str | FITS beam name template |
| `--FITSLAxis` | `-X` | str | L axis; minus reverses |
| `--FITSMAxis` | `Y` | str | M axis; minus reverses (help says "L axis") |
| `--FITSFeed` | (empty) | str | `xy` or `rl`; empty from MS |
| `--FITSFeedSwap` | `0` | int | 1 swaps feeds |
| `--FITSVerbosity` | `1` | int | message verbosity |
| `--ApplyPJones` | `0` | int | derotate data if beam sampled in time |
| `--FlipVisibilityHands` | `0` | int | swap hands with anti-diagonal matrix |
| `--FeedAngle` | `0` | float | offset added to parallactic angle |
| `--FITSFrame` | `altaz` | str | `altaz`, `altazgeo`, `equatorial` or `zenith` |

The beam multiplies the sky model; KAFCA scales process covariance by the mean
beam. Each model needs its DDFacet module; `LOFAR` needs
`LOFAR_ANTENNA_FIELD`. `--BeamCutoffFactor` uses lambda at the lowest frequency
of each beam band (circle for dishes, ground-plane radius for phased arrays);
`D` from `ANTENNA::DISH_DIAMETER`, or `Factor,D`. FITS options are read by
`DDFacet/Data/ClassFITSBeam.py`. With no beam model, `BeamAt` becomes
`tessel`. In FITS tests `meansource` failed with both model types and every
value with a catalogue; use an image model. See
[Solve with a beam](/killms/how-to/solve-with-a-beam).

## Pre-applied solutions: `PreApply`

| Option | Default | Type | What it does |
|---|---|---|---|
| `--PreApplySols` | `[]` | str | solution names or `.npz` files multiplied into model |
| `--PreApplyMode` | `[]` | str | mode per file: `A`, `P` or `AP` |

Names resolve like `--OutSolsName`; `.npz` paths accepted. `A` keeps
amplitudes, `P` phases; empty list means `AP` for all. One-direction files
apply to all; otherwise each direction takes the nearest. Stations match by
name when counts differ. With a catalogue model this stops with `KeyError:
'DicoFacetDirs'`; image mode follows another path (code reading).

## Weighting: `Weighting`

| Option | Default | Type | What it does |
|---|---|---|---|
| `--Resolution` | `0.0` | float | source size arcsec; lowers long-baseline weight in KAFCA |
| `--WeightInCol` | `None` | str | input weight column, one value per row and channel; other shapes **fail** |
| `--WeightOutCol` | `IMAGING_WEIGHT` | str | output imaging-weight column |
| `--WeightFlagTh` | `0` | float | flag weights below this fraction of median |
| `--Weighting` | `Natural` | str | **no effect** |
| `--Robust` | `0.0` | float | **no effect** |
| `--WeightUVMinMax` | `None` | str | `min,max` baseline lengths (km) keeping full weight |
| `--WTUV` | `1` | float | factor on weights outside `--WeightUVMinMax` |

*Input weights* enter the solve: `--WeightInCol` values enter noise covariance,
and values below `--WeightFlagTh` times median are flagged at read; otherwise
all 1. KAFCA always uses them; CohJones only with `--WeightInCol`.
`--Weighting`/`--Robust` reach `ClassChunkServer` with code commented out.
`--Resolution` multiplies KAFCA noise variance by a baseline-length factor;
CohJones uses it only with `--WeightInCol`. `--WeightUVMinMax`/`--WTUV`
downweight outside baselines (`--WTUV 0` removes). Output weights come from
`--LuckyWeights`/`--ClipTh`. `--WeightOutCol` accepts `.zarr`
(`<MS>/MYW.zarr`).

## Actions: `Actions`

| Option | Default | Type | What it does |
|---|---|---|---|
| `--DoPlot` | `0` | int | 1 plots gains as solved; 2 **fails** (`No module named 'Plot'`) |
| `--SubOnly` | `0` | int | 1 skips solve; subtraction fails |
| `--DoBar` | `1` | str | 0 hides solver progress bar; some bars still print |
| `--NCPU` | `0` | int | workers; 0 takes all cores in affinity |
| `--NChains` | `1` | int | chains per chunk; at most one per `2*ChainsOverlap+1` intervals and per core |
| `--ChainsOverlap` | `1` | int | widens each chain by this many intervals per side |
| `--NThread` | `1` | int | **not used** (assignment commented out) |
| `--DebugPdb` | `1` | int | 1 opens pdb after uncaught exception on terminal |
| `--DebugProfile` | `0` | int | 1 logs timing totals: per solution interval in chains, every minute in workers |
| `--LogFile` | `auto` | str | `auto` = `<MS or list without .txt>.<OutSolsName or kMS>.kMS.log`; `None`/empty/`0` disables; other text is file name |

More chains are faster and slightly less accurate (simulated KAFCA: 1.40° one
chain, 1.45° two with overlap 1, 1.79° two without). `--DebugPdb` opens pdb
only when stderr is a terminal; errors after pools start leave the process
alive regardless. `--LogFile auto` logs all processes. `--SubOnly 1` with
`--ExtSols` and no `--kills` writes nothing; with `--kills` or without
`--ExtSols` it reaches subtraction, fails with `NameError: name 'dict_to_shm'
is not defined` and hangs; without `--ExtSols` it first writes a one-slot
identity solution file.

## Solutions: `Solutions`

| Option | Default | Type | What it does |
|---|---|---|---|
| `--ExtSols` | (empty) | str | read this solution file instead of solving |
| `--ApplyMode` | `AP` | str | with `--ApplyToDir`: `AP` amplitude and phase; without `A`, phase only |
| `--LuckyWeights` | `True` | str | compute/write imaging weights from per-antenna residual noise; `False`: none unless `--ClipTh` |
| `--ClipTh` | `None` | str | zero weight where residual above `ClipTh` sigma; `None`/empty/`0`/negative off |
| `--OutSolsName` | (empty) | str | solution name; empty takes `--SolverType` |
| `--ApplyToDir` | `-2` | int | direction whose gains correct data; -2 off; -1 **fails** (`ValueError`) |
| `--MergeBeamToAppliedSol` | `0` | int | 1 merges beam into solutions for subtraction/application |
| `--SkipExistingSols` | `0` | int | batch: skip set with existing solution file |
| `--SolsDir` | `None` | str | directory for outputs; `None` inside MS |
| `--StripATeam` | `1` | int | remove `ATeam` directions from solution file |
| `--ForceDISolve` | `0` | str | image model: solve one direction for whole sky even with tessels |

**Output weights.** With `--LuckyWeights` true (default) or `--ClipTh` set and
`--SubOnly 0`, weights are computed per chunk and written to `--WeightOutCol`
and `killMS.<name>.Weights.<row>.npy`. `--LuckyWeights` gives baseline `pq`
weight $`1/(\sigma^2 + s_p^2 + s_q^2)`$: $`\sigma`$ is the smallest residual
standard deviation over stations, $`s_p`$ the excess of station $`p`$ over
$`\sigma`$ in the block (from `Stats`); values above median + 5 scaled MADs
are cut to that limit after normalisation. With `--ForceDISolve` and one
direction, weights get an extra $`2/\|G_q^{-H} G_p^{-1}\|_F^2`$ factor for
DI-corrected data.

**`--ClipTh`** uses the free-predict round internally: residual = data minus
model times solved gains (solver frame; DI-corrected with `--ApplyJonesCorr`).
Per channel and correlation, $`z = |\mathrm{resid}| \sqrt{W}`$ is compared with
`ClipTh` × its normal-scaled MAD; samples above get zero weight, and a
row-channel sample is zeroed if any correlation clips (needs 10+ valid
samples). Unpredicted rows (outside selections) stay unclipped. Compression
has no free predict: no clipping (logged), weights still written. For no
weights use `--LuckyWeights 0` and no `--ClipTh`.

**`--OutSolsName`** gives `<MS>/killMS.<name>.sols.npz` (`.npz` is a path).
`--ExtSols` reads instead of solving and writes weights under `--OutSolsName`,
no solution file. A file outside the observation time range is reduced to its
median and extended, with message `Solution time range is outside the
observation's` (test uses min times and min `t1`, so overlapping files can
also be reduced). `--ApplyToDir` applies inverse of one direction's gains;
`--ApplyMode` only matters there; its help describes another option.
`--ForceDISolve` applies to image models only.

## Smoother inside the solver: `Smoother`

| Option | Default | Type | What it does |
|---|---|---|---|
| `--SmoothEnable` | `False` | str | 1 fits a physical model during solve; default mode **fails** |
| `--SmoothInterpLevel` | `Inner` | str | `Inner` each iteration; `Outer` **no effect** |
| `--SmoothInterpMode` | `[Amp:Unit, Phase:TEC+CPhase, Amp:MedianFilter_5_0_7, Amp:Clip_0.5_1.5, Phase:Zero]` | str | fitting steps in order |
| `AlsoSmoothATeam` | `1` | parset only | 0 leaves `ATeam` directions unfitted; no CLI flag |

`--SmoothEnable` fits each station and direction across frequency and last 10
intervals with `ClassFitMultiModel.doFit_2D` in `workerSmooth` jobs. Accepted:
`Amp:Unit`, `Amp:PolyFreq_N`, `Amp:GaussFilter_X_Y`, same with `Re`/`Im`,
`Phase:Zero`, `Phase:TEC`, `Phase:TEC+CPhase`, bare `Clip_LOW_HIGH` or
`MedianClip_X_Y_TH`. The default list contains `Amp:MedianFilter_5_0_7` and
`Amp:Clip_0.5_1.5`, raising `ValueError: Unknown Filter ...` in jobs. `Inner`
with a valid list works; simulated `Amp:Unit,Phase:TEC+CPhase` gave 21° phase
error. `Outer` writes gains nothing copies back (matched no smoother).
`AlsoSmoothATeam` is set in a parset only.

## Solvers: `Solvers`

| Option | Default | Type | What it does |
|---|---|---|---|
| `--SolverType` | `CohJones` | str | `CohJones` or `KAFCA`; others raise `RuntimeError` |
| `--AsyncPredict` | `auto` | str | image model predict-ahead: `auto`, `1` on, `0` off |
| `--PrecisionDot` | `D` | str | **no effect**: complex128 set regardless |
| `--PolMode` | `Scalar` | str | `Scalar`, `IDiag` or `IFull` (help omits `IDiag`) |
| `--dt` | `30` | float | interval minutes; fractions of a second can fail |
| `--NChanSols` | `1` | int | frequency blocks; 0 gives one per channel |
| `--Sequential` | `1` | int | 1 waits for all stations per iteration; 0 **loses solutions** |

`--AsyncPredict` (image model only) predicts the next interval for all
baselines during the current solve into a shared array read by antenna jobs;
used when a chunk holds several intervals, otherwise each antenna job predicts
its own rows (every baseline twice). `auto` on if arrays (chains × 2 intervals
× directions × rows × channels × 2 pols, complex64) fit in half of `/dev/shm`
divided by MPI ranks on the node, decided once and logged; `1` forces on with
red warning if arrays exceed half free memory; `0` off.

`--dt` must make whole seconds; on 8 s data `0.14` and `0.27` failed near the
end; 6, 9, 12, 15, 18, 30 s ran. `--NChanSols` above channel count raises
`RuntimeError`; simulated phase error grew 1.40° (1 block) to 1.97° (4), 2.29°
(8). `--Sequential 0` leaves gains 1 in the file, `HasSolved` true, success
message, uncalibrated 47.15° error.

## CohJones: `CohJones`

| Option | Default | Type | What it does |
|---|---|---|---|
| `--NIterLM` | `7` | int | iterations per interval; at least 15 on first interval of each chunk |
| `--LambdaLM` | `1` | float | damping; step divided by `1 + LambdaLM` |
| `--LambdaTk` | `0.0` | float | Tikhonov term; non-zero **fails** (`KeyError: 'Linv'`) |

`--LambdaLM 0` gives oscillating amplitudes (simulated 0.227 vs 0.015 with 1).
`--LambdaTk` fails because `InitReg` creates `<chain>_DicoTikhonov` while
`GiveData` attaches `DicoTikhonov`; workers stop and the process hangs.

## KAFCA: `KAFCA`

| Option | Default | Type | What it does |
|---|---|---|---|
| `--NIterKF` | `6` | int | relinearised updates per interval |
| `--LambdaKF` | `0.5` | float | fraction of each correction applied |
| `--InitLM` | `0` | int | 1 initialises from Levenberg-Marquardt; **fails** |
| `--InitLMdt` | `5` | float | interval for `--InitLM`; **no effect** |
| `--CovP` | `0.1` | float | initial gain uncertainty, fraction of amplitude |
| `--CovQ` | `0.1` | float | process uncertainty per interval, fraction of amplitude for brightest direction |
| `--PowerSmooth` | `1.0` | float | **not used** (comments only) |
| `--evPStep` | `120` | int | covariance evolution every this many intervals after first ones |
| `--evPStepStart` | `1` | int | covariance evolution on every interval up to this one |
| `--EvolutionSolFile` | (empty) | str | solution file giving first guess each interval |
| `--SavePQ` | `False` | int | 1 saves covariance matrices in working directory |

Covariance evolution runs every interval up to `--evPStepStart`, then every
`--evPStep`, reusing the last value between; count restarts each chunk. Help
texts of `--evPStep` and `--evPStepStart` are swapped. `--InitLM 1` raises
`NameError: name 'GiveNoise' is not defined` (function in `kMS.py`) and hangs.
`--EvolutionSolFile` replaces starting gains with nearest time, band and
direction (simulated 1.01° vs 1.40°). `--SavePQ 1` writes `P.<name>.npy`,
`P.<name>.npz`, `DicoKapa.<name>.pickle`.

## See also

- [Helper commands](/killms/reference/helper-commands)
- [Solution files](/killms/reference/solution-files), [Output files](/killms/reference/output-files)
- [How a run is organised](/killms/explanation/how-a-run-is-organised)
