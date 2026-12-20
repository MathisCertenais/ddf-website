---
title: "Solve with a beam"
---

*How-to guide · [All guides](/killms/how-to) · [killMS documentation](/killms)*

A station is less sensitive away from where it points. This *station beam*
(primary beam) is known in advance and adds to the ionosphere. Giving it to
`kMS.py` leaves only what remains, mostly ionosphere, and keeps the flux scale
right across the field. (*Beam* here is the station beam; the *synthesised
beam* is the image point spread function.)

## What the option changes

Without a beam, gains hold the beam too: an edge source looks faint so its
gains come out small (e.g. 0.8 instead of 1). With a beam, `kMS.py` multiplies
each direction's model by the beam; gains stay near 1, which suits KAFCA and
separates the known smooth beam from the ionosphere. Give the same beam to
`kMS.py` and `DDF.py` so it counts once.

## Before you start

| What | Required? | Who provides it |
|---|---|---|
| DDFacet image model as sky model | Required: `--BeamModel` fails with a catalogue | `DDF.py` |
| Beam model for your telescope | Required | below |

| `--BeamModel` | Telescope | Needs |
|---|---|---|
| `LOFAR` | LOFAR | `lofar.stationresponse` (LOFARBeam) and MS antenna tables |
| `EveryBeam` | telescopes known to EveryBeam | `everybeam` and a recognised MS |
| `FITS` | any (measured/simulated patterns) | eight FITS images (4 correlations × real/imag), `Cattery` from DDFacet `fits-beam-support` |
| `ATCA`, `NENUFAR`, `GMRT` | these telescopes | matching DDFacet models |

`LOFAR` and `EveryBeam` need real telescope tables; on simulated data they
stop. ddf-pipeline runs `LOFAR` with `--PhasedArrayMode A --BeamAt facet`.

## Steps

### 1. Solve with the beam

```sh
kMS.py --MSName <ms> --InCol DATA \
    --BaseImageName <base> --NodesFile <nodes.npy> --wmax <wmax> \
    --BeamModel FITS --BeamAt tessel \
    --FITSFile 'beam/beam_$(corr)_$(reim).fits' --FITSFeed xy --FITSParAngleIncDeg 0.5 \
    --SolverType KAFCA --PolMode Scalar --dt 1 --NChanSols 1 --NIterKF 6 --CovQ 0.1 \
    --NCPU 4 --DoBar 0 --DebugPdb 0 --OutSolsName withbeam > withbeam.out 2>&1
grep -a "Update FITS beam" withbeam.out
```

Replace `<ms>`, `<base>`, `<nodes.npy>`, `<wmax>` with your files. Expected
log line:

```text
 - 14:12:51 ClassChunkServer          | Update FITS beam in 5 dirs, 8 times, 1 freqs ...
```

- `--BeamAt`: `facet` (default), `tessel` (direction centres), `meansource`
  (stops with both model types), `preapply` (image).
- `--FITSFile`: `$(corr)` is `xx`,`xy`,`yx`,`yy`, `$(reim)` is `re`,`im`; keep
  single quotes. `--FITSFeed xy` names receivers (else from MS).
- `--FITSParAngleIncDeg` triggers new evaluations on parallactic-angle change;
  `--DtBeamMin` (5 min) does the same in time; use small values for short data.
- `--CenterNorm` (default true) makes beam 1 at field centre.
- `--PhasedArrayMode` (`A`/`AE`) applies to LOFAR.
- `--BeamCutoffFactor` sets beam to 1e-6·I beyond `Factor*lambda/D` from
  pointing centre; `0` disables.

### 2. Check the gains

```sh
python3 -c "
import numpy as np
g = np.load('<ms>/killMS.withbeam.sols.npz', allow_pickle=True)['Sols']['G']
print(np.round(np.median(abs(g[:, 0, :, :, 0, 0]), axis=(0, 1)), 3))
"
```

Outer-direction amplitudes should stay near 1.

### 3. Apply the same beam in the image

```sh
DDF.py <parset> --Data-ColName=DATA --DDESolutions-DDSols=withbeam \
    --Beam-Model=FITS '--Beam-FITSFile=beam/beam_$(corr)_$(reim).fits' --Beam-FITSFeed=xy \
    --Beam-FITSParAngleIncDeg=0.5 --Beam-Smooth=1 --Output-Name=withbeam > withbeam-image.out 2>&1
```

See [Apply beams](/ddfacet/how-to/apply-beams).

## Measured: `--BeamAt`

Small simulated observation with a 4° Gaussian beam (voltage beam 0.80 at
outer directions, 1.6° from centre). Median amplitudes over stations/slots:

| Run | Median amplitudes | Vs gains with beam (deg, amp) | Vs gains without beam (deg, amp) |
|---|---|---|---|
| No beam | 0.99, 0.81, 0.82, 0.80, 0.79 | 1.81, 0.031 | 1.81, 0.178 |
| `--BeamAt tessel` | 0.99, 1.03, 1.01, 0.99, 0.98 | 1.88, 0.226 | 1.88, 0.034 |
| `--BeamAt facet` | 0.99, 1.25, 1.26, 1.25, 1.23 | 1.95, 0.499 | 1.95, 0.223 |

With `tessel` gains are beam-free; with `facet` they overshoot here because
five large facets put centres about 2.3° from field centre (voltage beam 0.64)
while sources lie at 1.6°. Smaller facets should bring them closer (not
measured). The beam made no difference to phase error or image fluxes here.

## Measured: `--BeamModel LOFAR` on real data

Two-hour LOFAR high-band observation, 61 stations, 135 MHz, five hand-placed
directions (one centre, four at 1.5°), KAFCA, 1-minute slots,
`--PhasedArrayMode A`, model with `--Beam-Model=LOFAR --Beam-CenterNorm=1`.
Median amplitude of the direction holding the 6.85 Jy model (brightest source
about 2.3° from field centre, 0.8° from direction centre):

| `--BeamAt` | Median amplitude |
|---|---|
| `facet` (default) | 0.995 |
| `tessel` | 0.841 |

Here `tessel` evaluated the beam closer to the pointing than the source; one
observation, one strong source, no general rule. With few large directions try
both and keep median amplitudes near 1.

## If something goes wrong

- **Catalogue model with beam**: `facet` stops with `The skymodel is of Type
  Catalog, I can't have access to the DicoImager, switch BeamAt to tessel or
  meansource`; `tessel` stops with `KeyError: 'DicoFacetDirs'`; `meansource`
  with `NameError: name 'stop' is not defined`. Use a DDFacet model.
- **`--BeamAt meansource`**: `RuntimeError: read the code`; use `tessel` or
  `facet`.
- **`DDF.py` `ZeroDivisionError: float division by zero` in `EstimateBeam`**:
  solution has one beam time; reduce `--FITSParAngleIncDeg`.
- **`TypeError: FITS file ... missing X or Y axis`**: axes must match
  `--FITSLAxis`/`--FITSMAxis` (defaults `-X`, `Y`; minus reverses).
- **`LOFAR`/`EveryBeam` fails on simulated data**: real telescope tables
  needed.

## Related

- [Apply beams in DDFacet](/ddfacet/how-to/apply-beams)
- [Options](/killms/reference/kms-options)
- [Predicting the model](/killms/explanation/predicting-the-model)
