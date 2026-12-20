---
title: "Calibrate several Measurement Sets"
---

*How-to guide · [All guides](/killms/how-to) · [killMS documentation](/killms)*

An observation can come as many Measurement Sets: one per frequency band, or
several over time. This guide covers lists, per-set solves, time concatenation,
solutions outside the data, and imaging.

## Before you start

- Measurement Sets you can write to, and a sky model covering them.
- For `--ConcatMSs`: identical antennas, baselines, integration time and
  channels, with no overlap in time.

## Choose a way

| Way | How | Use when |
|---|---|---|
| One solve per set | `.txt` list, default `--ConcatMSs False` | frequency bands or independent observations |
| One virtual solve in time | `.txt` list, `--ConcatMSs True` | sets at the same frequencies over time |
| Split at long gaps | `--ConcatMSs True --ConcatSplitGap <h>` | nights/gaps solved separately |
| One solve per band then smooth | per-set solves, `MergeSols.py`, `SmoothSols.py` | share information across frequency |

This tree has no option to concatenate frequency bands into one solve; solve
per band and smooth afterwards.

## 1. Make a list

Write one Measurement Set per line; the name must contain `.txt`:

```sh
printf '%s\n' bands/120MHz/band120.MS bands/126.25MHz/band126.25.MS > mslist.txt
```

## 2. Solve one set at a time

```sh
kMS.py --MSName mslist.txt --InCol DATA --SkyModel sky.npy \
    --SolverType KAFCA --PolMode Scalar --dt 1 --NChanSols 1 --NIterKF 6 --CovQ 0.1 \
    --NCPU 4 --DoBar 0 --DebugPdb 0 --OutSolsName multi > multi.out 2>&1
ls */*.MS/killMS.multi.sols.npz
```

`kMS.py` starts itself per set using `BatchCurrentParset.parset`, writing
`killMS.multi.sols.npz` inside each. It may log `Failed saving concatenated
solution files with message: ...`; `Not a directory` means only the combined
file is missing, `No such file or directory` means a member lacks its file.
Because a failed member leaves the list status 0 and `Dataset(s) calibrated
successfully`, count the solution files and read each member's log.

## 3. Concatenate sets in time

With matching antennas, baselines, integration time and channels and no time
overlap, `--ConcatMSs True` solves them as one virtual MS (sorted by start
time). `--SolsDir` is required:

```sh
kMS.py --MSName mslist.txt --ConcatMSs True --SolsDir sols \
    --InCol DATA --SkyModel sky.npy \
    --SolverType KAFCA --PolMode Scalar --dt 1 --NChanSols 1 --NIterKF 6 --CovQ 0.1 \
    --NCPU 4 --DoBar 0 --DebugPdb 0 --OutSolsName joint > joint.out 2>&1
ls sols/mslist.txt sols/*.MS
```

Solutions and parset go to `sols/mslist.txt/`; each sub-MS gets symbolic links
in `sols/<MS name>/`. `--SkipExistingSols 1` skips existing solutions.

`--ConcatSplitGap` (default 1 hour) splits gaps into `mslist.block0.txt`, ...
blocks, each solved separately with its own solution file and log
`<list>.block<i>.<name>.kMS.log`; `0` solves the whole list as one. If sets are
rotated to different phase centres, set `PhaseCenterRADEC=align` in the parset.

## 4. Keep solutions outside the data

`--SolsDir <dir>` puts files in `<dir>/<MS name>/`; give it to `DDF.py` as
`--DDESolutions-SolsDir`. Weights still go in the MS column, so the data must
stay writable.

## 5. Image

Give the list to `DDF.py` with `--Data-MS` and the solution name; see
[DDF.py options](/ddfacet/reference/ddf-options)
for the `--Data-MS` forms.

## If something goes wrong

- **List not recognised**: name must contain `.txt`; else `NotADirectoryError`.
- **`NotADirectoryError` with `--ConcatMSs True`**: add `--SolsDir`.
- **`ValueError: MS ... differs ...` or `MSs ... overlap in time`**: sets fail
  alignment checks.
- **`--ConcatMSs True` with frequency bands**: channels must match; solve
  per band instead.

## Related

- [Merge, smooth and interpolate](/killms/how-to/smooth-merge-interpolate)
- [Troubleshooting](/killms/how-to/troubleshooting)
- [`kMS.py` options](/killms/reference/kms-options)
