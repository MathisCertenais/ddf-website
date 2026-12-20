---
title: "Output products"
---

*Reference · [DDFacet reference](/ddfacet/reference) · [DDFacet](/ddfacet)*

This page lists every file that a run of `DDF.py` writes: what it holds, in which unit, and in which case it appears. It also gives the letter codes that `--Output-Images`, `--Output-Also` and `--Output-Cubes` accept. These codes are the only way to choose images, and the description in `--help` is wrong on several of them, so this page is the one to consult. The lists come from real runs of each mode on a small simulated observation, in version 1.0.0.0 of this tree. Each code was tried and compared with the code in `DDFacet/Imager/ClassDeconvMachine.py`. All file names start with the value of `--Output-Name`, written `<name>` below.

## The notions behind the images

**Dirty, residual, model, restored.** The *dirty image* is the sky blurred by the point spread function (PSF), the response of the telescope to a point source. *Deconvolution* finds a *model*, a list of sources, and the *residual image* is what remains of the data once the model is subtracted. The *restored image* is the model, convolved with a clean Gaussian beam, plus the residual. It is the usual scientific result.

**Apparent and intrinsic flux.** The sky reaches the data through the station beam, and calibration corrections scale it further. An image on the *apparent* flux scale includes those effects: a source far from the pointing centre looks fainter. An image on the *intrinsic* flux scale has them divided out, and shows the true flux density of the sources. The ratio of the two is a map of the square root of the *norm*. Upper-case codes and the names with `int` give intrinsic images, and lower-case codes and the names with `app` give apparent ones. The dirty image follows another naming: `.dirty` is apparent, and `.dirty.corr` is corrected to intrinsic flux.

**A norm that is one.** With no beam and no solutions, the apparent and intrinsic scales are the same. DDFacet then skips the intrinsic images, even if they are requested: `int` files do not appear. The dirty image is the exception, since `.dirty.corr` is written anyway. The test is on the mean norm, so applying solutions is enough to bring these files in.

**Band and cube.** With `--Freq-NBand` above 1, DDFacet computes one image per band. A plain image is the average of the bands, and a *cube* keeps them as planes along the frequency axis, on the fourth axis of the FITS (Flexible Image Transport System) file. `--Output-Cubes` asks for cubes.

**Units.** Images are FITS files, the standard image format of astronomy. Every one carries `BUNIT = 'Jy/beam'`, whatever it holds, so this keyword says nothing about a mask or a model. The table gives the real unit. A *model* image holds a flux density per pixel, in Jy, on single pixels. The *restored* images hold Jy per beam, for the restoring beam of the header (`BMAJ`, `BMIN`, `BPA`, in degrees). A *dirty* or *residual* image is in Jy per PSF beam. Norm images have no unit.

**Axes.** All images have four FITS axes: right ascension, declination, Stokes, frequency. Each has `RA---SIN` and `DEC--SIN` projections, with the phase centre as the reference point (`CRVAL1`, `CRVAL2`). With `--Image-ImageCenterRADEC`, that point does not move, and `CRPIX1` and `CRPIX2` leave the middle of the image.

## Letter codes

`--Output-Images` replaces the default set, `--Output-Also` adds to it, and either may be `all`. Case matters. Other letters are ignored in silence.

### Single images

| Code | File | Holds | Unit | When |
|---|---|---|---|---|
| `d` | `<name>.dirty.fits` | the dirty image, apparent | Jy/beam | when the dirty image is computed, and not read from the cache |
| `D` | `<name>.dirty.corr.fits` | the dirty image, on intrinsic flux | Jy/beam | as `d` |
| `p` or `P` | `<name>.psf.fits` | the PSF, normalised to a peak near 1 | none | when the PSF is computed |
| `n` | `<name>.NormFacets.fits` | the weight of each facet, from 0 to 1, tapered at its edges | none | as `d` |
| `N` | `<name>.Norm.fits` | the norm: the mean squared amplitude of the corrections | none | as `d` |
| `S` or `s` | `<name>.fluxscale.fits` | the square root of the norm, by which intrinsic flux is scaled to apparent flux | none | `Clean`, with a norm other than 1 |
| `m` | `<name>.app.model.fits` | the model, apparent | Jy/pixel | `Clean` |
| `M` | `<name>.int.model.fits` | the model, intrinsic | Jy/pixel | `Clean`, with a norm other than 1 |
| `c` | `<name>.app.convmodel.fits` | the model convolved with the restoring beam, apparent | Jy/beam | `Clean` |
| `C` | `<name>.int.convmodel.fits` | the same, intrinsic | Jy/beam | `Clean`, with a norm other than 1 |
| `r` | `<name>.app.residual.fits` | the final residual, apparent | Jy/beam | `Clean` |
| `R` | `<name>.int.residual.fits` | the final residual, intrinsic | Jy/beam | `Clean`, with a norm other than 1 |
| `i` | `<name>.app.restored.fits` | the restored image, apparent | Jy/beam | `Clean` |
| `I` | `<name>.int.restored.fits` | the restored image, intrinsic | Jy/beam | `Clean`, with a norm other than 1 |
| `x` | `<name>.restored.fits` | the mixed image: the intrinsic model plus the apparent residual | Jy/beam | `Clean` |
| `f` | `<name>.app.restored_mfs.fits` | the restored image, as the weighted sum of the bands | Jy/beam | `Clean` |
| `F` | `<name>.int.restored_mfs.fits` | the same, intrinsic | Jy/beam | `Clean`, with a norm other than 1 |
| `A` | `<name>.alpha.fits` | the spectral index per pixel | none | `Clean`, with several bands |
| `A` | `<name>.alphastd.fits` | the uncertainty of the spectral index | none | as above, with `Hogbom` or `WSCMS2` |

Mixed-scale restoration keeps the noise flat across the image, and shows the true flux of the sources.

### Images per major cycle

These codes give one file per major cycle, numbered from 1 with two digits. All of them need `Clean` mode.

| Code | File | Holds | When |
|---|---|---|---|
| `e` | `<name>.residual<NN>.fits` | the residual at the end of the cycle, apparent | each cycle |
| `o` | `<name>.model<NN>.fits` | the model at the end of the cycle, a cube over the degridding bands | each cycle |
| `k` | `<name>.mask<NN>.fits` | the mask of the cycle, 1 where deconvolution may go | a mask is in use |
| `z` | `<name>.noise<NN>.fits` | the noise map, in Jy/beam | `--Mask-Auto` |
| `z` | `<name>.brutalRestored<NN>.fits` | the restored image of the quick deconvolution behind the mask | `--Mask-Auto` |
| `z` | `<name>.brutalModelConv<NN>.fits` | the convolved model of that deconvolution | `--Mask-Auto` |

The modes `WSCMS` and `WSCMS2` use `k` for two further images: `<name>.GlobalMask.fits`, the mask over all scales, and `<name>.ScaleMask<i>.fits`, one per scale. `WSCMS` looks for the code in `--Output-Images` only, and `WSCMS2` in `--Output-Also` as well.

### Cubes

`--Output-Cubes` accepts these codes. The first column gives the code, and the file name follows from the single image, with `.cube` after `<name>`.

| Code | File | Note |
|---|---|---|
| `d` | `<name>.cube.dirty.fits` | |
| `D` | `<name>.cube.dirty.corr.fits` | |
| `p` or `P` | `<name>.cube.psf.fits` and `<name>.cube.psf.corr.fits` | the second is divided by the square root of the norm |
| `N` | `<name>.cube.Norm.fits` | |
| `S` or `s` | `<name>.cube.fluxscale.fits` | with a norm other than 1 |
| `m` | `<name>.cube.app.model.fits` | |
| `M` | `<name>.cube.int.model.fits` | with a norm other than 1 |
| `c` | `<name>.cube.app.convmodel.fits` | |
| `C` | `<name>.cube.int.convmodel.fits` | with a norm other than 1 |
| `r` | `<name>.cube.app.residual.fits` and `<name>.cube.residual<NN>.fits` per cycle | |
| `R` | `<name>.cube.int.residual.fits` | with a norm other than 1 |
| `i` | `<name>.cube.app.restored.fits` | |
| `I` | `<name>.cube.int.restored.fits` | with a norm other than 1 |

With `--Comp-Sparsification`, the PSF is computed again in each sparsified major cycle except the last, and written as `<name>.<NN>.psf.fits` or `<name>.<NN>.cube.psf.fits`. This rests on the code: the run behind this page had too few cycles to reach it.

### Other codes

The word `all` selects every code, in `--Output-Images`, `--Output-Also` or `--Output-Cubes`. These entries of the `--help` text do not match the code.

| In `--help` | In the code |
|---|---|
| `[X] mixed-scale` | the code is `x` in lower case: `X` writes nothing |
| `[g] intermediate dirty images` | no code reads `g`, and the option it names does not exist |
| `[o] intermediate mOdels (Model_i)` | the file is `<name>.model<NN>.fits` |
| `[e] intermediate rEsiduals (Residual_i)` | the file is `<name>.residual<NN>.fits` |
| only `MmRrIi` for `--Output-Cubes` | `c`, `C`, `d`, `D`, `N`, `p`, `P`, `S`, `s` also work |

### The default set

The default of `--Output-Images` is `DdPAMRIikemz`. It holds `R` and no `r`, `c` or `f`, with these consequences.

- A default run on data with no beam and no solutions has no residual image: `R` asks for an intrinsic one, which the run skips, and `r` is missing. To get one, add `--Output-Also=r`.
- A default run has no convolved model.
- The file `<name>.app.restored.fits` is there in all cases.

> **Caution.** In `Clean` mode, a value of `--Output-Images` that asks for no image of the final stage makes the run fail at its very end, with the message "no pending jobs matching 'save:*'" and exit status 1, once the model is saved. The run `--Output-Mode=Clean --Output-Images=d` does this. Keep at least one of `m`, `r`, `i`, `c`, `x` in the set.

## Files of every run

These files appear in all modes, whatever the codes.

| File | Holds |
|---|---|
| `<name>.rank<N>.log` | the log of rank `N` (`0` for a single process), as [Log format](/ddfacet/reference/log-format) describes |
| `<name>.parset` | every setting that the run used, as [Parset syntax](/ddfacet/reference/parset-syntax) describes |
| `<name>.PointingCenter.reg` | a region file of the DS9 image viewer with the pointing centre of each Measurement Set (MS) |
| `<name>.NodesCatAll.npy` | the directions that define the facets, as a cluster catalogue |
| `<name>.NodesCatImaged.npy` | the directions of the facets of the image |

[File formats](/ddfacet/reference/file-formats) describes these files. These files appear in all modes that use the corresponding set of facets: the image facets in `Dirty`, `Clean` and `Predict` modes, and the PSF facets in `PSF` and `Clean` modes.

| File | Holds |
|---|---|
| `<name>.tessel.reg` | a DS9 region file of the facets of the image |
| `<name>.psf.tessel.psf.reg` | the same for the PSF |
| `<name>.facetCoord.txt` | the centre of each facet of the image, in text |
| `<name>.facetCoord.psf.txt` | the same for the PSF |
| `<name>.DicoFacet` | a Python pickle of the facet layout |
| `<name>.psf.DicoFacet` | the same for the PSF |

## Files of a deconvolution

| File | Holds | When |
|---|---|---|
| `<name>.DicoModel` | the final sky model, as [File formats](/ddfacet/reference/file-formats) describes | at the end of `Clean` |
| `<name>.<NN>.DicoModel` | the model after major cycle `<NN>` | each cycle except the last |
| `<name>.continue.DicoModel` | the final model, when `--Predict-InitDicoModel` names `<name>.DicoModel`: the images and the `.tessel.reg` files take the base name `<name>.continue` too, and the other files keep `<name>` | `Clean` with that model |
| `<name>.Metro.DicoModel` | the model after Metropolis-Hastings sampling | `--Deconv-Mode=SSD` with `--SSDClean-RestoreMetroSwitch` |
| `<name>.Major<i>.DicoModel` | the model after a major cycle of `SSD3` | `--Deconv-Mode=SSD3` |
| `<name>.labelIslands<NN>.fits` | the islands of cycle `<NN>`: each pixel holds the number of its island, from 1, and 0 outside | each cycle of `SSD`, `SSD2` and `SSD3`, whatever the codes |
| `<name>.Taylor<i>.<NN>.fits` | parameter `<i>` of the spectrum per pixel, after cycle `<NN>` | each cycle of `SSD3` |
| `<name>.TaylorW.<NN>.fits` | the weight per pixel of that fit | each cycle of `SSD3` |
| `<name>.MaskZero.<NN>.fits` | 1 outside the islands of the cycle, and 0 inside | each cycle of `SSD3` |
| `<name>.estimated_residual<NN>.fits` | the estimate of the residual that goes with the fit | each cycle of `SSD3` |
| `<name>.metro.model.fits`, `.metro.model.sigma.fits`, `.metro.mask.fits` | the products of that sampling | `--SSDClean-RestoreMetroSwitch` |
| `<name>.model.mean_posterior.int.fits`, `.model.best_individual.int.fits` | the two models of `SSD3` posterior exploration | `--SSD3-Posterior` |

## Files of a prediction, and other cases

| File | Holds | When |
|---|---|---|
| a column of the MS, named by `--Predict-ColName` | the visibilities | `Predict`, and optionally `Clean` and `Dirty` |
| `<MS>/Predict_<column>_ck<chunk>.pickle` | the settings of that writing, inside the MS directory | each time a column is written |
| `<name>.cutsq.model.fits` | the model after `--Predict-MaskSquare` | `Predict` |
| `<name>.model.fits` | the model image | `Dirty` with `--Predict-InitDicoModel` |
| `<name>.stokes.app.residual.fits` | the final residual, in the Stokes parameters of `--Output-StokesResidues` | `Clean`, with `r` in the set |
| `<name>.stokes.int.residual.fits` | the same, intrinsic | `Clean`, with `R` in the set |
| `<name>.cube.stokes.app.residual.fits`, `<name>.cube.stokes.int.residual.fits` | the same as cubes | with `r` or `R` in the cubes |
| `<name>.MeanSmoothNorm.fits`, `<name>.SmoothNorm.fits` | the smooth beam, averaged and per band | `--Beam-Smooth` |
| `<name>.clean.solutions` | intermediate results of the `HMP` minor cycle, as pickled objects | `--Debug-DumpCleanSolutions` |
| `<name>.montblanc.log` | the log of Montblanc | `--RIME-ForwardMode=Montblanc` |
| `<name>.AdaptedClusterCat.npy` | the directions of a `.zarr` solution file, as a cluster catalogue | reading a `.zarr` solution file |

## What each mode writes

The table gives the files of real runs, on one MS with five facets, with the default of `--Output-Images`, starting from an empty cache. The files of [every run](#files-of-every-run) are left out. The word *facets* stands for the two region, text and pickle files of the layout named in the table above.

| Mode | Files |
|---|---|
| `Dirty` | `.dirty.fits`, `.dirty.corr.fits`, image facets |
| `PSF` | `.psf.fits`, PSF facets |
| `Clean` | `.dirty.fits`, `.dirty.corr.fits`, `.psf.fits`, `.app.model.fits`, `.app.restored.fits`, `.DicoModel`, one `.<NN>.DicoModel` per cycle before the last, and per cycle `.residual<NN>.fits`, `.mask<NN>.fits`, `.noise<NN>.fits`, `.brutalRestored<NN>.fits`, `.brutalModelConv<NN>.fits`, image and PSF facets |
| `Predict` | image facets, and the column in the MS |

A `Clean` run with `Mask-Auto` off writes no `mask`, `noise` or `brutal` file. With `--Freq-NBand` above 1 it adds `.alpha.fits`.

### When images are missing

> **Caution.** The dirty image and the PSF are written when they are computed. When a run takes them from the cache, it does not write them. A second `Dirty` run with the same settings ends with success and leaves no `.dirty.fits`, and a `Clean` run after a `Dirty` run leaves none either. With `--Cache-Dirty=reset` and `--Cache-PSF=reset`, the images are computed and written. [The cache](/ddfacet/reference/cache) gives the rules.

A value of `--Output-Mode` that names no known mode writes no image, and the run reports success. See [the entry of that option](/ddfacet/reference/ddf-options#section-output). Each run overwrites files of the same name, with no warning.

## Files outside the output name

| File | Holds |
|---|---|
| `last_DDFacet.obj` | a Python pickle of the options, in the working directory |
| `.ddf_task_logs/` | the task log, as [Log format](/ddfacet/reference/log-format#the-task-log) describes |
| `<MS name>.N<i>.F<f>.D<d>.ddfcache/` | [the cache](/ddfacet/reference/cache) |

## See also

- [DDF.py options](/ddfacet/reference/ddf-options#section-output): the section `Output`.
- [The cache](/ddfacet/reference/cache): why an image may be missing.
- [File formats](/ddfacet/reference/file-formats): DicoModel, catalogues and region files.
- [Log format](/ddfacet/reference/log-format): the log file.
