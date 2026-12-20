---
title: "CohJones"
---

*Explanation · [All explanations](/killms/explanation) · [killMS documentation](/killms)*

CohJones (*complex half-Jacobian optimisation for N-directional estimation*)
fits each interval from that interval's data alone
([Tasse 2014a](https://arxiv.org/abs/1410.8706);
[Smirnov and Tasse 2015](https://doi.org/10.1093/mnras/stv418)). Read
[Wirtinger calculus](/killms/explanation/wirtinger-calculus) first.

## Update rule

For station $`p`$: gains $`g_p`$, data $`d_p`$, model $`v_p = J_p g_p`$,
$`H_p = J_p^H J_p`$, residual $`r_p = d_p - J_p g_p`$. Levenberg-Marquardt:

```math
\delta g_p = \left( H_p + \lambda \, \mathrm{diag}(H_p) \right)^{-1} J_p^H \, r_p
```

Approximating $`H_p`$ by its diagonal
([Tasse 2014a](https://arxiv.org/abs/1410.8706)):

```math
g_p \leftarrow g_p + \frac{1}{1+\lambda} \, H_p^{-1} J_p^H \left( d_p - J_p g_p \right)
```

and with $`H_p^{-1} J_p^H J_p = I`$:

```math
g_p \leftarrow \frac{\lambda}{1+\lambda} \, g_p + \frac{1}{1+\lambda} \, H_p^{-1} J_p^H \, d_p
```

A step is a weighted mean of old gains and the station's least-squares fit;
`--LambdaLM 1` takes the plain average. `ClassSolverLM.doLMStep` uses the
residual form with a true inverse of $`H_p`$ and damping $`1/(1+\lambda)`$:
it shortens the Gauss-Newton step without turning it.

## Why damping is needed

One direction, constant model 1, no noise, true gains 1, all starting at
$`a`$: data are 1 and model $`a^2`$. For one station with $`M`$ baselines:

```math
H_p = M a^2, \qquad J_p^H d_p = M a, \qquad H_p^{-1} J_p^H d_p = \frac{1}{a}
```

Undamped stations jump to $`1/a`$ and back forever. With $`\lambda=1`$:

```math
a \leftarrow \frac{1}{2}\left( a + \frac{1}{a} \right)
```

from 1.2 gives 1.0167, 1.00014, 1.00000001. On the simulated observation (32
one-minute intervals):

| `--LambdaLM` | Phase error (deg rms) | Amplitude error (rms) |
|---|---|---|
| 1 (default) | 0.88 | 0.015 |
| 0 | 0.69 | 0.227 |

## One iteration

For one station, block and iteration, `doLMStep`:

1. reads gains with `GiveSubVecGainAnt`;
2. `CalcJacobianAntenna` multiplies kernels by other stations' conjugate gains
   to give $`J_p`$ and $`H_p`$;
3. `PrepareJHJ_LM` inverts $`H_p`$ with `ModLinAlg.invSVD`;
4. `J_x` gives model and residual `zr`; flagged visibilities zeroed;
5. `JH_z` gives $`J_p^H r_p`$; `JHJinv_x` applies the inverse;
6. divides by $`1+\lambda`$ and adds to gains.

Kernels are computed once per interval. `doNextTimeSolve_Parallel` runs
`--NIterLM` iterations per interval: one job per station and block, wait, copy
gains. The first interval of each chunk starts from gains 1 and runs at least
15 iterations; later intervals start from the previous gains but fit only
their own data.

## Weights and flags

By default all visibilities have equal weight and noise cancels. With
`--WeightInCol`, weights enter as $`R^{-1}`$: $`J_p^H R^{-1} J_p`$ and
$`J_p^H R^{-1} r_p`$. `--Weighting`/`--Robust` have no effect. A station with
under 20 % unflagged modelled visibilities is left unsolved: the step returns
gains unchanged and `HasSolved` records it (`fracFlagged` holds the kept
fraction).

## Option measurements

Simulated observation: 40 stations, 5 separated directions, 1 Jy noise per
part, 1-minute solutions. Noise floor predicted by $`H_p^{-1}`$: about 0.7°
median, 1.3° max.

| `--NIterLM` | Phase error (deg rms) | Amplitude error (rms) |
|---|---|---|
| 1 | 1.93 | 0.025 |
| 2 | 1.30 | 0.020 |
| 3 | 1.10 | 0.018 |
| 7 (default) | 0.88 | 0.015 |
| 15 | 0.81 | 0.014 |

| `--LambdaLM` | Phase error (deg rms) | Amplitude error (rms) |
|---|---|---|
| 0 | 0.69 | 0.227 |
| 0.5 | 0.75 | 0.013 |
| 1 (default) | 0.88 | 0.015 |
| 2 | 1.18 | 0.020 |

Errors settle near the noise floor; 15 gains little over 7. Keep
`--LambdaLM` between 0.5 and 1, never 0. These hold for well separated
directions; for near directions the simplified step is less exact.

## Papers vs code

| Papers | This code |
|---|---|
| one $`N_d \times N_d`$ block per station, $`O(N_s N_d^3)`$ | same, `L_JHJ` inverted by `invSVD` |
| simplified LM step if $`H_p`$ near diagonal | always, exact inverse of $`H_p`$ |
| kernels not recomputed | same, `KernelMat_AllChan` |
| noise covariance enters (eqs. 24–26) | only with `--WeightInCol` |
| few tens of iterations | ≥15 on each chunk's first interval, then `--NIterLM` (7) from previous solution |
| feed-forward updated stations | `--Sequential 0` lets jobs read new gains, and loses solutions: see [options](/killms/reference/kms-options) |
| one $`4 N_d`$ block per station | two identical $`2 N_d`$ blocks, one per Jones row |

## Related

- [KAFCA and Kalman filtering](/killms/explanation/kafca)
- [Regularisation and ill-conditioning](/killms/explanation/regularisation)
- [How a run is organised](/killms/explanation/how-a-run-is-organised)
