---
title: "Parset syntax"
---

*Reference · [DDFacet reference](/ddfacet/reference) · [DDFacet](/ddfacet)*

A *parset* is the parameter file of DDFacet. This page describes the parset syntax of `DDF.py` in version 1.0.0.0 of this tree: its form, the order in which settings override each other, and how a value written as text becomes a number, a list or a word. Read it when a setting seems ignored or misread. The options themselves are in [DDF.py options](/ddfacet/reference/ddf-options).

## Where settings come from

A run of `DDF.py` builds its settings in three layers, each overriding the one before: (1) the defaults in `DDFacet/Parset/DefaultParset.cfg`; (2) one parset file, named as the only argument without a leading `--`; (3) the options of the command line. So in `DDF.py my.parset --Output-Name=test` the output name comes from the command line and everything else that `my.parset` sets comes from `my.parset`. A parset holds only settings that differ from the defaults; all arguments may also be given on the command line alone, with no parset.

`DDF.py` accepts at most one parset. A second stops it with "Incorrect number of arguments. Use -h for help."; an unreadable file stops it with "Argument must be a valid parset file. Use -h for help.". Both exit with status 2.

## The form of a parset

A parset is a text file in the INI style, read by Python's `configparser` without interpolation. It holds sections, each opened by a name in square brackets, and lines of the form `Option = value`. A hash removes the rest of the line in a parset; on the command line, a hash is an ordinary character of the value.

```ini
# A line that starts with a hash is a comment.
[Data]
MS = observation/field.MS   # text after a hash is removed too
ColName = DATA

[Image]
NPix = 720
Cell = 30
```

- **Names are case-sensitive.** `[data]` is another section than `[Data]`, and `npix` another option than `NPix`.
- **Unknown names are ignored in silence.** A misspelt option has no effect at all; the list of selected options near the top of the log shows what was really taken. A removed option (currently only `SSD3-ForcePositiveModel`) is ignored with `WARNING: --SSD3-ForcePositiveModel (in <file>) was removed and is ignored: ...`. On the command line, an unknown option stops the run with "no such option".
- **Sections may come in any order**, and a section may be left out.
- **A semicolon** also opens a comment line, as a hash does.
- **A line indented more than the option line** continues the value. A newline stays in the value: `Cell = 1.5` followed by an indented `2.5` gives the text `1.5\n2.5`. Keep a value on one line unless it is text in which a newline does no harm.
- **`Output-Clobber` is ignored in a parset.** It takes effect only on the command line, since it protects the parset itself.

## How a value is interpreted

A setting arrives as text, and DDFacet converts it according to the type of the option; [DDF.py options](/ddfacet/reference/ddf-options) gives that type. Five types exist:

| Type | Conversion | Example | Result |
|---|---|---|---|
| `str` | the text as it stands, except `None` and `none` | `--Predict-ColName=none` | `None` |
| `int` | Python's `int`, and a failure stops the run | `--Deconv-MaxMajorIter=2.5` | error |
| `float` | Python's `float`, and a failure stops the run | `--Facets-Padding=2` | `2.0` |
| `bool` | a Python expression, then its truth value | `--Data-Dask=1` | `True` |
| `auto` | a list if there is a comma, or else a Python expression, or else a text | `--Image-NPix=100,200` | `[100, 200]` |

The command line and the parset follow the same conversion, with one difference. On the command line, `int` and `float` options are validated, with these messages and exit status 2.

```text
DDF.py: error: option --Facets-PSFOversize: invalid floating-point value: 'abc'
DDF.py: error: option --Deconv-MaxMajorIter: invalid integer value: '2.5'
```

A value from a parset has no such check and goes on as it was guessed: `MaxMajorIter = 2.5` in a parset gives the number 2.5.

### Lists

A value in square brackets, or a value that holds a comma, is cut at the commas. Each item is read as a Python expression, or as text if that fails. So `--Selection-UVRangeKm=[0.1,1000]` and `--Selection-UVRangeKm=0.1,1000` are the same setting.

Likewise `--Selection-FlagAnts=RS,CS017` gives the list `['RS', 'CS017']`, whereas `--Selection-FlagAnts=RS` gives the text `RS`. A list has no spaces on the command line, or the shell splits it.

### Text, numbers and expressions

For a type of `auto`, a value that Python can evaluate becomes the result (`100` is a number, `3*4` is 12, `None` is the empty value) and a value Python cannot evaluate stays a text, such as `align` or `my.fits`; the name of a Python built-in, such as `all`, stays a text too. A value can therefore change type without warning: `--Deconv-PSFBox=50` gives the number 50, and `--Deconv-PSFBox=auto` gives the text `auto`; the code handles both. A file named `1e3` would become a number.

### Truth values

An option of type `bool` is evaluated, and the result decides. This is safe for `0`, `1`, `True` and `False`. It is not safe for anything else, because any other text counts as true.

| Written | Result |
|---|---|
| `--Data-Dask=1` | `True` |
| `--Data-Dask=True` | `True` |
| `--Data-Dask=yes` | `True` |
| `--Data-Dask=false` | `True` |
| `--Data-Dask=0` | `False` |
| `--Data-Dask=False` | `False` |

> **Caution.** `false` with a lower-case initial turns the option on. Python knows `False` and not `false`, so that word stays a text, and a text that is not empty counts as true. Use `0` and `1`.

### The empty value

`None` means "not set" in any type of option. The lower-case `none` is handled differently from one type to another.

| Written | Type | Result |
|---|---|---|
| `--Predict-ColName=None` | `str` | `None` |
| `--Predict-ColName=none` | `str` | `None` |
| `--Output-Name=none` | `str` | `None` |
| `--Beam-Model=None` | `auto` | `None` |
| `--Beam-Model=none` | `auto` | the text `none`, which then stops the run |

An option left without a value in a parset, such as `TaQL =`, gives an empty text.

## What is checked, and what is not

`DDF.py` checks the form of `int` and `float` options on the command line; it does not compare a value with the list that `--help` shows. Thus `DDF.py --Deconv-Mode=Nonsense ...` starts normally and stops only when the deconvolution is set up, with `NotImplementedError: Unknown model type 'Nonsense'`. The list of a selector is a description; the code that reads the option decides what a value means, and several options accept values that `--help` does not list. Other settings are read only when a code path needs them; an option with no effect in the mode of a run is accepted without a word.

## The parset that a run writes

Each run writes `<Output-Name>.parset`, holding every option with the value the run used, one section after another, as this extract of a run shows.

```ini
[Data]
MS = observation/field.MS
ColName = DATA_NOGAIN
ChunkHours = 0
```

This file can serve as the input of a later run and reproduces the settings. `--Parallel-NCPU` appears with the number of processes in use, so a value of `0` becomes the real count. `--Output-Clobber` is left out. `--Misc-ParsetVersion` is included, so the file is read with no migration. If the input parset is the very file the run would write, `DDF.py` stops with "Your --Output-Name setting is the same as the base name of the parset", and `--Output-Clobber=1` lets it go on. A run also leaves `last_DDFacet.obj` in the working directory: a Python pickle of the option parser, which serves to restart a run by hand from Python. It is safe to delete.

## Parset versions and migration

The format has a version, in `ParsetVersion = 0.2` in the section `[Misc]`. A parset without that line counts as version 0.0. DDFacet then migrates it in memory, renaming sections and options of older versions, and the log says:

```text
WARNING: parset tour.parset is of a deprecated version 0.0
We have migrated the parset to the current version (0.2) automatically,
but please check the settings below to make sure they're correct.
```

For a parset written with the current names the warning is harmless and the settings are unchanged; to silence it, add these two lines:

```ini
[Misc]
ParsetVersion = 0.2
```

For a parset in the older form, these sections are renamed.

| Older section | Section |
|---|---|
| `Caching` | `Cache` |
| `VisData` | `Data` |
| `DataSelection` | `Selection` |
| `Images` | `Output` |
| `ImagerMainFacet`, `ImagerGlobal` | `Image` |
| `ImagerCF` | `CF` |
| `ImagerDeconv` | `Deconv` |
| `Compression` | `Comp` |
| `MultiScale` | `HMP` |
| `MultiFreqs` | `Freq` |
| `Logging` | `Log` |
| `Debugging` | `Debug` |

And these options are renamed or moved; sections are named after their renaming.

| Older option | Option |
|---|---|
| `Cache: ResetCache, CachePSF, CacheDirty, CacheVisData` | `Reset`, `PSF`, `Dirty`, `VisData` |
| `Data: MSName` | `Data: MS` |
| `Data: WeightCol` | `Weight: ColName` |
| `Data: PredictColName` | `Predict: ColName` |
| `Output: AllowColumnOverwrite` | `Predict: Overwrite` |
| `Output: PredictModelName` | `Predict: FromImage` |
| `Output: ImageName, SaveOnly, SaveImages, SaveCubes` | `Output: Name, Images, Also, Cubes` |
| `Image: Npix` | `Image: NPix` |
| `Image: Mode` | `Output: Mode` |
| `Image: NFacets` | `Facets: NFacets` |
| `Image: Weighting, Robust, Super, MFSWeighting` | `Weight: Mode, Robust, SuperUniform, MFS` |
| `Image: RandomSeed` | `Misc: RandomSeed` |
| `Image: Precision, PolMode` | `RIME: Precision, PolMode` |
| `Image: PredictMode` | `RIME: ForwardMode` (the value `DeGridder` becomes `BDA-degrid`) |
| `Image: PSFOversize, PSFFacets, Padding, Circumcision` | the same names in `Facets` |
| `Image: DiamMaxFacet, DiamMinFacet` | `Facets: DiamMax, DiamMin` |
| `DDESolutions: DecorrMode` | `RIME: DecorrMode` |
| `Deconv: MinorCycleMode` | `Deconv: Mode` (the value `MSMF` becomes `HMP`) |
| `Deconv: SearchMaxAbs` | `Deconv: AllowNegative` |
| `Deconv: SidelobeSearchWindow` | `Image: SidelobeSearchWindow` |
| `Comp: CompGridDecorr, CompGridFOV` | `Comp: GridDecorr`, and `GridFov`, which no code reads |
| `Comp: CompDeGridDecorr, CompDeGridFOV` | `Comp: DegridDecorr`, and `DegridFOV`, which no code reads |
| `HMP: PSFBox` | `Deconv: PSFBox` |
| `Freq: GridBandMHz, NFreqBands, NChanDegridPerMS` | `Freq: BandMHz, NBand, NDegridBand` |
| `Freq: Alpha` | `HMP: Alpha` |
| `Freq: PolyFitOrder` | `Hogbom: PolyFitOrder` |
| `Beam: BeamModel, NChanBeamPerMS` | `Beam: Model, NBand` |
| `Log: MemoryLogging, AppendLogFile` | `Log: Memory, Append` |

The migration drops these options, which have no successor: `Parallel: Enable`, `Data: MSListFile`, `Output: SaveIms, OpenImages, DefaultImageViewer, MultiFreqMap`, `Comp: CompGridMode, CompDeGridMode`, `HMP: MSEnable`.

## How the defaults file declares an option

`DDFacet/Parset/DefaultParset.cfg` defines every option, and `--help` is built from it. Adding an option means editing it; [Add a parset option](/ddfacet/how-to/develop/add-a-parset-option) gives the steps.

A line has this form, where the text after the first hash becomes the help text and words of the form `#name:value` become attributes of the option: `NFacets = 3   # Number of facets to use. #type:int #metavar:N`.

| Attribute | Effect |
|---|---|
| `#type:T` | fixes the type to `str`, `int`, `float` or `bool`; otherwise the type is `auto` |
| `#options:A\|B\|C` | sets the list that `--help` shows, and checks the default against it |
| `#metavar:WORD` | sets the word that `--help` shows after the option |
| `#cmdline_only:1` | ignores the option in parsets |
| `#no_cmdline:1` | removes the option from the command line |

A section may hold `_Help = text`, which becomes its heading in `--help`; a section without one, such as `[Predict]`, shows its own name. Three traps of this format explain some defects of `--help`.

- **A whole line that starts with a hash is a comment**, even if indented. An attribute alone on a continuation line is lost. That is why `--Output-Images` has no declared type, why `--Output-StokesResidues` and `--Beam-FITSFrame` show no list of values, and why `--Selection-TimeRange` shows no value form.
- **A word written without its hash stays in the help text**, as `type:float` for `--Weight-SigmoidTaperInnerCutoff` and `%metavar:DIR` for `--Cache-Dir`. These options then have no declared type.
- **The explanation at the end of the file gives the attribute as `#cmdline-only:1`**, with a hyphen, while the parser knows `cmdline_only`, with an underscore. It also describes an alias mechanism for short option names: the parser reads the form `Name|Alias`, the option parser creates no such flag, and no option of the file uses it.

## See also

[DDF.py options](/ddfacet/reference/ddf-options) for every option and its type; [Log format](/ddfacet/reference/log-format) for where the log prints the settings it took; [Environment variables](/ddfacet/reference/environment-variables) for settings that are not options; [Output products](/ddfacet/reference/output-products) for the parset among the files of a run.
