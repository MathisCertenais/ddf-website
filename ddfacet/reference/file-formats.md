---
title: "File formats"
---

*Reference · [DDFacet reference](/ddfacet/reference) · [DDFacet](/ddfacet)*

This page describes the files that DDFacet and its SkyModel tools read and write, other than images and Measurement Sets: sky models, cluster catalogues, solution files, region files and the small inputs in text and in JSON (JavaScript Object Notation). Read it to read such a file from your own code, or to prepare one by hand. Each structure comes from the code that reads and writes the file, and each was checked by loading a real file from a run of version 1.0.0.0 of this tree, except where an entry says otherwise. Many of these files are NumPy or pickle files. A *pickle* is the native serialisation of Python: a pickled file is loaded with `pickle.load`, and it can run code while loading, so load only files that you trust. A *record array* is a NumPy array whose elements have named fields, like the rows of a table, and a `.npy` file holds one array.

| File | Format | Written by | Read by |
|---|---|---|---|
| `<name>.DicoModel` | pickle | `DDF.py` | `DDF.py`, `MakeModel.py`, `MaskDicoModel.py`, `Restore.py`, killMS |
| `<name>.ClusterCat.npy` | NumPy record array | `MakeModel.py`, `ClusterCat.py` | `DDF.py`, killMS |
| `<name>.NodesCatAll.npy`, `.NodesCatImaged.npy` | NumPy record array | `DDF.py` | any program of the reader |
| `<name>.npy` (source catalogue) | NumPy record array | `MakeModel.py` | killMS |
| `<name>.DicoFacet` | pickle | `DDF.py` | any program of the reader |
| `<name>.facetCoord.txt` | text | `DDF.py` | any program of the reader |
| `killMS.<name>.sols.npz` | NumPy archive | killMS | `DDF.py` |
| `<name>.reg` | region text of the DS9 image viewer | several | `MakeMask.py`, `MakeModel.py` |

## DicoModel

A *DicoModel* holds the sky model that a deconvolution found, as a list of components with their spectra. It is what `--Predict-InitDicoModel` reads, and what killMS can use as a sky model. It is a Python pickle of a dictionary, saved in protocol 4 with `DDFacet.Other.MyPickle.Save`. These keys appear in a file from any mode. A real example:

| Key | Type | Meaning |
|---|---|---|
| `Type` | text | the algorithm: `HMP`, `Hogbom`, `SSD`, `SSD2`, `SSD3`, `WSCMS`, `WSCMS2`, `MultiSlice` |
| `RefFreq` | float | the reference frequency of the spectra, in Hz |
| `ModelShape` | tuple | the shape `(nband, npol, nx, ny)` of the image, in pixels |
| `GD` | dictionary | every option of the run, as a dictionary of sections |
| `Comp` | dictionary | the components, in a layout that depends on `Type`, absent from a `MultiSlice` file |

A real example:

```text
Type        'HMP'
RefFreq     120683593.75
ModelShape  (1, 1, 729, 729)
Comp        dictionary of 433 components
```

In `Comp`, a key is a pair of integer pixel coordinates `(a, b)`. The docstring of the code calls them $`(l,m)`$, and they are pixels. They do not follow the order of FITS (Flexible Image Transport System) images. In an image of `n` pixels, the key `(a, b)` is the pixel at row `b` and column `n-1-a`, counted from 0, of the array that a FITS reader returns. In a real image of 729 pixels, the component with the key `(530, 460)` sits at row 460 and column 198 of `<name>.app.model.fits`.

### `HMP`

Each value of `Comp` is a dictionary.

| Key | Shape | Meaning |
|---|---|---|
| `SolsArray` | `(nfunc, npol)`, `float32` | the flux of each basis function at this position, in Jy |
| `SumWeights` | `(npol,)`, `float32` | a running sum of the weights of the fit |

A further key `ListScales` of the file lists the basis functions, in the order of the first axis of `SolsArray`. Each item is a dictionary.

| Key | Meaning |
|---|---|
| `ModelType` | `Delta` for a point, or `Gaussian` |
| `Scale`, `CodeTypeScale` | the index of the scale in `--HMP-Scales`, 0 for a point |
| `Alpha` | the spectral index of the function |
| `SumFunc` | the integral of the function |
| `ModelParams` | the shape of a Gaussian, `(sigma_major, sigma_minor, theta)` in pixels, and zeros for a point |
| `Model` | the image of a Gaussian function, absent for a point |

So with a point source of the simplest kind, as in a single band:

```python
import pickle
model = pickle.load(open("clean.DicoModel", "rb"))
comp = model["Comp"][(364, 364)]
print(comp["SolsArray"], comp["SumWeights"])   # [[2.9022763]] [45.]
```

### `Hogbom`

Each value of `Comp` holds `SumWeights` and, for each Stokes parameter, an array named after it, such as `SolsArray_I`. That array holds the coefficients of the polynomial spectrum, with `--Hogbom-PolyFitOrder` terms. The key `ListScales` holds the text `Delta`.

### `WSCMS`

`Comp` has one level more: its keys are the indices of the scales. Under a scale, the key `NumComps` gives a count, and each other key is a position. The file also holds `Scale_Info`, which gives for each scale its width `sigma` in pixels, its `kernel` and the `extent` of the kernel.

### `SSD` and `SSD2`

Each value of `Comp` is a dictionary with one key, `Vals`: a list that holds one array, with one number per fitted parameter. The key `SolveParam` of the file names those parameters, in order. A file keeps the pixels of an island that ended at zero: in a real `SSD` file, 4809 of 7487 entries held a non-zero flux.

| Mode | `SolveParam` in a real file | Flux density at frequency $`\nu`$ |
|---|---|---|
| `SSD` | `['S', 'Alpha']` | $`S\,(\nu/\nu_0)^{\alpha}`$ |
| `SSD2` | `['Poly0', 'Poly1']` | $`p_0 \exp \sum_{n \geq 1} p_n \log^n(\nu/\nu_0)`$ |

Here $`\nu_0`$ is `RefFreq`, the logarithm is natural, and $`p_n`$ stands for `Poly<n>`. The flux density is in Jy. A further parameter `GSig`, if present, gives the standard deviation of a Gaussian, in pixels. The number of `Poly<n>` terms is that of `--SSD2-PolyFreqOrder`.

```python
import pickle
model = pickle.load(open("ssd.DicoModel", "rb"))
print(model["SolveParam"])        # ['S', 'Alpha']
print(model["Comp"][(415, 184)])  # {'Vals': [array([ 0.00033089, -0.09705934])]}
```

### `SSD3`

In this mode, `Comp` has no pixel keys. It holds whole images, whose two last axes follow the order `(a, b)` of the keys above.

| Key | Shape | Meaning |
|---|---|---|
| `Vals` | `(nparam, nx, ny)`, `float32` | the parameters per pixel, in the order of `SolveParam` |
| `Weights` | `(nx, ny)`, `float32` | the weight of each pixel, used when several estimates of a pixel are combined |
| `IsUnnormalized` | `(nx, ny)`, `bool` | the pixels whose values were not yet divided by that weight |
| `CurrentResid` | `(nband, 1, nx, ny)`, `float32` | the estimate of the residual that goes with the fit |

The parameters are named as for `SSD2`, and the flux density follows the same formula, with the exponent limited to the range from -10 to 10. The file also holds `GridFreqs`, the frequencies of the bands in Hz, and `PastModels` and `PastModels_Resid`, the store of `--SSD3-NLookBackModels`, empty at the default.

### `MultiSlice`

A file of this mode has no `Comp`. It holds the model as an image of coefficients.

| Key | Shape or value | Meaning |
|---|---|---|
| `CoefImage` | `(nterm, 1, nx, ny)`, `float32` | the terms of the spectrum per pixel, whose axes follow the order `(a, b)` of the keys above |
| `FluxScale` | `Exp` in a real file | the form of the spectrum |
| `ScaleS0` | `linear` in a real file | the scale of the first term: `linear`, or `log` for a power of ten |

With `Exp` and `linear`, the flux density follows the formula of `SSD2`, with $`p_n`$ the term `n` of `CoefImage`.

## Cluster catalogues

A *cluster catalogue* lists the directions of a calibration or of the facets. A direction is a region of sky that is treated as one, and it may hold many sources. Each row gives the position of the centre of a direction; the word *cluster* means a group of sources around it. It is a NumPy record array with this type, called `dtypeClusterCat` in `SkyModel/Sky/ClassSM.py`.

| Field | NumPy type | Meaning |
|---|---|---|
| `Name` | `S200` | a name, as bytes |
| `ra` | `float64` | right ascension, in radians |
| `dec` | `float64` | declination, in radians |
| `SumI` | `float64` | the total flux of the direction, in Jy |
| `Cluster` | `int64` | the number of the direction |
| `l`, `m` | `float64` | the direction cosines relative to the phase centre, absent from the files of `ClusterCat.py` and of `MakeModel.py --ds9PreClusterFile` |

These files have this form.

- `<name>.ClusterCat.npy`, from `MakeModel.py` and `ClusterCat.py`, where `ClusterCat.py` leaves `SumI` at zero
- `<name>.NodesCatAll.npy`, from `DDF.py`: the directions as given
- `<name>.NodesCatImaged.npy`, from `DDF.py`: the directions after the facets were cut, where `Name` and `SumI` are empty
- the `ClusterCat` and `SkyModel` arrays inside a solution file

`--Facets-CatNodes` needs the fields `ra` and `dec`, and other fields of a file are taken as they are. A catalogue can thus be made by hand, as in this sketch with one direction.

```python
import numpy as np
cat = np.zeros(1, dtype=[("Name", "S200"), ("ra", float), ("dec", float), ("SumI", float),
                         ("Cluster", int), ("l", float), ("m", float)]).view(np.recarray)
cat.ra[0], cat.dec[0], cat.SumI[0] = np.radians(202.4), np.radians(47.5), 1.0
np.save("nodes.npy", cat)
```

## Source catalogues

A *source catalogue* lists single components, for use as a sky model by killMS. `MakeModel.py` writes it as `<BaseImageName>.npy`, with its clustering in the field `Cluster`. It is a NumPy record array with this type, called `dtypeSourceList` in `SkyModel/Sky/ClassSM.py`.

| Field | Meaning | Unit |
|---|---|---|
| `Name`, `Patch` | the names of the source and of its group, as bytes | |
| `ra`, `dec` | the position | radians |
| `Sref` | the flux density at the reference frequency | Jy |
| `I`, `Q`, `U`, `V` | the Stokes parameters | Jy |
| `L`, `RM`, `RMPhi`, `AlphaL` | the linear polarisation and rotation measure | |
| `RefFreq` | the reference frequency | Hz |
| `alpha` | the spectral index | none |
| `ESref`, `Ealpha` | uncertainties | |
| `kill` | whether calibration solves for this source | 0 or 1 |
| `Cluster` | the number of its direction | |
| `Type` | 0 for a point, 1 for a Gaussian | |
| `Gmaj`, `Gmin`, `Gangle` | the Gaussian's axes and angle | radians |
| `Select`, `Exclude` | selection flags | |
| `l`, `m` | the direction cosines | |

This is the full list, which `observation/sky.npy` follows. A file from `MakeModel.py` lacks `Patch`, `L`, `RM`, `RMPhi` and `AlphaL`, and has two further fields, `X` and `Y`, the position in image pixels. The fields `Cluster` and `kill` tell killMS how to group the sources.

## Solution files

A *solution* is one calibration result. DDFacet reads solutions through `--DDESolutions-DDSols`, in three formats.

### killMS `.sols.npz`

This is a NumPy archive with these arrays, written by killMS and described in the [killMS reference](/killms/reference/solution-files). The dimensions below are `nt` time intervals, `nf` frequency domains, `na` stations and `nd` directions.

| Array | Shape | Meaning |
|---|---|---|
| `Sols` | `(nt,)` record array | the fields `t0`, `t1` (seconds, the limits of each interval), `G`, `Stats` and `HasSolved` |
| `Sols["G"]` | `(nt, nf, na, nd, 2, 2)`, `complex64` | the gains |
| `ClusterCat` | `(nd,)` | the directions, as a cluster catalogue |
| `SkyModel` | `(nd,)` | the same, read in place of `ClusterCat` for the direction positions |
| `StationNames` | `(na,)` | the station names |
| `FreqDomains` | `(nf, 2)` | the limits of each frequency domain, in Hz |
| `BeamTimes` | record array | the times at which the beam was computed, which replace `--Beam-DtBeamMin` if not empty |
| `MSName`, `MSNameTime0`, `ModelName`, `PreApplyTimes`, `MeanDataFreqPerSolBand` | various | information not used by DDFacet |
| `MaskedSols` | optional | directions marked as masked, which DDFacet replaces by unit matrices |

### `.zarr` solutions

A `.zarr` store holds the same content, with chunks that allow reading a part of the file. When a name is given in `--DDESolutions-DDSols`, a `.zarr` store next to the `.npz` file takes precedence. The code is in `DDFacet/Other/JonesZarrIO.py`. No such store was read for this page.

### H5parm

An H5parm is a file in HDF5 (Hierarchical Data Format version 5), in the layout of the LoSoTo tool. The value of `--DDESolutions-DDSols` has this form.

```text
<path>.h5:<solset>+<solset>/<soltab>+<soltab>
```

- Everything before the colon is the file path, which may hold shell wildcards.
- The first list names the solsets, whose directions are concatenated.
- The second list names the soltabs, from `tec000`, `phase000` and `amplitude000`. A valid set does not mix `tec000` with `phase000`.
- Without the colon part, `sol000/tec000` is used.

The directions come from the table `source` of the solset. This route rests on the code: it was not run for this page.

## Region files

A *region file* marks places on the sky, in the text format of the DS9 image viewer.

### Regions that DDFacet writes

| File | Content |
|---|---|
| `<name>.tessel.reg`, `<name>.psf.tessel.psf.reg` | a red point at each facet centre, labelled `[F<facet>_S<direction>]`, and green dashed lines around each facet |
| `<name>.PointingCenter.reg` | a blue point per Measurement Set, labelled `MS_<i>` |
| `<sm>.reg`, `<sm>.tessel.reg`, from `MakeModel.py` | the sources and directions of the sky model `<sm>`, and the cells of its tessellation |

Coordinates are in degrees, in the `fk5` frame.

```text
# Region file format: DS9 version 4.1
global color=green dashlist=8 3 width=1 font="helvetica 10 normal roman" select=1 highlite=1 dash=0 fixed=0 edit=1 move=1 delete=1 include=1 source=1
fk5
point(205.230331,48.716092) # text={[F0_S1]} point=circle 5 color=red width=2
line(206.811914,46.436538,203.999708,47.196368) # line=0 0 color=green dash=1 
```

### Regions that DDFacet reads

`MakeMask.py --ds9Mask` and `MakeModel.py --ds9PreClusterFile` read a region file, through the `regions` package, with `SkyModel/Sky/ModRegFile.py`. Only sky coordinates are understood, and these shapes: `circle`, `box`, `ellipse` (treated as a box), `line` and `point`. Any other shape stops the program with a `NameError`. The colour selects what the region means: a region whose colour holds the word `red` is an *exclusion*, and any other colour is an inclusion. A colour in hexadecimal counts as an exclusion if its red part is not `00`. A line is never an exclusion.

## FITS masks

`--Mask-External` reads a FITS image with one header data unit (HDU) and four axes, of the size of the image after rounding. A non-zero pixel may be deconvolved. `MakeMask.py` writes such files. An empty mask stops the run.

## FITS beams

A beam for `--Beam-Model=FITS` is a set of eight FITS files, a real and an imaginary part for each Jones term. `--Beam-FITSFile` gives the pattern of their names.

| Variable | Replaced by |
|---|---|
| `$(corr)`, `$(xy)` | the term in lower case, such as `xx` or `rr` |
| `$(CORR)`, `$(XY)` | the same in upper case |
| `$(reim)`, `$(REIM)`, `$(ReIm)` | `re`, `RE`, `Re` or `im`, `IM`, `Im` |
| `$(realimag)`, `$(REALIMAG)`, `$(RealImag)` | `real`, `REAL`, `Real` or `imag`, `IMAG`, `Imag` |
| `$(stype)`, `$(STYPE)` | the station type, in a JSON configuration |

The value `unity` applies a unit matrix.

### JSON configuration

A JSON file assigns patterns to *station types*, for an array with stations of several kinds. `--Beam-FITSFile` takes a file, or several separated by commas. A file holds one or more named blocks. Each block may have the keys `patterns` and `define-stationtypes`, and no other.

```json
{
  "lband": {
    "patterns": {
      "cmd::default": ["$(stype)_$(corr)_$(reim).fits"]
    },
    "define-stationtypes": {
      "cmd::default": "meerkat",
      "ska000": "ska"
    }
  }
}
```

This block gives the type `meerkat` to all stations except `ska000`, whose type is `ska`.

- `cmd::default` is the name of the default, in both tables.
- A station name that starts with `~` is a regular expression, such as `~ska[0-9]{3}`. If it matches no station, the run stops.
- A type may have a list of patterns, for different frequency ranges. The pattern whose range is closest to the frequencies of the Measurement Set is taken, and the first of equals.
- Blocks are chained: each adds patterns and types to the ones before, even across files. A station given two different types stops the run.

Without a JSON file, the pattern may not hold `$(stype)`, and all stations share it. This route rests on the code: no FITS beam was run for this page.

## Lists of Measurement Sets

A list for `--Data-MS` is a text file whose name ends in `.txt`, with one entry per line. An entry follows the syntax of the entry `--Data-MS` in [DDF.py options](/ddfacet/reference/ddf-options#section-data).

```text
observation/tutorial.MS
```

A line in the form `host:path` assigns that Measurement Set to a host, for runs under MPI (Message Passing Interface). In that form, each line must have a host. With several processes per computer, the form `host@rank:path` assigns the MS to one process.

## Lists of fields

`--Image-MultiFieldFile` reads a text file whose name ends in `.txt`. Its first line is skipped, and each other line gives the right ascension, the declination and the field of view in arcseconds, separated by one space. This mode stops at start in this version, so the file below was parsed and not imaged.

```text
ra dec FOVarcsec
13:29:36.0 +47:30:00.0 7200
13:40:00.0 +48:00:00.0 3600
```

## Facet coordinates

`<name>.facetCoord.txt` gives the centre of each facet. The comment that the code means to write as a header is not written, so the file holds lines only, with four columns.

```text
13:40:55.279, +48.42.57.931, 3.581945, 0.850256
```

The columns are the right ascension in sexagesimal form, the declination in sexagesimal form with dots, and the same two in radians. `<name>.DicoFacet` is a pickle of a dictionary with one entry per facet, numbered from 0. Each value is a dictionary of the facet's geometry, with these useful keys.

| Key | Meaning |
|---|---|
| `Polygon` | the corners of the facet, in direction cosines |
| `RaDec` | the centre, in radians |
| `pixCentral` | the centre, in pixels of the image |
| `NpixFacet`, `NpixFacetPadded` | the size, before and after padding |
| `iDirJones` | the direction of the solutions that this facet uses |
| `lmShift`, `lmExtent`, `lmExtentPadded` | the position and extent, in direction cosines |

## See also

- [Output products](/ddfacet/reference/output-products): which run writes which file.
- [SkyModel commands](/ddfacet/reference/skymodel-commands): the programs that make these files.
- [killMS solution files](/killms/reference/solution-files): the solution format in full.
- [Parset syntax](/ddfacet/reference/parset-syntax): the format of a parset.
