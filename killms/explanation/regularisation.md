---
title: "Regularisation and ill-conditioning"
---

*Explanation · [All explanations](/killms/explanation) · [killMS documentation](/killms)*

A calibration can finish with gains fitting noise instead of sky. This page
explains *ill-conditioning* and the remedies (*regularisation*), each with a
cost. Settings are in [Regularise](/killms/how-to/regularise).

## What ill-conditioning is

For one station, $`g_p = H_p^{-1} J_p^H d_p`$, $`H_p = J_p^H J_p`$. With noise
$`n`$:

```math
\delta g_p = H_p^{-1} J_p^H \, n
```

With independent noise $`\sigma`$ per real/imaginary part:

```math
\mathrm{var}\big( \mathrm{Re}\, g_p^{(d)} \big) = \sigma^2 \big[ H_p^{-1} \big]_{dd}
```

The *condition number* (largest/smallest singular value) of $`H_p`$ is near 1
when all directions are well determined and large when some gain combination
barely changes the model. $`[H_p]_{cd}`$ is an inner product of direction
kernels weighted by other stations' gains: diagonal entries grow with flux²,
off-diagonals with how similar two directions look.

## When it arises

**Directions too close.** From $`H_p`$ of one station of the simulated
observation (1-minute interval, two equal point sources or flux ratio 10,
resolution 3.2 arcmin):

| Separation (arcmin) | Condition number, equal | Condition number, ratio 10 |
|---|---|---|
| 0.25 | 290 | 7,451 |
| 0.5 | 72 | 1,893 |
| 1 | 18 | 504 |
| 2 | 4.2 | 162 |
| 5 | 1.5 | 104 |
| 20 | 1.1 | 100 |

Beyond a few resolution elements only flux ratio remains (100 = $`10^2`$).

**Directions too faint.** Small $`H_p`$ entries make the faint gain poorly
determined while the bright one stays intact. Predicted gain errors (2.5–4.5
Jy directions, 1 Jy noise):

| Solution interval | Median predicted error | Largest predicted error | Median condition number |
|---|---|---|---|
| 8 s | 0.035 | 0.064 | 10.7 |
| 30 s | 0.017 | 0.032 | 10.7 |
| 1 minute | 0.012 | 0.023 | 10.6 |
| 4 minutes | 0.0063 | 0.012 | 10.3 |
| 16 minutes | 0.0030 | 0.0055 | 9.5 |

Error falls as the square root of data; condition number stays near 10.

**Too many unknowns / few baselines.** Many directions, faint sky or short
intervals reduce data per unknown. `--UVMinMax` and flags weaken stations with
fewer rows; under 20 % usable visibilities leave a station unsolved.

## Effect on an image

Flexible gains fit noise or unmodelled sky; correction then removes real
signal. [Tasse (2014b)](https://doi.org/10.1051/0004-6361/201423503) describes
*source suppression*: missing sources, even thermal noise, absorbed by gains;
over-fitting lowers residual noise artificially and raises apparent dynamic
range. A beautiful image does not prove a good calibration; see
[Tell a good calibration from a bad one](/killms/how-to/judge-a-calibration).

## Remedies and costs

| Remedy | How | Effect | Cost |
|---|---|---|---|
| Longer intervals | `--dt`, `--NChanSols` | more terms per entry | gains may change inside interval |
| Fewer directions | coarser clustering | smaller matrix, more flux | weaker edge correction |
| Drop faint directions | `--ThSolve` (image model) | smaller matrix | those directions keep gain 1 |
| A prior | KAFCA, `--CovP`, `--CovQ` | adds $`P^{-1}`$ | slow for fast changes if $`Q`$ small |
| A physical law | `--SmoothEnable`, `SmoothSols.py` | projects gains on model | wrong where law fails |
| Tikhonov term | `--LambdaTk` | would add diagonal term | fails with `KeyError: 'Linv'` |
| Baseline selection | `--UVMinMax` | drops unfittable baselines | fewer data |

**Kalman prior.** KAFCA inverts $`A = P^{-1} + J_p^H R^{-1} J_p`$; weak data
leave gains near their previous value. Repeating updates weakens that prior
([KAFCA](/killms/explanation/kafca)); $`Q`$ is also scaled by direction flux.

**Damping and inverter floor.** `--LambdaLM`/`--LambdaKF` shorten steps against
oscillation ([CohJones](/killms/explanation/cohjones)), not noise. `ModLinAlg.invSVD` raises
singular values below $`10^{-10}`$ of the largest: arithmetic protection, far
too low to regularise condition number $`10^6`$.

**A physical law.** Ionospheric phase follows a law with frequency described
by TEC plus a constant.

- **During the solve.** `--SmoothEnable 1` fits `--SmoothInterpMode` steps to
  each station and direction across frequency and the last 10 intervals after
  each iteration (`Inner`). In this version `Outer` writes gains not copied
  back (no effect), and the default mode fails in jobs with
  `ValueError: Unknown Filter ...` (`Amp:MedianFilter_5_0_7` and
  `Amp:Clip_0.5_1.5` unsupported); use explicit steps such as
  `Amp:Unit,Phase:TEC+CPhase`. On the simulated observation that raised phase
  error to 21°. `--AlsoSmoothATeam 0` leaves `ATeam` directions unfitted
  (parset only).
- **After the solve.** `SmoothSols.py` fits a solution file, usually after
  merging bands; see
  [Merge, smooth and interpolate](/killms/how-to/smooth-merge-interpolate).

Both need several frequency blocks.

**Tikhonov term.** `PrepareJHJ_LM` would replace $`H_p`$ by

```math
H_p' = H_p + \frac{\lambda_{Tk} \, \overline{H}}{1 + \lambda} \, L^{-1}
```

with $`\overline H`$ mean diagonal, $`\lambda`$ from `--LambdaLM`,
$`L^{-1}`$ diagonal (1 without beam). The path fails: `InitReg` stores
`<chain>_DicoTikhonov`, `GiveData` attaches `DicoTikhonov`; workers stop with
`KeyError: 'Linv'` and the process hangs. Keep `--LambdaTk` at 0.

## Short intervals

Errors against injected gains:

| `--dt` (min) | CohJones phase (deg) | KAFCA phase (deg) | CohJones amp. | KAFCA amp. |
|---|---|---|---|---|
| 0.25 | 1.26 | 1.32 | 0.022 | 0.023 |
| 0.5 | 0.96 | 1.21 | 0.017 | 0.021 |
| 1 | 0.88 | 1.40 | 0.015 | 0.024 |
| 2 | 0.99 | 1.80 | 0.017 | 0.030 |
| 4 | 1.04 | 2.13 | 0.017 | 0.036 |
| 8 | 1.04 | 1.98 | 0.016 | 0.032 |

CohJones is limited by noise below 1 minute and by moving gains above it;
KAFCA with 6 updates has fewer total updates at long intervals. Favourable
case (five separated directions, complete model, bright sources), not a
ranking for real data.

## Related

- [Regularise](/killms/how-to/regularise)
- [KAFCA and Kalman filtering](/killms/explanation/kafca)
- [CohJones](/killms/explanation/cohjones)
