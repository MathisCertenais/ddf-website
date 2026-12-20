---
title: "SkyModel commands"
---

*Reference · [DDFacet reference](/ddfacet/reference) · [DDFacet](/ddfacet)*

The package `SkyModel` installs with DDFacet. It provides the commands that work on images and sky models outside an imaging run: making a mask from an image, finding the sources in an image, grouping them into directions for calibration, and converting between sky model forms. This page describes the commands of this tree (DDFacet version 1.0.0.0): what each reads, what it writes, and each of its flags. Where `--help` or a comment differs from the code, the entry follows the code and says so.

Each entry has a purpose, a usage line, flags and outputs. In a table, `Default` is the value the parser gives and `(none)` means no default value. A word in angle brackets is a placeholder. Most commands save their parsed options in a pickle in the working directory, such as `last_MakeMask.obj`; these can be deleted. Most also print `Warning: a bytes-like object is required, not 'str'` at start, which is harmless.

Terms used below: a *mask* is an image of zeros and ones marking where deconvolution may place components; a *cluster* or *direction* is a group of sources that calibration treats as one; a *tessellation* cuts the sky into the cells closest to a set of points; a *DicoModel* is the file in which `DDF.py` saves a deconvolved model ([File formats](/ddfacet/reference/file-formats#dicomodel)); FITS (Flexible Image Transport System) is the usual astronomical image format; BBS (BlackBoard Selfcal) is a LOFAR calibration program whose text sky model form these tools share; DS9 is an astronomical image viewer with a region text format; the PSF (point spread function) is the response of the instrument to a point source.

## The commands

| Command | Reads | Makes |
|---|---|---|
| `MakeMask.py` | a restored image | a mask image |
| `MakeCatalog.py` | a restored image | a source catalogue, through PyBDSF |
| `ClusterCat.py` | a PyBDSF catalogue | a cluster catalogue |
| `MakeModel.py` | a DicoModel, or a sky model file | a clustered sky model, and a cluster catalogue |
| `MaskDicoModel.py` | a DicoModel and a mask | a smaller DicoModel |
| `Gaussify.py` | an image and a mask | a sky model of Gaussians |
| `ExtractPSources.py` | an image | a sky model of point sources |
| `MyCasapy2bbs.py` | a model image | a sky model |
| `dsm.py` | images and region files | a DS9 display |
| `dsreg.py` | an image and a region file | a DS9 display |

`PEX.py` is a further script, not installed; its entry follows `ExtractPSources.py`. A common sequence for a sky model is `MakeMask.py`, a deconvolution with that mask, then `MakeModel.py` to cluster the result for killMS. Another is `MakeCatalog.py` then `ClusterCat.py`, to find directions from an image.

## Masks

### `MakeMask.py`

Makes a mask from a restored image by thresholding. It estimates the noise at each pixel, and a pixel enters the mask if it stands above `--Th` times the noise there. It is the usual way to prepare `--Mask-External` for `DDF.py`. The noise comes from *minimum statistics*: the most negative value in a box around each position, scaled by what Gaussian noise would give for a box of that size. Noise is the only source of negative values in a good image, so sources do not raise this estimate. Run: `MakeMask.py --RestoredIm=<image.fits> --Th=5 --Box=30,2`.

| Flag | Default | Meaning |
|---|---|---|
| `--RestoredIm` | (none) | the input image, required |
| `--Th` | `10` | the threshold, in units of the local noise |
| `--Box` | `30,2` | the box size and the step, in pixels |
| `--OutName` | `mask` | the middle of the output name |
| `--OutNameNoiseMap` | (empty) | the base name of a noise map to write |
| `--ExternalMask` | (empty) | a mask combined with this one by a logical AND |
| `--ds9Mask` | (empty) | a DS9 region file, as explained below |
| `--UseIslands` | `0` | also finds islands, and filters them by a fit to the PSF |
| `--RevertInput` | `0` | multiplies the image by -1 first |
| `--ConvNoise` | `0` | smooths the noise map with a Gaussian |
| `--OutMaskExtended` | `0` | the base name of a mask of extended emission |
| `--BaseImageName` | (empty) | the base name of a DicoModel, for the bright and faint split |
| `--SplitBrightFaint` | `0` | splits the DicoModel into bright and faint parts |
| `--SplitBrightFaintMethod` | `Overall` | method of that split: `Overall`, `PerFacet` or `OverallDEAP` |
| `--BrightMaxRadius` | `0` | a limit on the radius of bright sources, `0` turning it off |
| `--BrightMaxNDir` | `45` | `Overall` method: maximum number of bright islands |
| `--BrightMinScoreFrac` | `0.0` | `Overall` method: keep islands scoring at least this fraction of the best (`0` = no cut) |
| `--ExtendedMedThres` | `0.1` | sets what counts as extended for `--OutMaskExtended` |

**Output.** The mask goes to `<RestoredIm>.<OutName>.fits`, so `--OutName` is part of the name, not a whole name. The mask has the header of the image; the help text's statement that the default adds `.mask.fits` to the image name is right. With `--OutNameNoiseMap=<n>` it also writes `<n>.fits`, the noise map, and `<n>.mean.fits`, an image of zeros, a pair that some tools ask for.

**`--ds9Mask`.** The region file changes the mask inside its regions: circles of an inclusion colour are added to the mask at the same threshold, and regions in red are removed. The help text says green includes and red excludes; [File formats](/ddfacet/reference/file-formats#regions-that-ddfacet-reads) gives the colour rule.

**`--ExternalMask`.** The two masks are combined by a logical AND, so only pixels in both remain. The help text says "in addition", which suggests the opposite.

**`--OutMaskExtended=<n>`.** A place where the noise map falls below `--ExtendedMedThres` times its median counts as extended emission, the box there holding no negative pixel. The command groups these places into islands and writes `<n>.fits`, `<n>.pickle` (the outlines, as a list of arrays of right ascension and declination) and `<n>.reg`.

**`--SplitBrightFaint=1`.** With `--BaseImageName=<b>`, it reads `<b>.app.model.fits`, cuts the mask into a bright and a faint part, and aims to split `<b>.DicoModel` into `<b>.Bright.DicoModel` and `<b>.Faint.DicoModel`. The default `Overall` method writes, on the way, `<RestoredIm>.bright_mask.fits`, `<RestoredIm>.faint_mask.fits`, `<RestoredIm>.convex_mask.fits`, `<RestoredIm>.bright_cal.reg`, `<RestoredIm>.BrightFaint_ClusterCat.npy` and `<RestoredIm>.BrightFaint_ClusterCat.npy.MultiField.txt`. This page did not test the split; check that the two DicoModel files appear.

The `--help` of this program gives the task as "to build a boolean mask file from a restored fits image". `ClusterCat.py` prints the same line by mistake.

### `MaskDicoModel.py`

Removes components from a DicoModel outside a mask, or removes negative ones. Use it to clean a model before prediction. Run: `MaskDicoModel.py --InDicoModel=<in.DicoModel> --OutDicoModel=<out.DicoModel> --MaskName=<mask.fits>`.

| Flag | Default | Meaning |
|---|---|---|
| `--InDicoModel` | (empty) | the input model |
| `--OutDicoModel` | (none) | the output model, required; the command stops without it |
| `--MaskName` | (none) | a FITS mask: components where it is zero are removed |
| `--NPixOut` | (none) | moves the model to an image of this size |
| `--FilterNegComp` | `0` | removes negative components |
| `--InvertMask` | `0` | keeps the components where the mask is zero |

The help text gives "Name of the fits mask" for three flags; only `--MaskName` is that. `--FilterNegComp` and `--NPixOut` depend on the kind of model: an `HMP` model has neither method and stops with `AttributeError`. `RemoveNegComponants` exists on `SSD`, `SSD2`, `SSD3` and `WSCMS2` models; `ChangeNPix` on `SSD`, `SSD2` and `SSD3`, and stops on a Python 2 `print` statement in `SSD`/`SSD2` and at once in `SSD3`. So on an `HMP` model this command serves for masking only. The log ends with the number of components kept.

## Catalogues and clusters

### `MakeCatalog.py`

Finds the sources of an image with the PyBDSF package (`bdsf` in Python), an optional dependency of DDFacet. A source here is a group of Gaussian components that PyBDSF fits to the image. Run: `MakeCatalog.py --RestoredIm=<image.fits>`.

| Flag | Default | Meaning |
|---|---|---|
| `--RestoredIm` | (none) | the input image, which must exist |
| `--bdsm_thresh_isl` | `10.0` | island threshold of PyBDSF, in units of the noise |
| `--bdsm_thresh_pix` | `10.0` | pixel threshold of PyBDSF, in units of the noise |
| `--bdsm_rms_box` | `30,10` | size and step of the noise box of PyBDSF, in pixels |
| `--rmsmean_map` | (empty) | noise and mean maps for PyBDSF, as `[rms,mean]` |
| `--Parallel` | `1` | no effect |
| `--NCPU` | `0` | no effect on the search, which runs in one process |

**Output.** With `<base>` the image name without `.fits`, it writes `<base>.pybdsf.srl.fits` (source list), `<base>.pybdsf.gaul.fits` (Gaussians), `<base>.pybdsf.sky_in` (the Gaussians as a BBS sky model), `<base>.pybdsf_rms.fits` (noise map), `<base>.pybdsf_mean.fits` and, from PyBDSF, `<image>.pybdsf.log`. If `<base>.pybdsf.gaul.fits` or `<base>.pybdsm.gaul.fits` exists, the command skips the work and says so; delete that file to run it again.

### `ClusterCat.py`

Groups sources into directions with a genetic algorithm, and writes a cluster catalogue for killMS and for `--Facets-CatNodes`. The input is a PyBDSF source catalogue. Bright sources close to each other are first merged, within 2 arcminutes; the algorithm then looks for a tessellation that shares the flux well among the cells. Run: `ClusterCat.py --SourceCat=<catalogue.fits> --NCluster=45`.

| Flag | Default | Meaning |
|---|---|---|
| `--SourceCat` | (empty) | the PyBDSF source catalogue, in FITS |
| `--AvoidPolygons` | (empty) | a pickle of polygons to avoid, as `MakeMask.py --OutMaskExtended` writes |
| `--CentralRadius` | `0.0` | a central radius to avoid, in degrees |
| `--FluxMin` | `0.03` | lowest flux density of a source to use, in Jy |
| `--ExtentMax` | `0.0` | largest size of a source to use, with `0` taking all |
| `--NPop` | `1000` | size of the population of the genetic algorithm |
| `--NGen` | `300` | number of generations |
| `--DoPlot` | `1` | draws plots during the search |
| `--BigPolygonSize` | `0.5` | area above which an avoided polygon counts as big, in square radians on the $`(l,m)`$ plane |
| `--NCluster` | `45` | number of directions |
| `--NCPU` | `1` | number of processes |
| `--OutClusterCat` | (empty) | name of the output catalogue |
| `--FitnessType` | `Fair` | quantity to optimise: `Fair`, `BrightCal` or `PrimaryBeam` |

**Output.** The catalogue goes to `--OutClusterCat`, or by default to `<SourceCat>.ClusterCat.npy`. A region file `<SourceCat>.tessel.reg` shows the tessellation; the format is in [File formats](/ddfacet/reference/file-formats#cluster-catalogues). This catalogue has no fields `l` and `m`, and its field `SumI` is left at zero.

If fewer sources than `2 * NCluster` pass `--FluxMin`, the threshold is ignored and all sources are used. The run stops if the catalogue has fewer sources than directions. `--DoPlot=0` is needed on a computer with no display, unless `DOSHOW=0` is set. The `--help` text calls this a "Task to build a boolean mask file from a restored fits image", copied from `MakeMask.py`.

### `MakeModel.py`

Turns a sky model into a clustered one, for calibration. Its usual input is the DicoModel of a deconvolution. It writes a source catalogue, cuts the sky into `--NCluster` directions, and saves the result. It has three modes, depending on the flags. Run: `MakeModel.py --BaseImageName=<name> --NCluster=<n> --DoPlot=0`.

Here `<name>` is the `--Output-Name` of the `DDF.py` run, and `<n>` the number of directions.

| Flag | Default | Meaning |
|---|---|---|
| `--SkyModel` | (empty) | an input sky model file, in the BBS form or as `.npy` |
| `--BaseImageName` | (empty) | the base name of a run, for `<name>.DicoModel` |
| `--OutSkyModel` | (empty) | the output name, used when concatenating models |
| `--MaskName` | (empty) | a mask: components where it is zero are removed |
| `--CleanNegComp` | `0` | removes some negative components, by a local test |
| `--RemoveNegComp` | `0` | removes all negative components |
| `--NCluster` | `0` | number of directions |
| `--DoPlot` | `1` | plots the tessellation |
| `--DoSelect` | `0` | passes a selection flag to the sky model reader; the help calls it deprecated |
| `--DoPrint` | `0` | prints the source list at the end; the help calls it deprecated |
| `--CMethod` | `4` | clustering method, as below |
| `--ds9PreClusterFile` | (empty) | a DS9 region file that sets the directions |
| `--NoGaussian` | `0` | replaces Gaussian components by points |
| `--FromClusterCat` | (empty) | an external cluster catalogue to use |
| `--ApparantFlux` | `1` | clusters on apparent flux, from `<name>.Norm.fits` |

**From a DicoModel.** With `--BaseImageName`, the command needs `<name>.DicoModel`, `<name>.dirty.fits` for the coordinates, and with a beam model `<name>.Norm.fits`. If the run took its dirty image from the cache, `<name>.dirty.fits` may be missing and the command fails; see [Output products](/ddfacet/reference/output-products#when-images-are-missing).

**Output.** With `<sm>` the name of the sky model (`<name>.npy` in the case above), the command writes these files.

| File | Holds |
|---|---|
| `<sm>` | the source catalogue, with the field `Cluster` filled |
| `<sm>.ClusterCat.npy` | the directions, as a cluster catalogue |
| `<sm>.reg` | the sources and directions, as a DS9 region file |
| `<sm>.tessel.reg` | the cells of the tessellation |
| `<sm>.pickle` | a pickle of the catalogue, the directions and the settings of the run |

**`--CMethod`.** The value selects one clustering method.

| Value | Method |
|---|---|
| `1` | `ClassClusterClean`: picks the brightest source and grows clusters around such sources |
| `2` | `ClassClusterTessel`: starts with a fine tessellation and merges cells |
| `3` | `ClassClusterRadial`: groups in angular sectors and rings around the centre; it can return more directions than `--NCluster` |
| `4` | `ClassClusterKMean`: k-means, started from method 1 or from `--ds9PreClusterFile` |
| `5` | `ClassClusterSquareRadial`: square sectors (not listed in `--help`) |

**`--ds9PreClusterFile` alone.** With `--NCluster=0`, the command does no clustering: it turns the regions into `<file>.ClusterCat.npy`, one direction per region, and stops. With `--NCluster` set, the regions start the k-means of method 4.

**`--FromClusterCat`.** With `--NCluster=0`, the directions come from this catalogue and sources are assigned to the nearest one.

**`--SkyModel` with commas.** A comma-separated list of `.npy` models is concatenated in `--OutSkyModel`, with cluster numbers shifted so as not to collide.

### `Gaussify.py`

Fits Gaussians to the islands of a mask and writes a sky model. Run: `Gaussify.py --RestoredImage=<image.fits> --MaskName=<mask.fits> --Osm=<name>`.

| Flag | Default | Meaning |
|---|---|---|
| `--RestoredImage` | (empty) | the input image |
| `--MaskName` | (empty) | the mask that defines the islands |
| `--Osm` | (empty) | the output sky model, by default the name of the image |
| `--PSF` | (empty) | the beam `major,minor,angle`, in arcseconds, arcseconds and degrees, by default from the header |
| `--Pfact` | `1` | a factor on the size of the beam |
| `--DoPlot` | `0` | draws plots |
| `--DoPrint` | `0` | prints the results |
| `--NCPU` | `6` | number of processes |

**Output.** The sky model is `<Osm>.npy`, with `<Osm>.ClusterCat.npy` and `<Osm>.reg` for DS9.

### `ExtractPSources.py`

Finds islands above a threshold and fits point sources to them.

> **Caution.** In this version the command stops with `NameError: name 'stop' is not defined`, at the step `Labeling islands`: the island finder requires a mask and this command has no way to give it. `PEX.py` below gives such a mask and works.

Run: `ExtractPSources.py --im=<image.fits> --Osm=<name> --snr=7`.

| Flag | Default | Meaning |
|---|---|---|
| `--im` | (empty) | the input image |
| `--Osm` | (empty) | the output sky model, by default the name of the image |
| `--PSF` | (empty) | the beam `major,minor,angle`, in arcseconds, arcseconds and degrees, by default from the header |
| `--Pfact` | `1` | a factor on the size of the beam |
| `--DoPlot` | `1` | draws plots |
| `--DoPrint` | `0` | prints the results |
| `--Boost` | `3` | a step in pixels for the noise estimate |
| `--snr` | `7` | signal-to-noise above which an island starts |

The output would be `<Osm>.npy`, `<Osm>.ClusterCat.npy` and `<Osm>.reg`.

### `PEX.py`

A variant of `ExtractPSources.py`, not installed as a command. Run it through Python from the source tree with `python SkyModel/PEX.py`.

| Flag | Default | Meaning |
|---|---|---|
| `--im` | (empty) | the input image |
| `--Osm` | (empty) | the output sky model |
| `--PSF` | (empty) | the beam `major,minor,angle` |
| `--Pfact` | `1` | a factor on the size of the beam |
| `--DoPlot` | `1` | draws plots |
| `--DoPrint` | `0` | prints the results |
| `--Boost` | `3` | a step in pixels for the noise estimate |
| `--ConvolveInput` | `0` | accepted, not used in the code |
| `--snr` | `7` | signal-to-noise above which an island starts |
| `--NoiseImage` | (none) | a noise image |
| `--NoiseBox` | `300` | the box of the noise estimate, in pixels |
| `--MaskImage` | (none) | a mask image |
| `--ChFreq` | `0` | a channel frequency, in MHz |
| `--NodesFile` | (empty) | accepted, not used in the code |

The help text gives "Mask image" for three flags; it applies to `--MaskImage` alone. It writes `<im>.PEXNoise.fits`, `<im>.PEXMask.fits`, `<im>.GaussFit.fits`, and the sky model as `<Osm>.reg` and `<Osm>.pickle`.

### `MyCasapy2bbs.py`

Turns a model image into a sky model in which each non-zero pixel becomes a point source; the name recalls the BBS sky model format.

> **Caution.** In this version the command stops with `AttributeError: recarray has no attribute I` in the step that builds the sky model, with or without `--AutoMask`.

Run: `MyCasapy2bbs.py --ModelIm=<model.fits> --RestoredIm=<restored.fits> --ResidualIm=<residual.fits>`.

| Flag | Default | Meaning |
|---|---|---|
| `--ModelIm` | (empty) | the input model image |
| `--RestoredIm` | (none) | a restored image, for the automatic mask |
| `--ResidualIm` | (none) | a residual image, for the automatic mask |
| `--AutoMask` | `1` | keeps only components inside a mask made from those images |

The output would be `<sm>.npy`, `<sm>.reg` and `<sm>.ClusterCat.npy`, with `<sm>` the name of the model image.

## Display

These two commands call the DS9 viewer, which must be installed. Without it the shell prints an error, and the command ends all the same.

### `dsm.py`

Opens images in DS9 on one scale, locked together by sky position. It has no flags; its arguments are image names and `.reg` files to overlay. Shell wildcards work. The scale runs from -10 to 40 times the rms of the last image, measured on 10,000 random pixels. Run: `dsm.py <image1.fits> <image2.fits> <regions.reg>`.

### `dsreg.py`

Opens an image in DS9 with a region file. It has no flags and takes exactly two arguments. Run: `dsreg.py <image.fits> <regions.reg>`.

## See also

- [File formats](/ddfacet/reference/file-formats): DicoModel, catalogues and region files.
- [Helper commands](/ddfacet/reference/helper-commands): the commands of the package `DDFacet`.
- [DDF.py options](/ddfacet/reference/ddf-options): `--Mask-External`, `--Facets-CatNodes`.
- [How-to guides](/ddfacet/how-to): retained guides for the tasks above.
