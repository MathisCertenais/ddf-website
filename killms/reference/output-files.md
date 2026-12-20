---
title: "Output files"
---

*Reference · [All reference pages](/killms/reference) · [killMS documentation](/killms)*

What `kMS.py` writes in killMS 3.3.0 (commit `eb27de4`). `<MS>` is the
Measurement Set; `<name>` is `--OutSolsName` or, if empty, `--SolverType`.

## Inside the Measurement Set

With `--SolsDir <dir>` files go to `<dir>/<MS name>/` (created if missing).

| File | When | Content |
|---|---|---|
| `killMS.<name>.sols.npz` | after each chunk, replacing | solutions; see [Solution files](/killms/reference/solution-files) |
| `killMS.<name>.parset` | at start, and again in image mode | all run options in parset form |
| `killMS.<name>.Weights.<row>.npy` | after each chunk when `--LuckyWeights` (default true) or `--ClipTh` is set, with `--SubOnly 0` | weights, `float64` shape (rows, channels); `<row>` is the chunk's first row |

Example (187,200 rows, 8 channels, 32 intervals, 40 stations, 5 directions):
235 kB solution, 2.4 kB parset, 12 MB weights. An `--OutSolsName` ending
`.npz` is a path for all three: solutions replace the parset and weights go to
`<path>.npy`; each chunk replaces the previous weight file.

## Columns of the Measurement Set

The input column is unchanged unless named as output.

| Column | Condition | Type | Content |
|---|---|---|---|
| `IMAGING_WEIGHT` or `--WeightOutCol` | `--LuckyWeights` true or `--ClipTh` set, `--SubOnly 0` | `float32` per row and channel | imaging weights; created if missing, old values overwritten |
| `--OutCol` | subtraction/application or `--FreeFullSub 1` | as `DATA` | changed data |
| `--FreePredictColName` | set, no compression | as `DATA` | model without gains |
| `--FreePredictGainColName` | set, no compression | as `DATA` | model with solved gains; `NAME:data-DIR` writes data minus the model of directions containing `DIR` |

- **Default runs write `IMAGING_WEIGHT`**, which DDFacet reads. Keep an
  existing column by setting `--LuckyWeights 0` (no `--ClipTh`) or another
  `--WeightOutCol`; `--LuckyWeights 0` also skips the weight file.
- **`--OutCol` is created at the start of every run** if missing, shaped like
  `DATA`; if nothing is written it holds undefined values.
- **Flags are not written** (the `FLAG` write is commented out).
- A name ending `.zarr` writes `<MS>/<name>.zarr`.

## Working directory

| File | When | Content |
|---|---|---|
| `<MS or list without .txt>.<name>.kMS.log` | `--LogFile auto` (default) | full log, workers included; `--LogFile <file>` or `None` |
| `BatchCurrentParset.parset` | every run | options for per-set processes |
| `last_killMS.obj` | every run | pickled parser object |
| `SM_Compress.npy` | with compression | compression direction catalogue |
| `P.<name>.npy`, `P.<name>.npz`, `DicoKapa.<name>.pickle` | `--SavePQ 1` (KAFCA) | covariances and $`\kappa`$ series; `<name>` is `--OutSolsName` alone |
| `errSVDArray_<number>.npy` | failed inversion | failing matrix |

`last_killMS.obj` and `BatchCurrentParset.parset` are overwritten per run in
the same directory; start parallel runs in separate directories. The log is
also printed on standard output; `--DebugProfile 1` adds timing reports.

## Beside the image model

With `--BaseImageName`, DDFacet prediction products use
`<MS or list without .txt>.<OutSolsName or kMS>.kMS` as base name (not
`BaseImageName`), so imaging products are not overwritten:

| File | Where | Content |
|---|---|---|
| `<base>.*`, e.g. `*.NodesCatImaged.npy` | working directory | prediction products |
| `<MS name>.N<i>.F<f>.D<d>.ddfcache/` | working directory or `--DDFCacheDir` | DDFacet cache; see [The cache](/ddfacet/reference/cache) |

`--RemoveDDFCache True` deletes matching caches after each set in batch mode.

## Shared memory

Arrays live in `/dev/shm/ddf.<pid>/` while running and are removed at the end.
A killed run leaves the directory until removed, for example with DDFacet's
`CleanSHM.py`. See
[How a run is organised](/killms/explanation/how-a-run-is-organised).

## Batch and concatenated runs

A `.txt` list with `--ConcatMSs False` gives each set the files above and
tries to merge solutions at the end; failures log `Failed saving concatenated
solution files with message: ...`.

With `--ConcatMSs True`, `--SolsDir` is required (`NotADirectoryError`
otherwise). Solutions go to `<SolsDir>/<list name>/`; each sub-MS gets
symbolic links to solution file and parset. With `--ConcatSplitGap > 0`, each
time block is a list `<list>.block<i>.txt` with its own solution file and log.

## Helper-command files

`last_InterPol.obj` (`MergeSols.py`, `SmoothSols.py`), `last_plotSols.obj`
(`PlotSols.py`, `PlotSolsIm.py`, `MakePlotMovie.py`), `last_InterpSols.obj`
(`InterpSols.py`), `last_npz2xarray.obj` (`Npz2xarray.py`),
`last_param.obj` (`AQWeight.py`).

## See also

- [Solution files](/killms/reference/solution-files)
- [`kMS.py` options](/killms/reference/kms-options)
- [How a run is organised](/killms/explanation/how-a-run-is-organised)
