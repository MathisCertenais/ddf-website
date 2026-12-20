---
title: "Follow a run through the source"
---

*Developer guide · [All guides](/killms/how-to) · [Developer guides](/killms/how-to/develop) · [killMS documentation](/killms)*

Follow killMS in the order a calibration run uses it; part of the code is never
reached, so top-down reading misleads. Set `KILLMS_SRC`:

```sh
source .venv/bin/activate
KILLMS_SRC=$(python3 -c "import killMS, os; print(os.path.dirname(killMS.__file__))")
```

## 1. Entry point and options

`kMS.py` calls `kms_main` (`__main__.py`), which calls `driver()` in `kMS.py`.

```sh
grep -n "^def driver\|^def main\|^def read_options" "$KILLMS_SRC/kMS.py"
```

`driver()` reads an optional parset (first argument), then options. With a
`.txt` list and `--ConcatMSs False` it starts one `kMS.py` per set and merges
solutions; with `--ConcatMSs True --ConcatSplitGap > 0` it splits blocks and
runs one process per block; else it calls `main()`. `GD` holds the result of
`DefaultParset.cfg` plus `read_options()` (`GD["Solvers"]["PolMode"]`).

## 2. Sky model and data

```sh
grep -n "PredictMode=" "$KILLMS_SRC/kMS.py"
```

Four branches, three values: catalogue, column, image (FITS becomes
catalogue). `SM` is the model (`ClassSM` or `Predict/ClassImageSM2.py`); `VS`
is `ClassChunkServer` or `ClassMSConcat`; `computeSolutionTimeDomains` cuts
time into chunks and intervals before reading data.

```sh
grep -n "def computeSolutionTimeDomains\|def _workerLoadNextVisChunk\|def CalcWeigths" \
    "$KILLMS_SRC/Data/ClassChunkServer.py"
```

## 3. Solver objects

`kMS.py` imports `ClassWirtingerSolverMultiChain` as `ClassWirtingerSolver`.
`ClassWirtingerSolverLoops` derives from `ClassWirtingerSolver`;
`ClassWirtingerSolverMultiChain` holds one `ClassWirtingerSolverLoops` per
chain.

| Class | File | Holds |
|---|---|---|
| `ClassWirtingerSolverMultiChain` | `Wirtinger/ClassWirtingerSolverMultiChain.py` | chains; `InitGrids`, `createSolvers` |
| `ClassWirtingerSolverLoops` | `Wirtinger/ClassWirtingerSolverLoops.py` | loops, jobs, `--AsyncPredict` |
| `ClassWirtingerSolver` | `Wirtinger/ClassWirtingerSolver.py` | solution arrays, covariances, file content |

```sh
grep -n "def InitGrids\|def createSolvers\|def startAPP\|def doNextTimeSolve_Parallel" \
    "$KILLMS_SRC/Wirtinger/ClassWirtingerSolverMultiChain.py"
```

## 4. Chunks and intervals

```sh
grep -n "while True\|LoadNextVisChunk\|doNextTimeSolve_Parallel\|GiveDicoSols\|np.savez" \
    "$KILLMS_SRC/kMS.py"
grep -n "while True\|for LMIter in range\|for iChanSol in\|for iAnt in\|runJob\|awaitJobResults\|AppendGToSolArray" \
    "$KILLMS_SRC/Wirtinger/ClassWirtingerSolverLoops.py"
```

The `while True` loop in `main()` loads a chunk, solves it, writes results.
The multi-chain class splits intervals among chains (at most one per
`2*ChainsOverlap+1`) and launches `_worker_runChain`; each chain opens its pool.

```text
while intervals remain in chain:
    setNextData                 attach interval data
    for each station:           job _worker_initJM (kernels)
    for each iteration:
        for each frequency block:
            for each station:   job _worker_solver (one step)
            optional workerSmooth (--SmoothEnable)
        wait, copy gains
    free predict round          with FreePredict/FreeFullSub/ClipTh
    AppendGToSolArray
```

## 5. A station step

```sh
grep -n "def _worker_solver\|SolverClass=\|doLMStep\|doEKFStep" \
    "$KILLMS_SRC/Wirtinger/ClassWirtingerSolverLoops.py"
```

`_worker_solver` builds `ClassSolverLM` or `ClassSolverEKF` and calls one step.
The object dies with the job; persistent data live in shared memory:
`GiveData` builds station visibilities (`DicoData.A_<i>...`),
`CalcKernelMatrix` finds/computes kernels (`KernelMat.A_<i>...`),
`SelectChannelKernelMat` selects block channels. Derivations:
[CohJones](/killms/explanation/cohjones), [KAFCA](/killms/explanation/kafca).

## 6. Prediction and end of chunk

```sh
grep -n "def predictKernelPolCluster\|predict.dis\|GridMachine.get" \
    "$KILLMS_SRC/Predict/PredictGaussPoints_NumExpr5.py"
```

`CalcKernelMatrix` calls `predictKernelPolCluster` per direction. `ClassPredict`
works in the calling process; `ClassPredictParallel` (same file) splits rows
for the image model and `--AsyncPredict`.

After the solver: free-predict columns and `--FreeFullSub 1` output, solution
file, weights (`--LuckyWeights`/`--ClipTh`), source subtraction (still fails
with `NameError: name 'dict_to_shm' is not defined`), gain application, output
column. `Solver.GiveDicoSols` builds the solution file
([Solution files](/killms/reference/solution-files)).

```sh
grep -n "GiveDicoSols\|FreePredictGainColName\|LuckyWeights\|ApplyToDir" "$KILLMS_SRC/kMS.py"
```

## 7. Stop inside a job

Workers have no terminal. Set `SERIAL=True` and comment `SERIAL=False` in
`Wirtinger/ClassWirtingerSolverLoops.py` and
`Wirtinger/ClassWirtingerSolverMultiChain.py` in a private copy (last
assignment wins). Runs become slow; `breakpoint()` in `doLMStep` then stops in
your terminal. `--DebugPdb 1` (default) opens the debugger after an exception
in main when stderr is a terminal.

`ClassTimeIt` is the stopwatch; most functions call `T.disable()`. Remove that
line in the function you study. `--DebugProfile 1` logs timings through
`killMS/Other/Profiler.py`.

## Related

- [How a run is organised](/killms/explanation/how-a-run-is-organised)
- [Source layout](/killms/reference/source-layout)
- [Predicting the model](/killms/explanation/predicting-the-model)
