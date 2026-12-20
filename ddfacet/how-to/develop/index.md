---
title: "Developer guides for DDFacet"
---

*Index · [All guides](/ddfacet/how-to) · [DDFacet](/ddfacet)*

These guides are for readers who change DDFacet: adding an option, a
deconvolution algorithm, a beam model or a data backend, or using its worker
processes. They assume you can read Python and use a Linux shell. They do
not assume radio experience; the [explanation pages](/ddfacet/explanation)
give the background.

## Before you start

You need an editable install of a private source copy in its own
environment. [Install DDFacet](/ddfacet/how-to/install) describes installing the
source tree; use an editable install (`pip install -e .` or
`uv pip install -e .`) and work in a copy you can throw away. Each guide
also needs a Measurement Set and a parset you can image, in a working
directory such as `~/ddf-dev/work`.

## Guides

- [Find your way around the source](/ddfacet/how-to/develop/source-tour): where each stage of a
  run lives in the code.
- [Add a parset option](/ddfacet/how-to/develop/add-a-parset-option): declare an option, read it
  in the code, and decide whether it invalidates the cache.
- [Add a deconvolution algorithm](/ddfacet/how-to/develop/add-a-deconvolution-algorithm): write a
  small minor cycle and its model, and run it.
- [Add a beam model](/ddfacet/how-to/develop/add-a-beam-model): add an analytic primary beam and
  check its effect on the images.
- [Add a data backend](/ddfacet/how-to/develop/add-a-data-backend): read visibilities from
  something other than a Measurement Set, and check the image is unchanged.
- [Use the job pool and shared memory](/ddfacet/how-to/develop/use-the-job-pool-and-shared-memory):
  spread a small computation over the worker processes.
- [Contribute](/ddfacet/how-to/develop/contribute-to-ddfacet): what to check before proposing a change, and
  where the project lives.

## Related

- [The imaging run from start to end](/ddfacet/explanation/imaging-run)
- [The process pool and shared memory](/ddfacet/explanation/process-pool-and-shared-memory)
- [Source layout](/ddfacet/reference/source-layout)
