---
title: "How-to guides"
---

*[ddf-pipeline](/) · [Reference](/ddf-pipeline/reference) · [Explanations](/ddf-pipeline/explanation)*

Each guide gives the steps to one goal for a reader who knows the basics.
For real data, start with [Install ddf-pipeline](/ddf-pipeline/how-to/install), [Prepare the
data](/ddf-pipeline/how-to/prepare-data) and [Write a parset](/ddf-pipeline/how-to/write-a-parset).

## Before a run

- [Install ddf-pipeline](/ddf-pipeline/how-to/install): installers, dependencies, environment.
- [Prepare the data](/ddf-pipeline/how-to/prepare-data): from delivered data to a working
  directory with its two MS lists.
- [Write a parset](/ddf-pipeline/how-to/write-a-parset): settings, overrides, silent mistakes.
- [Start from the LoTSS parsets](/ddf-pipeline/how-to/lotss-parsets): reduce a survey field from
  a `tier1` parset.
- [Hardware and memory](/ddf-pipeline/how-to/hardware-and-memory): machine requirements,
  `/dev/shm`, cache.
- [Catalogues and databases](/ddf-pipeline/how-to/catalogues): what each stage needs from
  outside, and how to turn it off.

## During a run

- [Run under a batch scheduler](/ddf-pipeline/how-to/batch-scheduler): the SLURM launchers and a
  clean stop before the time limit.
- [Run in MPI mode](/ddf-pipeline/how-to/mpi-mode): several nodes and ranks, startup checks.
- [Restart a run](/ddf-pipeline/how-to/restart): continue after a stop, crash or time limit;
  repair what a kill leaves.
- [Stop a run with a signal](/ddf-pipeline/how-to/stop-with-a-signal): stop at the next step,
  nothing half-written.

## After a run

- [Check the quality](/ddf-pipeline/how-to/quality-checks): tell a good image from a bad one.
- [Make a mosaic](/ddf-pipeline/how-to/mosaics): combine pointings into one image.
- [Extract a target](/ddf-pipeline/how-to/extract-a-target): cut a source out and calibrate it
  further.
- [Spectral and polarisation products](/ddf-pipeline/how-to/spectral-and-polarisation): band and
  Stokes images by hand.
- [Clean up and archive](/ddf-pipeline/how-to/clean-up-and-archive): free disk, keep what matters.

## At any time

- [Troubleshooting](/ddf-pipeline/how-to/troubleshooting): messages and fixes.

## For developers

- [Development guides](/ddf-pipeline/how-to/develop): read, understand and contribute to
  the code.

## Where to start

For a first real field: [Prepare the data](/ddf-pipeline/how-to/prepare-data), [Hardware and
memory](/ddf-pipeline/how-to/hardware-and-memory), [Start from the LoTSS parsets](/ddf-pipeline/how-to/lotss-parsets),
in that order.
