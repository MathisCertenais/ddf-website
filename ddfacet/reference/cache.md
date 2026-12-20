---
title: "The cache"
---

*Reference · [DDFacet reference](/ddfacet/reference) · [DDFacet](/ddfacet)*

DDFacet stores expensive intermediate results on disk for reuse: the dirty image, the point spread function (PSF), the convolution functions, the imaging weights and others. This store is the *cache*. It saves minutes to hours on a large observation, and it can give wrong results in silence because it does not look at the data. The rules below were read in `DDFacet/Other/CacheManager.py` and where it is used, and tested by changing one setting at a time on a small simulated observation. The option names are in the section `Cache` of [DDF.py options](/ddfacet/reference/ddf-options#section-cache).

> **Caution.** A cached result is judged by the settings alone. If the contents of a Measurement Set column change, or a solution file is rewritten under the same name, DDFacet reuses the old result with no warning. Run with `--Cache-Reset=1` after such a change.

## Where the cache lives

Each Measurement Set (MS) has its own cache directory, named after the MS followed by three numbers and the suffix `.ddfcache`.

```text
<MS name>.N<i>.F<f>.D<d>.ddfcache
```

`<i>` is the position of the MS in the list that the process reads, from 0, `<f>` its `FIELD_ID` and `<d>` its `DATA_DESC_ID`. The same MS at another position has another cache; the first MS of a run on `tutorial.MS` uses `tutorial.MS.N0.F0.D0.ddfcache`. By default the directory sits beside the MS, in the directory that holds it, even when the run works elsewhere. `--Cache-Dir=<dir>` puts it in that directory, which must allow writing and may be created by the run; only the base name of the MS is kept.

Under MPI (Message Passing Interface, the standard that lets several processes cooperate) with more than one process, the name holds the rank too: `<MS name>.rank_<r>.N<i>.F<f>.D<d>.ddfcache`. The cache of the whole run is that of the first MS. If `--Data-MS` names a `.txt` list, the whole-run elements go to a further directory named after the list, `<list>.ddfcache`, or `<list>.rank_<r>.ddfcache` under MPI. Elements that concern one chunk sit in a subdirectory per chunk, `ch0`, `ch1` and so on; a *chunk* is the span of data read at once (`--Data-ChunkHours`).

A cache is several times the size of the images. On one simulated observation, a `Clean` run left 313 MiB of cache next to 109 MB of MS, with an image of 729 pixels; the convolution functions took 183 MiB of it and the cached visibilities 46 MiB.

## What it holds

Each element is a file or directory, with a companion `.hash` file beside it. These elements are in the top directory of a cache.

| Element | Holds | Made when |
|---|---|---|
| `Dirty` | the dirty image and its normalisation | in every mode that makes a dirty image |
| `PSF` | the PSF per facet, and the fitted beam | in `Clean` and `PSF` modes |
| `LastResidual` | the residual image of the last major cycle | at each major cycle in `Clean` mode |
| `FM_CF/` | one `<facet>.npz` of convolution functions per facet | at the start of a run |
| `FMPSF_CF/` | the same, when the run makes a PSF and no dirty image | in `PSF` mode |
| `FMPSF_CFPSF/` | the same for an oversized PSF | with `--Facets-PSFOversize` other than 1 |
| `STOKESFM_CF/` | the same for the Stokes residuals | with `--Output-StokesResidues` |
| `wmax`, `uvmax` | the largest $`w`$ and $`(u,v)`$ of the selected data | at the start of a run |
| `DicoSumJonesNorm_FacetLabel_<FM>.pickle` | the Jones power per facet and chunk, with `<FM>` being `FM`, `FMPSF` or `STOKESFM`, read by `--Facets-SkipTh` | always |
| `SmoothBeam.npy` | the smooth beam | with `--Beam-Smooth` |
| `HMPBasis`, `HMP_Masking` | the basis functions of hybrid matching pursuit (HMP) deconvolution, for the deconvolution and for the automatic mask | with `--Cache-HMP=1` |
| `HMP_InitSSD` | the same basis functions, for the first model of `SSD3` | `--Deconv-Mode=SSD3` |
| `WSCMS`, `WSCMS2` | the state of that deconvolution | with that `--Deconv-Mode` |

These elements are in each chunk subdirectory.

| Element | Holds | Made when |
|---|---|---|
| `ImagingWeights.npy` | the imaging weights | always, unless the run only predicts |
| `ImagingWeights.npy.sgn.npy` | the sign of each weight | with the weights |
| `A0A1UVWT.npz` | the antennas, $`u,v,w`$ and times of the rows | with `--Cache-VisData` other than `off` |
| `Data.npy` | the visibilities as read | with `--Cache-VisData` other than `off` |
| `Flags.npy` | the flags, after selection | with `--Cache-VisData` other than `off` |
| `BDA.Grid`, `BDA.Degrid` | the baseline-dependent averaging maps | with `--Cache-BDA=1` |
| `JonesNorm_killMS` and its `.npy` and `.npz` | the solutions, on the facet layout | with `--DDESolutions-DDSols` |
| `JonesNorm_Beam` and its `.npy` and `.npz` | the beam per facet | with `--Beam-Model` |

In one chunk of a simulated observation, `Data.npy` took 48 MB and `Flags.npy` 6 MB. At the default `--Cache-VisData=auto`, each chunk of data read is therefore also written to the cache, which needs as much disk space as the column itself, in single precision.

## How an element is judged valid

The name `.hash` is misleading: the file holds no hash. It holds a Python pickle of the settings on which the element depends, as a dictionary of dictionaries. `CacheManager.checkCache` tests these conditions in order: the element exists; its `.hash` file can be read; the stored settings equal the settings of this run.

The comparison uses the Python operator `==` on the two dictionaries, so any difference in any option of the sections concerned invalidates the element, even in an option with no effect on it. The log gives the differences, as here after changing `--Weight-Robust`.

```text
CacheManager              | cache hash ./tutorial.MS.N0.F0.D0.ddfcache/wmax.hash does not match, will re-make
CacheManager              |   differences in parameters (Param: this vs cached):
CacheManager              |     - Weight.Robust: -1.0 vs 0.0
```

An invalid element is deleted and made again. The `.hash` file is written when the new element is complete, so a run killed halfway leaves an element with no `.hash`, which the next run rebuilds. There is one version of each element: a cache does not keep a result per set of settings, so going from one value to another and back again computes the result three times.

## Which settings each element depends on

The keys stored in each `.hash` file, as read in real files and in the code. Each name is a section of options, so the whole section takes part. `MSNames` is the list of MS paths.

| Element | Depends on |
|---|---|
| `Dirty`, `PSF` | `MSNames`, `Data`, `Beam`, `Selection`, `Freq`, `Image`, `Comp`, `CF`, `RIME`, `Facets`, `Weight`, `DDESolutions`, and `--Predict-InitDicoModel` |
| `LastResidual` | `MSNames`, `Data`, `Beam`, `Selection`, `Freq`, `Image`, `Comp`, `RIME`, `Weight`, `Facets`, `DDESolutions` |
| `FM_CF` and the other convolution function directories | `CF`, `Image`, `Facets`, `RIME`, `--DDESolutions-DDSols`, and the oversize of the PSF |
| `wmax`, `uvmax`, `ImagingWeights.npy` | `Data`, `Selection`, `Freq`, `Image`, `Weight`, `DDESolutions` |
| `BDA.Grid`, `BDA.Degrid` | `Data` without `ColName`, `Comp`, `Freq`, `Selection` without `FlagAnts`, and `--Data-Sort` |
| `A0A1UVWT.npz` | `Data`, `Selection`, `Comp` |
| `Data.npy`, `Flags.npy` | the start time of the process |
| `DicoSumJonesNorm_FacetLabel_*.pickle` | `Data`, `Beam`, `Facets`, `Selection`, `DDESolutions`, `Image` |
| `JonesNorm_killMS` | `Data`, `DDESolutions`, `Selection`, `Image`, `Facets` |
| `JonesNorm_Beam` | `Data`, `Beam`, `Facets`, `Selection`, `DDESolutions`, `Image` |
| `SmoothBeam.npy` | `MSNames`, `Data`, `Beam`, `Selection`, `Freq`, `Image`, `Comp`, `Facets`, `Weight`, `RIME` |
| `HMPBasis`, `HMP_Masking` | `Data`, `Beam`, `Selection`, `Freq`, `Image`, `Facets`, `Weight`, `RIME`, `DDESolutions`, `Comp`, `CF`, `HMP` |

Sections that appear nowhere here never invalidate anything. For example, these did not disturb a cached dirty image in a test: `--Output-Name`, `--Parallel-NCPU`, `--Deconv-Gain`, `--Mask-SigTh`.

### What is not compared

The keys are settings; nothing about the contents of the files takes part.

- **The visibilities.** In a test, the column `DATA_NOGAIN` of an MS was doubled in place, and the same command was run again. The log said "Loading cached dirty image", and the run gave the old image. Writing a new calibration to a column, or flagging the MS, has this effect.
- **The solutions.** `--DDESolutions-DDSols` takes part as a name. A solution file rewritten under the same name counts as unchanged, by the code path.
- **The sky model.** `--Predict-InitDicoModel` takes part as a path, and a model file rewritten under the same path counts as unchanged, by the code path.
- **The software.** The cache is not tied to a version of DDFacet.

The message that DDFacet prints on a hit says so too: "If you think this is in error, or if your MS has changed, please remove the cache, or run with --Cache-PSF reset."

The section `Data` holds `--Data-ChunkHours`, so a change of the chunk size invalidates `Dirty`, `PSF` and the weights, like any other option of that section.

One key has a gap. `BDA.Grid` and `BDA.Degrid` depend on the size of the largest facet, and their key holds neither `Image` nor `Facets`. So a change of the image size reuses the old mappings, and averages more than `--Comp-GridDecorr` allows, with no message. In a test, an image twice as wide kept a compression of 92.64 %, where an empty cache gave 79.36 %. After a change of the image size or of the facets, run with `--Cache-Reset=1`.

## What a hit does to the outputs

A cached result replaces the work, and the files that the work would write.

> **Caution.** The dirty image and the PSF are written to FITS (Flexible Image Transport System) files when they are computed, and not when they are read from the cache. A second `Dirty` run with the same settings under another `--Output-Name` ends with success, and leaves no `.dirty.fits`. In a `Clean` run that follows a `Dirty` run with the same settings, `.dirty.fits` is missing too. To get the files, run with `--Cache-Dirty=reset` or `--Cache-PSF=reset`.

In `Dirty` mode, a cached dirty image does not spare the reading of the data. The run still reads each chunk, which is what the log line "Making Dirty Image and/or PSF" stands for there. In `Clean` mode, a cached dirty image and a cached PSF together skip that first pass.

## Controlling the cache

Most elements have an option, whose values follow one pattern.

| Value | Reads | Writes | Compares settings |
|---|---|---|---|
| `auto` | yes | yes | yes |
| `reset` | no | yes | no |
| `off` | no | no | no |
| `force` | yes | no | no |

With `force`, a PSF that is missing is computed, whereas the two `force` values of `--Cache-Dirty` stop the run: "--Cache-Dirty forcedirty in effect, but no cached dirty image found".

| Option | Element | Values |
|---|---|---|
| `--Cache-Reset` | the whole cache of each MS | `0`, or `1` to delete it at the start |
| `--Cache-Dirty` | `Dirty`, or `LastResidual` | `auto`, `reset`, `off`, `forcedirty`, `forceresidual` |
| `--Cache-PSF` | `PSF` | `auto`, `reset`, `off`, `force` |
| `--Cache-Weight` | `ImagingWeights.npy` | `auto`, `reset` |
| `--Cache-SmoothBeam` | `SmoothBeam.npy` | `auto`, `reset`, `force` |
| `--Cache-VisData` | `A0A1UVWT.npz`, `Data.npy`, `Flags.npy` | `auto`, `force`, `off` |
| `--Cache-BDA` | `BDA.Grid`, `BDA.Degrid`, for writing | `0`, `1` |
| `--Cache-CF` | the convolution functions | `0`, `1` |
| `--Cache-HMP` | `HMPBasis`, `HMP_Masking` | `0`, `1` |
| `--Cache-LastResidual` | `LastResidual` | `0`, `1`, `OnlyVeryLast` |

The keys of `Data.npy` and `Flags.npy` hold the start time of the process, so at `auto` they last for one run only. They serve the later major cycles of that run. With `--Cache-VisData=force`, a later run reuses them with no comparison, and the data of the MS is not read again. `--Cache-LastResidual=OnlyVeryLast` saves disk traffic by writing the residual only once.

`--Cache-Jones` and `--Cache-ResetWisdom` have no effect, as [DDF.py options](/ddfacet/reference/ddf-options#options-with-no-effect) records.

## Deleting a cache

A cache directory may be deleted at any time between runs, with `rm -rf`, and the next run makes it again. `--Cache-Reset=1` does the same for each MS at the start of a run, and it starts with `clearing cache`.

Under `--Cache-Dir`, the name of the cache holds the name of the MS and not its full path. Two Measurement Sets with the same name and the same position in their list share a cache directory, and each invalidates the elements of the other.

## Related stores

Two other stores are close to the cache.

- **FFTW wisdom** holds the plans of FFTW (the Fastest Fourier Transform in the West), the Fourier transform library, in `--Cache-DirWisdomFFTW`, which is `~/.fftw_wisdom` by default. It has its own rules, and it is not tied to an MS.
- **Remnant shared memory** keeps structures in memory between runs, with `--Cache-Remnant=True`: `AllImages_FM`, `AllImages_FMPSF` and `FM_CF` under `/dev/shm/Remnant_<user>`. They use the memory of the computer until they are removed. Validity is still decided by the `.hash` files, so a run in this mode also needs the cache. `CleanSHM.py` does not remove that directory: its rules name `ddf.*`, `shared_dict:*` and semaphores. It takes `rm -rf`.

## See also

- [Output products](/ddfacet/reference/output-products): the files a run writes.
- [DDF.py options](/ddfacet/reference/ddf-options#section-cache): every option of the section.
- [Log format](/ddfacet/reference/log-format): how to read the lines quoted here.
- [How-to guides](/ddfacet/how-to): the tasks around the cache and memory.
