---
title: "DDFacet and MPI"
---

*Explanation · [All explanations](/ddfacet/explanation) · [DDFacet](/ddfacet)*

This page explains how DDFacet makes one image with several programs running at the same time, possibly on
several computers. A single computer limits an imaging run in two ways: by memory, and by the disks that hold
the data. MPI lifts both limits, at a cost in communication, and with some restrictions that are not obvious.

*MPI*, the Message Passing Interface, is a standard for programs that run as several processes and exchange
messages. Each process is a *rank*, and `mpirun` starts them. [Computing for
astronomers](/foundations/computing-for-astronomers)
gives the background. MPI comes on top of the pool of [The process pool, shared memory and the
cache](/ddfacet/explanation/process-pool-and-shared-memory), and does not replace it.

## The idea

Gridding is a sum: the dirty image of two sets of visibilities is the sum of their grids, as long as the
weights are accounted for. So each rank can grid its own Measurement Sets on its own computer, and the ranks
then add their grids. A rank holds a copy of every grid and its share of the data. MPI divides the
visibilities, the reading of the disks and the gridding; it does not divide the image, so each node needs
memory for the whole set of grids.

The mode starts by itself: `DDFacet/Other/MPIManager.py` looks for `mpi4py` at import, and sets `useMPI` if
there are more than one rank. Setting the variable `DDF_FORCE_NOT_USE_MPI=1` turns it off. With one rank, the
log says `mpi4py properly initialised, but size=1, not using MPI mode`.

## How the data is shared out

In MPI mode, `--Data-MS` must name a text file that lists the Measurement Sets, one per line. Rank 0 reads the
file and broadcasts the list; then `splitMSList()`, in `DDFacet/Data/ClassMS.py`, decides who reads what.
Without host names, the list is dealt in two rounds: first between nodes, one Measurement Set at a time, so
that each node has a share spread across the band, and then between the ranks of a node. A run needs at least
as many Measurement Sets as ranks: with fewer, one rank stops with `You have at least one MPI Process with no MS
files`, and the others keep waiting at full use of a core until they are killed, so a run in this state never
ends by itself.

A line can also name the host: `host:path` assigns a set to a computer, and `host@rank:path` to a given rank
of that computer, which allows data on local disks. Each rank has its own cache directories, with `.rank_<n>`
in their names. Each rank writes its own log file, `<name>.rank<N>.log`, and each line starts with `[#<rank>@<node>]`,
so that `[#1@0]` is rank 1 on node 0.

## What is exchanged

The ranks stay in step by exchanging a small number of things, all in `ClassDeconvMachine.py`,
`ClassFacetMachine.py` and `ClassWeightMachine.py`.

| When | What | Operation |
|---|---|---|
| at start-up | the list of Measurement Sets | broadcast from rank 0 |
| at start-up | frequencies, largest $`(u,v)`$ and $`w`$ | gather, reduce |
| for weights | the weighting grid | sum across ranks |
| after gridding | each facet's grid | sum in place, with `mpiGridReduce()` |
| after gridding | the sums of weights and of Jones norms | sum across ranks |
| after the minor cycle | the model | broadcast from rank 0, with `bcast_chunk_dict()` |
| after the minor cycle | the state of the loop | broadcast from rank 0 |

The sum of the grids is the main cost: it moves each padded grid of the image across all ranks, once per major
cycle, and the grids of the PSF each time a PSF is made. A grid is 8 bytes per pixel per band, so each sum
moves as much data as the grids hold in memory.

## What stays on rank 0

All ranks grid and degrid, and rank 0 does the rest. In each major cycle only rank 0 updates the mask and runs
the minor cycle; it then broadcasts the model, and each rank degrids its own data. Only rank 0 writes images,
and the final `Restore()` runs there. SSD3 is the exception: the call of its minor cycle runs on all ranks,
which spread the islands between them. So the minor cycle sees no benefit from extra ranks: it is limited by
the cores of one node, and the memory of rank 0 sets the limit for deconvolution.

## The placement of processes

Each rank is a full DDFacet with its own pool of workers, and each pool takes the CPUs that the rank is
allowed to use. This is the main trap. By default `mpirun` binds each rank to one core, so the pool finds a
single CPU and runs with no workers; DDFacet prints a warning for this:

```text
NCPU requested is 2 but only 1 CPUs are available, maybe you can use --bind-to none in your mpirun call?
```

A run with this binding still works: each rank then does all its jobs in its own main process, one after the
other, and the test below took about 1 min 50 s in this way. The fix is a binding that gives each rank several
cores; with two ranks on one node, set `--Parallel-NCPU` to the cores per rank as well. `/dev/shm` holds the
data of all ranks of a node.

The default pinning of workers needs care too. Each rank decides on its own, starting from the first CPU it is
allowed, so with `--bind-to none` two ranks on one node both pin their workers to the same CPUs:

```text
[#1@0] AsyncProcessPool          | [APP] Worker processes fixed to CPUs [0, 1], (len = 2)
[#0@0] AsyncProcessPool          | [APP] Worker processes fixed to CPUs [0, 1], (len = 2)
```

This is harmless with one rank per node, and it wastes half of the cores with two. `--Parallel-Affinity=disable`
does not help in this version: the workers are pinned in the same way. What works is to let `mpirun` give each
rank its own cores, with `--map-by slot:pe=2 --bind-to core`; in a test, the same run then reported the CPUs
`[0, 1]` for one rank and `[2, 3]` for the other.

The run below splits the shared observation in two Measurement Sets, in time, and images them in two ways on
one computer: one process holding both, with four CPUs, and two ranks with two CPUs each.

| Run | Time | Peak of `/dev/shm` | Peak (Jy/beam) | Noise (mJy/beam) |
|---|---|---|---|---|
| one process, four CPUs | 35 s | 326 MiB | 2.996 | 1.00 |
| two ranks, two CPUs each, `--bind-to none` | 59 s | 611 MiB | 2.996 | 1.00 |

The two restored images agree to 2.4 × 10⁻⁷ Jy/beam per pixel, and both runs made the same number of
iterations, so the method gives the same result, as the sum of grids promises. On one computer it costs time
and memory for no gain: the second row holds all grids and kernels twice, in one `/dev/shm`, and its workers
shared two CPUs, as described above.

## What it costs

MPI buys capacity and spends time. The time saved by reading and gridding in parallel competes with the sum of
the grids, which grows with the image and the number of ranks; on one node, ranks add a cost for little gain,
since a single pool already uses all cores. Use MPI for data that does not fit on one node. The memory per
node stays the same as for a single run with the same image, since each node holds all the grids; only the
data is divided.

## What is proved

The runs above took place on one computer, with two ranks and two Measurement Sets made by splitting the
shared observation in time. A run over a network of several computers has not been measured here, and the
statements about it rest on the code; statements on large images come from the code too.

## Related

[The process pool, shared memory and the cache](/ddfacet/explanation/process-pool-and-shared-memory) · [Computing for
astronomers](/foundations/computing-for-astronomers)
