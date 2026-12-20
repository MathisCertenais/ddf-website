---
title: "How DDFacet works"
---

*Index · [All pages of DDFacet](/ddfacet)*

These pages explain how DDFacet works and why. They hold no steps: for a task see the [how-to
guides](/ddfacet/how-to), for an option the [reference](/ddfacet/reference). Each page starts from a
question, answers it from the code of this version, and states the trade-offs.

General theory lives in the [foundations](/foundations). The pages recall those notions in a line where they are needed, and concentrate on what DDFacet does, with what constants, and why. The paper of reference is Tasse et al. (2018), [Faceting for direction-dependent spectral deconvolution](https://doi.org/10.1051/0004-6361/201731474); the pages say where the code differs from it or goes beyond it.

## The whole picture

- [The imaging run from start to end](/ddfacet/explanation/imaging-run): one run through the code, stage by stage, with the time and the memory of each.

## Making an image

- [Facets and tessellation](/ddfacet/explanation/facets): why the image is cut, how the cut is made, how the pieces are glued, and what it costs.
- [W-projection and the convolution functions](/ddfacet/explanation/w-projection): how the curvature of the sky is corrected per facet, and why kernels take so much memory.
- [Smearing and baseline-dependent averaging](/ddfacet/explanation/smearing): how DDFacet averages on the fly, and what sparsification adds.
- [Weighting](/ddfacet/explanation/weighting): how each visibility gets its weight, and the trade-off between resolution and noise.
- [Applying direction-dependent corrections](/ddfacet/explanation/applying-corrections): where calibration and beams enter the gridder, and how the image is normalised.
- [Wideband imaging](/ddfacet/explanation/wideband-imaging): gridding and degridding bands, spectral models, and the effect of the beam across the band.

## Deconvolving

- [Major and minor cycles](/ddfacet/explanation/major-and-minor-cycles): the two loops, and the logic that stops them.
- [Deconvolution algorithms](/ddfacet/explanation/deconvolution-algorithms): HMP, Hogbom, SSD and its genetic algorithm, SSD2, SSD3, WSCMS, WSCMS2 and MultiSlice.

## Computing

- [The process pool, shared memory and the cache](/ddfacet/explanation/process-pool-and-shared-memory): the workers, `/dev/shm`, the cleaning of a run, and the cache on disk.
- [DDFacet and MPI](/ddfacet/explanation/mpi): how one image is made across several processes or computers.

## Where to start

Read [The imaging run from start to end](/ddfacet/explanation/imaging-run) first: the other pages are its chapters. To
understand one option, its section in the [options reference](/ddfacet/reference/ddf-options) says which page
to read. If you came from computing, read [Facets](/ddfacet/explanation/facets) and [Major and minor
cycles](/ddfacet/explanation/major-and-minor-cycles) next; if you came from astronomy, read [The process pool, shared memory
and the cache](/ddfacet/explanation/process-pool-and-shared-memory).
