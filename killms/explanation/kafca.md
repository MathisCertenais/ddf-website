---
title: "KAFCA and Kalman filtering"
---

*Explanation · [All explanations](/killms/explanation) · [killMS documentation](/killms)*

KAFCA is an extended Kalman filter carrying the best estimate of the gains and
their uncertainty from one interval to the next. This page explains
`--CovP`, `--CovQ`, `--NIterKF`, `--LambdaKF`, and the differences from
[Tasse (2014b)](https://doi.org/10.1051/0004-6361/201423503). Read
[Wirtinger calculus](/killms/explanation/wirtinger-calculus) first.

## The equations

For state $`x_k`$ and measurement $`y_k`$:

```math
x_k = x_{k-1} + w_k, \qquad y_k = J x_k + v_k
```

$`w_k`$, $`v_k`$ are random with covariances $`Q`$, $`R`$: $`Q`$ is how much
the state may change between intervals, $`R`$ how noisy a measurement is. $`P`$
is the covariance of $`\hat x`$; $`k|k-1`$ is before interval $`k`$'s
measurement, $`k|k`$ after.

Predict:

```math
\hat x_{k|k-1} = \hat x_{k-1|k-1}, \qquad P_{k|k-1} = P_{k-1|k-1} + Q
```

Update:

```math
\begin{aligned}
S &= J P_{k|k-1} J^H + R \\
K &= P_{k|k-1} J^H S^{-1} \\
\hat x_{k|k} &= \hat x_{k|k-1} + K \left( y_k - J \hat x_{k|k-1} \right) \\
P_{k|k} &= \left( I - K J \right) P_{k|k-1}
\end{aligned}
```

These are equations 3–9 of
[Tasse (2014b)](https://doi.org/10.1051/0004-6361/201423503) with $`F=I`$. The
*Kalman gain* $`K`$ turns data misfit into a state correction.

## One filter per station

Holding other stations fixed makes the model linear in $`g_p`$:
$`v_p = J_p g_p`$. Each station and frequency block has its own filter with
$`P`$ and $`Q`$ of size $`N_d \times N_d`$ in `--PolMode Scalar` (2 and 4
unknowns per direction in `IDiag` and `IFull`). Because $`J_p`$ depends on
other stations' changing gains, killMS repeats the update `--NIterKF` times
per interval, recomputing $`J_p`$ each time.

## Woodbury identity

$`S`$ has one row per visibility (2,340 × 2,340 for one station of the small
observation). Woodbury reduces its inverse to an $`N_d \times N_d`$ matrix:

```math
S^{-1} = \left( R + J P J^H \right)^{-1}
= R^{-1} - R^{-1} J \left( P^{-1} + J^H R^{-1} J \right)^{-1} J^H R^{-1}
```

$`R`$ is diagonal; the middle matrix is $`A = P^{-1} + J_p^H R^{-1} J_p`$.
`ApplyK_vec` applies $`K = P J^H S^{-1}`$ to a vector right to left:

| Step | Formula | `ApplyK_vec` |
|---|---|---|
| 1 | $`b = J^H R^{-1} z`$ | `JH_z=self.JH_z(Rinv_zr)` |
| 2 | $`x_1 = A^{-1} b`$ | `x1 = self.JHJinv_x(JH_z)` |
| 3 | $`z' = R^{-1} (z - J x_1)`$ | `z1 = self.J_x(x1)`, `zr-=z1`, `zr*=self.Rinv_flat` |
| 4 | $`x_2 = J^H z'`$ | `x2=self.JH_z(zr)` |
| 5 | $`x_3 = P x_2`$ | `Prod=np.dot(PaPol,...)` |

`PrepareJHJ_EKF` prepares $`A^{-1}`$.

## One interval

`doNextTimeSolve_Parallel` runs `--NIterKF` iterations per interval and block,
one job per station. `doEKFStep` computes $`J_p`$ and
$`z = d_p - J_p g_p`$; applies $`K`$ with `ApplyK_vec`; and updates
$`g_p \leftarrow g_p + \lambda_{KF} \, K z`$ (`--LambdaKF`, default 0.5).

$`P`$ stays fixed during iterations and changes at the last one: it applies
$`P \leftarrow (I - K J) P`$ using only the diagonal of $`I-KJ`$
(`CalcMatrixEvolveCov`, computed on the first intervals of each chunk, then
every `--evPStep` intervals, reusing the last value between), and
`ClassModelEvolution.Evolve0` adds $`Q`$. $`P`$ stays diagonal: direction
correlations are forgotten.

## Repeated updates

With one direction and $`KJ = a`$, one update covers fraction $`a`$ of the
distance to the least-squares fit; with damping, $`n`$ updates cover

```math
1 - (1 - \lambda_{KF} \, a)^n
```

- **Unlimited repeats forget the prior**: repeats stop at $`J^H S^{-1} z =
  0`$, the weighted least-squares condition. A test with 5,000 repeats ended
  on the least-squares fit, far from the single-update Kalman estimate.
- **Few repeats limit the step**: for weak data, fraction $`\approx n
  \lambda_{KF} a`$. With defaults ($`n=6`$, $`\lambda_{KF}=0.5`$), a faint
  direction's data count about 3 times over.

$`P`$ shrinks once per interval. The *iterated* Kalman update of [Bell and
Cathey (1993)](https://doi.org/10.1109/9.250476) and
[Goffin et al. (2024)](https://arxiv.org/abs/2404.10665) stays anchored to the
prior:

```math
x_{i+1} = \hat x + K_i \left( y - h(x_i) - J_i (\hat x - x_i) \right)
```

killMS starts from the latest gains with no anchor term.

## The two covariances

Set in `InitCovariance` (`Wirtinger/ClassWirtingerSolver.py`):

- **Initial** $`P = \sigma_P^2 I`$, $`\sigma_P`$ from `--CovP`: default 0.1
  means starting gains may be wrong by about 10 % (they start at 1).
- **Process**:

  ```math
  Q_{dd} = \sigma_Q^2 \, \max_d \big| g_p^{(d)} \big|^2 \, \frac{S_d}{S_{\max}} \, \bar b_d^2
  ```

  $`\sigma_Q`$ from `--CovQ`, $`S_d`$ direction flux, $`S_{\max}`$ largest
  flux, $`\bar b_d`$ mean beam amplitude (1 without beam). $`Q`$ is diagonal;
  $`S_d/S_{\max}`$ stiffens faint directions. $`Q`$ is per interval, so a
  shorter `--dt` lets gains wander faster in time for the same `--CovQ`.

**Adaptation.** `CalcKapa_i` computes

```math
\kappa = \max\left(1, \sqrt{ \frac{ \left| \mathrm{tr}(z z^H) - \mathrm{tr}(R) \right| }{ \mathrm{tr}(J P J^H) } } \right)
```

(equations 29–30 of [Tasse (2014b)](https://doi.org/10.1051/0004-6361/201423503),
diagonal of $`P`$ only; square roots add over polarisation blocks). killMS
takes $`\kappa`$ at the first iteration, averages it with past chunk values
with weights falling by $`e^{-2}`$ (≈0.14) per interval, and multiplies the
initial $`Q`$ by the result. The floor of 1 means $`Q`$ never drops below its
initial value. Entry 2 of `Stats` stores the last $`\kappa`$. On the simulated
observation with `--CovQ 0.1`, the last interval's $`Q`$ diagonal for one
station is 0.0100, 0.0077, 0.0074, 0.0056, 0.0058 in proportion to direction
fluxes; it was 12.8× larger on the first interval.

## Noise covariance

`GiveData` computes diagonal $`R = \sigma^2 / W^2`$; `--Resolution` adds a
baseline-length factor. $`\sigma`$ is estimated per interval in
`ClassSliceServer._loadNextVis` from XY/YX (or XX/YY if cross hands are zero),
is the noise on one real part, and goes to the last `Stats` entry; a visibility
with $`R`$ over 1,000× the station minimum is flagged. This suits `Scalar`,
where the XX+YY mean has complex variance $`\sigma^2`$; a single correlation
has $`2\sigma^2`$, so with `IDiag`/`IFull` $`R`$ is half the true variance and
the mean $`\kappa`$ is 3.6 instead of 1.00. The solver needs no noise setting:
it found 0.9996 Jy on average for true 1 Jy per part.

## Option measurements

Simulated observation, 1-minute solutions, 5 separated directions, gains
changing on 40–120-minute scales:

| `--CovQ` | Phase error (deg rms) | Amplitude error (rms) |
|---|---|---|
| 0.01 | 1.54 | 0.025 |
| 0.03 | 1.41 | 0.024 |
| 0.1 (default) | 1.40 | 0.024 |
| 0.3 | 1.40 | 0.024 |
| 1 | 1.40 | 0.024 |

| `--NIterKF` | Phase error (deg rms) | Amplitude error (rms) |
|---|---|---|
| 1 | 6.80 | 0.073 |
| 2 | 3.64 | 0.049 |
| 3 | 2.50 | 0.038 |
| 6 (default) | 1.40 | 0.024 |
| 10 | 1.00 | 0.017 |

| `--LambdaKF` | Phase error (deg rms) | Amplitude error (rms) |
|---|---|---|
| 0.25 | 2.68 | 0.039 |
| 0.5 (default) | 1.40 | 0.024 |
| 1 | 0.93 | 0.122 |

`--CovQ` hardly matters above 0.03 with strong, slow data; it matters for
faint directions or fast gains. More updates reduce error at proportional
cost; no extra first-interval iterations. `--LambdaKF 1` gives good phases
and poor amplitudes (the oscillation of [CohJones](/killms/explanation/cohjones)).

## Paper vs code

| Paper | This code |
|---|---|
| unscented filter with sigma points | extended Kalman filter using the Wirtinger Jacobian |
| physical state | effective gains per station and direction |
| one filter for array | one per station, others fixed |
| transformable data domain | visibilities |
| one recursion per time step | `--NIterKF` relinearised damped updates per interval |
| full covariance update | diagonal of $`I-KJ`$, every `--evPStep`, diagonal $`P`$ |
| regularisation via augmented measurements | none: `DoReg` false |
| Woodbury for Kalman gain | same, `ApplyK_vec` |
| $`\kappa`$-scaled process covariance | same idea, square root, floor 1, fixed decay |
| physical evolution $`f`$ | identity or nearest `--EvolutionSolFile` guess |

## Related

- [CohJones](/killms/explanation/cohjones)
- [Regularisation and ill-conditioning](/killms/explanation/regularisation)
- [`kMS.py` options](/killms/reference/kms-options)
