---
title: "Tell a good calibration from a bad one"
---

*How-to guide · [All guides](/killms/how-to) · [killMS documentation](/killms)*

`kMS.py` ends with `Dataset(s) calibrated successfully` and status 0 whatever
the quality. Run these checks after every solve; steps 1–4 need no truth, step
5 does.

## Before you start

You need a finished run and log, NumPy (step 2), a display (step 3), DDFacet
(step 4). `<ms>` is the Measurement Set, `<name>` the `--OutSolsName`, `<log>`
the log.

## 1. Read the end of the log

```sh
grep -a "unsolved" <log>
```

A line appears for each station unsolved in over 30 % of slots/frequency
blocks:

```text
  Antenna #15 has 100.00% of unsolved times/freqs
This can be due to (i) too many flaged data, (ii) too large pixel size (predict cannot be computed on the longuest baselines), (iii) too low wmax, (iv) your selection uvcut
```

An unsolved station keeps its previous gain (1 if never solved); 29 % draws no
warning.

## 2. Print health signs

Fields are in [Solution files](/killms/reference/solution-files).

```sh
python3 - <ms>/killMS.<name>.sols.npz <<'PY'
import sys, numpy as np
a = np.load(sys.argv[1], allow_pickle=True)
s = a["Sols"].view(np.recarray)
resid, noise, ok = s.Stats[..., 0], s.Stats[..., 3], s.HasSolved
solved = ok & (noise != 0)
print("unsolved %:", 100 * (1 - solved.mean()))
usable = (resid > 0) & (noise > 0)
chi = (resid[usable] / noise[usable]) ** 2
print("chi-square median %.3f largest %.3f" % (np.median(chi), chi.max()))
print("noise median %.3f" % np.median(noise[usable]))
g = s.G[:, 0, :, :, 0, 0]
step = g[1:] * np.conj(g[:-1])
common = np.angle(step.sum(axis=1, keepdims=True))
turn = np.angle(step * np.exp(-1j * common))
print("phase change %.2f deg rms" % np.degrees(np.sqrt((turn ** 2).mean())))
print("amplitudes median %.3f from %.3f to %.3f" %
      (np.median(np.abs(g)), np.abs(g).min(), np.abs(g).max()))
PY
```

| Line | Healthy | Bad value |
|---|---|---|
| `unsolved` | near 0 % | data flagged/cut or model missing on baselines; chi-square ignores unsolved cells |
| `chi-square` | near 1 (`Scalar`), near 2 (`IDiag`/`IFull`) with complete model | above: unexplained data; below: fitting noise or one bad station raised noise |
| `noise median` | expected | larger: bad data or strong polarised signal |
| `phase change` | small vs gains | noise drives solutions or slots too long |
| `amplitudes` | near 1 | offset: wrong model flux scale |

On real data: an incomplete model gives chi-square > 1 — compare runs in the
same mode, a lower value explains more data, not necessarily better gains. The
noise estimate comes from XY/YX, which hold polarised signal/leakage, so
chi-square can be &lt; 1 without over-fitting; where XY/YX are zero the log says
`Cross pol data is zero everywhere` and XX/YY are used (on one real LOFAR
observation: 2.50 Jy estimate, 0.008 median chi-square). Amplitudes hold
unmodelled beam; see [Solve with a beam](/killms/how-to/solve-with-a-beam). The fields
cover the first correlation of the first band; with `--NChanSols > 1` repeat
per band. Merged/smoothed files lack `HasSolved` and these statistics.

## 3. Draw the gains

```sh
PlotSols.py --SolsFile <ms>/killMS.<name>.sols.npz --DirList 0,1
```

Look for smooth phases (scatter as large means noise dominates); one station
unlike others (flat at 1 and 0 means never solved); amplitudes near 1
(swinging together in one direction means wrong model); faint directions that
look like noise (too little signal: fewer directions or regularise). Headless,
`PlotSols.py` writes nothing and exits 0.

## 4. Compare images with and without solutions

Same settings, apply solutions with `--DDESolutions-DDSols=<name>`:

| Measure | Good sign |
|---|---|
| Noise away from sources | falls by a large factor |
| Brightest source peak | rises or stays near catalogue value |
| Dynamic range | rises |
| Artefacts around bright sources | disappear |
| Faint sources absent from model | stay |

Over-flexible solvers absorb missing flux into gains (*source suppression*;
[Tasse et al. 2021](https://doi.org/10.1051/0004-6361/202038804)); keep some
sources out in a test run and check they keep flux. Also check positions and
fluxes against a catalogue. `--Sequential 0` writes gains of 1 with every
station marked solved and reports success; amplitudes all 1.000 reveal it.

## 5. Compare with a reference

Compare with an earlier calibration or survey; ddf-pipeline does this in its
astrometric and flux-scale steps. On a simulation, remove the free common
phase per direction and slot (multiply `G` by conjugate truth, subtract mean
phase over stations) and take rms phase and `|G|/|true| - 1`. A solved
direction should match a true direction; otherwise use the nearest.

## What each check catches

Small simulated observation, one defect at a time, KAFCA, 1-minute slots
unless noted. All printed success with no unsolved warning.

| Run | Phase error (deg) | Amplitude error | Chi-square median, max | Amplitudes | Image noise (mJy/beam) | Dynamic range |
|---|---|---|---|---|---|---|
| Right | 1.40 | 0.024 | 1.000, 1.29 | 0.63–1.44 | 1.08 | 2,744 |
| Model moved 20 arcmin | 92.3 | 0.102 | 1.060, 5.72 | 0.05–2.13 | 3.73 | 791 |
| Model twice too bright | 1.46 | 0.294 | 1.000, 1.34 | 0.45–1.02 | 1.10 | 2,687 |
| Brightest source per direction | 21.6 | 0.251 | 3.037, 5.13 | 0.03–2.60 | 8.67 | 344 |
| 15-minute slots | 4.87 | 0.033 | 1.206, 1.85 | 0.63–1.36 | 4.21 | 702 |
| One direction for sky | n/a | n/a | 11.23, 23.4 | 0.30–1.25 | 26.6 | 102 |
| No calibration | 47.15 | 0.117 | none | none | 33.2 | 52 |

Log/unsolved catches only missing data. Median chi-square catches incomplete
model, long slots, one direction; misses moved model (1.06) and flux scale
(1.00). Max chi-square adds moved model; amplitudes catch flux scale (median
0.71 = sqrt(1/2)) and moved/incomplete models; image noise catches all but
flux scale.

Two errors escape: **wrong flux scale** (apparent image looks right; read
intrinsic `*.int.restored.fits` fluxes) and **shifted model** (image sharper
but sources where model put them; compare with catalogue).

With known truth the reference run gives 1.40° and 0.024 against 47.15° and
0.117 uncalibrated; most error is in the first five KAFCA slots, afterwards
about 0.65°.

## Related

- [Troubleshooting](/killms/how-to/troubleshooting)
- [Options](/killms/reference/kms-options)
