---
title: "DDF.py options"
---

*Reference · [DDFacet reference](/ddfacet/reference) · [DDFacet](/ddfacet)*

This page describes every option of `DDF.py`, the imager of DDFacet, in version 1.0.0.0 of this tree (`HackathonRennes_June26_Adastra_CI`, commit
`9342496d`). It gives what an option does, its default value and the form of its value. [Parset syntax](/ddfacet/reference/parset-syntax) describes how settings
reach the program.

Descriptions come from reading how the code uses each option. They differ in places from the text that `DDF.py --help` prints, and an entry says so
where the difference matters. Defaults, types and value forms were compared with the program's parser and with its `--help` output. Options whose
route needs a library or a telescope that was not available are marked as resting on the code.

## The sections

Options are grouped in sections. In a *parset*, the parameter file of DDFacet, an option is written `Option = value` under a `[Section]` heading. On
the command line the same option is `--Section-Option=value`.

```ini
[Output]
Name = myimage
```

```text
--Output-Name=myimage
```

| Section | Covers | Options |
|---|---|---|
| [`Data`](#section-data) | the visibilities to read | 7 |
| [`Predict`](#section-predict) | writing model visibilities | 7 |
| [`Selection`](#section-selection) | choosing the data | 12 |
| [`Output`](#section-output) | what to do, and what to write | 9 |
| [`SPIMaps`](#section-spimaps) | spectral index maps | 1 |
| [`Image`](#section-image) | size and position of the image | 7 |
| [`Facets`](#section-facets) | cutting the image into facets | 14 |
| [`Weight`](#section-weight) | visibility and imaging weights | 12 |
| [`RIME`](#section-rime) | the transforms between image and visibilities | 8 |
| [`CF`](#section-cf) | the convolution functions | 4 |
| [`Comp`](#section-comp) | compression | 7 |
| [`Parallel`](#section-parallel) | processes and processors | 4 |
| [`Cache`](#section-cache) | keeping results between runs | 17 |
| [`Beam`](#section-beam) | the station beam | 24 |
| [`Freq`](#section-freq) | frequency bands | 4 |
| [`DDESolutions`](#section-ddesolutions) | applying calibration solutions | 15 |
| [`PointingSolutions`](#section-pointingsolutions) | pointing offsets | 2 |
| [`Deconv`](#section-deconv) | deconvolution | 13 |
| [`Mask`](#section-mask) | deconvolution masks | 6 |
| [`Noise`](#section-noise) | the noise map | 2 |
| [`HMP`](#section-hmp) | hybrid matching pursuit | 13 |
| [`Hogbom`](#section-hogbom) | Högbom CLEAN | 2 |
| [`WSCMS`](#section-wscms) | multi-scale CLEAN | 25 |
| [`Montblanc`](#section-montblanc) | direct Fourier prediction | 6 |
| [`SSDClean`](#section-ssdclean) | the SSD deconvolution mode | 13 |
| [`SSD2`](#section-ssd2) | the SSD2 deconvolution mode | 5 |
| [`SSD3`](#section-ssd3) | the SSD3 deconvolution mode | 22 |
| [`MultiSliceDeconv`](#section-multislicedeconv) | the MultiSlice deconvolution mode | 4 |
| [`GAClean`](#section-gaclean) | the genetic algorithm of the SSD family | 13 |
| [`MORESANE`](#section-moresane) | the PyMORESANE library | 5 |
| [`Log`](#section-log) | logging | 3 |
| [`Debug`](#section-debug) | debugging | 9 |
| [`Misc`](#section-misc) | miscellaneous | 6 |
| [`katdal`](#section-katdal) | MeerKAT archive data | 1 |

Total: 302 options.

## How to read an entry

Each section starts with the notions its options rely on. A table then gives the facts of each option, and a list explains what each one does. The
table has four columns: **Option** is the name on the command line; **Default** is the value the parser gives when nothing sets the option, with
`(empty)` for empty text and `None` for not set; **Type** is `str`, `int`, `float`, `bool`, or `auto`, where `auto` means the option declares no
type and DDFacet guesses from how the value is written, as [Parset syntax](/ddfacet/reference/parset-syntax#how-a-value-is-interpreted) explains; **Value in
`--help`** is the form `--help` prints after the option. A list such as `Dirty\|Clean\|Predict\|PSF` gives expected values, which DDFacet does not
enforce; `(none)` means no form is declared and `--help` shows a name made from section and option; `(parset only)` marks the one option with no
command-line form. The table mirrors the parser: comments on continuation lines of `DefaultParset.cfg` are dropped before attributes are read, so
some old metavars, types and option lists no longer appear.

An option of type `bool` takes `0` or `1`; an entry says "when set to `1`" for it, and "when non-zero" or "when `True`" for an `auto` option that
acts the same way. An entry that starts with **No effect** describes an option the code accepts and ignores; [Options with no
effect](#options-with-no-effect) lists them together.

## Section `Data`

A *Measurement Set* (MS) is the directory in which an observation is stored: a table with one row per baseline and time step, each row holding
complex *visibilities* per frequency channel and *correlation* (XX, XY, ...). Versions may sit in columns such as `DATA` and `CORRECTED_DATA`. A
*chunk* here is a span of observing time loaded at once; smaller chunks need less memory and read the disk more often.

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--Data-MS` | (empty) | `auto` | `MS(s)` |
| `--Data-ColName` | `CORRECTED_DATA` | `str` | `COLUMN` |
| `--Data-ChunkHours` | `0` | `auto` | `N` |
| `--Data-ChunkRows` | `0` | `auto` | (none) |
| `--Data-Sort` | `False` | `bool` | `0\|1` |
| `--Data-Dask` | `False` | `bool` | `0\|1` |
| `--Data-ApplyJonesCorr` | `None` | `auto` | (none) |

- **`--Data-MS`** names the Measurement Set or Sets to image; if empty the run stops with "--Data-MS not specified, can't continue.". A value is a
  path, comma-separated list, `.txt` file of paths, or `.pickle` list; wildcards are expanded and sorted. Under MPI it must be a text file (the
  first process opens it), and each process needs at least one MS or stops with "You have at least one MPI Process with no MS files". Suffixes
  `//D<x>` choose `DATA_DESC_ID` and `//F<y>` choose `FIELD_ID`, with `<x>` a number, Python range `0:16` (end excluded), inclusive range `0~15`, or
  `*` (e.g. `foo.MS//D*//F0:2`); otherwise `--Selection-DDID` and `--Selection-Field` apply. A suffix ending `_DATA` (e.g. `//MODEL_DATA`) reads
  that column instead of `--Data-ColName`. A colon marks `host:path`: only that host loads the MS, and a list cannot mix both forms.
- **`--Data-ColName`** names the column of visibilities to image. An MS usually holds `DATA`, and calibration software writes `CORRECTED_DATA`, the
  default here; the run fails if the column is missing. A value `A-B` subtracts column `B` from column `A` on read, and further `-C` terms subtract
  more, so `CORRECTED_DATA-MODEL_DATA` images what remains once a model is removed.
- **`--Data-ChunkHours`** sets chunk length in hours of observing time: `0` makes the whole MS one chunk, and a non-zero value requires `TIME` in
  increasing order or the run stops. A value ending `Gb`, such as `100Gb`, sets a memory target converted to hours from the MS station, channel and
  correlation counts at 8 bytes per visibility, counting every baseline and autocorrelation; flags, weights and intermediates come on top.
- **`--Data-ChunkRows`** sets the chunk length in rows and is read only with `--Data-Dask=1`. `0` leaves chunking to `--Data-ChunkHours`; a positive
  value overrides it; `-1` keeps the stored dataset's chunks, which `zarr` and `katdal` require (they refuse any other value).
- **`--Data-Sort`** reorders the rows of each chunk by baseline and time when set to `1`; DDFacet restores the original order before writing to the
  MS. `--help` says this usually speeds up processing; sorting itself takes time at each read.
- **`--Data-Dask`** reads data through the optional dask-ms library instead of casacore when set to `1`, and can open `zarr` and `katdal` stores. It
  needs the optional dependency group `alternate-data-backends` and refuses `--Selection-TaQL`. Without the library each start prints
  "Dask-MS alternative backend not available", harmless while this is `0`. Rests on the code: not run for this page.
- **`--Data-ApplyJonesCorr`** corrects visibilities on read with a solution file: it takes the Jones matrices of the file's first direction, inverts
  them and applies the inverses. A *Jones matrix* is the 2 by 2 complex matrix describing how one station alters the signal. The value is a solution
  name or path resolved as `--DDESolutions-DDSols`. This corrects the data as a whole for one direction; the DDE route is `--DDESolutions-DDSols`.

## Section `Predict`

To *predict* is to compute the visibilities a sky model would produce, by running imaging backwards; the result can go to an MS column.
`--Output-Mode=Predict` does only this. *Model* here means the sky model, not a telescope model. The `--help` heading of this section is `Predict`.

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--Predict-ColName` | `None` | `str` | `COLUMN` |
| `--Predict-MaskSquare` | `None` | `auto` | (none) |
| `--Predict-FromImage` | `None` | `str` | `IMAGE` |
| `--Predict-InitDicoModel` | `None` | `str` | `FILENAME` |
| `--Predict-Overwrite` | `True` | `bool` | `0\|1` |
| `--Predict-InjectNoise` | `0` | `auto` | (none) |
| `--Predict-SkipAlreadyDone` | `0` | `auto` | (none) |

- **`--Predict-ColName`** names the MS column for predicted visibilities. DDFacet adds the column if missing, with the description of
  `--Data-ColName`; an existing column is overwritten. `--Output-Mode=Predict` requires it and stops with "--Predict-ColName must be set" otherwise.
  In `Clean` mode a set value writes the model of the last major cycle; in `Dirty`, with `--Predict-InitDicoModel`, it writes that model's
  visibilities.
- **`--Predict-MaskSquare`** zeroes part of the model before a prediction, in `Predict` mode only. The value is `[M,N]`: `N` is the side of a
  central square in pixels, rounded to a fast Fourier size. `M=0` zeroes the model inside and predicts only outside; `M=1` zeroes outside. The
  resulting model is written to `<Output-Name>.cutsq.model.fits`. The parser drops the `#metavar:IMAGE` comment line, so `--help` prints no value
  form; the value is this pair.
- **`--Predict-FromImage`** takes the prediction model from a four-axis FITS image in place of a DicoModel, in `Predict` mode. Pixels hold flux
  density per pixel, as in `<name>.app.model.fits`. Different frequency plane counts take the first planes or repeat the first; another spatial size
  is adapted to `--Image-NPix` with `ClassAdaptShape`. A file without four axes stops the run. In multifield runs it stops with
  `--Predict-FromImage is not supported in multifield mode, use --Predict-InitDicoModel`.
- **`--Predict-InitDicoModel`** loads an earlier *DicoModel* file ([File formats](/ddfacet/reference/file-formats)). `Predict` mode predicts it; `Clean` subtracts
  it before the first minor cycle and resumes; `Dirty` gives its residual image. Its algorithm must match `--Deconv-Mode`, else
  `NotImplementedError`; its reference frequency replaces the data's; in `Dirty` it must match the image size. If `--Output-Name` equals the file's
  base name, `.continue` is added to output names.
- **`--Predict-Overwrite`** **No effect.** The test that read this option is commented out in the code. An existing column named by
  `--Predict-ColName` is always overwritten; to protect a column, name another one.
- **`--Predict-InjectNoise`** adds noise to visibilities written to an MS column. Only `Diam:30m` (station diameter) acts; the final `m` is
  required, else `ValueError` ("Predict.InjectNoise diameter must end with 'm' (meters)"). With `T_sky = 60 (nu/300 MHz)^-2.55` K and
  `A = pi (D/2)^2`, `SEFD = 2 k_B T_sky / A` per channel and `sigma = SEFD / sqrt(2 dt dnu)` per visibility is added independently to real and
  imaginary parts.
- **`--Predict-SkipAlreadyDone`** skips chunks already predicted with identical settings when non-zero and when `--Predict-ColName` is set. Each
  column write saves the whole configuration in `<MS>/Predict_<column>_ck<chunk>.pickle` inside the MS directory; the option compares that file with
  the current configuration, covering every option including `--Output-Name`, and does not inspect the column contents.

## Section `Selection`

These options narrow the data. *Row and channel selection* (`--Selection-Field`, `--Selection-DDID`, `--Selection-TaQL`, `--Selection-ChanStart`,
`--Selection-ChanEnd`, `--Selection-ChanStep`) decides what is read; the other options read the data and flag part in memory, without changing the
MS `FLAG` column. DDFacet always flags autocorrelations, non-numeric visibilities, all correlations of a visibility when one is flagged, and a
station with more than 90 % flagged data.

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--Selection-Field` | `0` | `int` | `FIELD` |
| `--Selection-DDID` | `0` | `int` | `DDID` |
| `--Selection-TaQL` | (empty) | `str` | `TaQL` |
| `--Selection-ChanStart` | `0` | `int` | `N` |
| `--Selection-ChanEnd` | `-1` | `int` | `N` |
| `--Selection-ChanStep` | `1` | `int` | `N` |
| `--Selection-FlagAnts` | (empty) | `auto` | `ANT,...` |
| `--Selection-UVRangeKm` | `[0, 2000]` | `auto` | `KM_MIN,KM_MAX` |
| `--Selection-TimeRange` | (empty) | `auto` | (none) |
| `--Selection-TimeRangeFromStartMin` | (empty) | `auto` | (none) |
| `--Selection-DistMaxToCore` | (empty) | `auto` | `KM` |
| `--Selection-AutoFlagNyquist` | `0` | `auto` | (none) |

- **`--Selection-Field`** gives the `FIELD_ID` to read for an MS named without a `//F` suffix. A *field* is a region of sky observed; an MS may hold
  several.
- **`--Selection-DDID`** gives the `DATA_DESC_ID` to read for an MS named without a `//D` suffix.
- **`--Selection-TaQL`** adds a TaQL condition (casacore query language, e.g. `ANTENNA1<10`) ANDed with field and `DATA_DESC_ID` selection; failing
  rows are not read. With `--Data-Dask=1` a non-empty value stops with "TaQL support not available with dask-ms". On an MS with one field and one
  `DATA_DESC_ID` it fails in this version: the first query part is dropped, leaving a stray `&&`, and the run stops with "Error in TaQL command".
  Use `--Selection-FlagAnts` for stations and `--Selection-TimeRangeFromStartMin` for time.
- **`--Selection-ChanStart`** gives the first channel to read, counted from zero. Together with the next two options it forms the Python slice
  `[ChanStart:ChanEnd:ChanStep]` applied to the channels of every MS.
- **`--Selection-ChanEnd`** gives the end of the channel slice; the channel with this number is excluded. `-1` means up to and including the last
  channel.
- **`--Selection-ChanStep`** gives the step; `2` reads every second channel. Skipped channels are left out, not averaged in.
- **`--Selection-FlagAnts`** flags stations by name. The value is one text or a comma-separated list, and each item is matched as part of the
  station name: `RS` flags every station whose name holds these letters, and `CS017LBA` flags that one.
- **`--Selection-UVRangeKm`** keeps visibilities whose projected baseline length `sqrt(u^2+v^2)` lies between the two limits in kilometres and flags
  the rest; the limits do not depend on frequency. The default flags baselines longer than 2,000 km.
- **`--Selection-TimeRange`** is meant to keep data between two UTC times given as two comma-separated values in a form casacore's quanta accept. In
  this version a run with this option stops with `AttributeError: module 'datetime' has no attribute 'utcfromtimestamp'` because of a wrong import;
  use `--Selection-TimeRangeFromStartMin`.
- **`--Selection-TimeRangeFromStartMin`** keeps a span given as two numbers of minutes, `[t0,t1]`, and flags the rest. The minutes count from the
  first time of each chunk, so with `--Data-ChunkHours` the span repeats per chunk; a row is kept when its time since that start is at least `t0`
  and less than `t1`. The description printed by `--help`, "In minutes before start of obs.", is wrong on both counts.
- **`--Selection-DistMaxToCore`** flags stations farther than this many kilometres from the centre of the array. The centre is the median of the
  station positions and the distance is measured in three dimensions; this removes the longest baselines of an array with a dense core.
- **`--Selection-AutoFlagNyquist`** flags visibilities a pixel size cannot represent when non-zero: `(u,v)` distance in wavelengths above one third
  of the inverse pixel size, tested per channel, with the flagged fraction in the log. At `0` the test does not run and no warning about
  undersampled baselines is printed.

## Section `Output`

This section sets what a run does (`--Output-Mode`), the base name of what it writes (`--Output-Name`) and which images it writes. [Output
products](/ddfacet/reference/output-products) lists every file with the letter code that asks for it.

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--Output-Mode` | `Clean` | `auto` | `Dirty\|Clean\|Predict\|PSF` |
| `--Output-Clobber` | `False` | `bool` | `0\|1` |
| `--Output-Name` | `image` | `str` | `BASENAME` |
| `--Output-ShiftFacetsFile` | `None` | `auto` | (none) |
| `--Output-RestoringBeam` | `None` | `auto` | (none) |
| `--Output-Also` | (empty) | `str` | `CODES` |
| `--Output-Cubes` | (empty) | `str` | `CODES` |
| `--Output-Images` | `DdPAMRIikemz` | `auto` | (none) |
| `--Output-StokesResidues` | `I` | `auto` | (none) |

- **`--Output-Mode`** selects what the run does: `Dirty` makes the dirty image, `PSF` the point spread function, `Clean` both and then deconvolves,
  `Predict` writes model visibilities to an MS column. The code also reads `Subtract` (as `Predict`, also reading `--Data-ColName`),
  `RestoreAndShift` (`NotImplementedError`) and `CleanMinor` (`TypeError` after the first major cycle). The value is not validated: other words read
  settings, lay out facets, write layout files and build convolution functions, do no imaging and report success with exit status 0.
- **`--Output-Clobber`** allows the run to overwrite its input parset, and can only be set on the command line. DDFacet writes the settings it used
  to `<Output-Name>.parset`; if that is the file it was given, it refuses to start unless this is set. Images are not protected: each run overwrites
  any file of the same name.
- **`--Output-Name`** gives the base name of every output file, for example `image` gives `image.app.restored.fits`. The value may hold a directory,
  which DDFacet creates if missing, one level deep at most.
- **`--Output-ShiftFacetsFile`** **No usable effect.** This file gives the astrometric correction per facet of `RestoreAndShift`, and that mode
  stops with `NotImplementedError("RestoreAndShift: Remnant mount not implemented yet")` before reading it.
- **`--Output-RestoringBeam`** forces the *restoring beam*, the Gaussian convolving the model in the restored image; without it DDFacet fits a
  Gaussian to the PSF main lobe. `None` takes the fitted PSF; one number gives a circular beam of that FWHM in arcseconds; `[bmaj,bmin,pa]` gives
  widths in arcseconds and position angle in degrees; `circular` makes the fitted PSF circular with FWHM = `(maj+min)/2` per band.
- **`--Output-Also`** adds images to those named by `--Output-Images`. The value is a string of letter codes and `all` asks for everything; for
  example `--Output-Also=r` adds the apparent residual image to the default set.
- **`--Output-Cubes`** asks for cube versions of images, one plane per band of `--Freq-NBand` instead of the band average. The value is letter
  codes, `all` for all; `--help` limits the codes to `MmRrIi`, and the code also honours `CcDdNPpSs` ([Output products](/ddfacet/reference/output-products)).
- **`--Output-Images`** names images to write as letter codes, replacing the default set; `all` asks for everything and [Output
  products](/ddfacet/reference/output-products) lists each code. The default `DdPAMRIikemz` holds `R` and no `r`, so a default run writes no
  `<name>.app.residual.fits`. Intrinsic upper-case images, needing a beam or solutions, are skipped when neither applies. The `--help` description
  differs from the code: mixed-scale restored is `x`, not `X`; the PSF accepts `p` as well as `P`; `g` does nothing.
- **`--Output-StokesResidues`** asks for residual images in other Stokes parameters (I total, Q and U linear, V circular). After a Stokes I run,
  DDFacet grids the final residual visibilities once more into these products if `r` or `R` is requested and this differs from `--RIME-PolMode`;
  deconvolution stays on Stokes I. With another `--RIME-PolMode` it is ignored with
  "Warning: Performing polarization CLEAN. Will not output Stokes residuals". `--help` shows no list; `DefaultParset.cfg` names `I`, `IQ`, `IV`,
  `QU`, `IQUV`, unchecked.

## Section `SPIMaps`

The *spectral index* α says how the brightness of a source changes with frequency ν, in the law `S ∝ ν^α`. A spectral index map holds one such
number per pixel. It is written when `A` is among the output images and there are several frequency bands.

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--SPIMaps-AlphaThreshold` | `15` | `int` | `N` |

- **`--SPIMaps-AlphaThreshold`** sets where the spectral index is fitted: at pixels of the model brighter than this number times the rms of the
  final residual image. It is read by the `Hogbom`, `WSCMS` and `WSCMS2` modes only; other modes compute their map from their model components and
  ignore it.

## Section `Image`

A *pixel* covers a small square of sky whose size is the *cell*; a common rule gives three or more pixels across the smallest detail the longest
baseline resolves. The image is a flat projection tangent at the *phase centre*; *rephasing* moves that centre by applying a rotation to the
visibilities.

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--Image-NPix` | `5000` | `auto` | `NPIX` |
| `--Image-Cell` | `5.0` | `auto` | `ARCSEC` |
| `--Image-PhaseCenterRADEC` | `auto` | `auto` | (none) |
| `--Image-ExcludeMSMargin` | `None` | `auto` | (none) |
| `--Image-ImageCenterRADEC` | `None` | `auto` | (none) |
| `--Image-SidelobeSearchWindow` | `200` | `auto` | (none) |
| `--Image-MultiFieldFile` | `None` | `auto` | (none) |

- **`--Image-NPix`** sets the image size in pixels. One number gives a square image and `[nx,ny]` a rectangular one. DDFacet moves each number to
  the closest odd size that its Fourier transforms handle fast, so `720` becomes `729`; the log line `Main field` gives the final size. This
  rounding matters to any file that must match the image, such as a mask.
- **`--Image-Cell`** sets the pixel size in arcseconds. One number gives square pixels and `[dx,dy]` rectangular ones; `--Deconv-Mode=WSCMS` expects
  one number.
- **`--Image-PhaseCenterRADEC`** rephases visibilities to another phase centre. `auto` (default): MSs sharing a centre are not rephased; different
  centres are rephased to `(min+max)/2` in RA and Dec, written in the DicoModel, with an image size suggested. `align` rephases to the first MS's
  centre. `[HH:MM:SS,DD:MM:SS]` gives the centre; empty or `None` does not rephase. Predicted visibilities are moved back to the original centre
  before writing.
- **`--Image-ImageCenterRADEC`** centres the image elsewhere than the phase centre, without rephasing. The pair `[HH:MM:SS,DD:MM:SS]` gives the
  centre, with right ascension in hours and declination in degrees. The image stays on the plane tangent at the phase centre, so it is cut
  off-centre from that plane.
- **`--Image-SidelobeSearchWindow`** sets the size in pixels of the box, centred on the PSF main lobe, in which DDFacet fits the PSF and looks for
  its highest sidelobe. A *sidelobe* is a secondary peak of the PSF.
- **`--Image-ExcludeMSMargin`** drops MSs whose pointing centre is outside the image (`NPix x Cell` around the centre, or outside every field with
  `--Image-MultiFieldFile`) grown by this many primary-beam FWHMs per side, with FWHM = 1.02 lambda/D at the centre frequency and D from
  `ANTENNA::DISH_DIAMETER` or a telescope table. `None` keeps all; `0` is the edge; `>0` keeps pointings up to that many FWHMs outside; `<0` also
  excludes pointings closer to the edge. It applies in all modes, after `--Image-PhaseCenterRADEC=auto` is resolved. The MSs used go to
  `<Output-Name>.mslist.txt`, which replaces `--Data-MS` when some are excluded; no MS in the box stops the run.
- **`--Image-MultiFieldFile`** images several regions in one run. The value is a `.txt` file with one region per line (`ra`, `dec`, `FOVarcsec` in
  arcseconds; `#` lines and blanks skipped), or another extension read as CSV with `RA` and `DEC` in degrees. Each region takes its size from
  `FOVarcsec`, else `--Image-NPix`, and its own centre. `--Output-Name` becomes a directory; images are
  `<Output-Name>/image_Field<i>.<product>.fits`. In Clean mode only `--Deconv-Mode SSD3` is supported, else `NotImplementedError`; multifield
  refuses `--Cache-Remnant`, `--Beam-Smooth` with a beam and `--RIME-ForwardMode Montblanc`.

## Section `Facets`

A *facet* is a piece of the image small enough to treat as flat and share one calibration correction; facets are imaged on their own and stitched. A
*tessel* is a cell of the Voronoi tessellation around one calibration direction. The layout comes from the first that applies: `--Facets-CatNodes`,
a solution file in `--DDESolutions-DDSols`, or a grid from `--Facets-NFacets`. [Facets](/ddfacet/explanation/facets) explains the method.

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--Facets-NFacets` | `3` | `int` | `N` |
| `--Facets-CatNodes` | `None` | `auto` | (none) |
| `--Facets-DiamMax` | `180.0` | `float` | `DEG` |
| `--Facets-DiamMin` | `0.0` | `float` | `DEG` |
| `--Facets-MixingWidth` | `10` | `auto` | (none) |
| `--Facets-SinglePSF` | `0` | `auto` | (none) |
| `--Facets-PSFOversize` | `1.0` | `float` | `X` |
| `--Facets-PSFFacets` | `0` | `int` | `N` |
| `--Facets-Padding` | `1.7` | `float` | `FACTOR` |
| `--Facets-Circumcision` | `0` | `auto` | `N` |
| `--Facets-FluxPaddingAppModel` | `None` | `auto` | (none) |
| `--Facets-FluxPaddingScale` | `2.0` | `auto` | (none) |
| `--Facets-SkipTh` | `0.0` | `auto` | (none) |
| `--Facets-SkipPower` | `Weighted` | `auto` | `Beam\|Jones\|Weighted` |

- **`--Facets-NFacets`** sets the number of facets along each side of a regular grid, so `3` gives nine facets on a square image. It is used only
  when neither `--Facets-CatNodes` nor `--DDESolutions-DDSols` gives directions.
- **`--Facets-CatNodes`** gives the directions of the facets in an `.npy` catalogue file with fields `ra` and `dec` in radians (see [File
  formats](/ddfacet/reference/file-formats)). The text value `Single` or `FieldBased` puts one direction at the centre of the image. If solutions are given too, the
  log warns that the two may have different clusterings.
- **`--Facets-DiamMax`** sets the largest facet size in degrees; larger facets are cut into smaller ones.
- **`--Facets-DiamMin`** sets the smallest facet size in degrees; smaller facets are merged into a neighbour.
- **`--Facets-MixingWidth`** sets the standard deviation in pixels of the Gaussian that blends adjacent facets along their edges.
- **`--Facets-SinglePSF`** replaces the PSFs of all facets by that of the central facet when non-zero, ignoring the variation of the PSF across the
  field.
- **`--Facets-PSFOversize`** makes the PSF larger than the facet by this factor. `2` gives a PSF twice as wide, avoiding cuts to its sidelobes, and
  costs more memory and a separate convolution function cache.
- **`--Facets-PSFFacets`** **No effect.** Any non-zero value is reset to `0`, with the log line "the PSFFacets version is currently not supported".
  There is always one PSF per image facet, unless `--Facets-SinglePSF` is set.
- **`--Facets-Padding`** grows each facet before its Fourier transform: a padded facet has a finer grid, keeping aliasing from sources outside the
  facet low. `1.7` widens the facet 1.7 times; grid memory grows with the square of this factor; the padded size is at least 513 pixels.
- **`--Facets-Circumcision`** is meant to set, in pixels, the size to which each PSF is cropped when facet PSFs are assembled into the variable-PSF
  cube. `0` computes it from the padded facet size and `--Facets-Padding`; in this version any other value stops the run when the PSF is assembled
  with an `UnboundLocalError` on `NPixMin_x`. It is a debugging option.
- **`--Facets-FluxPaddingAppModel`** gives an apparent model image or cube whose facet fluxes set extra padding for bright facets; padding per facet
  follows `--Facets-FluxPaddingScale`, and average facets keep `--Facets-Padding`.
- **`--Facets-FluxPaddingScale`** scales bright-facet padding with `--Facets-FluxPaddingAppModel`: a facet gets this number times `--Facets-Padding`
  times the ratio of its flux excess over the median to the largest flux, never below `--Facets-Padding`.
- **`--Facets-SkipTh`** skips gridding and degridding of a facet for a chunk where it is almost out of the beam, as in mosaics: the mean Jones power
  is compared with the square of this value. `0` skips nothing; if no pointing of a facet passes, nothing is skipped for it.
- **`--Facets-SkipPower`** chooses how the per-(facet, MS-chunk) Jones power is estimated before any gridding: `Beam` uses the beam model only with
  uniform weights (cheapest); `Jones` the beam and DDE solutions with uniform weights; `Weighted` the beam and solutions weighted by the imaging
  weights and flags as the gridder applies them (one extra pass over cached weights). Other values raise `ValueError`.

## Section `Weight`

Each visibility has a *statistical weight* in the MS; an *imaging weight* is computed to trade sensitivity for resolution. *Natural* weighting uses
statistical weights only; *Uniform* evens density on the `(u,v)` plane; *Briggs* (robust) moves between them.
[Weighting](/ddfacet/explanation/weighting) explains the method.

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--Weight-ColName` | `WEIGHT_SPECTRUM` | `auto` | `COLUMN` |
| `--Weight-Mode` | `Briggs` | `auto` | `Natural\|Uniform\|Robust\|Briggs` |
| `--Weight-MFS` | `True` | `bool` | `0\|1` |
| `--Weight-Robust` | `0.0` | `float` | `R` |
| `--Weight-JonesPowerReweight` | `0.0` | `float` | `ALPHA` |
| `--Weight-SuperUniform` | `1.0` | `float` | `X` |
| `--Weight-OutColName` | `None` | `str` | `COLUMN` |
| `--Weight-EnableSigmoidTaper` | `0` | `auto` | (none) |
| `--Weight-SigmoidTaperInnerCutoff` | `0.0` | `auto` | (none) |
| `--Weight-SigmoidTaperOuterCutoff` | `0.0` | `auto` | (none) |
| `--Weight-SigmoidTaperInnerRolloffStrength` | `0.5` | `auto` | (none) |
| `--Weight-SigmoidTaperOuterRolloffStrength` | `0.5` | `auto` | (none) |

- **`--Weight-ColName`** names where statistical weights are read: `WEIGHT_SPECTRUM` (per channel), `WEIGHT` (per row, averaged over correlations),
  or a list such as `[WEIGHT_SPECTRUM,IMAGING_WEIGHT]` with multiplied weights. `.zarr` reads a zarr column; `.npy` is meant to read an array and in
  this version stops with a `TypeError` on a slice index; a FITS file holds a dynamic weight spectrum for variable sources, a negative weight
  swapping cross-polarisation signs (rests on the code: not run for this page); `Lucky_kMS`, with `--DDESolutions-DDSols`, reads weights killMS
  wrote beside its solutions.
- **`--Weight-Mode`** chooses the imaging weighting. `Natural`, `Uniform` and `Briggs` have the meanings above, and `Robust` is another name for
  `Briggs`. The value is not sensitive to case.
- **`--Weight-MFS`** sets how uniform and Briggs weights count the data on the `(u,v)` plane: `1` (multi-frequency synthesis) shares one grid among
  all channels; `0` gives each band of `--Freq-NBand` its own grid.
- **`--Weight-Robust`** sets the balance of Briggs weighting, from `-2` (close to uniform) to `2` (close to natural); it has no effect with other
  modes.
- **`--Weight-JonesPowerReweight`** multiplies imaging weights by `BB^alpha`, `BB` the squared two-station power of the applied Jones (beam x DDE).
  It is a reweighting, not part of the Jones correction: `alpha>0` suppresses low-gain data at the cost of thermal noise. `0` disables it; the value
  must be finite and >= 0, else `ValueError`. With `--Comp-BDAJones grid` or `both` the Jones at the BDA block centre is used.
- **`--Weight-SuperUniform`** sets the field of view used for counting data on the `(u,v)` plane as a multiple of the image size. A cell of the
  counting grid has size `1/(X FoV)` in wavelengths, so a value below `1` gives larger cells (super-uniform) and above `1` smaller cells
  (sub-uniform).
- **`--Weight-OutColName`** saves the computed imaging weights in a column of this name in the MS; it has no effect in `Predict` mode.
- **`--Weight-EnableSigmoidTaper`** multiplies weights by a *taper*, a smooth function of `(u,v)` distance, when non-zero: a pair of sigmoid curves
  suppressing data below an inner and above an outer distance. The `type:bool` text in its comment has no `#`, so no type is declared; the option is
  `auto` with value `0`.
- **`--Weight-SigmoidTaperInnerCutoff`** gives the taper's inner distance in wavelengths; `--help` shows the words `type:float` in this description
  because of a typing slip in `DefaultParset.cfg`.
- **`--Weight-SigmoidTaperOuterCutoff`** gives the outer distance of the taper in wavelengths.
- **`--Weight-SigmoidTaperInnerRolloffStrength`** sets how sharp the inner edge of the taper is: `1` is close to a sharp step and `0` gives a very
  long roll-off.
- **`--Weight-SigmoidTaperOuterRolloffStrength`** sets how sharp the outer edge of the taper is, on the same scale.

## Section `RIME`

RIME is the radio interferometer measurement equation. This section holds low-level settings of the *forward* transform (image to visibilities,
*degridding*/predict) and *backward* transform (visibilities to image, *gridding*). Averaging in time or frequency blurs sources away from the phase
centre: *decorrelation* or *smearing* ([Smearing](/ddfacet/explanation/smearing)).

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--RIME-Precision` | `S` | `auto` | `S\|D` |
| `--RIME-PolMode` | `I` | `auto` | `I\|IQ\|IU\|IV\|IQU\|IQUV` |
| `--RIME-FullMTilde` | `False` | `auto` | (none) |
| `--RIME-FFTMachine` | `FFTW` | `auto` | (none) |
| `--RIME-ForwardMode` | `BDA-degrid` | `auto` | `BDA-degrid\|Classic\|Montblanc` |
| `--RIME-BackwardMode` | `BDA-grid` | `auto` | `BDA-grid\|Classic` |
| `--RIME-DecorrMode` | (empty) | `auto` | (none) |
| `--RIME-DecorrLocation` | `Edge` | `auto` | `Center\|Edge` |

- **`--RIME-Precision`** chooses single (`S`) or double (`D`) precision for the grids and visibilities in the gridder. Stitched images are single
  precision in both cases; the double-precision route needs twice the memory for its grids.
- **`--RIME-PolMode`** sets the Stokes parameters to image: `I`, `IQ`, `IU`, `IV`, `IQU` or `IQUV`; other values stop the run. The MS must hold the
  needed correlations. `HMP`, `SSD`, `SSD2`, `SSD3`, `WSCMS`, `WSCMS2` and `MultiSlice` accept `I` alone; use `Hogbom` for others.
- **`--RIME-FullMTilde`** applies the full image-plane correction, for `IQUV` imaging only; with other values of `--RIME-PolMode` it has no effect.
- **`--RIME-FFTMachine`** chooses the Fourier transform library. `FFTW` uses FFTW (the Fastest Fourier Transform in the West) through `pyfftw`;
  `LAPACK` uses NumPy's transform on the facets and produces no FFTW wisdom files.
- **`--RIME-ForwardMode`** chooses the forward transform: `BDA-degrid` (degridder with baseline-dependent averaging), `Classic` (plain C degridder
  for Stokes I), `Montblanc` (direct Fourier transform via the optional Montblanc library, Stokes I). It also accepts `BDA-degrid-classic`, a C
  version of the first for Stokes I, not listed by `--help`.
- **`--RIME-BackwardMode`** chooses the backward transform: `BDA-grid` is the gridder with baseline-dependent averaging. `Classic`, listed by
  `--help`, stops the run with "unknown --RIME-BackwardMode" (no such branch). The code accepts `BDA-grid-classic`, a C version in single precision,
  not listed by `--help`.
- **`--RIME-DecorrMode`** models decorrelation in the PSF and predict. Terms: `F` frequency, `T` time, `<term>[@<centre>]` with centre `Phase`
  (default) or `AzEl` (`T` only); empty is off, `FT` = `F@Phase,T@Phase`, `FTO` = `F@Phase,T@AzEl`. `--help` mentions only the PSF, but the
  correction reaches gridder and degridder alike. See `DDFacet/Data/DecorrMode.py`.
- **`--RIME-DecorrLocation`** chooses where in a facet decorrelation is estimated: at the `Center`, or at the `Edge` nearest to the phase centre.

## Section `CF`

*Gridding* places each visibility on a regular grid by adding a small pattern around its position, the *convolution function* (CF). Baselines out of
the array plane need a pattern per w, the *w-term*; DDFacet keeps one per *w-plane*. [W-projection](/ddfacet/explanation/w-projection) explains it.

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--CF-OverS` | `11` | `int` | `N` |
| `--CF-Support` | `7` | `int` | `N` |
| `--CF-Nw` | `100` | `int` | `PLANES` |
| `--CF-wmax` | `0` | `auto` | (none) |

- **`--CF-OverS`** sets the oversampling factor: the number of positions per grid cell at which the pattern is tabulated. A higher value is more
  exact and takes more memory.
- **`--CF-Support`** sets the width of the pattern in grid cells for the plain function before the w-term widens it. A higher value is more exact
  and slower.
- **`--CF-Nw`** sets the number of w-planes. `1` turns w-projection off and enables AIPS-style faceting; the log says
  "Disabling W-projection. Enabling AIPS-style faceting".
- **`--CF-wmax`** sets the largest w covered by the w-planes in metres. `0` takes the largest `|w|` of the data (`--help` says it imposes no
  maximum, which is the same). Visibilities with larger w than a non-zero value are left out, so a low value silently removes data.

## Section `Comp`

*Baseline-dependent averaging* (BDA) averages visibilities in time and frequency by an amount that depends on the baseline: short baselines change
slowly and can be averaged more. This shrinks the data and speeds up gridding; too much averaging blurs sources, and *decorrelation* measures that
loss. *Sparsification* throws away a random part of the data in early major cycles, when the model is still coarse. A *major cycle* is one pass
between image and visibilities.

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--Comp-GridDecorr` | `0.02` | `float` | `X` |
| `--Comp-GridFoV` | `Facet` | `auto` | `Full\|Facet` |
| `--Comp-DegridDecorr` | `0.02` | `float` | `X` |
| `--Comp-DegridFoV` | `Facet` | `auto` | `Full\|Facet` |
| `--Comp-Sparsification` | `0` | `auto` | (none) |
| `--Comp-BDAMode` | `1` | `auto` | `1\|2` |
| `--Comp-BDAJones` | `0` | `auto` | (none) |

- **`--Comp-GridDecorr`** sets the largest amplitude loss BDA may cause when gridding, as a fraction (`0.02` allows 2 %). The limit applies to time
  and frequency averaging separately, so a block reaching both loses about twice this value.
- **`--Comp-GridFoV`** sets the area over which that loss is computed when gridding: the `Facet` or the `Full` image; `Full` averages less.
- **`--Comp-DegridDecorr`** sets the same limit for degridding.
- **`--Comp-DegridFoV`** sets the same area for degridding.
- **`--Comp-Sparsification`** gives sparsification factors for the first major cycles: `100,30,10` uses 1/100 of the data in the first cycle, 1/30
  in the second, 1/10 in the third and all from the fourth; `0` disables it. The last major cycle always uses all data, and the first factor also
  applies in `Dirty` and `PSF` modes.
- **`--Comp-BDAMode`** chooses how averaging blocks are computed: `1` or `2`. Mode `2` is faster, and `DefaultParset.cfg` warns of a known problem
  with it, issue #319.
- **`--Comp-BDAJones`** sets how often Jones matrices are applied. `0` applies them per visibility; `grid` has the gridder apply them per BDA block;
  `both` makes the degridder do so too. A per-block correction is faster and less exact when matrices change quickly.

## Section `Parallel`

DDFacet spreads work over a pool of worker processes. *Pinning* a process ties it to one processor core, which keeps its data in nearby memory.

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--Parallel-NCPU` | `0` | `int` | `N` |
| `--Parallel-Affinity` | `1` | `auto` | (none) |
| `--Parallel-MainProcessAffinity` | `disable` | `auto` | (none) |
| `--Parallel-NIOWorkers` | `1` | `auto` | (none) |

- **`--Parallel-NCPU`** sets the number of worker processes. `0` uses all cores of the computer; `1` turns parallelism off. A value above the number
  of cores allowed to the process prints a warning and goes on with fewer.
- **`--Parallel-Affinity`** sets worker pinning: an integer `n` takes every n-th available core (sign ignored); a list such as `0,2,4` names cores.
  `disable` does not turn pinning off in this version: it matches `1`, each worker tied to one of the first available cores, and the log says
  `Worker processes fixed to CPUs`; no value leaves the choice to the operating system. `enable_ht` and `disable_ht` described by `--help` stop with
  "Invalid requested_worker_cpus". Cores come from the allowed set in a container or batch job.
- **`--Parallel-MainProcessAffinity`** **No effect in `DDF.py`.** It is meant to pin the main process to a core number, `auto` for a core workers do
  not use, or `disable`. `DDF.py` builds its pool in `ClassDeconvMachine` with this argument commented out; only a standalone `ClassVisServer`
  without an `APP` passes it on.
- **`--Parallel-NIOWorkers`** sets the number of I/O processes loading data chunks: up to that many chunks are read ahead in parallel, each in
  shared memory until processed. `1` reads one chunk ahead, as before. It is ignored (1) when a column is written back to the MSs
  (`--Predict-ColName`), because writes go through I/O worker 0 and must not overlap the next read.

## Section `Cache`

DDFacet stores expensive results on disk so a later run with the same settings can reuse them. [The cache](/ddfacet/reference/cache) describes the layout and
validity test: a stored copy of the relevant settings is compared; MS and solution file contents are not. Options accept `auto` (reuse when settings
match), `reset` (recompute), `off` (neither read nor write) and `force` (use without comparing).

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--Cache-Reset` | `False` | `bool` | `0\|1` |
| `--Cache-Jones` | `auto` | `auto` | `reset\|auto` |
| `--Cache-SmoothBeam` | `auto` | `auto` | `reset\|auto\|force` |
| `--Cache-Weight` | `auto` | `auto` | `reset\|auto` |
| `--Cache-PSF` | `auto` | `auto` | `off\|reset\|auto\|force` |
| `--Cache-Dirty` | `auto` | `auto` | `off\|reset\|auto\|forcedirty\|forceresidual` |
| `--Cache-VisData` | `auto` | `auto` | `off\|auto\|force` |
| `--Cache-BDA` | `True` | `bool` | `0\|1` |
| `--Cache-LastResidual` | `1` | `auto` | (none) |
| `--Cache-Dir` | (empty) | `auto` | (none) |
| `--Cache-DirWisdomFFTW` | `~/.fftw_wisdom` | `auto` | (none) |
| `--Cache-ResetWisdom` | `False` | `bool` | `0\|1` |
| `--Cache-CF` | `True` | `bool` | `0\|1` |
| `--Cache-HMP` | `False` | `bool` | `0\|1` |
| `--Cache-Remnant` | `False` | `auto` | (none) |
| `--Cache-RemnantMinFreeShm` | `0.5` | `auto` | (none) |
| `--Cache-ModelGrids` | `auto` | `auto` | (none) |

- **`--Cache-Reset`** deletes the cache of each MS at the start when set to `1`. This is the remedy when the contents of an MS changed; it deletes
  the whole directory for all settings.
- **`--Cache-Jones`** **No effect.** No code reads this option. Cached Jones matrices are compared with the settings, and `--Cache-Reset` removes
  them.
- **`--Cache-SmoothBeam`** controls the cached smooth beam of `--Beam-Smooth`, with values `auto`, `reset` and `force`.
- **`--Cache-Weight`** controls the cached imaging weights; `reset` recomputes them, other values compare settings as `auto` does.
- **`--Cache-PSF`** controls the cached PSF, with values `off`, `reset`, `auto` and `force`.
- **`--Cache-Dirty`** controls the cached dirty image (`off`, `reset`, `auto`). `forcedirty` reuses the cached dirty image without comparing
  settings and `forceresidual` reuses the last residual image (see `--Cache-LastResidual`), allowing deconvolution to continue; both stop the run if
  the file is missing.
- **`--Cache-VisData`** caches visibilities and flags as read. `auto` keeps the cache for the run (keyed by process start time), so the MS is read
  once and the cache afterwards; `force` reuses an earlier run's content without comparison; `off` reads the MS each time.
- **`--Cache-BDA`** caches the BDA block mappings when set to `1`.
- **`--Cache-LastResidual`** caches the residual image, at the end of each major cycle by default. `OnlyVeryLast` saves it only at the end of the
  run, which costs less disk traffic; `0` turns it off. This cache is what `--Cache-Dirty=forceresidual` reads.
- **`--Cache-Dir`** sets the directory holding caches. Empty keeps each cache beside its MS in a directory named after it; fast local storage is
  better when the MS is on a network disk, and DDFacet warns if the cache is on NFS (Network File System). A relative path counts from the working
  directory. The parser drops the comment's continuation lines, so `--help` ends this description at "Default is to keep cache next to the MS, but".
- **`--Cache-DirWisdomFFTW`** sets the directory for FFTW *wisdom*: the plans that FFTW measures so later transforms run fast. A leading `~` means
  the home directory; files are named after the processor, so one directory can serve several kinds of computer.
- **`--Cache-ResetWisdom`** **No effect.** No code reads this option. To rebuild the wisdom, delete the directory set by `--Cache-DirWisdomFFTW`.
- **`--Cache-CF`** caches the convolution functions when set to `1`. With many cores, recomputing them can be faster than reading them.
- **`--Cache-HMP`** caches the basis functions of the `HMP` deconvolution mode when set to `1`. With many cores, recomputing them can be faster.
- **`--Cache-Remnant`** keeps some structures in shared memory after the run when `True`, under `/dev/shm/Remnant_<user>/<scope>`. A later run with
  the same cache key mounts them instead of reading disk, and removes a remnant made with other parameters; live runs hold a lock. `CleanSHM.py`
  leaves the directory; `DDF.py -r` lists remnants and `DDF.py -r clean` removes them.
- **`--Cache-RemnantMinFreeShm`** checks free `/dev/shm` at startup: below this fraction, DDFacet removes this user's remnants the run cannot use
  (other MS lists, oldest first; this list's too when `--Cache-Remnant` is off), never a live run's. `0` never removes any.
- **`--Cache-ModelGrids`** keeps the facets' normalised, FFT'd model grids in shared memory for the degridding of a pass, freed at its end; a facet
  is recomputed only when its model changes. `auto` does this only if the grids fit in 80 % of free memory (`/dev/shm` and the node), otherwise each
  degrid job computes its facet grid; `force` does it regardless; `off` disables it.

## Section `Beam`

Here *beam* is the *station beam* (primary beam), the sensitivity of one station across the sky, not the image PSF (*synthesised beam*). Sources
away from the beam centre look fainter. This section chooses a beam model as Jones matrices applied during imaging; *apparent* flux includes it,
*intrinsic* flux has it divided out.

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--Beam-Model` | `None` | `auto` | `None\|LOFAR\|FITS\|GMRT\|ATCA\|NENUFAR\|Everybeam` |
| `--Beam-At` | `facet` | `auto` | (none) |
| `--Beam-PhasedArrayMode` | `A` | `auto` | `A\|AE` |
| `--Beam-ForceScalar` | `False` | `auto` | (none) |
| `--Beam-NBand` | `0` | `int` | `N` |
| `--Beam-CenterNorm` | `False` | `bool` | `0\|1` |
| `--Beam-CutoffFactor` | `0` | `auto` | (none) |
| `--Beam-Smooth` | `False` | `auto` | (none) |
| `--Beam-SmoothNPix` | `11` | `auto` | (none) |
| `--Beam-SmoothInterpMode` | `Linear` | `auto` | (none) |
| `--Beam-FITSFile` | `beam_$(corr)_$(reim).fits` | `auto` | (none) |
| `--Beam-FITSFeed` | `None` | `auto` | `None\|xy\|XY\|rl\|RL` |
| `--Beam-FITSFeedSwap` | `False` | `bool` | `0\|1` |
| `--Beam-DtBeamMin` | `5.0` | `float` | `MIN` |
| `--Beam-FITSParAngleIncDeg` | `5.0` | `float` | `DEG` |
| `--Beam-FITSLAxis` | `-X` | `str` | `AXIS` |
| `--Beam-FITSMAxis` | `Y` | `str` | `AXIS` |
| `--Beam-FITSVerbosity` | `0` | `int` | `LEVEL` |
| `--Beam-FITSFrame` | `altaz` | `auto` | (none) |
| `--Beam-FeedAngle` | `0.0` | `float` | (none) |
| `--Beam-ApplyPJones` | `0` | `auto` | (none) |
| `--Beam-FlipVisibilityHands` | `0` | `auto` | (none) |
| `--Beam-PointingCentre` | `PhaseDir` | `auto` | (none) |
| `--Beam-RotationDirection` | `North2East` | `auto` | (none) |

- **`--Beam-Model`** chooses the beam model; the default leaves the beam out. `LOFAR` computes the LOFAR station beam through EveryBeam, which finds
  the telescope in MS tables. `FITS` reads FITS patterns (see `--Beam-FITSFile`) through optional `meqtrees-cattery`. `GMRT` and `ATCA` use built-in
  models. `NENUFAR` computes the NenuFAR beam, case-insensitively. `Everybeam` calls EveryBeam directly; any value starting with these letters in
  any case selects it. The no-model check is exact comparison with `None`: `none` stops with "Unknown keyword for Beam-Model".
- **`--Beam-At`** chooses where the beam is computed when solutions are applied too: `facet` computes one value per facet, `tessel` one per
  direction of the solutions. Without solutions the beam is computed per facet.
- **`--Beam-PhasedArrayMode`** chooses what the beam of an array of antennas holds. `A` is the array factor alone, the effect of combining the
  antennas; `AE` adds the pattern of the antenna element.
- **`--Beam-ForceScalar`** replaces the beam by the average magnitude of its two diagonal terms when `True`, making it a single real number per
  direction and removing its polarisation and phase. This is useful with a FITS beam known for one polarisation.
- **`--Beam-NBand`** sets the number of frequency bands over which the beam is computed; `0` computes it per MS channel. A small value saves time
  for a slowly varying beam; all models honour it. The `--help` text, "Number of channels over which same beam value is used", is the reverse of
  what it does.
- **`--Beam-CenterNorm`** normalises the beam by its value at the phase centre when set to `1`: each beam matrix is multiplied by the inverse of the
  central one, so the amplitude at the centre becomes 1.
- **`--Beam-CutoffFactor`** sets beam Jones matrices to `1e-6` times the identity beyond `Factor*lambda/D` from the pointing centre, lambda at the
  lowest frequency of each beam band. `D` comes from `ANTENNA::DISH_DIAMETER`, else a telescope table, unless given as `Factor,D` (e.g. `3,13.5`).
  Dishes get a sky circle; phased arrays (LOFAR, NenuFAR and others) get the same radius on the station ground plane, an ellipse elongated by
  `1/sin(elevation)`. `0` disables the cut.
- **`--Beam-Smooth`** computes a *smooth beam* when `True`: the observation's mean beam interpolated from a coarse grid. Apparent images are
  normalised with it instead of the facet piecewise beam; `<name>.SmoothNorm.fits` and `<name>.MeanSmoothNorm.fits` hold it.
- **`--Beam-SmoothNPix`** sets the side of that coarse grid in points; on a rectangular image this is the shorter side.
- **`--Beam-SmoothInterpMode`** chooses the interpolation of the coarse grid: `Linear`, or `Log` for interpolation on the logarithm of the beam. The
  value is not sensitive to case, and other values stop the run.
- **`--Beam-FITSFile`** gives the file pattern of a FITS beam of eight files: real and imaginary parts of the four Jones terms. `$(corr)` or `$(xy)`
  is the Jones term (e.g. `xx`, `rr`), `$(reim)` is `re` or `im`, `$(realimag)` is `real` or `imag`; upper-case variables give upper-case values.
  Labels come from the MS unless `--Beam-FITSFeed` sets them. `unity` applies a unit matrix, useful for `--Beam-ApplyPJones` alone. For mixed
  station types, give JSON files separated by commas; [File formats](/ddfacet/reference/file-formats) lists keys and precedence.
- **`--Beam-FITSFeed`** overrides the correlation labels of the MS for a FITS beam: `xy` for linear feeds or `rl` for circular ones; upper case is
  accepted.
- **`--Beam-FITSFeedSwap`** swaps the feeds, X with Y or R with L, in the file names of a FITS beam when set to `1`.
- **`--Beam-DtBeamMin`** sets the time step of the beam in minutes for all models; the beam is recomputed at this interval. If the solutions hold
  beam times, those are used in place of this step.
- **`--Beam-FITSParAngleIncDeg`** sets a further step for a FITS beam: the beam is also recomputed when the parallactic angle changes by this many
  degrees. The *parallactic angle* is the rotation of the sky seen by an alt-azimuth telescope.
- **`--Beam-FITSLAxis`** names the FITS axis that holds the l direction of a FITS beam; a minus sign means the axis runs the other way.
- **`--Beam-FITSMAxis`** names the FITS axis that holds the m direction of a FITS beam, with the same sign rule.
- **`--Beam-FITSVerbosity`** sets the amount of output from the interpolator of a FITS beam; values above `0` print more.
- **`--Beam-FITSFrame`** gives the beam FITS coordinate frame: `altaz` or `altazgeo` for a pattern turning with parallactic angle, `equatorial` for
  an equatorial mount, `zenith` for a fixed zenith mount. The parser does not check it; an unknown value stops the run with `RuntimeError`.
- **`--Beam-FeedAngle`** adds this offset to the parallactic angle, in degrees, for a FITS beam.
- **`--Beam-ApplyPJones`** derotates the visibilities when non-zero, for a FITS beam sampled in time: it corrects the rotation of the feeds against
  the sky. On an equatorial mount the feeds do not rotate and this must stay off.
- **`--Beam-FlipVisibilityHands`** applies an anti-diagonal matrix when non-zero, for a FITS beam: it swaps X with Y, or R with L, and their hands.
- **`--Beam-PointingCentre`** gives the pointing centre of a FITS beam. `PhaseDir` takes the phase centre of the field; a list
  `J2000,xxhxxmxxs,xxdxxmxxs` gives another direction; other forms stop the run.
- **`--Beam-RotationDirection`** sets the sense of the sky rotation for a FITS beam: `North2East` or `North2West`; other values stop the run.

## Section `Freq`

DDFacet can image several frequency bands at once, which allows a sky model with a spectrum. The *gridding bands* are the planes of the image cube;
the *degridding bands* are the frequencies at which the model is predicted, per MS. Both are ranges of frequency channels.

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--Freq-BandMHz` | `0.0` | `float` | `MHz` |
| `--Freq-DegridBandMHz` | `0.0` | `float` | `MHz` |
| `--Freq-NBand` | `1` | `int` | `N` |
| `--Freq-NDegridBand` | `0` | `int` | `N` |

- **`--Freq-BandMHz`** sets the width of each gridding band in MHz. `0` takes the number of bands from `--Freq-NBand`; a non-zero value overrides
  that option.
- **`--Freq-DegridBandMHz`** sets the width of each degridding band in MHz; `0` takes the number of bands from `--Freq-NDegridBand`.
- **`--Freq-NBand`** sets the number of gridding bands, limited to the number of channels. `1` turns multi-frequency imaging off, and all spectral
  fitting with it.
- **`--Freq-NDegridBand`** sets the number of degridding bands per MS; `0` predicts each channel. It cannot exceed the number of channels of the MS.

## Section `DDESolutions`

A *direction* is a region of sky that calibration treats as one; a *solution* is a Jones matrix for one station, direction, time and frequency. A
*direction-dependent effect* (DDE) differs between directions. This section applies solutions during imaging, facet by facet, as [Applying
corrections](/ddfacet/explanation/applying-corrections) explains; the `--help` heading asks for documentation, so the entries come from the code.
`--help` calls several options here "Deprecated?"; the code reads all of them.

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--DDESolutions-DDSols` | (empty) | `auto` | (none) |
| `--DDESolutions-SolsDir` | `None` | `auto` | (none) |
| `--DDESolutions-GlobalNorm` | `None` | `auto` | (none) |
| `--DDESolutions-JonesNormList` | `AP` | `auto` | (none) |
| `--DDESolutions-JonesMode` | `Full` | `auto` | `Scalar\|Diag\|Full` |
| `--DDESolutions-DDModeGrid` | `AP` | `auto` | (none) |
| `--DDESolutions-DDModeDeGrid` | `AP` | `auto` | (none) |
| `--DDESolutions-ScaleAmpGrid` | `0` | `auto` | (none) |
| `--DDESolutions-ScaleAmpDeGrid` | `0` | `auto` | (none) |
| `--DDESolutions-CalibErr` | `10.0` | `auto` | (none) |
| `--DDESolutions-Type` | `Nearest` | `auto` | `Krigging\|Nearest` |
| `--DDESolutions-Scale` | `1.0` | `auto` | `DEG` |
| `--DDESolutions-gamma` | `4.0` | `auto` | (none) |
| `--DDESolutions-RestoreSub` | `False` | `auto` | (none) |
| `--DDESolutions-ReWeightSNR` | `0.0` | `auto` | (none) |

- **`--DDESolutions-DDSols`** names solutions to apply; empty applies none. `tour` means `killMS.tour.sols.npz` in each MS directory (or under
  `--DDESolutions-SolsDir`), preferring `.zarr` when both exist. A path ending `.npz` or `.zarr` names one file for all MSs. A value holding `.h5`
  names an H5parm as `<file>.h5:<solset>+<solset>/<soltab>+<soltab>`, shell wildcards accepted; without `:` it uses solset `sol000` and soltab
  `tec000`; accepted soltabs are `tec000`, `phase000`, `amplitude000`. A list applies several sets in order; each has one direction or the same
  within 1 arcsecond. [File formats](/ddfacet/reference/file-formats) describes them. Unless `--Facets-CatNodes` is set, solution directions become the facets.
- **`--DDESolutions-SolsDir`** gives a directory holding the solutions in place of the MS directory; DDFacet looks for
  `<SolsDir>/<MS name>/killMS.<name>.sols.npz` and creates the MS subdirectory if missing.
- **`--DDESolutions-GlobalNorm`** divides solutions by a factor computed from themselves to leave mean flux scale unchanged; default none, and a
  list gives one value per file. `MeanAbs` divides by mean amplitude per direction over time, frequency and stations; `MeanAbsAnt` per direction and
  station; `BLBased` derives a factor per station and direction from mean amplitude products over baselines; `SumBLBased` does as `MeanAbs` then
  divides by a per-direction factor from the mean products over all baselines.
- **`--DDESolutions-JonesNormList`** keeps amplitude, phase or both when solutions are read: the value holds `A` and `P`. Without `A` each solution
  is divided by its amplitude; without `P` its phase is set to zero. A list gives one value per file; `--help` calls it deprecated and the code
  reads it.
- **`--DDESolutions-JonesMode`** chooses which Jones elements are applied: `Scalar` (one number), `Diag` (diagonal) or `Full` (whole matrix). Only
  the older C routines read it, those of `--RIME-BackwardMode=BDA-grid-classic` and `--RIME-ForwardMode=BDA-degrid-classic`; the default gridder and
  degridder always apply the whole matrix.
- **`--DDESolutions-DDModeGrid`** chooses what is applied when gridding: amplitude (`A`), phase (`P`) or both (`AP`).
- **`--DDESolutions-DDModeDeGrid`** chooses the same when degridding.
- **`--DDESolutions-ScaleAmpGrid`** damps solution amplitude when gridding, when non-zero, to allow for a position error: it computes
  `a = exp(-2 pi sigma^2 R^2)`, sigma from `--DDESolutions-CalibErr` and `R` the `(u,v)` distance in wavelengths; each Jones amplitude `g` becomes
  `(1-a) + a g`, so short baselines keep the solution and long baselines tend to 1. `--help` calls it deprecated and the code reads it.
- **`--DDESolutions-ScaleAmpDeGrid`** does the same when degridding.
- **`--DDESolutions-CalibErr`** gives sigma for the two options above, in arcseconds; without them it has no effect.
- **`--DDESolutions-Type`** chooses how a facet gets its solution. `Nearest` takes the nearest direction; `Krigging` weights several with the next
  two options: weight `I / (1 + d/d0)^gamma` at distance `d`, with `I` the flux; directions below 20 % of the largest weight are dropped and at most
  three kept.
- **`--DDESolutions-Scale`** gives `d0` of `Krigging`, in degrees.
- **`--DDESolutions-gamma`** gives `gamma` of `Krigging`.
- **`--DDESolutions-RestoreSub`** puts back into the restored image components the model machine subtracted, when `True`; if the mode does not
  support it, the log says "Failed putting back subtracted components" and the run goes on.
- **`--DDESolutions-ReWeightSNR`** lowers visibility weight where solutions change fast between time slots when non-zero: with gain amplitudes
  `g0, g1` and changes `delta0, delta1` over neighbouring slots, the weight is multiplied by `1/(1+R^2)`, with `R` this value times
  `g1 delta0 + g0 delta1`. `--help` calls it deprecated and the code reads it.

## Section `PointingSolutions`

*Pointing offsets* are small errors in where each station really points. This section applies them to the beam during a direct-Fourier prediction,
so it acts only with `--RIME-ForwardMode=Montblanc`. In any other mode the log says
"Montblanc predict not enabled. Will not apply pointing corrections.". This route rests on the code: it was not run for this page.

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--PointingSolutions-PointingSolsCSV` | `None` | `auto` | (none) |
| `--PointingSolutions-InterpolationMode` | `LERP` | `auto` | `LERP` |

- **`--PointingSolutions-PointingSolsCSV`** names a CSV file of pointing solutions that vary in time; the default sets all offsets to zero.
- **`--PointingSolutions-InterpolationMode`** chooses how the offsets are interpolated in time. `LERP`, linear interpolation, is the only value.

## Section `Deconv`

A *dirty image* is the sky blurred by the PSF. *Deconvolution* finds the sources it explains in two loops: a *minor cycle* works on images, finding
peaks and subtracting the PSF; a *major cycle* returns to the visibilities, subtracts the model and makes a new residual image. [Major and minor
cycles](/ddfacet/explanation/major-and-minor-cycles) explains the loop.

A minor cycle stops at the highest of several thresholds, the *stopping flux*: each of `--Deconv-FluxThreshold`, `--Deconv-RMSFactor`,
`--Deconv-PeakFactor`, `--Deconv-PrevPeakFactor` and `--Deconv-CycleFactor` gives one, and `0` turns it off. The log prints them at the start of a
minor cycle. Deconvolution ends when the peak reaches `--Deconv-FluxThreshold`, a minor cycle does nothing or fails, or after
`--Deconv-MaxMajorIter`.

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--Deconv-Mode` | `HMP` | `auto` | `HMP\|Hogbom\|SSD\|WSCMS\|SSD2` |
| `--Deconv-MaxMajorIter` | `20` | `int` | `N` |
| `--Deconv-MaxMinorIter` | `20000` | `int` | `N` |
| `--Deconv-AllowNegative` | `True` | `bool` | `0\|1` |
| `--Deconv-Gain` | `0.1` | `float` | `GAIN` |
| `--Deconv-FluxThreshold` | `0.0` | `float` | `Jy` |
| `--Deconv-CycleFactor` | `0` | `auto` | (none) |
| `--Deconv-RMSFactor` | `0.0` | `float` | `X` |
| `--Deconv-PeakFactor` | `0.15` | `float` | `X` |
| `--Deconv-PrevPeakFactor` | `0.0` | `float` | `X` |
| `--Deconv-NumRMSSamples` | `10000` | `int` | `N` |
| `--Deconv-ApproximatePSF` | `0` | `auto` | (none) |
| `--Deconv-PSFBox` | `auto` | `auto` | (none) |

- **`--Deconv-Mode`** chooses the algorithm: `HMP` (hybrid matching pursuit: scales and spectral indices), `Hogbom` (classic CLEAN with polynomial
  spectrum, the polarisation mode), `SSD` (islands fitted by a genetic algorithm), `SSD2` (with polynomial spectrum), `WSCMS` (multi-scale CLEAN, as
  in WSClean). The code also accepts `SSD3`, `WSCMS2` and any value starting `MultiSlice` ([Deconvolution
  algorithms](/ddfacet/explanation/deconvolution-algorithms)). `SSD`, `SSD2` and `SSD3` deconvolve islands of a mask and need `--Mask-Auto=1` or
  `--Mask-External` (or `--SSD3-UniqueIsland=1`), else a `UserInputError` names the missing mask. All modes except `Hogbom` need `--RIME-PolMode=I`.
- **`--Deconv-MaxMajorIter`** sets the largest number of major cycles. `0` runs no deconvolution: with `--Predict-InitDicoModel` the run subtracts
  that model and writes model, residual and restored images (restored images from a saved model); without it the run makes the dirty image and PSF,
  writes no model or restored image, and reports success.
- **`--Deconv-MaxMinorIter`** sets the largest total number of minor cycle iterations over all major cycles. It applies to `HMP`, `Hogbom`, `WSCMS`
  and `WSCMS2`; the `SSD` family does not iterate on peaks and uses it only as a test at the start of a cycle.
- **`--Deconv-AllowNegative`** lets deconvolution pick negative peaks when set to `1` by searching the absolute value of the image; at `0` it looks
  at positive peaks only, in all modes.
- **`--Deconv-Gain`** sets the *loop gain*, the fraction of a peak that each iteration subtracts; a small value is more careful and slower. It
  applies to `HMP`, `Hogbom`, `WSCMS` and `WSCMS2`. The word *gain* here has no relation to a station gain.
- **`--Deconv-FluxThreshold`** sets an absolute stopping flux in Jy; deconvolution ends when the peak falls below it. All modes honour it.
- **`--Deconv-CycleFactor`** sets a stopping flux from the PSF sidelobe level: with peak `P`, sidelobe level `s` and factor `c`, the threshold is
  `P ((c-1)/4 (1-s) + s)`; `0` turns it off. Around `2.5` is usual and may give very shallow minor cycles; all modes honour it.
- **`--Deconv-RMSFactor`** sets a stopping flux at this number times the rms of the residual at the start of the minor cycle. All modes honour it,
  and `--help` names only three of them.
- **`--Deconv-PeakFactor`** sets a stopping flux at this fraction of the peak at the start of the minor cycle. All modes honour it, and `--help`
  names only three of them.
- **`--Deconv-PrevPeakFactor`** sets a stopping flux at this fraction of the peak at the end of the previous minor cycle; only `HMP` reads it.
- **`--Deconv-NumRMSSamples`** sets how many pixels are drawn to estimate the rms; `0` uses all of them. It applies to `HMP`, `Hogbom`, `WSCMS` and
  `WSCMS2`.
- **`--Deconv-ApproximatePSF`** allows a simpler PSF in sparsified major cycles: while the sparsification factor is above this value the central
  facet PSF serves all facets, speeding the start of an `HMP` major cycle; `0` never does this.
- **`--Deconv-PSFBox`** sets the box where `HMP` subtracts the PSF. `auto` or `sidelobe` takes a box out to a sidelobe, faster, in the manner of
  Clark's CLEAN; `full` subtracts the whole PSF, more exact, in the manner of Högbom's CLEAN (combine with `--Facets-PSFOversize`); an integer gives
  the half-width in pixels.

## Section `Mask`

A *mask* marks pixels where deconvolution may place components (not a bit mask), keeping the algorithm away from noise. Each major cycle's mask is
the union of the external mask, the automatic mask and the previous mask: the `--help` formula
`Mask_{i+1} = ExternalMask | ResidualMask | Mask_{i}`.

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--Mask-External` | `None` | `auto` | `FILENAME` |
| `--Mask-Auto` | `False` | `auto` | (none) |
| `--Mask-AutoRMSFactor` | `3` | `auto` | (none) |
| `--Mask-SigTh` | `10` | `auto` | (none) |
| `--Mask-FluxImageType` | `ModelConv` | `auto` | (none) |
| `--Mask-ThFilterRFI` | `False` | `auto` | (none) |

- **`--Mask-External`** names a FITS image used as a mask; non-zero pixels may be deconvolved. The file needs one header data unit (HDU) and four
  axes, and its size must match the image; the run stops if it is empty.
- **`--Mask-Auto`** builds a mask automatically at each major cycle when `True`. Only `HMP`, `SSD`, `SSD2` and `SSD3` support this; with another
  `--Deconv-Mode` the run stops with "Automasking only supported under HMP and SSD. Use Mask-External instead".
- **`--Mask-AutoRMSFactor`** sets, for the quick deconvolution behind the automatic mask, the stopping flux as a multiple of the rms; it applies to
  `--Noise-BrutalHMP`.
- **`--Mask-SigTh`** sets the threshold of the automatic mask: a pixel enters the mask when it stands above this many times the local noise.
- **`--Mask-FluxImageType`** chooses the image compared with that threshold, when `--Noise-BrutalHMP` is on: `ModelConv` (the convolved model of the
  quick deconvolution) or `Restored` (that model plus the residual).
- **`--Mask-ThFilterRFI`** filters interference out of the residual cube when set: the value is the threshold. RFI (radio frequency interference) is
  man-made signal; the default `False` turns this off.

## Section `Noise`

The automatic mask needs local noise at each pixel. DDFacet estimates it by *minimum statistics*: the lowest value in a box tells the noise level,
because the negative side holds noise and no sources.

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--Noise-MinStats` | `[60, 2]` | `auto` | (none) |
| `--Noise-BrutalHMP` | `True` | `auto` | (none) |

- **`--Noise-MinStats`** gives `[box,step]`: the box size in pixels and the step between positions of the box.
- **`--Noise-BrutalHMP`** runs a quick `HMP` deconvolution when `True` before computing the noise map and takes the map from its restored image,
  removing sources that would raise the estimate. It uses `--Mask-AutoRMSFactor`, loop gain 0.1 and at most 10,000 iterations, and writes
  `<name>.brutalRestored<cycle>.fits` and `<name>.brutalModelConv<cycle>.fits` with code `z`. At `0` with `--Mask-Auto=1` the map comes from the
  residual image and those files are skipped.

## Section `HMP`

`HMP` models the sky with a dictionary of basis functions at several scales and spectral indices, fitting each peak with the combination that best
matches the data. Its implementation is called MSMF in code and logs; in the `SSD` family it also gives the first island estimate.

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--HMP-Alpha` | `[-1.0, 1.0, 11]` | `auto` | `MIN,MAX,N` |
| `--HMP-Scales` | `[0]` | `auto` | `LIST` |
| `--HMP-Ratios` | `['']` | `auto` | (none) |
| `--HMP-NTheta` | `6` | `auto` | `N` |
| `--HMP-SolverMode` | `PI` | `auto` | `PI\|NNLS` |
| `--HMP-AllowResidIncrease` | `0.1` | `auto` | (none) |
| `--HMP-MajorStallThreshold` | `0.8` | `auto` | (none) |
| `--HMP-Taper` | `0` | `int` | (none) |
| `--HMP-Support` | `0` | `int` | (none) |
| `--HMP-PeakWeightImage` | `None` | `auto` | (none) |
| `--HMP-Kappa` | `0` | `auto` | (none) |
| `--HMP-OuterSpaceTh` | `2.0` | `auto` | (none) |
| `--HMP-FractionRandomPeak` | `None` | `auto` | (none) |

- **`--HMP-Alpha`** gives the spectral indices of the dictionary as `[min,max,n]`: `n` values from `min` to `max`. With one frequency band it is
  replaced by a single value of zero.
- **`--HMP-Scales`** lists the full widths at half maximum of the basis functions in pixels; `0` means a delta function, a point source.
- **`--HMP-Ratios`** lists the axis ratios of elongated basis functions; the default list holds no ratio, so all functions are round. With a ratio,
  `--HMP-NTheta` gives the orientations; the ratio `1` is ignored.
- **`--HMP-NTheta`** sets the number of position angles for elongated basis functions; it has no effect without `--HMP-Ratios`.
- **`--HMP-SolverMode`** chooses how the combination is fitted: `PI`, the pseudo-inverse, or `NNLS`, non-negative least squares. The hidden values
  `MatchingPursuit` and `ComplementaryMatchingPursuit` exist in the code.
- **`--HMP-AllowResidIncrease`** sets how far the residual peak may rise, as a fraction, above the lowest one reached in a minor cycle before the
  cycle ends as diverging.
- **`--HMP-MajorStallThreshold`** ends the deconvolution if a major cycle starts with a peak above this fraction of the start of the previous major
  cycle; the log says "STALL!". The test is skipped when deconvolving on a signal-to-noise map.
- **`--HMP-Taper`** sets the width of the weighting taper of the fit in pixels; `0` computes it as the larger of 6 and the largest scale.
- **`--HMP-Support`** sets the size of the area of the fit in pixels; `0` computes it as the larger of 15 and three times the taper.
- **`--HMP-PeakWeightImage`** names a FITS image that weights the peak search: peaks are looked for in the residual multiplied by this image, while
  the flux of a component is still read from the residual itself.
- **`--HMP-Kappa`** regularises the fit: the more the spread of fitted amplitudes over spectral indices exceeds the mean flux divided by this value,
  the more the solution is forced towards a regularised one; `0` turns this off.
- **`--HMP-OuterSpaceTh`** **No effect.** The only line that used this option is commented out.
- **`--HMP-FractionRandomPeak`** picks each peak at random among pixels brighter than this fraction of the true peak; the default takes the true
  peak.

## Section `Hogbom`

`Hogbom` subtracts the PSF at the brightest pixel, one point source at a time; each component carries a polynomial spectrum. It is the one mode that
deconvolves polarisation.

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--Hogbom-PolyFitOrder` | `4` | `auto` | (none) |
| `--Hogbom-LinearPeakfinding` | `Joint` | `auto` | `Joint\|Separate` |

- **`--Hogbom-PolyFitOrder`** sets the number of polynomial terms of the spectrum of each component.
- **`--Hogbom-LinearPeakfinding`** chooses how linear polarisation is searched. `Joint` treats Q and U as one complex number, which keeps the
  polarisation angle; `Separate` cleans Q and U on their own; other values stop the run.

## Section `WSCMS`

`WSCMS` and `WSCMS2` run a multi-scale CLEAN, as in the WSClean imager: the model is a set of Gaussian components of several sizes, an outer loop
picks a scale and a *sub-minor loop* cleans on it. Entries marked WSCMS2 apply to the newer machine.

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--WSCMS-NumFreqBasisFuncs` | `2` | `auto` | (none) |
| `--WSCMS-MultiScale` | `True` | `auto` | (none) |
| `--WSCMS-MultiScaleBias` | `0.55` | `auto` | (none) |
| `--WSCMS-ScaleBasis` | `Gauss` | `auto` | (none) |
| `--WSCMS-Scales` | `None` | `auto` | (none) |
| `--WSCMS-ScaleDensity` | `1.6` | `auto` | (none) |
| `--WSCMS-MaxScale` | `250` | `auto` | (none) |
| `--WSCMS-NSubMinorIter` | `250` | `auto` | (none) |
| `--WSCMS-SubMinorPeakFact` | `0.85` | `auto` | (none) |
| `--WSCMS-MinorStallThreshold` | `0.001` | `auto` | (none) |
| `--WSCMS-MinorDivergenceFactor` | `1.3` | `auto` | (none) |
| `--WSCMS-AutoMask` | `True` | `auto` | (none) |
| `--WSCMS-AutoMaskThreshold` | `None` | `auto` | (none) |
| `--WSCMS-AutoMaskRMSFactor` | `3` | `auto` | (none) |
| `--WSCMS-AutoMaskForceLast` | `True` | `auto` | (none) |
| `--WSCMS-CompactMargin` | `1.0` | `auto` | (none) |
| `--WSCMS-CacheSize` | `3` | `auto` | (none) |
| `--WSCMS-Padding` | `1.2` | `auto` | (none) |
| `--WSCMS-NegMaxScale` | `None` | `auto` | (none) |
| `--WSCMS-NegModelMode` | `1` | `int` | (none) |
| `--WSCMS-RescueRMSFactor` | `None` | `auto` | (none) |
| `--WSCMS-LocalRMS` | `False` | `auto` | (none) |
| `--WSCMS-PlacementSigTh` | `None` | `auto` | (none) |
| `--WSCMS-AllowRefreeze` | `False` | `auto` | (none) |
| `--WSCMS-RefreezeDepth` | `0.3` | `auto` | (none) |

- **`--WSCMS-NumFreqBasisFuncs`** sets the number of polynomial terms of each component spectrum. `WSCMS2` warns unless the number of bands is at
  least twice this number; the warning wording, "You should set NumFreqBasisFuncs >= 2 x NBand", has the two the wrong way round.
- **`--WSCMS-MultiScale`** uses several scales when `True`; at `False` components are points, and `Hogbom` serves the same purpose.
- **`--WSCMS-MultiScaleBias`** sets the scale bias beta: a small value favours large scales. A scale is weighted by `beta^(-1-log2(alpha/alpha1))`,
  where `alpha` is its width and `alpha1` that of the first non-zero scale.
- **`--WSCMS-ScaleBasis`** **No effect.** No code reads this option; the kernels are always Gaussian.
- **`--WSCMS-Scales`** lists scale sizes in pixels of full width at half maximum, such as `[0,4,8,16]`; `None` derives them from the synthesized
  beam (or longest baseline if unavailable) and `--WSCMS-MaxScale`.
- **`--WSCMS-ScaleDensity`** sets the geometric growth factor between automatic scales when `--WSCMS-Scales=None`; it must exceed 1, else a warning
  is printed and 1.6 is used.
- **`--WSCMS-MaxScale`** sets the largest extent of the automatic scales in pixels.
- **`--WSCMS-NSubMinorIter`** sets the largest number of iterations in the sub-minor loop.
- **`--WSCMS-SubMinorPeakFact`** sets the end of the sub-minor loop: it works down to this fraction of the peak at the scale.
- **`--WSCMS-MinorStallThreshold`** sets the relative decline fraction of the stall detector: peak, global rms and per-scale peak are compared with
  their window means, and a scale not declining by more than this fraction for more than 5 counts is retired; when all scales stall, a new major
  cycle starts.
- **`--WSCMS-MinorDivergenceFactor`** ends the minor cycle if the peak grows by more than this factor between iterations.
- **`--WSCMS-AutoMask`** uses scale-dependent masks when `True`: once the peak drops below the threshold, new components may go only where
  components already exist. This is unrelated to `--Mask-Auto`, which `WSCMS` refuses.
- **`--WSCMS-AutoMaskThreshold`** gives that threshold in Jy; `None` takes it from `--WSCMS-AutoMaskRMSFactor`.
- **`--WSCMS-AutoMaskRMSFactor`** gives that threshold as a multiple of the rms.
- **`--WSCMS-AutoMaskForceLast`** forces the auto-mask freeze on the last major cycle regardless of the threshold, when `True` (WSCMS2).
- **`--WSCMS-CompactMargin`** sets the minimum ratio of the (biased) scale-0 to scale-s response for a point to count as compact and be vetoed from
  that scale.
- **`--WSCMS-CacheSize`** sets how many arrays per kind stay in memory before spilling to disk, for the convolved PSFs of each scale.
- **`--WSCMS-Padding`** sets the padding of the minor cycle convolutions as a factor on the image size; it may be much smaller than
  `--Facets-Padding`.
- **`--WSCMS-NegMaxScale`** gives an optional cap in pixels: scales larger than this cannot fit negative components. `None` removes the cap;
  `--WSCMS-NegModelMode=2` ignores it.
- **`--WSCMS-NegModelMode`** sets the WSCMS2 negative-component policy: `0` positive only; `1` (default) negatives only where the model has flux at
  the pixel and the scale is at most `--WSCMS-NegMaxScale`; `2` free negatives, diagnostics only.
- **`--WSCMS-RescueRMSFactor`** sets the multiple of the rms for the freeze rescue mask; `None` or a value &lt;= 0 inherits
  `--WSCMS-AutoMaskRMSFactor`.
- **`--WSCMS-LocalRMS`** feeds a per-major-cycle local noise map (minimum statistics of the residual) into WSCMS2 when `True`, weighting peak
  placement by local noise and applying the significance floor; it writes `<Output-Name>.noise<maj>.fits` if `z` is among the output images.
- **`--WSCMS-PlacementSigTh`** is the significance floor for placing components (peak to local noise) in WSCMS2: `None` follows `--Mask-SigTh`; `0`
  disables the floor, and the map still orders placement without blocking.
- **`--WSCMS-AllowRefreeze`** re-runs the freeze rescue and rebuild when the peak drops to `--WSCMS-RefreezeDepth` times the last freeze peak; off
  gives freeze-once behaviour. At most 2 refreezes occur per run.
- **`--WSCMS-RefreezeDepth`** sets the peak fraction of the last freeze peak that triggers `--WSCMS-AllowRefreeze`; each refreeze re-baselines the
  freeze peak.

## Section `Montblanc`

Montblanc is an optional library computing visibilities from model components by a direct Fourier transform. This section applies with
`--RIME-ForwardMode=Montblanc`, which needs the optional `dft-support` dependency group. Rests on the code: not run for this page.

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--Montblanc-TensorflowServerTarget` | (empty) | `str` | `URL` |
| `--Montblanc-LogFile` | `None` | `auto` | `FILENAME` |
| `--Montblanc-MemoryBudget` | `4.0` | `float` | (none) |
| `--Montblanc-LogLevel` | `WARNING` | `str` | `NOTSET\|DEBUG\|INFO\|WARNING\|ERROR\|CRITICAL` |
| `--Montblanc-SolverDType` | `double` | `str` | `single\|double` |
| `--Montblanc-DriverVersion` | `tf` | `str` | `tf` |

- **`--Montblanc-TensorflowServerTarget`** **No effect.** No code reads this option.
- **`--Montblanc-LogFile`** names the log file of Montblanc; `None` writes it to `<Output-Name>.montblanc.log`.
- **`--Montblanc-MemoryBudget`** sets the memory budget of the predictor in GiB.
- **`--Montblanc-LogLevel`** sets the level of messages printed to the console; messages below it go to the log file only.
- **`--Montblanc-SolverDType`** sets the data type used in the solver: `single` or `double`.
- **`--Montblanc-DriverVersion`** sets the driver version of Montblanc; `tf` is the only value.

## Section `SSDClean`

`SSD` cuts the residual image into *islands* of connected emission and fits each with a genetic algorithm. Options here also apply to `SSD2` and
`SSD3` where the entry says so.

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--SSDClean-Parallel` | `True` | `bool` | `0\|1` |
| `--SSDClean-IslandDeconvMode` | `GA` | `auto` | (none) |
| `--SSDClean-SSDSolvePars` | `['S', 'Alpha']` | `auto` | (none) |
| `--SSDClean-SSDCostFunc` | `['Chi2', 'MinFlux']` | `auto` | (none) |
| `--SSDClean-BICFactor` | `0.0` | `auto` | (none) |
| `--SSDClean-ArtifactRobust` | `False` | `auto` | (none) |
| `--SSDClean-ConvFFTSwitch` | `1000` | `auto` | (none) |
| `--SSDClean-NEnlargePars` | `0` | `auto` | (none) |
| `--SSDClean-NEnlargeData` | `2` | `auto` | (none) |
| `--SSDClean-RestoreMetroSwitch` | `0` | `auto` | (none) |
| `--SSDClean-MinMaxGroupDistance` | `[10, 50]` | `auto` | (none) |
| `--SSDClean-MaxIslandSize` | `0` | `auto` | (none) |
| `--SSDClean-InitType` | `HMP` | `auto` | (none) |

- **`--SSDClean-Parallel`** **No effect.** No code reads this option.
- **`--SSDClean-IslandDeconvMode`** **No effect on the result.** The code only prints this value in a log line; the genetic algorithm is always
  used, and the values `Moresane` and `Sasir` mentioned by `--help` change nothing.
- **`--SSDClean-SSDSolvePars`** lists the parameters that `SSD` fits per pixel: `S`, the flux density at the reference frequency, and `Alpha`, the
  spectral index. `Alpha` is removed with one frequency band; `SSD2` and `SSD3` use their own `SolvePars`.
- **`--SSDClean-SSDCostFunc`** lists the *fitness* terms for the whole `SSD` family: `Chi2` matches the data, `MinFlux` penalises negative flux, and
  `BIC` adds a Bayesian information criterion weighted by `--SSDClean-BICFactor`.
- **`--SSDClean-BICFactor`** sets the weight of the `BIC` term: this number times the non-zero parameter count times the logarithm of the data-point
  count; it acts only if `BIC` is in `--SSDClean-SSDCostFunc`.
- **`--SSDClean-ArtifactRobust`** compensates, when `True`, for a large difference between estimated and true Jones matrices by rescaling the fit
  data, for the whole family.
- **`--SSDClean-ConvFFTSwitch`** sets the island size in pixels above which it is large and convolve by fast Fourier transform rather than matrix
  product; each large island then runs in parallel on its own, for the whole family.
- **`--SSDClean-NEnlargePars`** extends each island by this many pixels on all sides for the parameters of the fit.
- **`--SSDClean-NEnlargeData`** takes this many more pixels around each island into account as data for the fit.
- **`--SSDClean-RestoreMetroSwitch`** above `0`, in `SSD` only, samples islands larger than this size with Metropolis-Hastings at restoration,
  writing `<name>.metro.model.fits`, `<name>.metro.model.sigma.fits` and `<name>.metro.mask.fits`. `--help` calls it deprecated and the code path
  exists; rests on the code: not run for this page.
- **`--SSDClean-MinMaxGroupDistance`** gives `[min,max]` in pixels: islands closer than `min` merge, those farther than `max` never do; between them
  they merge if the PSF at their distance exceeds 5 % of its peak.
- **`--SSDClean-MaxIslandSize`** cuts islands larger than this many pixels across into smaller ones; `0` keeps them whole. `SSD3` has its own
  `--SSD3-MaxIslandSize`.
- **`--SSDClean-InitType`** chooses how `SSD` makes the first estimate of an island: `HMP` or `MORESANE`; other values stop the run.

## Section `SSD2`

`SSD2` develops `SSD`: each island carries a polynomial spectrum in place of a power law, and islands can be started by more methods.

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--SSD2-SolvePars` | `['Poly']` | `auto` | (none) |
| `--SSD2-PolyFreqOrder` | `2` | `auto` | (none) |
| `--SSD2-InitType` | `['HMP', 'MultiSlice:Orieux']` | `auto` | (none) |
| `--SSD2-ConvexifyIslands` | `1` | `auto` | (none) |
| `--SSD2-NLastCyclesDeconvAll` | `1` | `auto` | (none) |

- **`--SSD2-SolvePars`** lists what `SSD2` fits per island: `Poly` is a polynomial spectrum, and `GSig` adds a Gaussian size.
- **`--SSD2-PolyFreqOrder`** sets the number of terms of the polynomial. It must not exceed the number of frequency bands, or the run stops with
  "NFreqBands should be greater that SSD2-PolyFreqOrder"; the default `2` needs `--Freq-NBand=2` or more, and `0` stops the run. The description in
  `--help` says "Add Polyi to --SSDClean-SSDSolvePars", while the code builds those names from `--SSD2-SolvePars`.
- **`--SSD2-InitType`** lists the methods that start the islands, tried in order: `HMP`, `MORESANE`, or `MultiSlice:<type>`.
- **`--SSD2-ConvexifyIslands`** replaces each island by its convex hull before deconvolution when non-zero.
- **`--SSD2-NLastCyclesDeconvAll`** sets how many of the last major cycles deconvolve all islands whatever their brightness. `0` uses the thresholds
  of `[Deconv]` in all cycles; `-1` deconvolves all islands in every cycle.

## Section `SSD3`

`SSD3` is a further form of the family. `--help` does not list it under `--Deconv-Mode`; `--Deconv-Mode=SSD3` selects it. It needs a mask
(`--Mask-External` or `--Mask-Auto=1`) or `--SSD3-UniqueIsland=1`. In Clean mode `--Image-MultiFieldFile` is supported only with `SSD3`.

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--SSD3-PolyFreqOrder` | `2` | `auto` | (none) |
| `--SSD3-SolvePars` | `['Poly']` | `auto` | (none) |
| `--SSD3-InitType` | `['HMP_0-50', 'MultiSlice:Orieux']` | `auto` | (none) |
| `--SSD3-GAIslSize` | `All` | `auto` | (none) |
| `--SSD3-RunSimpleClean` | `True` | `auto` | (none) |
| `--SSD3-PropagatePrevGen` | `True` | `auto` | (none) |
| `--SSD3-AlphaScaleModel` | `False` | `auto` | (none) |
| `--SSD3-ConvexifyIslands` | `1` | `auto` | (none) |
| `--SSD3-UniqueIsland` | `0` | `auto` | (none) |
| `--SSD3-MaxIslandSize` | `0` | `auto` | (none) |
| `--SSD3-NegSpectralMask` | `['Th=3', 'Box=10', 'Save=1']` | `auto` | (none) |
| `--SSD3-PolyBounds` | `['P0=0:', 'P1=-3:3', 'P2=-1:1']` | `auto` | (none) |
| `--SSD3-CompactSplit` | `1` | `auto` | (none) |
| `--SSD3-NPixEnlargeIslands` | `0` | `auto` | (none) |
| `--SSD3-AllowFacetOverlap` | `0` | `auto` | (none) |
| `--SSD3-FitLevelsInit` | `Both` | `auto` | `None\|Separate\|Joint\|Both` |
| `--SSD3-NLookBackModels` | `0` | `auto` | (none) |
| `--SSD3-Posterior` | `0` | `auto` | (none) |
| `--SSD3-PosteriorNIter` | `100` | `auto` | (none) |
| `--SSD3-PosteriorNPoints` | `50` | `auto` | (none) |
| `--SSD3-PosteriorAlpha` | `0.01` | `auto` | (none) |
| `--SSD3-NLastCyclesDeconvAll` | `2` | `auto` | (none) |

- **`--SSD3-PolyFreqOrder`** sets the number of terms of the polynomial as for `SSD2`; it must not exceed the number of frequency bands, or the run
  stops with "NFreqBands should be greater that SSD3-PolyFreqOrder".
- **`--SSD3-SolvePars`** lists what `SSD3` fits per island, as for `SSD2`.
- **`--SSD3-InitType`** lists methods that start the islands; a form such as `HMP_0-50` applies that method to islands of 0 to 50 pixels.
- **`--SSD3-GAIslSize`** sets which islands the GA evolves: `All` (or `1`) evolves all with `--GAClean` parameters; `[min,max]` in pixels evolves
  only those in range and only estimates fitness elsewhere; `None` or `0` only estimates fitness for all, with no evolution.
- **`--SSD3-RunSimpleClean`** runs a simple CLEAN when `True` on islands that no initialisation method covered.
- **`--SSD3-PropagatePrevGen`** carries the best individual of the previous major cycle into the current one when `True`.
- **`--SSD3-AlphaScaleModel`** scales up, when `True`, the residual power that the previous cycle did not model; this helps when the PSF is poor.
- **`--SSD3-ConvexifyIslands`** replaces each island by its convex hull before deconvolution when non-zero.
- **`--SSD3-UniqueIsland`** treats the whole image as one island when non-zero, and removes the need for a mask.
- **`--SSD3-MaxIslandSize`** splits islands along facet borders and into cells of at most this many pixels; `0` keeps them whole.
- **`--SSD3-NegSpectralMask`** removes from islands pixels below `-Th*sigma` in at least one band of the restored image (residual + model*beam);
  pixels with model components stay and are refitted. sigma per band comes from the minimum-statistic noise map in boxes of `Box` beams. `1`/`True`
  uses defaults; keys `Th` (3), `Box` (10 beams), `Save` (1: `<Output-Name>.NegSpectralMask.Major<i>.fits`, a prefix, or 0); `0`/`False` disables.
  Commas make a list of strings, joined back by the code.
- **`--SSD3-PolyBounds`** bounds spectral Taylor terms as `Pk=lo:hi` (empty side unbounded; `Poly1=` accepted). Poly0 outside range zeroes the whole
  pixel; Poly1+ are clipped, and unlisted Poly1+ are clipped to +/-10. The default `P0=0:` keeps Poly0 >= 0; `None` or `0` turns bounds off.
- **`--SSD3-CompactSplit`** splits islands around compact sources, each deconvolved on its own. `0`/`False` disables; `1` uses defaults equal to
  `Scale=4,Th=10,Dilate=2,Round=0.3,Save=1`; a key=value list overrides: `Scale` (high-pass Gaussian width in pixels, 4), `Th` (high-pass rms
  threshold, 10; 0 = mask only), `Dilate` (pixels grown in the island, 2), `Round` (minimum roundness 0..1, 0.3; 0 = no test), `Mask` (FITS compact
  mask, non-zero = compact), `Save` (1 writes `<Output-Name>.CompactMask.fits`, or a name, or 0). Compact sources are peaks of a high-pass of the
  restored image and/or mask regions; compact islands persist across major cycles.
- **`--SSD3-NPixEnlargeIslands`** increases the size of each island by this many pixels on all sides (or `auto`); `0` leaves islands unchanged.
- **`--SSD3-AllowFacetOverlap`** lets islands cross facet boundaries when non-zero; otherwise they are cut there.
- **`--SSD3-FitLevelsInit`** adds level-fitted copies (`a M + b Support`) of initial models to the GA population: `None` off; `Separate`, `Joint` or
  `Both`; `True` or `1` means `Separate`; other values raise `ValueError`.
- **`--SSD3-NLookBackModels`** uses this many previous models to constrain the current estimate; `0` turns this off.
- **`--SSD3-Posterior`** explores the model posterior in the last major cycle when non-zero and writes `<name>.model.mean_posterior.int.fits` and
  `<name>.model.best_individual.int.fits`; `--help` says it is not ready. Rests on the code: not run for this page.
- **`--SSD3-PosteriorNIter`** sets the number of iterations of that sampling.
- **`--SSD3-PosteriorNPoints`** sets the number of points of that sampling.
- **`--SSD3-PosteriorAlpha`** sets the step size of that sampling.
- **`--SSD3-NLastCyclesDeconvAll`** sets how many of the last major cycles deconvolve all islands, as for `SSD2`; `-1` deconvolves all islands in
  every cycle.

## Section `MultiSliceDeconv`

*MultiSlice* deconvolves each frequency band on its own and fits a polynomial through frequency. It runs with `--Deconv-Mode=MultiSlice`, and starts
islands in `SSD2`/`SSD3` through `MultiSlice:<type>` in their `InitType`, which overrides `--MultiSliceDeconv-Type`.

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--MultiSliceDeconv-Type` | `MORESANE` | `auto` | (none) |
| `--MultiSliceDeconv-PolyFitOrder` | `2` | `auto` | (none) |
| `--MultiSliceDeconv-ForcePositiveModel` | `1` | `auto` | (none) |
| `--MultiSliceDeconv-HyperSmooth` | `1` | `auto` | (none) |

- **`--MultiSliceDeconv-Type`** chooses the method per slice: `MORESANE` needs `moresane-support`; `Orieux` needs a mask; `Sara` needs module `pfb`,
  which no dependency group installs, and stops with `ModuleNotFoundError` without it.
- **`--MultiSliceDeconv-PolyFitOrder`** sets the number of terms of the polynomial through frequency; the description in `--help` calls them Taylor
  terms.
- **`--MultiSliceDeconv-ForcePositiveModel`** forces the model to be positive when non-zero.
- **`--MultiSliceDeconv-HyperSmooth`** sets the smoothness hyperparameter of `Orieux` to 10 to the power of this value.

## Section `GAClean`

A *genetic algorithm* keeps a population of candidate solutions, called *sourcekin*, combines and mutates them and keeps the fittest over
*generations*. All `SSD` modes read this section; options ending `InitHMP` set the `HMP` run that starts islands.

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--GAClean-NSourceKin` | `50` | `auto` | (none) |
| `--GAClean-NMaxGen` | `50` | `auto` | (none) |
| `--GAClean-MinSizeInit` | `10` | `auto` | (none) |
| `--GAClean-AlphaInitHMP` | `[-4.0, 1.0, 6]` | `auto` | (none) |
| `--GAClean-ScalesInitHMP` | `[0, 1, 2, 4, 8, 16, 24, 32]` | `auto` | (none) |
| `--GAClean-GainInitHMP` | `0.1` | `auto` | (none) |
| `--GAClean-RatiosInitHMP` | `['']` | `auto` | (none) |
| `--GAClean-NThetaInitHMP` | `4` | `auto` | (none) |
| `--GAClean-MaxMinorIterInitHMP` | `10000` | `auto` | (none) |
| `--GAClean-AllowNegativeInitHMP` | `False` | `auto` | (none) |
| `--GAClean-RMSFactorInitHMP` | `3.0` | `auto` | (none) |
| `--GAClean-ParallelInit` | `True` | `bool` | `0\|1` |
| `--GAClean-NCPU` | `0` | `auto` | (none) |

- **`--GAClean-NSourceKin`** sets the size of the population.
- **`--GAClean-NMaxGen`** sets the number of generations.
- **`--GAClean-MinSizeInit`** sets the island size in pixels from which an island is started by `InitType`; `-1` starts none.
- **`--GAClean-AlphaInitHMP`** gives the spectral indices of that `HMP` run as `[min,max,n]`.
- **`--GAClean-ScalesInitHMP`** lists the scales of that `HMP` run in pixels.
- **`--GAClean-GainInitHMP`** sets the loop gain of that `HMP` run.
- **`--GAClean-RatiosInitHMP`** lists the axis ratios of that `HMP` run.
- **`--GAClean-NThetaInitHMP`** sets the number of position angles of that `HMP` run.
- **`--GAClean-MaxMinorIterInitHMP`** sets the largest number of iterations of that `HMP` run.
- **`--GAClean-AllowNegativeInitHMP`** lets that `HMP` run pick negative peaks when `True`.
- **`--GAClean-RMSFactorInitHMP`** sets the stopping flux of that `HMP` run as a multiple of the rms.
- **`--GAClean-ParallelInit`** runs the start of the islands in parallel when `True`; the serial form lowers memory use and helps debugging.
- **`--GAClean-NCPU`** sets the number of cores for computing the fitness of large islands; `0` follows `--Parallel-NCPU`. A small number helps when
  memory runs out at this step.

## Section `MORESANE`

PyMORESANE is an optional wavelet deconvolution library, used by the `MORESANE` type of `MultiSliceDeconv` and the options below. It needs the
`moresane-support` group.

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--MORESANE-NMajorIter` | `200` | `auto` | (none) |
| `--MORESANE-NMinorIter` | `200` | `auto` | (none) |
| `--MORESANE-Gain` | `0.1` | `auto` | (none) |
| `--MORESANE-ForcePositive` | `True` | `auto` | (none) |
| `--MORESANE-SigmaCutLevel` | `1` | `auto` | (none) |

- **`--MORESANE-NMajorIter`** sets the largest number of iterations of its major loop.
- **`--MORESANE-NMinorIter`** sets the largest number of iterations of its minor loop.
- **`--MORESANE-Gain`** sets its loop gain.
- **`--MORESANE-ForcePositive`** requires the model to be positive when `True`.
- **`--MORESANE-SigmaCutLevel`** sets the number of standard deviations at which its wavelet coefficients are thresholded.

## Section `Log`

DDFacet writes a log to the terminal and to `<Output-Name>.rank<N>.log`, where N is the process rank (0 for a single process). [Log
format](/ddfacet/reference/log-format) describes it.

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--Log-Memory` | `False` | `bool` | `0\|1` |
| `--Log-Boring` | `False` | `bool` | `0\|1` |
| `--Log-Append` | `False` | `bool` | `0\|1` |

- **`--Log-Memory`** logs memory use when set to `1`: node memory in use and this run's shared arrays in percent of node memory on each line,
  per-process memory when the peak grows by more than 10 %, and at the end of each pass.
- **`--Log-Boring`** turns off progress bars and coloured output on the terminal when set to `1`; it also changes the meaning of `--Debug-Pdb=auto`.
  It suits batch jobs and captured logs.
- **`--Log-Append`** appends to `<Output-Name>.rank<N>.log` when set to `1`, in place of starting a new file.

## Section `Debug`

These options serve developers. The `--help` heading calls them "Debugging options for the discerning masochist".

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--Debug-PauseWorkers` | `False` | `bool` | `0\|1` |
| `--Debug-FacetPhaseShift` | `[0.0, 0.0]` | `auto` | `L,M` |
| `--Debug-PrintMinorCycleRMS` | `False` | `bool` | `0\|1` |
| `--Debug-DumpCleanSolutions` | `0` | `auto` | (none) |
| `--Debug-DumpCleanPostageStamps` | (empty) | `auto` | `X,Y,R` |
| `--Debug-CleanStallThreshold` | `0.0` | `float` | (none) |
| `--Debug-MemoryGreedy` | `True` | `bool` | `0\|1` |
| `--Debug-APPVerbose` | `0` | `int` | (none) |
| `--Debug-Pdb` | `auto` | `auto` | `never\|always\|auto` |

- **`--Debug-PauseWorkers`** stops each worker process with `SIGSTOP` at launch when set to `1`, so a debugger can attach.
- **`--Debug-FacetPhaseShift`** **No effect.** No code reads this option.
- **`--Debug-PrintMinorCycleRMS`** **No effect.** The only lines that read this option are commented out.
- **`--Debug-DumpCleanSolutions`** writes, in `HMP`, intermediate results of the minor cycle to a file: `0` turns this off, `1` writes the default
  list of quantities, and a comma-separated list chooses them.
- **`--Debug-DumpCleanPostageStamps`** also writes small images around a position in the form `X,Y,R` (pixel coordinates and a radius in pixels),
  and implies `--Debug-DumpCleanSolutions`.
- **`--Debug-CleanStallThreshold`** raises an exception in `HMP` when a fitted component falls below this flux; `0` turns this off.
- **`--Debug-MemoryGreedy`** **No effect.** The only code that reads this option is in `DDFacet/Imager/ClassWeighting.py`, a module that nothing
  imports.
- **`--Debug-APPVerbose`** sets the verbosity of the process pool (the *APP*, asynchronous process pool); higher values print more.
- **`--Debug-Pdb`** chooses what happens on an unexpected main-process error: `always` enables pdb, `never` does not, `auto` enables it unless
  `--Log-Boring` is on. pdb opens only if standard error is a terminal, where the run then waits at the prompt; with no terminal the traceback goes
  to standard error and exit status is 1, while `<name>.rank<N>.log` holds neither traceback nor final message: see [How a run
  ends](/ddfacet/reference/log-format#how-a-run-ends). Scripts should set `--Debug-Pdb=never` or `--Log-Boring=1`.

## Section `Misc`

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--Misc-RandomSeed` | `None` | `auto` | (none) |
| `--Misc-ParsetVersion` | `0.2` | `auto` | (parset only) |
| `--Misc-ConserveMemory` | `0` | `auto` | (none) |
| `--Misc-IgnoreDeprecationMarking` | `False` | `bool` | `0\|1` |
| `--Misc-QuickUVScan` | `False` | `bool` | `0\|1` |
| `--Misc-AlignSolsDomainsToMS` | `0` | `auto` | (none) |

- **`--Misc-RandomSeed`** seeds the random number generators for reproducible choices such as sparsification; `None` uses the system time. The log
  prints the seed used, while `<name>.parset` keeps `None`. To repeat a run, take the seed from the log.
- **`--Misc-ParsetVersion`** records the parset format version. It exists in parsets only and `DDF.py` writes it in `<Output-Name>.parset`; a parset
  with no such line or another value is migrated at reading, as [Parset syntax](/ddfacet/reference/parset-syntax) describes.
- **`--Misc-ConserveMemory`** tries to use less memory when non-zero, at some cost in time: it resets and reinitialises the deconvolution machines
  at each major cycle and the station-start machines of the `SSD` family.
- **`--Misc-IgnoreDeprecationMarking`** lets deprecated code run when set to `1`; at `0`, a Python `DeprecationWarning` raised inside DDFacet or
  SkyModel stops the run.
- **`--Misc-QuickUVScan`** estimates largest `u,v` and `w` from station positions and pointing when set to `1` instead of reading `UVW`. It saves a
  pass and overestimates by counting all baselines, flagged or not; it is honoured only if cached values are out of date.
- **`--Misc-AlignSolsDomainsToMS`** aligns a `.zarr` solution file to the MS when non-zero: out-of-range time/frequency requests wrap periodically,
  the antenna axis is rebuilt to the MS antenna list by positional wrapping, and directions are rotated so the stored phase centre lands on the MS
  phase centre. At `0` an out-of-range request raises `IndexError`; the error names `GD['Misc']['AlignSolsDomainsToMS']=True`.

## Section `katdal`

katdal reads the MeerKAT archive format. This section applies when a `katdal` store is read through `--Data-Dask=1`. Rests on the code: not run for
this page.

| Option | Default | Type | Value in `--help` |
|---|---|---|---|
| `--katdal-ApplyCal` | `default` | `auto` | (none) |

- **`--katdal-ApplyCal`** lists the calibration products to apply, separated by commas, such as `K,B,G`. `default` applies the products that the
  option's help text calls L1 and L2, and `all` applies all available products; these names belong to the `katdal` library and its archives.

## Options with no effect

These options are accepted and change nothing. In a parset or on a command line they do no harm; they are not a way to reach the behaviour their
name suggests.

| Option | Why |
|---|---|
| `--Predict-Overwrite` | the test is commented out: a column is always overwritten |
| `--Output-ShiftFacetsFile` | only the `RestoreAndShift` mode reads it, and that mode stops with a `NotImplementedError` |
| `--Parallel-MainProcessAffinity` | `DDF.py` builds its pool in `ClassDeconvMachine` with this argument commented out; only a standalone `ClassVisServer` passes it on |
| `--Facets-PSFFacets` | any non-zero value is reset to `0` |
| `--Cache-Jones` | no code reads it |
| `--Cache-ResetWisdom` | no code reads it |
| `--HMP-OuterSpaceTh` | the only reading line is commented out |
| `--WSCMS-ScaleBasis` | no code reads it |
| `--Montblanc-TensorflowServerTarget` | no code reads it |
| `--SSDClean-Parallel` | no code reads it |
| `--SSDClean-IslandDeconvMode` | the code only prints it in the log |
| `--Debug-FacetPhaseShift` | no code reads it |
| `--Debug-PrintMinorCycleRMS` | the only reading lines are commented out |
| `--Debug-MemoryGreedy` | only a module that nothing imports reads it |

## See also

- [Parset syntax](/ddfacet/reference/parset-syntax): how a parset is read, and how values are interpreted.
- [File formats](/ddfacet/reference/file-formats): solutions, catalogues, masks and input tables.
- [Output products](/ddfacet/reference/output-products): the letter codes of `--Output-Images` and every file a run writes.
- [The cache](/ddfacet/reference/cache): which options invalidate which cached result.
- [Facets](/ddfacet/explanation/facets): how the image is cut into facets.
- [Weighting](/ddfacet/explanation/weighting): how each visibility gets its weight.
- [Smearing](/ddfacet/explanation/smearing): averaging, decorrelation and sparsification.
- [W-projection](/ddfacet/explanation/w-projection): convolution functions and w-planes.
- [Major and minor cycles](/ddfacet/explanation/major-and-minor-cycles): the deconvolution loops.
- [Deconvolution algorithms](/ddfacet/explanation/deconvolution-algorithms): HMP, Hogbom, SSD and its family, WSCMS and MultiSlice.
- [Applying direction-dependent corrections](/ddfacet/explanation/applying-corrections): where calibration and beams enter the gridder.
- [Log format](/ddfacet/reference/log-format): how a run ends and what the log holds.
- [How-to guides](/ddfacet/how-to): the tasks behind these options.
