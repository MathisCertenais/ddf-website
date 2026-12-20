---
title: "Helper commands"
---

*Reference · [All reference pages](/killms/reference) · [killMS documentation](/killms)*

Command lines of the killMS 3.3.0 programs other than `kMS.py` (commit
`eb27de4`), from the code. Most print a usage line `--ms=somename.MS` from a
shared copy; none has an `--ms` option. Each accepts `--help` and `--version`
unless noted.

| Program | Installed | State |
|---|---|---|
| `MergeSols.py` | yes | works |
| `SmoothSols.py` | yes | works; full-pol and `Clip` raise errors |
| `InterpSols.py` | yes | stops at import |
| `ClipCal.py` | yes | works |
| `PlotSols.py`, `PlotSolsIm.py` | yes | work; need a display |
| `MakePlotMovie.py` | yes | works with `--PlotMode A` or `P` |
| `AQWeight.py` | yes | stops at import |
| `dsc.py`, `grepall.py` | yes | work; `dsc.py` needs `image2fits` and `ds9` |
| `Npz2xarray.py` | no | needs merged, TEC-smoothed input |
| `BLCal.py`, `TestSpeedNp.py` | no | no `driver`; benchmark works |

## `MergeSols.py`

Joins solution files along frequency (and time windows) into one regular grid.

| Option | Default | Type | What it does |
|---|---|---|---|
| `--SolsFilesIn` | `None` | str | pattern with `*`, or `.txt` list |
| `--SolFileOut` | `None` | str | output name; `.npz` added if missing |
| `--SigmaFilterOutliers` | `None` | float | replaces amplitude outliers (median + this many MADs, per frequency, hard bounds) |

`--SolsFilesIn` must contain `*` or `.txt` (else `UnboundLocalError`); quote a
glob. No match raises `RuntimeError: No files found`. Files must agree on
antennas/directions, may differ in time and frequency, and frequency blocks
must be equally spaced. Fields in [Solution files](/killms/reference/solution-files).

```sh
MergeSols.py --SolsFilesIn='*.MS/killMS.name.sols.npz' --SolFileOut=merged.npz
```

## `SmoothSols.py`

Replaces gains with smooth laws: phases along frequency, amplitudes along
time.

| Option | Default | Type | What it does |
|---|---|---|---|
| `--SolsFileIn` | `None` | str | input file |
| `--SolsFileOut` | `None` | str | output file; `.npz` added if missing |
| `--InterpMode` | `TEC,Amp` | str | comma-separated steps |
| `--CrossMode` | `1` | int | 1 fits station differences for `TEC` |
| `--RemoveAmpBias` | `0` | int | **no effect**: not passed on |
| `--RemoveMedianAmp` | `1` | int | remove median amplitude along frequency |
| `--Amp-SmoothType` | `Gauss` | str | `Amp` step: `Gauss` or `Poly` |
| `--Amp-PolyOrder` | `2` | int | order of the `Poly` amplitude fit |
| `--Amp-GaussKernel` | `1,3` | str | Gaussian kernel (time, frequency) bins; parsed as tuple |
| `--NCPU` | `0` | int | workers; 0 takes all cores |

| Step | Effect | State |
|---|---|---|
| `TEC` | TEC + constant phase fit per time, direction, polarisation | works |
| `Amp` | amplitude smoothing along time (`Gauss` or `Poly`) | works |
| `PolyAmp` | polynomial along frequency, order up to 10, clip 0.3–2 | works |
| `UnitAmp` | amplitudes set to 1 | works |
| `Clip` | amplitude clip | `TypeError`: missing arguments |

Full-polarisation raises `NotImplementedError`. A TEC fit needs several
bands. `InactiveDirs` cells are excluded and set back to identity. With
`ArraySolsPath` in the input, a symbolic link to the output is created next to
each original file.

## `InterpSols.py`

Meant to evaluate smoothed solutions on other bands. Stops at import:
`ImportError: cannot import name 'APP' from 'DDFacet.Other.AsyncProcessPool'`;
`--help` also fails.

| Option | Default | Type | What it does |
|---|---|---|---|
| `--SolsFileIn` | `None` | str | input file |
| `--SolsFileOut` | `None` | str | output file |
| `--MSOutFreq` | (empty) | str | `.txt` list of target Measurement Sets |
| `--NFreqPerMS` | `1` | int | blocks per target |
| `--NCPU` | `0` | int | workers |

## `ClipCal.py`

Clips visibilities of outlying amplitude per channel and correlation using the
normal-scaled MAD.

| Option | Default | Type | What it does |
|---|---|---|---|
| `--MSName` | (empty) | str | Measurement Set or `.txt` list |
| `--Th` | `20.0` | float | threshold in noise units |
| `--ColName` | `CORRECTED_DATA` | str | column to inspect; `A-B` subtracts `B` |
| `--WeightCol` | `IMAGING_WEIGHT` | str | column to change; `FLAG` writes flags; `.zarr` writes a store |
| `--ReinitWeights` | `0` | int | 1 sets weights to 1 first |
| `--InFlagCol` | `FLAG` | str | input flags |
| `--ApplyJonesCorr` | `None` | str | apply solution first; requires `--SolsDir` |
| `--SolsDir` | `None` | str | solution directory |
| `--ChunkHours` | `0.0` | float | process in row chunks of about this length; 0 = whole MS |

The weight column is created if missing. With `--WeightCol FLAG`, flags are
first copied to `FLAG_BACKUP_CLIPCAL` once, then zero weights become flags. A
`.zarr` store must already exist (`ValueError: No zarr column`).

> **Caution.** `--WeightCol FLAG` changes MS flags for every later program; a
> threshold of 3 flags much of the signal. Restore `FLAG_BACKUP_CLIPCAL` to
> undo it.

## `PlotSols.py`

Plots gains against time, one panel per station, one figure per direction,
rotated so the first station has zero phase. Saves nothing; needs a display
(with `MPLBACKEND=Agg` exits 0 and writes no file).

| Option | Default | Type | What it does |
|---|---|---|---|
| `--SolsFile` | (empty) | str | comma-separated solution files |
| `--DoResid` | `-1` | int | other values plot difference of first two files |
| `--PlotMode` | `AP` | str | `AP`, `ReIm`, `A` or `P` |
| `--DirList` | (empty) | str | comma-separated directions; empty plots all |
| `--NoTicks` | off | flag | hides Y scale |
| `--ChanList` | (empty) | str | read, not used |

## `PlotSolsIm.py`

Amplitude and phase images of time against frequency, one panel per station
and figure per direction; saves nothing.

| Option | Default | Type | What it does |
|---|---|---|---|
| `--SolsFile` | (empty) | str | comma-separated solution files |
| `--DoResid` | `-1` | int | other values add difference of first two files |
| `--PlotMode` | `0` | int | **no effect** |
| `--iPol` | `0` | int | 0 for `G[...,0,0]`, 3 for `G[...,1,1]`; other values fail |
| `--DirList` | (empty) | str | comma-separated directions |
| `--FlagStations` | (empty) | str | leaves out stations whose name contains text |

## `MakePlotMovie.py`

Writes one PNG per time slot into `png/` and joins them into `animation.gif`
with ImageMagick.

| Option | Default | Type | What it does |
|---|---|---|---|
| `--SolsFile` | (empty) | str | comma-separated solution files |
| `--DoResid` | `-1` | int | as `PlotSols.py` |
| `--PlotMode` | `AP` | str | `AP`, `ReIm`, `A` or `P` |

Default `AP` can fail on Matplotlib 3.10 with `RuntimeError: set_aspect(...)`;
`--PlotMode A` or `P` runs.

## `AQWeight.py`

Stops at import: `ImportError` for `APP`, and `from killMS.Weights import
W_Jones` names an absent module. Table from source:

| Option | Default | Type | What it does |
|---|---|---|---|
| `--ListMSName` | (empty) | str | Measurement Set or list |
| `--DataCol`, `--PredictCol` | `CORRECTED_DATA`, `DDF_PREDICT` | str | data and model columns |
| `--WeightCol` | `None` | str | weight column |
| `--SolsFile`, `--SolsDir` | `None` | str | solution file and directory |
| `--CovType` | `ImagCov` | str | `DiagBL`, `AntFull`, `Jones`, `VarImag`, `ImagCov`, `TimeCov` |
| `--TBinBox` | `20` | int | time box size |
| `--ds9reg`, `--FileCoords` | (empty) | str | region file; coordinates file |

## `Npz2xarray.py`

Writes a Zarr store for `xarray.open_zarr`; run as
`python3 -m killMS.Npz2xarray`. Needs fields of a merged, TEC-smoothed file;
see [Solution files](/killms/reference/solution-files).

| Option | Default | Type | What it does |
|---|---|---|---|
| `--SolsFile` | (empty) | str | input file; required |
| `--OutName` | (empty) | str | output store; empty replaces `.npz` with `.zarr` |
| `--TimeChunk` | `1` | int | storage chunk along time; -1 whole axis |
| `--FreqChunk` | `1` | int | storage chunk along frequency; -1 whole axis |

## Small programs

- `dsc.py <image>`: converts a CASA image with `image2fits`, opens in `ds9`;
  one positional argument, no options (`--help` is read as an image name).
- `grepall.py <text> <extension>`: `grep -r "<text>" --include=*.<extension> .`;
  two arguments, missing raises `IndexError`.
- `BLCal.py`: baseline calibration with fixed columns, no command line; no
  `driver`, so `blcal_main` would fail.
- `TestSpeedNp.py`: times two NumPy matrix products; no options; run with
  `python3 -m killMS.TestSpeedNp`.

## See also

- [`kMS.py` options](/killms/reference/kms-options)
- [Solution files](/killms/reference/solution-files) and [Output files](/killms/reference/output-files)
