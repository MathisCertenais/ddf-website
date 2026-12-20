---
title: "The process pool, shared memory and the cache"
---

*Explanation · [All explanations](/ddfacet/explanation) · [DDFacet](/ddfacet)*

This page explains how DDFacet uses the processors and the memory of one computer. It answers the questions
that come up when a run is slow, fails with a *bus error*, or leaves memory behind: which processes exist, how
they share the data, what lands in `/dev/shm` and in the cache directory, and what can go wrong. A *job* on
this page is a work item of DDFacet's own pool, not a batch scheduler's job. Running across several computers
is the subject of [DDFacet and MPI](/ddfacet/explanation/mpi); to use the pool in your own code, see [Use the job pool and shared
memory](/ddfacet/how-to/develop/use-the-job-pool-and-shared-memory). A reader from astronomy will find the basic
notions in [Computing for
astronomers](/foundations/computing-for-astronomers):
a *process* is a running program with its own memory, and *shared memory* is a region that several processes
can read at once.

## Why processes

Python runs only one thread of Python code at a time in a process, under its *global interpreter lock*, so
DDFacet cannot use many cores with threads: it starts several processes, each with its own interpreter. The
drawback is that processes do not see each other's memory, and the data here is large: a chunk of
visibilities, the grids and the kernels are all needed by many workers, and copying them through a pipe would
be slow and would multiply the memory. DDFacet therefore keeps these arrays in shared memory and sends the
workers only a name.

Each facet is a natural unit of work, which is why parallelism in DDFacet is first of all a job per facet.
Tasse et al. (2018, section 5.1) report that on their test about 98 % of the computation was parallelised this
way, that the serial time was about 12 hours with 94 % of it in gridding, and that with 16 cores the speedup
reached a factor of 12.

## The process tree

When `DDF.py` runs with `--Parallel-NCPU=4`, the process tree looks like this (output of `ps`, shortened):

```text
  PID  PPID NLWP   RSS PSR COMMAND
 1646     7    8 631552  7  \_ python DDF.py tour.parset ...
 1710  1646    1 193932  5  |   \_ python DDF.py tour.parset ...
 1711  1710    2 238008  0  |       \_ python DDF.py tour.parset ...
 1712  1710    2 231372  1  |       \_ python DDF.py tour.parset ...
 1713  1710    2 228676  2  |       \_ python DDF.py tour.parset ...
 1714  1710    2 231876  3  |       \_ python DDF.py tour.parset ...
 1715  1710    3 211992  9  |       \_ python DDF.py tour.parset ...
```

`NLWP` is the number of threads. `RSS` is the memory in KiB, in which the pages of shared arrays are counted
once for each process that touched them, so these numbers do not add up. `PSR` is the CPU on which the
process last ran: the compute workers sit on CPUs 0 to 3, and the I/O worker is not pinned.

- The **main process** runs `ClassImagerDeconv.main()`. It decides what happens next, and it runs the minor cycle of most algorithms.
- A small intermediate process, nicknamed **Taras Bulba** in the code and called `TB` in the logs, starts the workers and watches them. It is forked by `APP.startWorkers()`, once the options, the facets and the machines exist, and before any data, grid or image is in memory.
- The **compute workers**, `comp00` to `comp03` here, take jobs from one queue; there is one per CPU.
- One **I/O worker**, `io00`, reads and writes data. It has a queue of its own, so a long read does not hold up the compute jobs, and the next chunk can be read while the previous one is gridded.

The pool is created in the constructor of `ClassImagerDeconv`. A beam model starts a second small pool from
inside the I/O worker, for the time of the computation, with the name `APP_Beam_MS0`.

Workers are *forked*: each starts as a copy of its parent at that moment, and Taras Bulba is itself a copy of
the main process taken when `APP.startWorkers()` runs. This shapes the whole design. A worker holds a copy of
every object that existed in the main process at that call, in the state it had then, which is how it knows
the options, the list of facets and the visibility server without being sent them. A change made in the parent
after that moment never reaches a worker, so all data that varies goes through arguments or shared memory.
Job handlers must be registered with `APP.registerJobHandlers()` before the workers start; a later call raises
an error.

The intermediate process exists because Python programs that run for days grow, through fragmentation and
small leaks. `ClassImagerDeconv.main()` therefore asks for all workers to be replaced, between two major
cycles, at most once every 600 seconds: forking them from the main process, which has grown by then, would
give them its large memory image, while forking from Taras Bulba, which has stayed as it was, resets their
memory. If a worker dies, for example from a bus error, Taras Bulba sees it within 5 seconds, prints
`worker 'comp02' killed by signal SIGBUS`, and asks everything to stop.

## Jobs

The main process starts a job with `APP.runJob()` and waits for a group of jobs with `APP.awaitJobResults()`.

```python
for iFacet in self.DicoImager.keys():
    self.APP.runJob("%sF%d" % (self._grid_job_id, iFacet), self._grid_worker,
                    args=(iFacet, DATA.readonly(), self._CF[iFacet].readonly(),
                          self._facet_grids.readonly(), self.ComputeMTilde))
...
results = self.APP.awaitJobResults(self._grid_job_id+"*", progress="Grid 1.1")
```

These lines are shortened from `ClassFacetMachine`. A job has a name, unique while it is pending, and a
handler, a bound method of a registered object. `runJob()` puts on a queue a small description of the job:
the identity of the handler and the arguments. The first free worker takes it, so a large facet does not hold
up small ones and the load balances itself. Results return through a queue, along with the time spent, which
gives the timing lines of the log:

```text
AsyncProcessPool          | Grid 1.1: 5 jobs complete, average single-core time 0.25s per job
```

Two lighter mechanisms exist for jobs without a return value: a *job counter* counts running jobs across
processes, and an *event* is a flag; the weights and the averaging mappings use them, since those jobs store
their results in shared memory. With `--Parallel-NCPU=1`, no worker is started and each job runs at once in
the main process; passing `serial=True` to `runJob()` does this for one job. Both help when debugging, since
an exception then appears in the main process.

## Shared dictionaries

A *SharedDict*, in `DDFacet/Array/shared_dict.py`, is a Python dictionary whose contents live in `/dev/shm`, a
file system kept in memory on Linux. The name `/dev/shm` is hard-coded, and this is why DDFacet runs on Linux
only. A SharedDict is a directory; each key is a file whose name says how to read it, in the form
`keytype:key:valuetype`:

| Suffix | Content | Stored as |
|---|---|---|
| `a` | a NumPy array | a raw file mapped into memory by the module `SharedArray` |
| `d` | a sub-dictionary | a subdirectory |
| `p` | anything else | a Python pickle |

So `str:data:a` in a directory `DATA:0:0` is the array `DATA["data"]`. Here is part of the tree of a run,
captured during a run:

```text
/dev/shm/ddf.1646
/dev/shm/ddf.1646/FM_Grid
/dev/shm/ddf.1646/FM_normDict
/dev/shm/ddf.1646/FM_normDict/str:JonesNorm:a
/dev/shm/ddf.1646/FM_normDict/str:FacetNorm:a
/dev/shm/ddf.1646/AllImages_FM
/dev/shm/ddf.1646/AllImages_FM/str:JonesNorm:a
/dev/shm/ddf.1646/AllImages_FM/str:MeanImage:a
/dev/shm/ddf.1646/AllImages_FMPSF/str:OutImShape:p
/dev/shm/ddf.1646/AllImages_FMPSF/str:Facets:d
...
```

A process that attaches to a SharedDict maps the arrays that it reads, and this copies nothing. All processes
see one array, and a worker that writes to it, like a gridder writing into a grid, writes for all. Nothing
protects against two writers, so DDFacet relies on a discipline: either many jobs write to different keys, or
one process writes while others wait. The arguments of a job state the intent: a dictionary is passed as
`dd.readonly()`, `dd.writeonly()` or `dd.readwrite()`, and passing the dictionary itself raises a `TypeError`.
When several writers must reach one array, as in the degridder, they take a named semaphore first. `NpShared`
is the lower layer: the functions in `DDFacet/Array/NpShared.py` wrap the `SharedArray` calls, and also pack a
list of arrays of different sizes, which is how a list of w-kernels fits in one array.

## What `/dev/shm` holds

A run keeps in shared memory everything that several processes need. For the run of the shared observation,
sampled during the second major cycle:

| Directory | Size | Content |
|---|---|---|
| `FM_CF` | 183 MiB | kernels, tapers and spatial weights of all facets |
| `DATA:0:0` | 76 MiB | the chunk: visibilities, flags, coordinates, averaging mappings |
| `AllImages_FM` | 17 MiB | residual image and its companions |
| `AllImages_FMPSF` | 17 MiB | PSF images and cubes |
| `FM_Model` | 16 MiB | the model image, during degridding |
| `FM_normDict`, `FMPSF_normDict` | 6 MiB each | normalisation images |
| `HMPBasis` | 4 MiB | the precomputed basis of HMP |
| named semaphores | 14 MiB | 3,373 files of 4 KiB |

The peak was 346 MiB. It depends mainly on the padded facet sizes, the number of bands and the amount of data
in a chunk, so it can be estimated in advance: each grid costs 8 bytes per pixel per band, twice over because
of the PSF, and a chunk costs 8 bytes for each visibility of each correlation, plus weights and flags.

Shared memory is real memory and counts as such. Linux usually limits `/dev/shm` to half of the memory, and
Docker limits it to 64 MiB unless told otherwise. `DDF.py` checks the limit at the start and warns if it is
below 60 % of the memory:

```text
DDFacet                   | WARNING: max shared memory size is only 13% of total RAM size.
```

When `/dev/shm` fills up, a process does not get a clean error: the array exists, and the first access to a
page without backing fails with the signal SIGBUS. This is what a *bus error* means in DDFacet; [Manage memory
and shared memory](/ddfacet/how-to/memory-and-dev-shm) gives the remedies. `--Misc-ConserveMemory` frees more of
these arrays between steps, and computes the weights one chunk at a time, for less memory at a cost in time.

## Threads and CPU pinning

Inside a worker, gridding runs in one thread and the FFT of a facet uses one core: parallelism comes from one
job per core. The main process is the exception, since it has a serial minor cycle to run; in HMP it uses
`numexpr` and a few parallel helpers, set to `--Parallel-NCPU` threads, for that loop.

`--Parallel-Affinity` pins each compute worker to one CPU, with the value 1 meaning consecutive CPUs. This
prevents the operating system from moving workers around and helps with the processor caches. A value of 2
takes every second CPU, a way to avoid hyper-threads, and a list names the CPUs. The value `disable` does not
turn pinning off in this version: the log still says `Worker processes fixed to CPUs`, and the workers stay on
the first CPUs allowed. The help also offers `enable_ht` and `disable_ht`, which this version refuses.
`--Parallel-MainProcessAffinity` has no effect: the main process is not pinned.

The CPUs come from the *affinity* of the main process at import time, the set that the operating system allows
it. If this set is small, the pool is small: under `mpirun` with the default binding, each rank may get a
single CPU. The log warns about it, and [DDFacet and MPI](/ddfacet/explanation/mpi) gives the fix.

## How a run cleans up

At the end of a run, `DDF.py` stops the workers and calls `Multiprocessing.cleanupShm()`, which deletes
`/dev/shm/ddf.PID`; the same function is registered to run at exit. The log says so:

```text
Multiprocessing           | rm -rf /dev/shm/ddf.10
```

A process killed by a hard signal cannot clean up, so the data stays in `/dev/shm` and keeps consuming memory
until it is deleted, since `/dev/shm` is not attached to any process. In this version the next run does not
repair this, even though it tries: `cleanupStaleShm()` in `DDFacet/Other/Multiprocessing.py` looks for the
directories of dead processes, but it tests the path `dev/shm/...`, relative to the working directory, which
exists only when the working directory is `/`. A test confirmed that the repair works there and nowhere else;
in another test, a run killed with `kill -9` left 198 MiB and 3,394 files in `/dev/shm`, and the following run
left them all in place. After a crash, remove them with `CleanSHM.py`, which took the test back to 21 files
and 1.4 MiB; it does not check that a run is dead and deletes what it finds, so do not use it while another
DDFacet of yours runs. `--Cache-Remnant=1` keeps some structures alive on purpose, under
`/dev/shm/Remnant_<user>`, so that the next run can attach to them without reading them from disk.

## The cache on disk

Some results take long to compute and do not change from one run to the next, so DDFacet stores them in a
*cache directory* next to the Measurement Set, named `<ms>.N0.F0.D0.ddfcache`, or under `--Cache-Dir`. Here `N`
is the number of the Measurement Set in the list, and `F` and `D` are the selected field and spectral window;
[The cache](/ddfacet/reference/cache) lists its contents in full. Each item has a *hash file*, written last,
which stores the options that the item depends on; before using an item, `CacheManager.checkCache()` compares
these with the options of the current run, and a difference invalidates the item and prints the difference:

```text
CacheManager              | cache hash .../Dirty.hash does not match, will re-make
CacheManager              |   differences in parameters (Param: this vs cached):
```

The method has two limits, both from comparing options instead of content. A change to the data on disk is
invisible to it, as long as the options are the same: writing into a column of a Measurement Set and imaging
again would reuse a cached dirty image, so the log warns `If you think this is in error, or if your MS has
changed, please remove the cache, or run with --Cache-Dirty reset`. And the stored keys are whole sections of
the options, so an unrelated change in such a section makes an item invalid.

One item has a gap in its key: the averaging mappings depend on the size of the largest facet, and their key
omits the sections `Image` and `Facets`, so changing the image does not invalidate them. In a test, an image
twice as wide reused the mapping of the smaller image, with a compression of 92.64 % where an empty cache gave
79.36 %: such a run averages more than `--Comp-GridDecorr` allows, and nothing says so. After a change of the
image size or of the facets, start with an empty cache, or pass `--Cache-Reset=1`. For the shared observation
the cache takes 313 MiB, most of it kernels, and a second identical run takes 24.7 s instead of 42.3 s, since
the dirty image, the PSF, the kernels and the weights are all reused.

The cached visibilities are a special case: `Data.npy` and `Flags.npy` hold the arrays of the current run and
are marked with the start time of the run, so they are valid only during that run. Their purpose is to let a
later major cycle read a chunk quickly; with `--Cache-VisData=force` they are reused whatever their age.

## Related

[Computing for
astronomers](/foundations/computing-for-astronomers) · [DDFacet and MPI](/ddfacet/explanation/mpi) · [The cache](/ddfacet/reference/cache) · [Manage memory and shared memory](/ddfacet/how-to/memory-and-dev-shm) · [Use the job pool and shared memory](/ddfacet/how-to/develop/use-the-job-pool-and-shared-memory) · Tasse et al. (2018), [A&A 611, A87](https://doi.org/10.1051/0004-6361/201731474), section 5.1
