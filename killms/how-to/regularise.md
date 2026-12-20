---
title: "Regularise"
---

*How-to guide · [All guides](/killms/how-to) · [killMS documentation](/killms)*

*Regularisation* adds prior knowledge so solutions stay stable when data alone
cannot decide. Use it when solutions look noisy, faint directions wander, or
intervals are short or directions many. Why it works:
[Regularisation](/killms/explanation/regularisation).

## Options

| Solver | Option | Default | Controls |
|---|---|---|---|
| KAFCA | `--CovQ` | 0.1 | allowed gain change per slot, fraction of amplitude, brightest direction |
| KAFCA | `--CovP` | 0.1 | initial gain uncertainty |
| KAFCA | `--NIterKF` | 6 | updates per slot |
| KAFCA | `--LambdaKF` | 0.5 | share of each update applied |
| CohJones | `--NIterLM` | 7 | steps per slot |
| CohJones | `--LambdaLM` | 1 | damping; step divided by `1 + LambdaLM` |
| CohJones | `--LambdaTk` | 0 | Tikhonov pull to 1; leave 0 (fails in this version) |

Do not trust stable-looking solutions without the checks of
[Tell a good calibration from a bad one](/killms/how-to/judge-a-calibration).

## KAFCA

### `--CovQ`: process noise

Small values stiffen the filter; large values follow slot noise. Variance is
scaled by direction flux and raised per station when residuals exceed
expectation. It acts once per slot, so shorter `--dt` lets gains wander faster
in time at the same `--CovQ`. Start at 0.1 (ddf-pipeline uses 0.02 in first
direction-dependent solves, 0.1 later). Lower it for faint, slow directions;
too low takes long to leave the starting gains of 1.

Simulated observation, 1-minute slots, true model; error rms over all steps:

| `--CovQ` | Normal noise: phase (deg), amp. | Ten times noise, from slot 5: phase (deg), amp. |
|---|---|---|
| 0.001 | 3.87, 0.035 | not measured |
| 0.01 | 1.54, 0.025 | 4.21, 0.051 |
| 0.1 | 1.40, 0.024 | 4.55, 0.079 |
| 1 | 1.40, 0.024 | 5.85, 0.103 |

Above 0.01 works with normal noise; 0.001 is too stiff. With ten times noise a
lower value helps amplitudes; 1 loses most filter benefit. These gains change
slowly; stiff filters lag on fast gains.

### `--CovP`: starting uncertainty

Simulated gains start 47° rms from 1:

| `--CovP` | Phase error all slots (deg) | First slot (deg) |
|---|---|---|
| 0.01 | 3.81 | 20.8 |
| 0.1 (default) | 1.40 | 5.5 |
| 1 | 1.40 | 5.5 |
| 10 | 1.40 | 5.5 |

Keep the default; larger values do not shorten start-up.

### `--NIterKF`, `--LambdaKF`: leave defaults at first

| Setting | Phase error (deg) | Amplitude error |
|---|---|---|
| `--NIterKF 1` | 6.80 | 0.073 |
| `--NIterKF 3` | 2.50 | 0.038 |
| `--NIterKF 6` (default) | 1.40 | 0.024 |
| `--NIterKF 12` | 0.90 | 0.016 |
| `--LambdaKF 1` | 0.93 | 0.122 |

`--NIterKF 12` cuts first-slot error from 5.5° to 3.3° and doubles runtime
(18 s to 35 s here). `--LambdaKF 1` takes full steps: good phases, amplitudes
five times worse than default 0.5.

## CohJones

- **`--NIterLM`**: steps per slot from the previous gains; the first slot of
  each chunk gets at least 15. Simulated: 3 gives 1.10°, 0.018; default 7 gives
  0.88°, 0.015.
- **`--LambdaLM`**: default 1 halves each step; larger values calm the solver.
  With ten times noise and 1-minute slots, 5 lowers phase error from 6.07° to
  4.90° and amplitude error 0.107 to 0.084. Keep 0.5–1, never 0.
- **`--LambdaTk`**: leave 0. Any non-zero value stops workers with
  `KeyError: 'Linv'` and the process hangs
  ([Troubleshooting](/killms/how-to/troubleshooting)).

## Other ways to add signal

Fewer directions (more flux per direction), longer intervals (more data per
gain), `SmoothSols.py` across frequency
([Merge and smooth](/killms/how-to/smooth-merge-interpolate)), `--ConcatMSs` for time-split
data ([Several Measurement Sets](/killms/how-to/several-measurement-sets)).

## If something goes wrong

- **Smooth solutions, no better image**: a stiff filter can hide a wrong
  solution; compare chi-square with a larger `--CovQ` (rises if gains cannot
  follow data).
- **Bad first slots**: solver start-up; see [KAFCA](/killms/explanation/kafca).

## Related

- [Regularisation](/killms/explanation/regularisation)
- [`kMS.py` options](/killms/reference/kms-options)
