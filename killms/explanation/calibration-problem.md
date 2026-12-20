---
title: "The direction-dependent calibration problem"
---

*Explanation · [All explanations](/killms/explanation) · [killMS documentation](/killms)*

killMS solves one equation; every option changes something in it. Background
is in the shared
[measurement equation](/foundations/measurement-equation)
and [calibration](/foundations/calibration)
pages.

## What a pair of stations measures

For stations $`p`$ and $`q`$ at one time and channel:

```math
V_{pq} = \sum_{d=1}^{N_d} g_p^{(d)} \, K_{pq}^{(d)} \, \overline{g_q^{(d)}} + n_{pq}
```

$`V_{pq}`$ is the visibility; $`d`$ indexes $`N_d`$ directions;
$`K_{pq}^{(d)}`$ is the *kernel* — what the baseline records from direction
$`d`$ with perfect gains ([Predicting the model](/killms/explanation/predicting-the-model));
$`g_p^{(d)}`$ is station $`p`$'s gain towards $`d`$; the bar is the conjugate
(a correlator multiplies one signal by the conjugate of the other);
$`n_{pq}`$ is noise. This is the scalar direction-dependent measurement
equation ([Tasse 2014a](https://arxiv.org/abs/1410.8706),
[Smirnov and Tasse 2015](https://doi.org/10.1093/mnras/stv418)).

## What is unknown

Kernels are known; gains are unknown. Three choices make the problem finite:

**Directions.** Sources are grouped into regions sharing one gain. In a
catalogue `Cluster` names each source's direction; from an image a direction
is a group of facets. A gain averages its region, so a source far from its
centre is corrected less well.

**Solution intervals.** Gains are constant over a block of time and frequency:
`--dt` sets the time block in minutes, `--NChanSols` divides the band. One
value of all gains for one block is a *solution*.

**Polarisation.** Two receptors X and Y make each gain a 2×2 Jones matrix:

```math
\mathbf{V}_{pq} = \sum_{d} \mathbf{J}_p^{(d)} \, \mathbf{M}_{pq}^{(d)} \, \big(\mathbf{J}_q^{(d)}\big)^H + \mathbf{N}_{pq}
```

| `--PolMode` | Jones matrix | Numbers per station and direction | Data used |
|---|---|---|---|
| `Scalar` | one diagonal gain | 1 | mean of parallel correlations, (XX + YY)/2 |
| `IDiag` | two independent diagonal gains | 2 | XX and YY |
| `IFull` | all four entries | 4 | all four correlations |

Only the diagonal of $`\mathbf{M}_{pq}^{(d)}`$ is filled; each Jones row is a
separate scalar-like problem.

## How many unknowns

Simulated observation: 40 stations, 780 baselines, 8 channels, 8 s steps,
5 directions, 1-minute solutions (≈7.5 steps).

| Quantity | Counting | Value |
|---|---|---|
| Complex unknowns per interval | 40 stations × 5 directions | 200 |
| Complex visibilities per interval | 780 × 7.5 × 8 | 46,800 |
| Visibilities per unknown | 46,800 / 200 | 234 |
| Solution intervals | 32 min / 1 min | 32 |

Short intervals, many directions or faint directions shrink the margin; see
[Regularisation and ill-conditioning](/killms/explanation/regularisation).

## Non-linear with a linear core

The model multiplies two gains, so it is non-linear and must iterate. With all
stations except $`p`$ fixed,

```math
V_{pq} = \sum_{d=1}^{N_d} g_p^{(d)} \, \Big( K_{pq}^{(d)} \, \overline{g_q^{(d)}} \Big) + n_{pq}
```

the bracket is known and the model is linear in station $`p`$'s $`N_d`$
gains. Each station is one small linear least-squares problem; all stations of
an iteration use the previous gains. This is the *complex half-Jacobian*
structure of [Wirtinger calculus](/killms/explanation/wirtinger-calculus).

## What the data cannot determine

- **A common phase per direction** is free: multiplying all gains of a
  direction by $`e^{i\phi}`$ changes no visibility. Rotate solutions before
  comparing; `PlotSols.py` sets the first station's phase to zero.
- **The amplitude scale comes from the model**: a model brighter by $`f`$
  fits with gains smaller by $`\sqrt f`$. Missing sources can be absorbed by
  nearby directions (*source suppression*, in
  [Regularisation](/killms/explanation/regularisation)).

## What solving means

One interval minimises

```math
\chi^2 = \sum_{p<q} \sum_{t,\nu} \left| V_{pq}(t,\nu) - \sum_{d} g_p^{(d)} K_{pq}^{(d)}(t,\nu) \overline{g_q^{(d)}} \right|^2
```

CohJones fits each interval alone ([CohJones](/killms/explanation/cohjones)); KAFCA tracks
gains and covariance in time ([KAFCA](/killms/explanation/kafca)). `--SolverType` selects; both
share the linear core.

## Where the equation lives in the code

| Part | Code |
|---|---|
| station data $`V_{pq}`$ | `ClassJacobianAntenna.GiveData` |
| kernels $`K_{pq}^{(d)}`$ | `ClassJacobianAntenna.CalcKernelMatrix` |
| bracket $`K_{pq}^{(d)} \overline{g_q^{(d)}}`$ | `ClassJacobianAntenna.CalcJacobianAntenna` |
| model at current gains | `ClassJacobianAntenna.J_x` |
| one station step | `ClassSolverLM.doLMStep`, `ClassSolverEKF.doEKFStep` |
| interval/iteration/station loop | `ClassWirtingerSolverLoops.doNextTimeSolve_Parallel` |
| 2×2 output conversion | `ClassWirtingerSolver.GiveSols` |

## Related

- [Wirtinger calculus and the Jacobian](/killms/explanation/wirtinger-calculus)
- [How a run is organised](/killms/explanation/how-a-run-is-organised)
- [`kMS.py` options](/killms/reference/kms-options)
