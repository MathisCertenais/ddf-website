---
title: "Find your way around the source"
---

*How-to guide · [Developer guides](/ddfacet/how-to/develop) · [All guides](/ddfacet/how-to) · [DDFacet](/ddfacet)*

This guide helps you find the code that does a given thing. It follows the order in which a run reaches the code, then answers the usual questions in the form "to change this, start there". For the directory map, read [Source layout](/ddfacet/reference/source-layout); for the design, read [The imaging run from start to end](/ddfacet/explanation/imaging-run).
## Before you start
| What | Required? | Who provides it |
|---|---|---|
| A copy of the source tree | Required | You: [Install DDFacet](/ddfacet/how-to/install) or clone the tree |
| Knowledge of Python | Required | You |
| A DDFacet log of a real run | Optional, and useful: the log names the modules at work | You: any run of `DDF.py` |

All paths below start from the root of the source tree. No step needs administrator rights, and nothing here changes the tree.
## 1. Learn the vocabulary of the class names
- **`Class...Machine`** is an object that owns one task. A *machine* is an ordinary Python class: `ClassFacetMachine` owns the facets, `ClassImageDeconvMachine...` owns a minor cycle, and `ClassModelMachine...` owns the sky model that a minor cycle builds.
- **`Dico...`** is a Python dictionary. `DicoImager` describes the facets.
- **`GD`** is the global dictionary of options: `GD["Section"]["Name"]` holds the value of `--Section-Name`.
- **`DATA`** is the dictionary of the visibility chunk being processed; it lives in shared memory, which several processes can read at once.
- **`APP`** is the AsyncProcessPool, the pool of worker processes.
- **`F`, `FM`, `FMPSF`** in names of jobs and shared dictionaries stand for a facet, the facet machine of the image, and the facet machine of the point spread function.

A *job* in this code is a work item of that pool, and has nothing to do with a batch scheduler's job.
## 2. Follow one run through the entry points
The command `DDF.py` is declared in `pyproject.toml` as a call to `DDFacet.__main__:ddf_main`, which calls `DDFacet/DDF.py`. From there a run passes through these places, in this order.

| Stage | File | What to read |
|---|---|---|
| Options | `DDFacet/DDF.py`, `DDFacet/Parset/ReadCFG.py`, `DDFacet/Parset/MyOptParse.py`, `DDFacet/Parset/DefaultParset.cfg` | `read_options()`, `driver()` |
| System checks, seed, thread counts | `DDFacet/DDF.py` | `main()` |
| The whole run | `DDFacet/Imager/ClassDeconvMachine.py` | `ClassImagerDeconv.Init()`, `main()`, `GiveDirty()`, `Restore()` |
| Reading data | `DDFacet/Data/ClassVisServer.py`, `DDFacet/Data/ClassMS.py` | `_handler_LoadVisChunk()`, `GiveChunk()`, `ReadData()` |
| Weights | `DDFacet/Data/ClassWeightMachine.py` | `_CalcWeights_handler()` |
| Averaging blocks | `DDFacet/Data/ClassSmearMapping.py` | `GiveBlocksRowsListBL_old()`, the default, and `GiveBlocksRowsListBL()` |
| Calibration and beams | `DDFacet/Data/ClassJones.py` and `DDFacet/Data/Class*Beam.py` | `InitDDESols()`, `InitBeamMachine()` |
| Facets | `DDFacet/Imager/MultiFields/ClassFacetMachineMultiFields.py`, `DDFacet/Imager/ClassFacetMachine.py`, `DDFacet/Imager/ClassFacetMachineTessel.py` | `setFacetsLocs()`, `_grid_worker()`, `_degrid_worker()`, `FacetsToIm()` |
| Convolution functions | `DDFacet/Imager/ModCF.py` | `ClassWTermModified.InitW()` |
| Gridding, in C++ | `DDFacet/Imager/ClassDDEGridMachine.py`, then `DDFacet/Gridder/gridder.h`, `DDFacet/Gridder/degridder.h`, `DDFacet/Gridder/JonesServer.cc` | `put()`, `get()` |
| Minor cycle | the directories of `DDFacet/Imager/` listed under step 4 | `Deconvolve()` |
| Parallelism | `DDFacet/Other/AsyncProcessPool.py`, `DDFacet/Array/shared_dict.py`, `DDFacet/Array/NpShared.py`, `DDFacet/Other/Multiprocessing.py` | `runJob()`, `awaitJobResults()` |
| Cache | `DDFacet/Other/CacheManager.py` | `checkCache()`, `saveCache()` |
| MPI | `DDFacet/Other/MPIManager.py` | the module body, `bcast_chunk_dict()` |
## 3. Use the log to find the module at work
Each log line names the logger of the module that wrote it, in the second column; this is usually the quickest way from a behaviour to the code. Suppose that you want to change how the peak search is reported. Take a line from a log of a run:
```text
 - 09:09:20 ClassImageDeconvMachineMS [0.6/0.6 1.7/1.7 0.3Gb]     Dirty image peak           =    1.75065 Jy [(min, max) = (-0.448, 1.75) Jy]
```
The second column is cut at 25 characters. A search for the text of the message leads to the file, and works for most messages because they are written in place:
```sh
grep -rn "Dirty image peak" DDFacet/
```
`AsyncProcessPool` reports each group of jobs when it ends, with the time per job. Its messages name the stage, as in `Grid 1.1: 5 jobs complete`; the same words appear in the code as the `progress=` argument of `awaitJobResults()`.
## 4. Look up where to start for your change
| You want to change | Start in |
|---|---|
| an option, or add one | `DDFacet/Parset/DefaultParset.cfg`, then [Add a parset option](/ddfacet/how-to/develop/add-a-parset-option) |
| which facets exist and their shapes | `setFacetsLocs()` in `DDFacet/Imager/ClassFacetMachineTessel.py`, `AppendFacet()` in `DDFacet/Imager/ClassFacetMachine.py` |
| how facets are glued into one image | `FacetsToIm_Channel()` and `BuildFacetNormImage()` in `DDFacet/Imager/ClassFacetMachine.py` |
| the w-kernels and the spheroidal | `DDFacet/Imager/ModCF.py` |
| what happens to one visibility | `DDFacet/Gridder/gridder.h`, then run `pip install -e .` again, as [Install DDFacet](/ddfacet/how-to/install) describes |
| where Jones matrices are applied | `updateJones()` in `DDFacet/Gridder/JonesServer.cc`, and the calls to it in `gridder.h` and `degridder.h` |
| imaging weights | `DDFacet/Data/ClassWeightMachine.py` |
| how much data is averaged | `DDFacet/Data/ClassSmearMapping.py` |
| when major cycles stop | `main()` in `DDFacet/Imager/ClassDeconvMachine.py` and the `Deconvolve()` of your algorithm |
| the automatic mask | `DDFacet/Imager/ClassMaskMachine.py`, `DDFacet/Imager/ClassImageNoiseMachine.py` |
| a deconvolution algorithm | [Add a deconvolution algorithm](/ddfacet/how-to/develop/add-a-deconvolution-algorithm), and the table below |
| a beam model | `DDFacet/Data/ClassJones.py`, then [Add a beam model](/ddfacet/how-to/develop/add-a-beam-model) |
| reading another data format | `DDFacet/Data/ClassMS.py`, `DDFacet/Data/ClassDaskMS.py`, then [Add a data backend](/ddfacet/how-to/develop/add-a-data-backend) |
| what is written to FITS | `Restore()` in `DDFacet/Imager/ClassDeconvMachine.py`, `DDFacet/Imager/ClassCasaImage.py` |

The minor cycles live in these directories. `--Deconv-Mode` selects one in `giveImageDeconvMachineSingleField()` of `DDFacet/Imager/MultiFields/ClassImageDeconvMachineMultiFields.py`, called from `ClassImagerDeconv.Init()`.

| `--Deconv-Mode` | Directory of `DDFacet/Imager/` | Machine |
|---|---|---|
| `HMP` | `MSMF/` | `ClassImageDeconvMachineMSMF.py`, with `ClassMultiScaleMachine.py` |
| `Hogbom` | `HOGBOM/` | `ClassImageDeconvMachineHogbom.py`, the smallest complete example |
| `SSD` | `SSD/` and `SSD/GA/` | `ClassImageDeconvMachineSSD.py`, `GA/ClassEvolveGA.py` |
| `SSD2` | `SSD2/` and `SSD2/GA/` | same names, an independent copy |
| `SSD3` | `SSD3/` and `SSD3/GA/` | same names, an independent copy |
| `WSCMS` | `WSCMS/` | `ClassImageDeconvMachineWSCMS.py`, `ClassScaleMachine.py` |
| `WSCMS2` | `WSCMS2/` | same names, with `ClassWSCMS_MinorLoop.py` |
| `MultiSlice` | `MultiSliceDeconv/` | `ClassImageDeconvMachineMultiSlice.py` |

`SSD`, `SSD2` and `SSD3` are separate copies of the same files, so a fix in one does not reach the others. The file `DDFacet/Imager/ClassImageDeconvMachine.py` looks like a base class and is none: it holds Python 2 syntax, cannot be imported by Python 3, and no machine inherits from it. Machines share a method convention, which [Add a deconvolution algorithm](/ddfacet/how-to/develop/add-a-deconvolution-algorithm) describes.

`DDFacet/Imager/MultiFields/` holds the per-field wrappers used by both single-field and multi-field runs; with `--Image-MultiFieldFile`, each field has its own facet machine, and `--Deconv-Mode SSD3` is the only supported deconvolution mode. `DDFacet/Imager/ClassMontblancMachine.py` predicts visibilities with the Montblanc direct Fourier transform. `SkyModel/` is a second Python package in the same tree, which holds the catalogue, mask and clustering tools documented in [SkyModel commands](/ddfacet/reference/skymodel-commands).
## If something goes wrong
- **A search for a message finds nothing.** The message is built from pieces, or comes from a compiled extension. Search for a shorter part, and look under `DDFacet/Gridder/` as well.
- **The file you changed seems to have no effect.** Python may import another copy. `DDF.py` prints the path it uses in the line `Using python package located at:`; check that it names your editable checkout (see [Install DDFacet](/ddfacet/how-to/install)).
## Related
- [Source layout](/ddfacet/reference/source-layout)
- [The imaging run from start to end](/ddfacet/explanation/imaging-run)
- [Log format](/ddfacet/reference/log-format)
- [Install DDFacet](/ddfacet/how-to/install)
