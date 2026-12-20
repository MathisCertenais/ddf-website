---
title: "How a run is organised"
---

*Explanation · [All explanations](/killms/explanation) · [killMS documentation](/killms)*

How one run of `kMS.py` turns an observation into work spread over the cores
of one computer: `--TChunk`, `--NChains`, `--NCPU`, `--AsyncPredict`, the log,
and failure behaviour. Background on processes and shared memory is in
[Computing for astronomers](/foundations/computing-for-astronomers).

## Units of work

| Unit | Code name | What it is | Set by |
|---|---|---|---|
| chunk | `Chunk` | span of data loaded at once | `--TChunk`, hours |
| chain | `Chain` | consecutive intervals with its own solver | `--NChains` |
| interval | `Slice` | one solution in time | `--dt`, minutes |
| frequency block | `iChanSol` | one solution in frequency | `--NChanSols` |
| job | `worker_solver` etc. | one work item for a worker | station, block, iteration |

*Job* is a process-pool item, not a batch-scheduler job; *slice* is the code's
word for an interval.

## Path of a run

```mermaid
flowchart TD
    a["driver: options, parset, log file"] --> b["main: sky model and Measurement Set"]
    b --> c["computeSolutionTimeDomains: chunks and intervals"]
    c --> d["ClassWirtingerSolverMultiChain: solvers"]
    d --> e["LoadNextVisChunk: read chunk, prefetch next"]
    e --> f["one job per chain"]
    f --> g["per interval: kernels, iterations, free predict"]
    g --> h["solutions, weights, columns"]
    h --> e
    h --> i["end: unsolved report, remove shared memory"]
```

At start `main` warns (without stopping) if `/dev/shm` is small,
`vm.max_map_count` low, or memory locks limited; a too-small `/dev/shm` ends
with a bus error. `--LogFile auto` (default) also writes
`<MS or list without .txt>.<OutSolsName or kMS>.kMS.log`; `--LogFile None`
disables it, other text sets the name. `--DebugProfile 1` logs timings per
interval in chains and every minute in solver workers.

## Cutting time and frequency

`computeSolutionTimeDomains` cuts time into `--TChunk`-hour chunks (rounded to
the second), then each chunk into `--dt`-minute intervals; non-empty intervals
go to `DicoDataDesc`. Chunk edges are interval edges, so intervals restart
each chunk; pick `--TChunk` as a multiple of `--dt`. `Init` cuts the band into
`--NChanSols` equal blocks (0 = per channel). A `--dt` longer than the chunk
is cut with a message. On the small simulated observation `--dt 1` and default
`--TChunk 15` give one chunk of 32 intervals.

## Reading a chunk

`LoadNextVisChunk` reads ahead: chunk 0 is requested, the next is queued on
the I/O worker of `APP_Chunk`, and chunk 0 is awaited. Two chunks occupy memory
at once. `SemLoadChunk` semaphores order loads.

`_workerLoadNextVisChunk`:

1. reads data, flags, weights, times, stations, `UVW`;
2. in image mode flags rows with $`|w|`$ beyond `--wmax`;
3. lists stations left out by `--FlagAnts` and `--DistMaxToCore`;
4. flags non-finite visibilities;
5. creates free-predict arrays when needed (`--FreePredictColName`,
   `--FreePredictGainColName`, `--FreeFullSub`, `--ClipTh`);
6. stores `DataChunk_Chunk<i>`;
7. evaluates beams, reads and merges pre-applied solutions.

Step 7 explains long chunk loads with a beam on small data.

## Preparing an interval

`ClassSliceServer._loadNextVis` takes interval rows, applies `--UVMinMax`,
excluded stations and `--FillFactor`, drops autocorrelations, and estimates
noise from XY/YX (or XX/YY if cross hands are zero) divided by $`\sqrt 2`$.
A slot with over 90 % flags is skipped: gains stay, it gets a row,
`HasSolved` copies the previous slot (can read as solved), `Stats` stay 0.

## Chains

A chain solves consecutive intervals with its own gains and core share. One
chain on many cores with few stations leaves cores idle; several chains work
on different times. `doNextTimeSolve_Parallel` splits the chunk into
`min(--NChains, --NCPU)` chains, limited to one per `2*--ChainsOverlap+1`
intervals, sharing all cores otherwise. Each chain is widened by
`--ChainsOverlap` intervals per side and starts from gains 1; earlier chain
solutions win in overlaps. Shared state carries across chunks (last gains,
KAFCA covariances) but Python state does not: intervals restart fresh each
chunk, so CohJones runs at least 15 iterations on a chain's first interval,
KAFCA recomputes covariance evolution and forgets its $`\kappa`$ history.

## Jobs and prediction

`doNextTimeSolve_Parallel` launches:

- `_worker_initJM`: one per station, computes all kernels into shared memory;
- `_worker_solver`: one per station, frequency block and iteration, waits for
  kernels and does one step;
- `_workerSmooth`: with `--SmoothEnable` inner smoothing;
- `worker_FreePredict`: when `--FreePredictColName`,
  `--FreePredictGainColName`, `--FreeFullSub` or `--ClipTh` is set, after last
  iteration.

Stations are queued by decreasing mean $`|w|`$; an iteration ends when jobs
return and gains are copied, so stations in an iteration use previous gains.

```math
N_{\mathrm{jobs}} = N_{\mathrm{intervals}} \, N_s \, \big( 1 + N_{\mathrm{iter}} N_f \big)
```

On the simulated observation with `--dt 1 --NIterKF 6`: 32 × 40 × 7 = 2,240.

**`--AsyncPredict`** (image model): predicts the next interval for all
baselines during the current solve into shared rows antenna jobs read; used
when a chunk holds several intervals, otherwise each antenna job predicts its own
rows (every baseline twice). `auto` decides once at start: on if arrays
(chains × 2 intervals × directions × rows × channels × 2 pols, complex64) fit
in half of `/dev/shm` divided by MPI ranks on the node, logged; `1` forces on
with a warning if arrays exceed half of free shared memory; `0` off.

## Processes

killMS uses DDFacet's `AsyncProcessPool`; workers fork from the parent,
inheriting options and sky model, and reading large arrays from shared memory.

| Pool | Started by | Purpose |
|---|---|---|
| `APP_PrepareGrids` | `InitGrids` | model preparation; stopped before first chunk |
| `APP_Chunk` | `ClassChunkServer.startAPP` | chunk reading on I/O worker; pinned compute workers |
| `APP_MC` | multi-chain solver, per chunk | chain jobs and prediction jobs |
| `APP_Chain<i>` | each chain | station jobs of the chain |

With `--NCPU 4`, a sample showed about 18 processes (nested `APP_Chunk` and
`APP_MC` pools of 4 workers plus I/O workers, and a nested `APP_Chain0` pool
inside a chain worker). Chain pools restart each chunk, releasing unrecovered
memory. `--NCPU 0` uses all affinity cores; because pools rarely overlap, a run
uses about `--NCPU` cores.

## Shared memory

Job objects are short-lived; persistent state lives in shared dictionaries
under `/dev/shm/ddf.<pid>/` as memory-mapped arrays.

| Dictionary | Content | Lifetime |
|---|---|---|
| `DicoSemaphores` | load state | run |
| `DataChunk_Chunk<i>`, `DicoPreApplyJones_Chunk<i>` | chunk visibilities; beams, pre-applied solutions | chunk |
| `DicoPredictedVis_Chunk<i>` | free-predict arrays | chunk |
| `<chain>_DicoSolsArray`, `<chain>_DicoCurrentGains`, `<chain>_DicoCov` | solutions, gains, KAFCA covariances | run |
| `<chain>_DicoData_<i>` and `.A_<a>.ch_<c>.Slice_<i>` | interval data, per station | interval |
| `<chain>_KernelMat.A_<a>.Slice_<i>` | station kernels | interval |

Peak use on the simulated observation (`--TChunk 0.25`, two chunks) was 74 MB.
A killed run leaves its directory until removed with DDFacet's `CleanSHM.py`.
`/dev/shm` must hold two chunks, interval kernels and `--AsyncPredict` arrays
when on.

## End of a chunk

After the chains, `main` processes each chunk:

1. writes `--FreePredictColName` / `--FreePredictGainColName` columns and,
   with `--FreeFullSub 1`, residual data to `--OutCol`;
2. gathers solutions and rewrites the solution file;
3. with `--LuckyWeights` (default true) or `--ClipTh`, computes weights, writes
   `--WeightOutCol` and weight file (`--ClipTh` first zeroes outlying residuals);
4. if selected, subtracts `--kills` sources and applies `--ApplyToDir` gains;
5. writes `--OutCol` after subtraction/application.

Source subtraction still fails with `NameError: name 'dict_to_shm' is not
defined`; other steps run. With `--ConcatMSs`, solution file and parset are
linked into each sub-MS solution directory. `printUnSolvedRepport` lists
stations over 30 % unsolved; see [Output files](/killms/reference/output-files).

## When something fails

- **Bad data**: a station with too few usable visibilities is unsolved and the
  run continues; `Dataset(s) calibrated successfully` prints anyway.
- **A job raises**: worker logs `exception raised processing job`; main raises
  `RuntimeError: some distributed jobs have failed`.
- **Exception in main**: before pools start, traceback and exit 1; after pools
  start, traceback and idle process because workers stay alive, even with
  `--DebugPdb 0`. Use timeouts and search logs for `Traceback`.

## Where the time goes

One run (130 intervals, 2 blocks, 6 KAFCA iterations, 30-source catalogue)
took 200 s on four shared cores: 5,200 kernel jobs averaging 10 ms (54 s) and
about 61,500 station-step jobs averaging 7.5 ms (462 s across cores). Chunk
reads took 1 s each; the rest went to pools and dispatch. Image models shift
cost to prediction; `--NChanSols`, `--NIterKF` and interval count are the first
runtime levers.

## Related

- [Follow a run through the source](/killms/how-to/develop/source-tour)
- [How killMS predicts the model](/killms/explanation/predicting-the-model)
- [Output files](/killms/reference/output-files)
