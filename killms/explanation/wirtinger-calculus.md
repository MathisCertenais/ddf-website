---
title: "Wirtinger calculus and the Jacobian"
---

*Explanation · [All explanations](/killms/explanation) · [killMS documentation](/killms)*

Wirtinger calculus makes the calibration Jacobian fall apart into one tiny
block per station: on the small simulated observation the matrix inversion is
more than 400 times faster than with a real/imaginary formulation. This page
assumes [the calibration equation](/killms/explanation/calibration-problem).

## Least squares and the Jacobian

Gauss-Newton computes residual $`r = y - h(x_k)`$, linearises with Jacobian
$`J_{ij} = \partial h_i / \partial x_j`$, and solves

```math
\delta x = \left( J^T J \right)^{-1} J^T r , \qquad x_{k+1} = x_k + \delta x
```

Cost lies in forming and inverting $`J^T J`$ (cubic in size);
Levenberg-Marquardt adds damping ([CohJones](/killms/explanation/cohjones)).

## Why a conjugate is a problem

$`f(z) = \bar z`$ would have derivative $`1`$ along the real axis and $`-1`$
along the imaginary axis, so $`\overline{g_q}`$ has no ordinary complex
derivative. Splitting into real and imaginary unknowns works but gives a dense
matrix for all stations.

## Wirtinger derivatives

Keep $`z = x + iy`$ and $`\bar z`$ independent:

```math
\frac{\partial}{\partial z} = \frac{1}{2}\left( \frac{\partial}{\partial x} - i \frac{\partial}{\partial y} \right),
\qquad
\frac{\partial}{\partial \bar z} = \frac{1}{2}\left( \frac{\partial}{\partial x} + i \frac{\partial}{\partial y} \right)
```

```math
\frac{\partial z}{\partial z} = 1, \quad
\frac{\partial \bar z}{\partial z} = 0, \quad
\frac{\partial z}{\partial \bar z} = 0, \quad
\frac{\partial \bar z}{\partial \bar z} = 1
```

A term holding $`\bar z`$ is constant for $`\partial / \partial z`$ and vice
versa. [Kreutz-Delgado (2009)](https://arxiv.org/abs/0906.4835) and
[Smirnov and Tasse (2015)](https://doi.org/10.1093/mnras/stv418) show that
Gauss-Newton and Levenberg-Marquardt carry over and equal the real/imaginary
equations when exact.

## The calibration Jacobian

```math
\frac{\partial v_{pq}}{\partial g_p^{(d)}} = K_{pq}^{(d)} \, \overline{g_q^{(d)}}, \qquad
\frac{\partial v_{pq}}{\partial \overline{g_q^{(d)}}} = g_p^{(d)} \, K_{pq}^{(d)}, \qquad
\frac{\partial v_{pq}}{\partial g_q^{(d)}} = 0, \qquad
\frac{\partial v_{pq}}{\partial \overline{g_p^{(d)}}} = 0
```

Two derivatives vanish; neither survivor contains its variable: the model is
linear in $`g_p`$ with the rest fixed. The Jacobian has halves

```math
J = \begin{bmatrix} J_g & J_{\bar g} \end{bmatrix}
```

Listing each baseline in both orders ($`v_{qp} = \overline{v_{pq}}`$) gives
each station its own rows; the row of baseline $`pq`$ in $`J_g`$ is non-zero
only in station $`p`$'s $`N_d`$ columns.

## Structure of the matrix to invert

```math
J^H J = \begin{bmatrix} A & B \\ B^H & \bar A \end{bmatrix},
\qquad A = J_g^H J_g
```

Columns of different stations do not overlap, so $`A`$ is block-diagonal:

```math
H_p = J_p^H J_p,
\qquad
\big[ J_p \big]_{(q,t,\nu),\,d} = K_{pq}^{(d)}(t,\nu) \, \overline{g_q^{(d)}}
```

$`B`$ couples gains with conjugates across stations. An entry of $`A`$ sums
over all baselines of a station; an entry of $`B`$ comes from one baseline.
[Smirnov and Tasse (2015)](https://doi.org/10.1093/mnras/stv418) assume
$`B \approx 0`$ by analogy with the direction-independent case, and
[Tasse (2014a)](https://arxiv.org/abs/1410.8706) states the cross terms are
smaller. CohJones sets $`B=0`$; the lower half is then the conjugate of the
upper and only the left half of $`J`$ is needed — *complex half-Jacobian
optimisation for N-directional estimation*.

The figure shows $`J^H J`$ for one 1-minute interval of the simulated
observation: 40 stations, 5 directions, 400 real unknowns.

![Two square grey maps of a 400 by 400 matrix on one logarithmic grey scale. On the left, with real and imaginary parts as unknowns, almost every entry is grey with a darker main diagonal. On the right, with gains and conjugates as unknowns, the top-left and bottom-right quadrants are white except for a thin diagonal of small blocks, and only the two other quadrants are grey.](/images/killms/images/wirtinger-jhj-structure.png)

| Measured on this matrix | Value |
|---|---|
| Non-zero entries, real/imaginary unknowns | 99.75 % |
| Non-zero entries, gain/conjugate unknowns | 50 % |
| Non-zero entries in $`A`$ alone | 2.5 % |
| $`B`$ size relative to $`A`$ (Frobenius norm) | 0.28 |
| Largest $`B`$ / largest $`A`$ | 0.054 |
| Invert full 400 × 400 matrix once | 119 ms |
| Invert all 40 blocks of 5 × 5 | 0.26 ms |

Cost falls from $`O((N_s N_d)^3)`$ to $`O(N_s N_d^3)`$; savings grow as
$`N_s^2`$.

## Three shortcuts

**One system per station.** With $`B=0`$:

```math
\delta g_p = H_p^{-1} \, J_p^H \, r_p
```

Each station is an independent job.

**Model computed once per interval.** $`\partial v_{pq}/\partial g_p^{(d)}`$
does not contain $`g_p^{(d)}`$, so $`v_p = J_p g_p`$. Kernels are computed
once per interval and every iteration only multiplies by gains
([Tasse 2014a](https://arxiv.org/abs/1410.8706)); see
[Predicting the model](/killms/explanation/predicting-the-model).

**Update from data.** Replacing $`r_p`$ by $`d_p - J_p g_p`$:

```math
g_p + \delta g_p = g_p + H_p^{-1} J_p^H \left( d_p - J_p g_p \right) = H_p^{-1} J_p^H \, d_p
```

since $`H_p^{-1} J_p^H J_p = I`$: the new gains are the least-squares fit of
the station given the others (StefCal with one direction).

## Polarisation

The model $`\mathbf{J}_p \mathbf{M}_{pq} \mathbf{J}_q^H`$ is linear in
$`\mathbf{J}_p`$: write it as $`\mathbf{J}_p \mathbf{Y}`$. Row $`i`$ depends
only on row $`i`$ of $`\mathbf{J}_p`$, so in `--PolMode IFull` each row has
its own system of two columns per direction. The code names the row count
`NJacobBlocks_X` and columns per direction `NJacobBlocks_Y`.

| `--PolMode` | `NJacobBlocks_X` | `NJacobBlocks_Y` | Block size per station |
|---|---|---|---|
| `Scalar` | 1 | 1 | $`N_d`$ |
| `IDiag` | 2 | 1 | $`N_d`$, twice |
| `IFull` | 2 | 2 | $`2 N_d`$, twice |

[Smirnov and Tasse (2015)](https://doi.org/10.1093/mnras/stv418) use one
$`4 N_d`$ block; killMS reorders the same unknowns by row. The model matrix is
diagonal, so only $`K_{XX}`$ and $`K_{YY}`$ are needed.

## Where each equation lives

Methods of `ClassJacobianAntenna` (`killMS/Wirtinger/ClassJacobianAntenna.py`):

| Quantity | Function | Remark |
|---|---|---|
| station baselines, both orders | `GiveData` | second-order rows conjugated, cross hands swapped |
| $`K_{pq}^{(d)}`$ all channels | `CalcKernelMatrix` | shared `KernelMat_AllChan` |
| channels of one block | `SelectChannelKernelMat` | flags zero-model visibilities |
| $`J_p`$ | `CalcJacobianAntenna` | `J0[:]=(g0_conj*K_XX).reshape((K_XX.size,))` in `Scalar` |
| $`H_p`$ | `CalcJacobianAntenna` | list `L_JHJ` |
| $`J_p x`$ | `J_x` | model at gains $`x`$ |
| $`J_p^H z`$ | `JH_z` | |
| $`H_p^{-1} x`$ | `JHJinv_x` | inverse from `invSVD` |

The measured $`B/A`$ ratio of 0.28 supports $`B\approx 0`$ here; entries of
$`A`$ sum a station's baselines while $`B`$ entries come from one baseline, so
more stations lower the ratio.

## Related

- [CohJones](/killms/explanation/cohjones)
- [KAFCA and Kalman filtering](/killms/explanation/kafca)
- [Regularisation and ill-conditioning](/killms/explanation/regularisation)
- [The direction-dependent calibration problem](/killms/explanation/calibration-problem)
