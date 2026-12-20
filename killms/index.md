---
title: "killMS documentation"
---

killMS measures radio interferometer errors. `kMS.py` compares data with a sky
model and solves, per station and per sky *direction*, complex *gains* called
*calibration solutions*. DDFacet uses them to correct data and image it.

This covers the killMS 3.3.0 development line, commit `eb27de4`. Shared
background:
[ddf-pipeline foundations](/foundations/calibration)
and [glossary](/glossary).

## Why killMS exists

An array measures one *visibility* per baseline, time step and channel; each
station multiplies the signal by a *gain* (amplitude and phase, from
electronics and ionosphere). One gain for the whole sky is *direction-
independent*; gains differing across the field are *direction-dependent*.

With 60 stations, 45 directions and one gain per minute over 8 hours there are
about 1.3 million complex unknowns per band, entering as products of two gains
(a non-linear problem). killMS uses *Wirtinger calculus* to separate it into
one small problem per station. Two solvers:

- **CohJones** fits each interval from that interval alone with
  Levenberg-Marquardt, starting from the previous gains
  ([Tasse 2014a](https://arxiv.org/abs/1410.8706),
  [Smirnov and Tasse 2015](https://doi.org/10.1093/mnras/stv418)).
- **KAFCA** is an extended Kalman filter tracking gains and uncertainty in time
  ([Tasse 2014b](https://doi.org/10.1051/0004-6361/201423503)).

See [CohJones](/killms/explanation/cohjones) and [KAFCA](/killms/explanation/kafca).

## Inputs and outputs

```mermaid
flowchart LR
    ms[("Measurement Set")] --> kms["kMS.py"]
    sky["Sky model"] --> kms
    kms --> sols["Solutions: killMS.name.sols.npz"]
    kms --> weights["Weights: column IMAGING_WEIGHT"]
    sols --> ddf["DDF.py applies them in imaging"]
    weights --> ddf
    ddf --> image["Better image, better sky model"]
    image -.-> sky
```

- **Data**: one Measurement Set or a `.txt` list; `--InCol` usually `DATA` or
  `CORRECTED_DATA`.
- **Sky model**: catalogue, DDFacet image (`--BaseImageName`), FITS image or
  Measurement Set column (`--SkyModelCol`); sources group into directions.
- **Solutions**: `<MS>/killMS.<name>.sols.npz`, `<name>` from `--OutSolsName`
  or `--SolverType`.
- **Weights**: written to `--WeightOutCol` (default `IMAGING_WEIGHT`) when
  `--LuckyWeights` is true (default) or `--ClipTh` is set; see
  [Output files](/killms/reference/output-files).

The arrow back to the sky model is the self-calibration loop; ddf-pipeline
drives it automatically.

> **Caution.** `Dataset(s) calibrated successfully` only means the program
> reached its last line. See
> [Tell a good calibration from a bad one](/killms/how-to/judge-a-calibration).

## Programs

| Command | Does | Guide |
|---|---|---|
| `kMS.py` | solves gains, applies/subtracts data | [Options](/killms/reference/kms-options) |
| `PlotSols.py`, `PlotSolsIm.py` | plots gains vs time, or time-frequency images | [Helper commands](/killms/reference/helper-commands) |
| `MergeSols.py`, `SmoothSols.py` | joins bands; fits smooth laws | [Merge and smooth](/killms/how-to/smooth-merge-interpolate) |
| `InterpSols.py` | interpolation; stops at import | [Helper commands](/killms/reference/helper-commands) |
| `ClipCal.py` | clips outlying visibilities via weights/flags | [Helper commands](/killms/reference/helper-commands) |
| `AQWeight.py` | weight covariance; stops at import | [Helper commands](/killms/reference/helper-commands) |
| `MakePlotMovie.py` | PNG per slot; needs `--PlotMode A`/`P` | [Helper commands](/killms/reference/helper-commands) |
| `dsc.py`, `grepall.py` | developer conveniences | [Helper commands](/killms/reference/helper-commands) |

## Where to start

- **With an observation**: [Tell a good calibration from a bad one](/killms/how-to/judge-a-calibration),
  [Install](/killms/how-to/install), [Regularise](/killms/how-to/regularise),
  [Solve with a beam](/killms/how-to/solve-with-a-beam).
- **Several Measurement Sets**: [Several Measurement Sets](/killms/how-to/several-measurement-sets),
  [Merge and smooth](/killms/how-to/smooth-merge-interpolate).
- **Whole LOFAR chain**: [ddf-pipeline](/ddf-pipeline).
- **Failure**: [Troubleshooting](/killms/how-to/troubleshooting).
- **Exact facts**: [Options](/killms/reference/kms-options),
  [Solution files](/killms/reference/solution-files),
  [Output files](/killms/reference/output-files).
- **Changing code**: [source tour](/killms/how-to/develop/source-tour),
  [Source layout](/killms/reference/source-layout).

## Map of pages

- **How-to**: [index](/killms/how-to), [install](/killms/how-to/install),
  [judge](/killms/how-to/judge-a-calibration), [regularise](/killms/how-to/regularise),
  [beam](/killms/how-to/solve-with-a-beam),
  [several MSs](/killms/how-to/several-measurement-sets),
  [merge/smooth](/killms/how-to/smooth-merge-interpolate),
  [troubleshooting](/killms/how-to/troubleshooting),
  [developer guides](/killms/how-to/develop).
- **Reference**: [index](/killms/reference), [options](/killms/reference/kms-options),
  [solution files](/killms/reference/solution-files),
  [helper commands](/killms/reference/helper-commands),
  [output files](/killms/reference/output-files),
  [environment variables](/killms/reference/environment-variables),
  [source layout](/killms/reference/source-layout).
- **Explanation**: [index](/killms/explanation),
  [calibration problem](/killms/explanation/calibration-problem),
  [Wirtinger calculus](/killms/explanation/wirtinger-calculus),
  [CohJones](/killms/explanation/cohjones), [KAFCA](/killms/explanation/kafca),
  [regularisation](/killms/explanation/regularisation),
  [prediction](/killms/explanation/predicting-the-model),
  [run organisation](/killms/explanation/how-a-run-is-organised).

## Limits

- **Linux only**: uses `/dev/shm`; use a Linux container elsewhere.
- **One computer per run**: no MPI; ddf-pipeline spreads runs across computers.
- **Development line**: version 3.3.0 of `HackathonRennes_June26_Adastra_CI`
  (head `eb27de4`), differing from the published package; see
  [Versions](/foundations/versions).
- **Some paths still stop**: see [Troubleshooting](/killms/how-to/troubleshooting)
  and [options](/killms/reference/kms-options).
