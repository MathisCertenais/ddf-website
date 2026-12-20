---
title: "Merge, smooth and interpolate solutions"
---

*How-to guide · [All guides](/killms/how-to) · [killMS documentation](/killms)*

When bands are calibrated separately, `MergeSols.py` joins them and
`SmoothSols.py` fits smooth laws across frequency. This tree has no working
interpolator: `InterpSols.py` stops at import.

## The idea

```mermaid
flowchart LR
    a["killMS.name.sols.npz per band"] --> b["MergeSols.py"]
    b --> c["merged.npz"]
    c --> d["SmoothSols.py"]
    d --> e["smoothed.npz"]
    e --> f["DDF.py"]
```

- **Phase**: across frequency, per direction, station and slot:

  ```math
  \phi(\nu) = \frac{K \, T}{\nu} + \phi_0
  ```

  $`\nu`$ in Hz, $`T`$ TEC difference in TECU ($`10^{16}`$ e/m²),
  $`K = 8.4479745 \times 10^9`$, $`\phi_0`$ constant phase. Two numbers replace
  one phase per band.
- **Amplitude**: smoothed band by band (along time or frequency), not by a
  physical law; `PolyAmp` clips to 0.3–2; `--RemoveMedianAmp 1` (default) adds
  back the median over bands.

## Before you start

Solutions of several bands with identical time slots, stations and directions;
bands on a regular grid of their own width; at least three bands for a
TEC+constant fit.

## 1. Merge

Quote globs so the shell leaves them:

```sh
MergeSols.py --SolsFilesIn='bands/*/killMS.multi.sols.npz' \
    --SolFileOut=multi_merged.npz > merge.out 2>&1
```

A regular frequency grid is built with step one band width; missing bands become
empty entries marked in `MaskedSols`. Gains are rotated to zero phase at the
first station per direction and slot. `--SigmaFilterOutliers` replaces
amplitude outliers (median plus that many MADs, per frequency with hard bounds)
by a real median, losing phase; use only if needed.

## 2. Smooth

```sh
SmoothSols.py --SolsFileIn=multi_merged.npz --SolsFileOut=multi_smoothed.npz \
    --InterpMode=TEC,PolyAmp --NCPU=4 > smooth.out 2>&1
```

| `--InterpMode` step | Effect |
|---|---|
| `TEC` | TEC and constant phase fit |
| `PolyAmp` | polynomial along frequency, order up to 10, clip 0.3–2 |
| `Amp` | smooth amplitudes along time with `--Amp-SmoothType` (`Gauss` default or `Poly` with `--Amp-PolyOrder`); width from `--Amp-GaussKernel` |
| `UnitAmp` | amplitudes to 1 |
| `Clip` | fails with `TypeError` in this version |

Full-polarisation raises `NotImplementedError`. Output keeps originals in
`SolsOrig`, fit in `SolsTEC` and `SolsCPhase`. With `ArraySolsPath` in the
input, a symbolic link to the output is made next to each original solution.
`--RemoveAmpBias` has no effect (not passed on).

## 3. Apply

`DDF.py` takes a `.npz` path as it stands:

```sh
DDF.py <parset> --Data-ColName=DATA --DDESolutions-DDSols=multi_smoothed.npz \
    --Output-Name=smoothed > smoothed.out 2>&1
```

Raw solutions can give an image with lower noise than smoothed ones even when
smoothed gains are closer to truth: raw gains partly fit their own band's noise.
Image noise does not always rank solution sets; keep the checks of
[Tell a good calibration from a bad one](/killms/how-to/judge-a-calibration) on faint
sources. Smoothing pays where a band has little signal.

## 4. Interpolation

`InterpSols.py` stops at import (`ImportError: cannot import name 'APP' from
'DDFacet.Other.AsyncProcessPool'`); there is no working interpolator in this
tree. The smoothed file has what an interpolator needs: evaluate the phase law
from `SolsTEC`/`SolsCPhase` at a new band centre per time, direction and
station, and interpolate amplitudes linearly between nearest solved bands (or
take the nearest outside the range).

## If something goes wrong

- **`RuntimeError: Solutions have got to be equally spaced in frequency`**:
  bands not on a grid of one band width (with 1.5625 MHz bands, 120 and
  126.25 MHz are 4 widths apart and merge; 120 and 124 MHz at 2.56 widths do
  not).
- **Different time windows**: `MergeSols.py` builds a common time grid marking
  uncovered cells; antennas and directions must match exactly.
- **Wrong fit**: real data can break the 1/frequency law (a clock offset gives
  phase linear in frequency); plot before/after with
  `PlotSols.py --SolsFile a.npz,b.npz`.

## Related

- [Several Measurement Sets](/killms/how-to/several-measurement-sets)
- [Regularise](/killms/how-to/regularise)
- [Solution files](/killms/reference/solution-files)
- [Helper commands](/killms/reference/helper-commands)
