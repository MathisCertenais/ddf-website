---
title: "Environment variables"
---

*Reference · [All reference pages](/killms/reference) · [killMS documentation](/killms)*

Variables that killMS reads or sets, from the source tree at commit `eb27de4`.
Most behaviour is controlled by [`kMS.py` options](/killms/reference/kms-options).

## Variables of killMS

| Variable | Read or set by | Value | Effect |
|---|---|---|---|
| `DDF_FORCE_NOT_USE_MPI` | set by `kMS.py` | `1` | stops DDFacet's MPI manager; killMS still uses many processes on one computer |
| `KILLMS_DIR` | set by `killMS/__init__.py` when absent | the package directory | no active line reads it |
| `PYTHONPATH_FIRST` | read by `kMS.py` | `0` or `1`, other non-zero | puts `PYTHONPATH` entries at the head of `sys.path` after `import killMS` |
| `PYTHONPATH` | read by `kMS.py` when `PYTHONPATH_FIRST` is non-zero | colon-separated directories | prepended to `sys.path` |
| `KMS_SERIAL_CHUNK_LOAD` | read by `Data/ClassChunkServer.py` | `1` enables | loads chunks inline in the main process (no read-ahead), for debugging |
| `SLURM_NTASKS_PER_NODE`, `OMPI_COMM_WORLD_LOCAL_SIZE`, `MPI_LOCALNRANKS`, `SLURM_TASKS_PER_NODE` | read by `ClassWirtingerSolverLoops.giveNRanksOnNode` | MPI ranks per node | divides the `/dev/shm` budget of `--AsyncPredict auto` by the number of ranks on the node |

Any value of `DDF_FORCE_NOT_USE_MPI` is overwritten on the first lines of
`kMS.py`, before DDFacet is imported. `PYTHONPATH_FIRST` set to a non-integer
stops the program with `ValueError`. To run a modified copy of killMS, set
`PYTHONPATH` with `PYTHONPATH_FIRST=1` or install the copy.

## Numerical libraries

killMS sets no thread variables, and `--NThread` does not set them: the
assignment is commented out in `kMS.py`. Each worker should use one thread:

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
```

| Variable | Read by | Recommended value |
|---|---|---|
| `OPENBLAS_NUM_THREADS` | OpenBLAS behind NumPy | `1` |
| `OMP_NUM_THREADS` | libraries using OpenMP | `1` |

See
[Computing for astronomers](/foundations/computing-for-astronomers)
for why these settings exist.

## Variables of other packages

killMS imports DDFacet, NumPy and Casacore, so their variables apply; see
[DDFacet environment variables](/ddfacet/reference/environment-variables).
`InterpSols.py` mentions `TMPDIR` for temporary files.

The acceptance test in `TestHarness/` uses the DDFacet test directories:

| Variable | Default | Meaning |
|---|---|---|
| `DDFACET_TEST_DATA_DIR` | `./` | input data and reference images |
| `DDFACET_TEST_OUTPUT_DIR` | `/tmp/` | test products |
| `DDFACET_TEST_NCPU` | `8` | cores given to DDFacet |

## See also

- [`kMS.py` options](/killms/reference/kms-options)
- [Install killMS](/killms/how-to/install)
