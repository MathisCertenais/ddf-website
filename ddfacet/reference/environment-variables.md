---
title: "Environment variables"
---

*Reference · [DDFacet reference](/ddfacet/reference) · [DDFacet](/ddfacet)*

An *environment variable* is a named value that a program inherits from the shell that starts it. DDFacet takes nearly all its settings from its options and reads only a few variables, for matters decided before the options are parsed, or how it is started. None is needed for ordinary work.

## Variables that DDFacet reads

| Variable | Values | Default | Read by |
|---|---|---|---|
| `DOSHOW` | an integer | `1` | `DDF.py`, `MemMonitor.py` |
| `DDF_FORCE_NOT_USE_MPI` | an integer | `0` | every program that loads the DDFacet package |
| `DDF_TASK_LOG_DIR` | a directory | `.ddf_task_logs` in the working directory | `DDFacet/Other/TaskLogger.py` |
| `DDF_SAVE_OPTIONS_AND_EXIT` | an integer | `0` | `DDF.py` |
| `MAIN_PROCESS_RANKS` | four comma-separated integers | not set | every program that loads the DDFacet package |
| `PYTHONPATH_FIRST` | an integer | not set | `DDF.py`, `Restore.py`, `MakeMask.py`, `ClusterCat.py`, `MakeCatalog.py` |
| `PYTHONPATH` | colon-separated directories | not set | the last five programs, when `PYTHONPATH_FIRST` is non-zero |
| `CATTERY_PATH`, `MEQTREES_CATTERY_PATH` | a directory | not set | `DDFacet/Data/ClassFITSBeam.py` |
| `DDF_MONITOR_DIR` | a directory | the home directory | `DDFacet/Other/MonitorDir.py` (`MemMonitor.py`, `IOMonitor.py`) |
| `DDF_ALLOW_MIXED_OPENMP` | `1` or unset | not set | `DDFacet/Other/ModCheckEnvironment.py`, called by `DDF.py` |
| `LD_LIBRARY_PATH` | colon-separated directories | not set | `ModCheckEnvironment.py` |
| `CXI_FORK_SAFE` | any value | not set | `ModCheckEnvironment.py` |
| `SSH_CONNECTION`, `SSH_CLIENT`, `USER` | text | not set | `MultiFieldView.py` |

- **`DOSHOW`.** The value `0` selects the Agg backend of matplotlib, which draws without a display, and prints "Switch to Agg backend: will not show matplotlib plots". Use it on a computer with no display.
- **`DDF_FORCE_NOT_USE_MPI`.** A non-zero value stops the import of `mpi4py` and the program runs as a single process. `CleanSHM.py` and `MakeMask.py` set it to `1` as their first action, since they are always run alone.
- **`DDF_TASK_LOG_DIR` and `DDF_SAVE_OPTIONS_AND_EXIT`.** The first is the directory of the task log ([Log format](/ddfacet/reference/log-format#the-task-log)); point it elsewhere when the working directory must stay clean or is read-only. A non-zero value of the second makes `DDF.py` read its options and parset, write `last_DDFacet.finalised.obj` in the working directory, and exit 0 with no imaging, to check how a set of options is interpreted.
- **`MAIN_PROCESS_RANKS` and `PYTHONPATH_FIRST`.** The first holds the rank, local rank, node number and size of a parent MPI run, in this order, so a helper program outside MPI, such as `MemMonitor.py`, prints lines with its parent's rank; a value that does not hold exactly four items stops the program with `ValueError` at import. A non-zero `PYTHONPATH_FIRST` puts the `PYTHONPATH` directories at the front of the Python module search path, so a development copy of a package wins over an installed one; the value must be an integer or the program stops with `ValueError`.
- **`CATTERY_PATH`, `MEQTREES_CATTERY_PATH`.** Each is added to the module search path if set, and forces DDFacet to load the `Siamese` modules of the Cattery from that directory. These modules interpolate beams in FITS (Flexible Image Transport System) files, for `--Beam-Model=FITS`. Without either variable the installed `Cattery` package is used. Read from the code; not run for this page.
- **`DDF_MONITOR_DIR`, `DDF_ALLOW_MIXED_OPENMP`, `LD_LIBRARY_PATH`, `CXI_FORK_SAFE`.** The first is the directory of `DDF_monitor.*.csv`, `DDF_io_monitor.*.csv` and `DDF_register.*.csv`, created if missing. `DDF_ALLOW_MIXED_OPENMP=1` turns the mixed-OpenMP-runtimes error of the environment check into a warning. `LD_LIBRARY_PATH` and `CXI_FORK_SAFE` are read only to warn: directories under `/pe/cce/` in the path, and a missing `CXI_FORK_SAFE` with MPI on a CXI network.
- **`SSH_CONNECTION`, `SSH_CLIENT`, `USER`.** `MultiFieldView.py` prints an SSH-tunnel hint instead of opening a browser on a remote session.

A variable read as an integer must hold an integer: `DOSHOW=no` stops `DDF.py` with a `ValueError` at start.

## Variables that DDFacet sets

Setting these before a run has no lasting effect, except where the entry says so.

| Variable | Value | Set by | Meaning |
|---|---|---|---|
| `NUMEXPR_MAX_THREADS` | `--Parallel-NCPU` | `DDF.py`, at start | the thread limit of numexpr |
| `OMP_NUM_THREADS` | `6` | `ClassDDEGridMachine`, on each gridding call | the thread limit of OpenMP code |
| `OMP_NUM_THREADS` | `--Parallel-NCPU` | during a `Montblanc` prediction, restored after it | the same, for that step |

The compiled array routines take their OpenMP thread count separately, at start, from `--Parallel-NCPU`.

Libraries around DDFacet have their own thread variables, such as `OPENBLAS_NUM_THREADS`, which DDFacet neither reads nor sets. [Computing for astronomers](/foundations/computing-for-astronomers) explains why one thread per process is usual when the program already runs many processes.

## Variables of the test suite

The tests under `DDFacet/Tests` read these; the programs do not.

| Variable | Default | Meaning |
|---|---|---|
| `DDFACET_TEST_DATA_DIR` | `./` or `/`, by test | the directory of the test data |
| `DDFACET_TEST_OUTPUT_DIR` | `/tmp/` | the directory of the test outputs |
| `DDFACET_TEST_NCPU` | `8` | the number of processes of a test run |

`DDFacet/Tests/__init__.py` also sets `MPLBACKEND=Agg`, so the tests draw no windows.

## Variables with no effect

These names appear in the sources but are not read by code that a program reaches.

| Variable | Where |
|---|---|
| `DDF_USE_MONIT0R` | in comments of `DDFacet/DDF.py` |
| `HYPERCAL_DIR` | in comments of `DDFacet/ToolsDir/GiveMDC.py`, `DDFacet/Data/ClassData.py`, `SkyModel/Other/ClassCasaImage.py` |
| `PYTHONHASHSEED` | in a comment of `DDFacet/Imager/ClassFacetMachineTessel.py` |
| `DDFACET_DIR` | read by the function `testGrid` of `DDFacet/Imager/ClassDDEGridMachine.py`, which no program calls |

## The terminal type

DDFacet reads no `TERM` variable by name; the `curses` library behind its progress bars and colours does. On a terminal with no colours, such as `TERM=dumb` in a batch job or a container, the setup fails and the program prints `Warning: a bytes-like object is required, not 'str'` at start. It goes on with no colours, so the line is harmless. With no `TERM` at all, the same step prints `Warning: setupterm: could not find terminfo database`, with the same effect. Commands that do not load this module do not print it.

## See also

- [DDF.py options](/ddfacet/reference/ddf-options): the settings that are options.
- [Log format](/ddfacet/reference/log-format): the task log and the rank field of log lines.
