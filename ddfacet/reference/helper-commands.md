---
title: "Helper commands"
---

*Reference · [DDFacet reference](/ddfacet/reference) · [DDFacet](/ddfacet)*

Beside `DDF.py`, the package `DDFacet` holds smaller programs: to restore an image from a model, clean shared memory after a crash, watch memory and disk use, view FITS images, and compare results. Some are installed as commands; others are scripts in the source tree, called through Python.

Each entry gives the purpose, a usage line, the flags, and what the program writes. In a table, `Default` is the value the parser gives and `(none)` means no default value. A word in angle brackets is a placeholder. The entries describe version 1.0.0.0 of this tree; flags and defaults come from each program's `--help` where it prints one and from its source otherwise, and where the two differ the entry follows the code. For the programs of the package `SkyModel`, see [SkyModel commands](/ddfacet/reference/skymodel-commands).

## Installed commands

`pyproject.toml` declares these commands, so an install of DDFacet puts them on the search path. `DDF.py` has [its own page](/ddfacet/reference/ddf-options).

| Command | Purpose |
|---|---|
| `CleanSHM.py` | removes what crashed runs left in shared memory |
| `IOMonitor.py` | records disk input and output |
| `MemMonitor.py` | records or plots memory use |
| `MultiFieldView.py` | quick-look viewer for FITS images in a browser |
| `Restore.py` | makes restored images from a DicoModel; does not start in this version |

### `CleanSHM.py`

A run keeps large arrays in *shared memory*, visible as files under `/dev/shm`. A run removes them at its end, including most crashes, but a process killed outright leaves them behind, still occupying memory. This command removes them for the current user: arrays and shared dictionaries named `ddf.<pid>` in `/dev/shm`, entries matching `shared_dict:*`, and semaphores `sem.*`. Any DDFacet or killMS run of the same user then loses its shared memory, so no such run may be in progress. `DDF.py` is meant to clean at start the arrays of its own user's processes that have ended, and in this version it does so only when its working directory is `/`, as [The process pool](/ddfacet/explanation/process-pool-and-shared-memory#how-a-run-cleans-up) explains; so this command is the way to clean up after a crash. The directory `/dev/shm/Remnant_<user>` of `--Cache-Remnant` is left in place. Run: `CleanSHM.py`.

| Flag | Default | Meaning |
|---|---|---|
| `--ID` | (none) | limits the first step to arrays whose name holds this text |

`--ID` limits one step only: the rest of the cleaning runs in all cases.

### `MemMonitor.py`

Watches the memory of the computer and either plots it live or appends it to a file. `ddf-pipeline` starts it in the background of its runs. Run: `MemMonitor.py --Mode=Dump`.

| Flag | Default | Meaning |
|---|---|---|
| `--Mode` | `Plot` | what to do: `Plot`, `Dump`, `ReadAndPlot`, `PlotOnce` |
| `--Reset` | `0` | deletes the dump file at start, when non-zero |
| `--SaveDir` | (empty) | directory in which plots are saved as PNG images |
| `--HostName` | the host name of the computer | a name; the code takes the host name itself |

The help text gives "Reset dump" for `--SaveDir`, which is wrong.

- `Plot` draws a live window; it needs a display.
- `Dump` appends a line to `<dir>/DDF_monitor.<host>_<rank>_<node>.csv` about five times per second: time, memory used, available and total in GiB, swap used and total in GiB, and percentage of processor use. `<dir>` is `$DDF_MONITOR_DIR` if set, otherwise the home directory. It runs until killed.
- `ReadAndPlot` reads such files, and those of `IOMonitor.py`, in a loop, saving `Monitor<nnnnn>.png` in `--SaveDir` or the working directory.
- `PlotOnce` does this once. A suffix such as `PlotOnce:1` selects how the ranks of MPI (Message Passing Interface, the standard that lets processes cooperate) are shown; `:3` gives an overview for many nodes. On a dump file it stopped with `TypeError: not all arguments converted during string formatting` while titling the plot.

The dump files of several runs on one computer share one name, and they grow until deleted.

### `MultiFieldView.py`

A quick-look viewer for many FITS images on one common sky frame. It starts a local web server and prints a URL; open it in a browser, through an SSH tunnel when the images are on a remote machine. Each image is drawn from its own WCS (World Coordinate System) onto a common gnomonic frame, so images with different reference points or projections line up without resampling. It needs numpy and astropy (matplotlib is optional, for more colormaps). Run: `MultiFieldView.py image_Field*.app.restored.fits [extra.reg ...] [--reg more.reg] [--port 8765]`.

| Argument or flag | Default | Meaning |
|---|---|---|
| `files` | required | FITS images, and optionally `.reg` region files |
| `--reg` | (empty) | a DS9 region file to overlay; repeatable, globs accepted |
| `--port` | `8765` | port to listen on; the next free one within 50 is used if busy |
| `--host` | `127.0.0.1` | interface to bind |
| `--mesh` | `24` | WCS mesh subdivisions per image axis |
| `--no-tessel` | off | do not look for `*tessel*.reg` next to the images |
| `--f16` | off | start with float16 transfer, halving bandwidth over slow tunnels |
| `--no-browser` | off | do not try to open a browser |

On a remote session (`SSH_CONNECTION` or `SSH_CLIENT` set) it prints the `ssh -N -L` command to type from the local machine instead of opening a browser.

### `IOMonitor.py`

The counterpart of `MemMonitor.py`: it records the input and output of the disk, and `MemMonitor.py --Mode=ReadAndPlot` reads its files. Run: `IOMonitor.py --Mode=Dump`.

| Flag | Default | Meaning |
|---|---|---|
| `--Path` | `PWD` | no effect: the measure in use does not read it |
| `--Interval` | `1.0` | no effect: the measure in use takes one second |
| `--Mode` | `Dump` | `Dump` records; any other value does nothing |
| `--Reset` | `1` | deletes the dump file at start |
| `--HostName` | the host name of the computer | a name; the code takes the host name itself |

`Dump` appends one line per second to `<dir>/DDF_io_monitor.<host>_<rank>_<node>.csv`: time, and the read and write rates in MiB per second, summed over the processes of the user from `/proc/<pid>/io`. `<dir>` is `$DDF_MONITOR_DIR` if set, otherwise the home directory. The help text calls the other mode `Print`: it prints nothing and keeps one core busy in an empty loop. The script runs until killed.

### `Restore.py`

Rebuilds a restored image from a DicoModel and a residual image, with another beam or on another frequency grid, with no imaging.

> **Caution.** In this version `Restore.py` does not start. At import it asks for the name `APP` in `DDFacet.Other.AsyncProcessPool`, which does not exist, and stops with `ImportError: cannot import name 'APP'`, with no `--help`. The flags below come from its source. Reading the code, two further obstacles remain: `ClassCasaImage.createScratch` indexes a scalar pixel size, and the `--PSFCache` route imports `DDFacet/Imager/GA/ClassSmearSM`, which is not in the tree.

`DDF.py` can do this work: with `--Output-Mode=Clean`, `--Predict-InitDicoModel=<model>` and `--Deconv-MaxMajorIter=0`, it wrote `<name>.app.restored.fits` from a saved model, with the beam of `--Output-RestoringBeam`.

| Flag | Default | Meaning |
|---|---|---|
| `--BaseImageName` | (none) | base name: the program reads `<name>.DicoModel` |
| `--ResidualImage` | (empty) | the residual image, by default `<name>.app.residual.fits` |
| `--BeamPix` | `5.0` | full width of the restoring beam, in pixels |
| `--SmoothMode` | `0` | reads `<name>.MeanSmoothNorm.fits` in place of `<name>.Norm.fits`, when non-zero |
| `--MakeCorrected` | `1` | also writes an image corrected by the norm |
| `--MaskName` | `5` | a mask for the components, as a file name |
| `--NBands` | `1` | number of frequency bands |
| `--CleanNegComp` | `0` | removes some negative components |
| `--Mode` | `App` | at `App`, scales the model to apparent flux |
| `--RandomCat` | `0` | replaces the model by a random catalogue |
| `--RandomCat_TotalToPeak` | `1.0` | ratio of total to peak flux of the random sources |
| `--RandomCat_CountsFile` | (none) | a NumPy file of source counts |
| `--ZeroNegComp` | `0` | sets negative model pixels to zero |
| `--DoAlpha` | `0` | also writes a spectral index map |
| `--OutName` | (empty) | base name of the outputs |
| `--PSFCache` | (empty) | a cached point spread function, for a route that stops with an error |
| `--NCPU` | three quarters of the cores | number of processes |
| `--AddNoise` | `0` | adds noise of this amplitude to the model before convolution |

The default of `--MaskName` is the number 5, a slip in the code: the option parser keeps it, and since the value is not empty the program would try to open it as a file. A run needs `--MaskName=` with an empty value.

## Scripts that are not installed

These scripts live in the source tree, are not on the search path after an install, and are called by their full path. To find that path, ask Python where the package is. Run: `python -c "import DDFacet, os; print(os.path.dirname(DDFacet.__file__))"`.

Below, `$DDF` stands for that directory. `SkyModel/PEX.py` is the same kind of script and is described under [SkyModel commands](/ddfacet/reference/skymodel-commands).

| Script | Purpose |
|---|---|
| `PlotMS.py` | plots the geometry of a Measurement Set |
| `SplitMS.py` | copies a time range of a Measurement Set |
| `MakeMovie.py` | makes one dirty image per span of time |
| `CompareImages.py` | writes the difference of two images in FITS form |
| `FindDiffsCache.py` | compares two cache directories |
| `plot_clean_logs.py` | plots the progress of deconvolution from logs |
| `fits2png.py` | draws a FITS image with a package that the install lacks |
| `grepall.py` | a search in source files |

Two files at the same place have no command-line use: `SelfCal.py` is an example with fixed file names whose options `DDF.py` refuses, and `TensorFlowServerFork.py` holds a function for the Montblanc route.

### `PlotMS.py`

Reads a Measurement Set and draws the elevation of the source and the $`(u,v,w)`$ coverage against time, with an envelope computed from the array geometry. The figure helps to choose `--CF-wmax` and the pixel size. Run: `python $DDF/PlotMS.py --ms <name.MS> --outdir plots`.

| Flag | Default | Meaning |
|---|---|---|
| `--ms` | (none) | the Measurement Set, required |
| `--stride` | `997` | reads one row in this many, a prime number to avoid the pattern of the rows |
| `--outdir` | `.` | directory of the figure |
| `--nel` | `500` | number of points of the elevation curve |
| `--nenv` | `300` | number of time points of the envelope |

The figure goes to `<outdir>/<MS name>_uvw_elevation.png`, and the output gives the estimates, in this form:

```text
  --> ANALYTIC estimate: uvmax = 2641.5 m   wmax = 1918.6 m   (max baseline length = 2703.4 m)
  --> ACTUAL subsample : uv_max = 2440.8 m   |w|_max = 1883.4 m
Saved figure to plots/<MS name>_uvw_elevation.png
```

It warns when the subsampled maximum exceeds the analytic estimate by more than 1 %.

### `SplitMS.py`

Copies a time range of a Measurement Set to a new one. Run: `python $DDF/SplitMS.py --msin=<in.MS> --msout=<out.MS> --t0=0 --t1=0.1`.

| Flag | Default | Meaning |
|---|---|---|
| `--msin` | (empty) | the input Measurement Set |
| `--msout` | (empty) | the output Measurement Set |
| `--t0` | (empty) | start of the range, in hours after the start of the input |
| `--t1` | (empty) | end of the range, in hours after the start of the input |

The help text gives "Input MS to draw" for both `--msin` and `--msout`. The output is a deep copy with all columns and subtables, its rows sorted by time and antennas. The time test is strict at both ends, so `--t0=0` leaves out the first time step: on a test observation, `--t0=0 --t1=0.01` kept 4 time steps, from the second to the fifth, or 3120 of 187,200 rows. The copy is slow, since it writes the columns one by one: a range of `--t1=0.1` had not ended after five minutes.

### `MakeMovie.py`

Runs `DDF.py` once per span of time, to make a sequence of snapshot images. Run: `python $DDF/MakeMovie.py --Parset=<my.parset> --RunDir=<directory> --Incr=10`.

| Flag | Default | Meaning |
|---|---|---|
| `--Parset` | (empty) | the parset to start from; must give `--Data-MS` and `--Output-Name` |
| `--RunDir` | `MOVIE` | directory of the snapshots, created if missing |
| `--EnablePlot` | `0` | opens plots |
| `--Incr` | `10` | length of a snapshot, in time steps of the Measurement Set |

The script reads the parset file alone, without the defaults of `DDF.py`, so those two options must appear in it. For each span of `--Incr` time steps of field 0 and spectral window 0, it runs `DDF.py` on the parset with `--Output-Mode Dirty`, `--Output-Images d`, `--Deconv-Mode Hogbom`, `--Freq-NBand 1`, `--Mask-External None`, `--Cache-Reset 0`, `--Debug-Pdb 0`, and a `--Selection-TaQL` condition that picks the span. Each snapshot goes to `<RunDir>/<Output-Name>.snap<nnnnn>`, `nnnnn` the five-digit number of the span. The script writes `last_param.obj` in the working directory. It ignores the status of each run and ends with status 0, so look for the images in `<RunDir>` after it ends.

### `CompareImages.py`

Subtracts one FITS image from another of the same shape and writes the result. Run: `python $DDF/CompareImages.py <a.fits> <b.fits> <out.fits>`.

It takes two or three arguments and no flags. The third gives the output, by default `Diff.cube.psf.fits`. The output keeps the header of the first image.

### `FindDiffsCache.py`

Compares two cache directories, file by file, and prints the differences of the arrays and values inside. It helps find why two runs differ. Run: `python $DDF/FindDiffsCache.py <directory1> <directory2>`.

It takes exactly two arguments and no flags. For each array it prints the name, the shape and the largest absolute difference, followed by a word.

```text
wmax           : [()]  = 0.0
Same
```

The number carries the result. The word depends only on the number of axes: an array of four or more axes gets `Different`, with a plot of its first plane, and any other array gets `Same`. An empty array raises an error. A cache of a `Clean` run holds `LastResidual`, a file the script cannot load; with that file removed from both directories, a cache compared with a copy of itself ended with status 0.

### `plot_clean_logs.py`

Reads log files of `DDF.py` and plots the peak residual against iteration, one curve per log. It takes one or more log files and no flags. Run: `python $DDF/plot_clean_logs.py <name.rank0.log>`.

The script prints the log lines it uses, then calls `pylab.show()`. It saves no file, so it needs a display. Its `colors` list has five entries, so by the code it takes at most five logs.

The label of a curve gives the number of major cycles, from the pattern `Dirty image peak flux`, which does not match the log line `Dirty image peak` that [Log format](/ddfacet/reference/log-format#lines-worth-searching-for) shows. On a log of an HMP run that pattern matched no line, so the label is `0 m/c` and there are no marks for the start of each major cycle. The pattern for the peak residual does match. The plot itself was not seen on a display.

### `fits2png.py`

Draws a FITS image with the `aplpy` package, which an install of DDFacet does not provide; without it the script stops at import with `No module named 'aplpy'`. It also imports `findrms` and `rad2hmsdms` as top-level modules, which needs `DDFacet/ToolsDir` on the Python path. It takes the image and an optional padding factor, 1.4 by default; in the code it saves `<image>.pdf`. No run was possible here, so this entry rests on the code.

### `grepall.py`

A small helper in `DDFacet/Other` for developers. It prints the `grep` command it runs, and searches the files of a given extension under the working directory. Run: `python $DDF/Other/grepall.py <text> <extension>`.

## See also

- [SkyModel commands](/ddfacet/reference/skymodel-commands): masks, catalogues and sky models.
- [DDF.py options](/ddfacet/reference/ddf-options): the imager.
- [File formats](/ddfacet/reference/file-formats): the files these programs read.
- [Source layout](/ddfacet/reference/source-layout): where these programs sit in the tree.
