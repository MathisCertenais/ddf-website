---
title: "Explanation pages of killMS"
---

*Index · [killMS documentation](/killms)*

These pages explain how and why killMS works: the calibration problem, the
mathematics of the solvers, and the organisation of a run. They connect
equations to the functions that compute them and note where the code differs
from the papers. Measurements come from a small 40-station simulated
observation with known true gains.

## The mathematics

Read in this order; each rests on the previous one.

- [The direction-dependent calibration problem](/killms/explanation/calibration-problem): the
  equation killMS solves and its unknowns.
- [Wirtinger calculus and the Jacobian](/killms/explanation/wirtinger-calculus): why the
  equation separates into one small problem per station.
- [CohJones](/killms/explanation/cohjones): the solver that fits each time interval alone.
- [KAFCA and Kalman filtering](/killms/explanation/kafca): the solver that tracks the gains in
  time.
- [Regularisation and ill-conditioning](/killms/explanation/regularisation): when the problem
  is hard, and what each remedy costs.

## The machinery

- [How killMS predicts the model](/killms/explanation/predicting-the-model): from catalogue,
  image or column to the kernels the solvers use.
- [How a run is organised](/killms/explanation/how-a-run-is-organised): chunks, intervals,
  chains, jobs and processes.

## Where to start

New to the equations? Read the shared background on
[calibration](/foundations/calibration),
then [The direction-dependent calibration problem](/killms/explanation/calibration-problem).
If you know the measurement equation, start with
[Wirtinger calculus and the Jacobian](/killms/explanation/wirtinger-calculus). To change the
code, read [How a run is organised](/killms/explanation/how-a-run-is-organised) beside the
[source tour](/killms/how-to/develop/source-tour).
