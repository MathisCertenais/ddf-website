---
title: "DDFacet"
---

*Index*

DDFacet makes radio images from Measurement Sets. It reads the visibilities
of a radio interferometer and writes FITS images of the sky. It targets wide
fields, low frequencies, and direction-dependent errors.

It also ships the SkyModel tools: `MakeMask.py`, `MakeModel.py`,
`MakeCatalog.py`, `ClusterCat.py` and others.

## What DDFacet does

DDFacet images, deconvolves, and predicts visibilities into a Measurement Set
column. It applies direction-dependent corrections; it does not compute them.
Calibration solutions come from [killMS](/killms).
[ddf-pipeline](/)
runs that loop on LOFAR data.

DDFacet divides the image into *facets*, each small enough for the sky inside
it to be flat and to share one correction. It also deconvolves wide-band data
and models how each source changes with frequency. For the method, see
Tasse et al. (2018), [Faceting for direction-dependent spectral
deconvolution](https://doi.org/10.1051/0004-6361/201731474).

`DDF.py` runs on Linux only, because it keeps its shared data in `/dev/shm`.
On macOS it runs in a Linux container.

## Where to start

- **New to DDFacet:** read [Parset syntax](/ddfacet/reference/parset-syntax), then
  [Image a LOFAR field](/ddfacet/how-to/image-a-lofar-field).
- **Installing:** [Install DDFacet](/ddfacet/how-to/install).
- **A beam:** [Apply beams](/ddfacet/how-to/apply-beams).
- **Memory or `/dev/shm`:** [Manage memory and shared memory](/ddfacet/how-to/memory-and-dev-shm).
- **Look up an option:** [Options of DDF.py](/ddfacet/reference/ddf-options).
- **Understand the method:** [How DDFacet works](/ddfacet/explanation).
- **Change or extend DDFacet:** [Developer guides](/ddfacet/how-to/develop).
- **Background:** shared foundations and the glossary live in the
  [ddf-pipeline documentation](/)
  and the [glossary](/glossary).

## Map of the pages

### How-to guides

See [all guides](/ddfacet/how-to).

- [Install DDFacet](/ddfacet/how-to/install)
- [Image a LOFAR field](/ddfacet/how-to/image-a-lofar-field)
- [Apply beams](/ddfacet/how-to/apply-beams)
- [Manage memory and shared memory](/ddfacet/how-to/memory-and-dev-shm)
- [Developer guides](/ddfacet/how-to/develop)

### Reference

See [DDFacet reference](/ddfacet/reference).

- [Options of DDF.py](/ddfacet/reference/ddf-options)
- [Parset syntax](/ddfacet/reference/parset-syntax)
- [Output products](/ddfacet/reference/output-products)
- [The cache](/ddfacet/reference/cache)
- [SkyModel commands](/ddfacet/reference/skymodel-commands)
- [Helper commands](/ddfacet/reference/helper-commands)
- [File formats](/ddfacet/reference/file-formats)
- [Environment variables](/ddfacet/reference/environment-variables)
- [Log format](/ddfacet/reference/log-format)
- [Source layout](/ddfacet/reference/source-layout)

### Explanation

See [How DDFacet works](/ddfacet/explanation).

- [The imaging run from start to end](/ddfacet/explanation/imaging-run)
- [Facets](/ddfacet/explanation/facets)
- [W-projection and convolution functions](/ddfacet/explanation/w-projection)
- [Smearing](/ddfacet/explanation/smearing)
- [Major and minor cycles](/ddfacet/explanation/major-and-minor-cycles)
- [Deconvolution algorithms](/ddfacet/explanation/deconvolution-algorithms)
- [Wideband imaging](/ddfacet/explanation/wideband-imaging)
- [Applying direction-dependent corrections](/ddfacet/explanation/applying-corrections)
- [Weighting](/ddfacet/explanation/weighting)
- [The process pool and shared memory](/ddfacet/explanation/process-pool-and-shared-memory)
- [MPI](/ddfacet/explanation/mpi)

### Developing DDFacet

[Developer guides](/ddfacet/how-to/develop): a tour of the source, adding
an option, a deconvolution algorithm, a beam model or a data backend,
working with the job pool, and contributing.

## Version

These pages describe DDFacet version 1.0.0.0 of this tree
(`HackathonRennes_June26_Adastra_CI`, commit `9342496d`). The package
`DDFacet` on the Python Package Index holds other code. See
[Install DDFacet](/ddfacet/how-to/install) for a working route.
