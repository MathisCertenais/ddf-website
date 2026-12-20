---
title: "Troubleshooting"
---

*How-to guide · [All guides](/killms/how-to) · [killMS documentation](/killms)*

When `kMS.py` or a helper stops, hangs, or gives a result you do not believe.
Errors after worker pools start usually hang the process.

Keep the full log (`> run.out 2>&1` or the `--LogFile` file, default
`<MS>.<name>.kMS.log`). Strip colour with:

```sh
sed 's/\x1b\[[0-9;]*m//g' <log> > clean.log
```

## The program never ends

Signs: log stops growing, cores idle, processes remain, prompt absent. The log
often ends with:

```text
RuntimeError: some distributed jobs have failed
```

Any error after pools start prints a traceback and leaves the main process
waiting for live workers; `--DebugPdb` only controls whether a debugger opens
first. Before pools start, an error exits with status 1.

1. Find the real error higher up:

   ```sh
   grep -a -A30 "exception raised" <log> | grep -E "Error|^ *File" | head
   ```

2. Stop everything: `pkill -f kMS.py`
3. Remove `/dev/shm/ddf.<number>` with DDFacet's `CleanSHM.py` (only when no
   other `DDF.py`/`kMS.py` of yours runs).
4. In scripts use a timeout: `timeout 2h kMS.py ... > run.out 2>&1 || echo
   "kMS.py failed or hung"`.

| Message in log | Cause | Remedy |
|---|---|---|
| `ValueError: operands could not be broadcast together with shapes ...` in `ClassSliceServer.py` | slot edge on an 8 s step within rounding | `--dt` making whole seconds |
| `IndexError: index 1 is out of bounds for axis 0 with size 1` | observation 1–1.5 × `--dt` long | shorter `--dt` (catches default 30 min on 32 min data) |
| `KeyError: 'Linv'` | `--LambdaTk` above 0 | keep 0 |
| `NameError: name 'GiveNoise' is not defined` | `--InitLM 1` | keep 0 |
| `NameError: name 'dict_to_shm' is not defined` | source subtraction: `--kills` selecting sources, `--SubOnly 1` | solve only; `--FreeFullSub 1`, `--FreePredictColName`, `--FreePredictGainColName` work |
| `ValueError: no field of name HasSolved` at end | `--ExtSols` with `MergeSols.py`/`SmoothSols.py` file | use a `kMS.py` file |
| `KeyError: 'DicoFacetDirs'` | catalogue model with `--BeamModel`/`--PreApplySols` | use DDFacet model; [Solve with a beam](/killms/how-to/solve-with-a-beam) |
| `ValueError: cannot reshape array of size 20 into shape (40,4)` | `--ApplyToDir -1` | apply one direction, e.g. `--ApplyToDir 0` |
| `NameError: name 'stop' is not defined` in `SmoothSols.py` | stub path; `Clip` step gives `TypeError` | avoid `Clip`; use `TEC,PolyAmp` |
| `ValueError: Unknown Filter MedianFilter_5_0_7` in `workerSmooth` | `--SmoothEnable 1` with default `--SmoothInterpMode` | leave off or give accepted steps |
| `NameError: name 'stop' is not defined` in `_worker_initJM` after divide warning in `ClassImToGrid.py` | invalid model values; `--NodesFile` facets leave image uncovered | directions surrounding the field |
| `IndexError: boolean index did not match ...` / `ValueError: too many values to unpack` | `--WeightInCol WEIGHT`/`WEIGHT_SPECTRUM` | one value per row and channel, like `IMAGING_WEIGHT` |
| `IndexError` in the step | `--CompressionMode auto` with KAFCA | use CohJones |

## The program stops with an error

| What you see | Status | Cause | Remedy |
|---|---|---|---|
| `FileNotFoundError: ... '.DicoModel'` | 1 | no sky model option | give `--SkyModel`, `--BaseImageName`, `--SkyModelCol` or `--FITSSkyModel` |
| `FileNotFoundError: ... 'nope.npy'` or `'nope.MS/killMS.<name>.parset'` | 1 | missing catalogue or MS | check path |
| `RuntimeError: TableProxy::getColumn: column NOPE does not exist` | 1 | missing `--WeightInCol` column | give existing column; first run has no `IMAGING_WEIGHT` |
| `NotADirectoryError: ... 'mslist.txt/killMS.<name>.parset'` | 1 | `--ConcatMSs True` without `--SolsDir` | add `--SolsDir` |
| `RuntimeError: Your NChanSols [...] is larger than the number of channels [...]` | 1 | `--NChanSols` too high | lower |
| `RuntimeError: Solutions have got to be equally spaced in frequency` (`MergeSols.py`) | 1 | irregular bands | see [Merge and smooth](/killms/how-to/smooth-merge-interpolate) |
| `ImportError: cannot import name 'APP' ...` (`AQWeight.py`, `InterpSols.py`) | 1 | do not start in this version | [Helper commands](/killms/reference/helper-commands) |
| `RuntimeError: set_aspect(...)` in `MakePlotMovie.py` | 1 | default `AP`/`ReIm` with Matplotlib 3.10 | `--PlotMode A` or `P` |
| `RuntimeError: NChains==0: nothing to solve`; `RuntimeError: Unknown SolverType ...` | 1 | `--NChains 0`; bad `--SolverType` | use ≥1; `CohJones`/`KAFCA` |
| `ModuleNotFoundError: No module named 'Plot'` | 1 | `--DoPlot 2` wrong import path | use `--DoPlot 0` or `1` |
| `ValueError: MS ... differs from ... in ...` or `MSs ... overlap in time` | 1 | sets fail `--ConcatMSs` checks | matching sets or per-set solves |
| `ValueError: Unknown BeamModel ...` | 1 | bad `--BeamModel` | `LOFAR`, `FITS`, `ATCA`, `NENUFAR`, `GMRT`, `EveryBeam` |

With default `--DebugPdb 1` on a terminal an error in main opens pdb (`(Pdb)`,
type `q`). Redirected stderr opens no debugger; after pools start `q` leaves
workers alive.

## Ends normally with no result

| End of log | Cause |
|---|---|
| `Give an MS name!` | missing `--MSName` |
| `Column NOPE not in MS` | missing `--InCol`; only parset written |

In a `.txt` list, `kMS.py` runs each member and continues if one fails; it logs
`Failed saving concatenated solution files` then `Dataset(s) calibrated
successfully` with status 0. `Not a directory` means only the joint file is
missing; `No such file or directory` means a member lacks its solution file.

## Stations are unsolved

```text
  Antenna #15 has 100.00% of unsolved times/freqs
This can be due to (i) too many flaged data, (ii) too large pixel size (predict cannot be computed on the longuest baselines), (iii) too low wmax, (iv) your selection uvcut
```

A station is solved if ≥20 % of its samples remain after flags/selections; the
message lists stations over 30 % unsolved. Unsolved stations keep their last
gain (1 if never solved). Check: stations with no rows (`Antenna #48[...] is
not in the MS`; harmless), flags, model pixel too large, `--wmax` too low
(`w-Flagged 71.0% of the data`), `--UVMinMax` selection (use
`--WeightUVMinMax` with `--WTUV` instead).

## The result is wrong

All end with status 0 and success message; checks are in
[Tell a good calibration from a bad one](/killms/how-to/judge-a-calibration).

| Sign | Likely cause | Remedy |
|---|---|---|
| Chi-square well above 1 | model lacks sources/direction | deepen model in self-calibration |
| Chi-square 1, sharp image, sources misplaced | model shifted; gains absorb shift | compare positions with catalogue |
| All amplitudes near one non-unit value | wrong flux scale (1.41 = model twice too faint) | compare fluxes |
| Chi-square below 1, faint sources lose flux | too much freedom (short slots, many directions) | [Regularise](/killms/how-to/regularise) |
| Chi-square 1, noisy image | too many directions | reduce directions |
| Image unchanged after re-solving | DDFacet cache | new solution name or `--Cache-Reset=1` |
| Amplitudes 1, phases 0, file looks complete | `--Sequential 0` | keep `--Sequential 1` |
| `--OutCol` nonsense | nothing applied; column created at start | give `--ApplyToDir` or `--FreeFullSub 1`; look for `Save visibilities` |
| `Selected for subtraction: 0/30` | no `--kills` match | check selection |
| Slot with no data reads solved | >90 % flagged slots copy previous `HasSolved` | test `Stats` too (index 3 = 0) |
| `--ClipTh` did not clip | compression on (no free predict); logged | check log line `ClipTh: no free predict for this chunk` |

`DDF.py` validates its cache from options, not solution contents; re-solving
under the same `--OutSolsName` with same imaging options applies old gains
(log: `using cached Jones matrices from ...`). Use a new name or
`--Cache-Reset=1`.

## Slow run, shared memory, figures

- Slow with busy cores: `echo $OPENBLAS_NUM_THREADS` should print `1`; set
  `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1`.
- No `/dev/shm` (`FileNotFoundError: ... '/dev/shm/ddf.13'`): run on Linux or
  in a Linux container.
- `worker ... killed by signal SIGBUS` / `WorkerProcessError`: `/dev/shm` full
  (8 MiB provoked this where 85 MiB was needed); clean old runs or enlarge.
- `WARNING: max shared memory size is only 13% of total RAM size`: warning.
- `PlotSols.py`/`PlotSolsIm.py` write no file headless (exit 0); save figures
  with matplotlib or use `MakePlotMovie.py` with `--PlotMode A`/`P`.

## Related

- [Tell a good calibration from a bad one](/killms/how-to/judge-a-calibration)
- [DDFacet documentation](/ddfacet)
- [`kMS.py` options](/killms/reference/kms-options)
