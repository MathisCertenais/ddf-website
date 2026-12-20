---
title: "Log format"
---

*Reference · [DDFacet reference](/ddfacet/reference) · [DDFacet](/ddfacet)*

A run of `DDF.py` prints a long log. This page describes the form of a log line, where the log goes, the parts that a run prints in a fixed order, and the messages that tell how a run ended. It also describes the separate task log, which records what each process did and when. Read it when a script must parse a log, or to find where in a log a fact sits. The form comes from `DDFacet/Other/logger.py`; the examples are lines of real runs of version 1.0.0.0 of this tree, on a small simulated observation.

## Where the log goes

The same messages go to two places.

- **The terminal**, through the standard error stream, with colours unless `--Log-Boring=1` is set.
- **The file** `<Output-Name>.rank<N>.log`, with the colours removed, where `N` is the process rank (`0` for a single process). Each MPI rank writes its own file. Each run starts a new file, unless `--Log-Append=1` is set.

Before `<Output-Name>.rank<N>.log` is opened, some lines go to the terminal alone. Lines printed directly by Python, such as the version banner at the very start, go to the standard output stream and never reach the file. In a test run, the terminal output held 735 lines, and the log file 683. To keep a whole run, capture both streams:

```text
DDF.py my.parset > my.out 2>&1
```

## The form of a line

```text
 - 09:11:50 DDFacet                   | DDFacet ended successfully after 0m23.1s
```

| Field | Form | Meaning |
|---|---|---|
| prefix | ` - ` | a space, a hyphen and a space, on every line |
| rank | `[#r@n] ` | the rank and node of the process, present only under MPI (Message Passing Interface) with more than one process |
| time | `HH:MM:SS` | the local time of the computer, with no date |
| logger name | 25 characters, padded or cut | the part of the program that speaks |
| worker | `[name] ` | the label of a worker process, present only in a worker |
| memory | `[r/rp v/vp sGb] ` | the memory use, present only with `--Log-Memory=1` |
| separator | `\| ` | a bar, left out when a worker or memory field is present |
| message | free text | the message |

The *logger name* is usually the name of the Python module or class that prints the line, such as `ClassMS`, `CacheManager` or `ClassImageDeconvMachine`. It is cut at 25 characters. A message may take several lines; its continuation lines have no prefix and start with whatever the message holds. A parser must treat a line that does not start with ` - ` as the continuation of the line before. The time has a resolution of one second and no date, so a run that crosses midnight wraps; for durations, use the task log or the timing messages.

### The worker field

The main process prints no worker field. A worker process prints its label in blue on the terminal, in place of the separator. The labels are those of the process pool, such as `comp00`. Workers print little: the runs behind this page held no such line, so this field is described from the code.

### The rank field

MPI (Message Passing Interface) is the standard that lets several processes cooperate, on one computer or several. Its *rank* is the number of a process in such a run. Under MPI, each line starts with the rank and the node of the process, each padded with zeros to the width of the number of processes.

```text
 - [#1@0] 10:29:22 DDFacet                   | starting DDFacet (...
```

This field is also printed by a program started outside MPI by a parent process, if the environment variable `MAIN_PROCESS_RANKS` is set. See [Environment variables](/ddfacet/reference/environment-variables).

### The memory field

With `--Log-Memory=1`, each line carries five numbers in GiB, between square brackets.

```text
 - 09:56:35 ClassFacetMachineTessel   [0.3/0.3 0.8/0.8 5.4Gb]    - Main field :   [729 x 729] pix
```

| Position | Meaning |
|---|---|
| 1 and 2 | the resident memory of the process, now and at its peak |
| 3 and 4 | the virtual memory of the process, now and at its peak |
| 5 | the shared memory of the whole computer, from `Shmem` in `/proc/meminfo` |

The first four figures describe the process that prints the line, so a line from a worker gives that worker's figures. The fifth covers every process of the computer, including those of other users.

## The order of a run

A run prints these parts in order. The headings between rows of equal signs make good marks for a search.

1. **The start.** `starting DDFacet (...)` with the whole command, then the version and the working directory.
2. **The parset.** `Successfully read parset`, or the three lines of a migration.
3. **The system check.** `Checking system configuration:`, then the size of `/dev/shm`, the value of `vm.max_map_count` and the limit on locked memory, with a warning for each that is low.
4. **The selected options.** The line ` Selected Options:` and then every option with its final value, section by section, in the form below. This is the place to check what a run really took.
5. **The setup.** The random seed, the number of processes, the properties of each Measurement Set, the bands, the facets. This part also names the cache directory.
6. **The imaging.** Each stage opens with a heading such as `Making Dirty Image and/or PSF`. A `Clean` run then prints `Running major cycle 0` and so on.
7. **The end.** The names of the files saved, the end of the process pool, the final message.

An option line of part 4 has this form, with the section title first.

```text
 - 09:11:27 DDFacet                   | [Data] Visibility data options
 - 09:11:27 DDFacet                   |  - MS ................................................ = observation/tutorial.MS
 - 09:11:27 DDFacet                   |  - ColName ........................................... = DATA_NOGAIN
```

## Lines worth searching for

| Pattern | Meaning |
|---|---|
| `Main field` | the final size of the image, after rounding |
| `Number of Facets` | the number of facets in use |
| `Fraction of flagged data` | the share of the data flagged, per chunk |
| `MultiFrequency Mode` | whether the run images several bands |
| `Dirty image peak` | the peak at the start of a minor cycle |
| `Stopping flux` | the threshold of that minor cycle, under its five contributions |
| `Save image data as FITS file` | one line per image written |
| `found valid cached` | a cached result in use |
| `does not match, will re-make` | a cached result invalidated, followed by the differences |
| `WARNING` | a warning, in words: a log line carries no severity field |
| `Effective compression` | what baseline-dependent averaging achieved |

In a minor cycle, these lines give the thresholds, here shortened. Only the largest applies.

```text
 - 09:11:29 ClassImageDeconvMachineMS |     Dirty image peak           =    3.01682 Jy [(min, max) = (-0.6...
 - 09:11:29 ClassImageDeconvMachineMS |       RMS-based threshold      =   0.135205 Jy [rms = 0.0451 Jy; R...
 - 09:11:29 ClassImageDeconvMachineMS |       Sidelobe-based threshold =          0 Jy [sidelobe  = 0.172 ...
 - 09:11:29 ClassImageDeconvMachineMS |       Peak-based threshold     =  0.0301682 Jy [0.010 of peak]
 - 09:11:29 ClassImageDeconvMachineMS |       Previous peak-based thr  =          0 Jy [0.000 of previous ...
 - 09:11:29 ClassImageDeconvMachineMS |       Absolute threshold       =      0.003 Jy
 - 09:11:29 ClassImageDeconvMachineMS |     Stopping flux              =   0.135205 Jy [0.045 of peak ]
```

The logger name is cut at 25 characters, as these lines show: the class is `ClassImageDeconvMachineMSMF`.

## How a run ends

The last lines say how the run ended. A script should check both these lines and the exit status. An exit status of 0 says only that the program ended without an error; it does not say that the images are good. A run with an unknown `--Output-Mode` also ends with status 0.

| Last message | Exit status | Meaning |
|---|---|---|
| `DDFacet ended successfully after <time>` | 0 | the run completed |
| `DDFacet interrupted by Ctrl+C` | 1 | interrupted |
| `There was a problem with some user input. See messages above for an indication.` | 1 | a setting is wrong, such as an empty `--Data-MS` |
| `A worker process has died on us unexpectedly.` | 1 | a worker failed: look above in the log |
| `There was a problem after <time>; if you think this is a bug please open an issue,` | 1 | an unexpected error, with the traceback above, when the debugger is not enabled |

After these lines, a few lines of the form `rm -rf /dev/shm/ddf.<pid>` report the cleaning of shared memory, so the final message is not the last line of the file. Search for `ended successfully`, and do not rely on the last line. A worker that dies names the cause shortly before the final message; for example, a worker killed by a bus error, which usually means that `/dev/shm` ran out, gives these lines.

```text
 - 09:43:34 AsyncProcessPool          | worker 'comp00' killed by signal SIGBUS
 - 09:43:34 AsyncProcessPool          | 1 worker(s) have died. Initiating shutdown.
 - 09:43:40 DDFacet                   | A worker process has died on us unexpectedly. This probably indicates a bug:
```

An unexpected error ends differently when the Python debugger is enabled, which is the case with `--Debug-Pdb=always`, and with the default `--Debug-Pdb=auto` unless `--Log-Boring=1` is set. If the standard error stream is a terminal, the debugger opens and waits for a person, and the process stays alive. If it is not a terminal, as in a batch job, the traceback goes to the standard error stream alone, and the exit status is 1. `<name>.rank<N>.log` then holds no traceback and no final message. In a test with no terminal, the file stopped at the last ordinary line, and the code takes the same path with one. So capture the standard error stream, and set `--Debug-Pdb=never` or `--Log-Boring=1` in unattended work, which keeps the traceback and the final message in the file.

A comment in the code calls the signal `SIGUSR1` a graceful stop of the deconvolution, and the message would be `user stop signal (SIGUSR1) received`. In a test, this signal changed nothing: the run went through all its major cycles. The cause is that `DDF.py` imports two modules that set a handler for it, and the handler that stays sets a flag that an ordinary run does not read.

## Lines that are not log lines

A run prints a few lines to the standard output that do not follow this format, so they appear in captured output and not in the log file. They include `DDFacet version is 1.0.0.0`, `Using python package located at:`, the banner, and `Warning: a bytes-like object is required, not 'str'`. A run with automatic masking also prints the line `LFDKLSDFKSLKSDL SET`, a debugging message left in the code, which means nothing.

## The task log

Next to the main log, DDFacet writes one small file per process, recording the tasks of that process and the time of each. From these files, a timeline of a run can be drawn with any plotting tool: the plotter that the comments of the code name, `PlotTaskTimeline.py`, is not part of this tree. The task log is always on. The files go to the directory named by the environment variable `DDF_TASK_LOG_DIR`, or by default to `.ddf_task_logs` in the working directory. The directory is hidden, and it grows by one to a few files per run. Each file is named in this way.

```text
tasks.<hostname>.node<node>.rank<rank>.local<local>.pid<pid>.log
```

A file is in CSV form, with one header line, and one line per event.

```text
event,ts,taskid,depth,type,label,parent,hostname,node_id,rank,local_rank,pid,tid
START,1793870017.031325,1084-0,0,Init,Initialise stuff,,ac4c8fccddf0,0,0,0,1084,281473615180992
START,1793870018.612269,1084-1,1,updateMask,updateMask 1,1084-0,ac4c8fccddf0,0,0,0,1084,281473615180992
END,1793870022.913471,1084-1,1,updateMask,updateMask 1,1084-0,ac4c8fccddf0,0,0,0,1084,281473615180992
```

| Column | Meaning |
|---|---|
| `event` | `START` or `END` |
| `ts` | the time, in seconds since 1970, from `time.time()` |
| `taskid` | the identity of one task, which pairs its two lines |
| `depth` | the nesting level of the task |
| `type` | the kind of task, such as `Init` or `updateMask` |
| `label` | a free description |
| `parent` | the identity of the enclosing task, empty at the top level |
| `hostname`, `node_id`, `rank`, `local_rank`, `pid`, `tid` | where the task ran: the computer, the MPI position, the process and the thread |

A `START` line with no matching `END` is a task that was still running when the process ended.

## See also

- [DDF.py options](/ddfacet/reference/ddf-options#section-log): `--Log-Boring`, `--Log-Memory`, `--Log-Append`.
- [Environment variables](/ddfacet/reference/environment-variables): `DDF_TASK_LOG_DIR`.
- [Output products](/ddfacet/reference/output-products): the other files of a run.
