---
title: "Foundations"
---

*[ddf-pipeline](/) · [Foundations](/foundations)*

This section explains the radio-interferometry, computing and data-format
background that ddf-pipeline, DDFacet and killMS share. Each tool's pages
assume it.

## The subject

Read in this order; each page rests on the one before.

- [Radio interferometry](/foundations/radio-interferometry) — what a visibility measures,
  and why a set of visibilities is a Fourier sample of the sky.
- [The measurement equation](/foundations/measurement-equation) — how the sky, the
  atmosphere and the instrument combine in the recorded data.
- [Imaging and deconvolution](/foundations/imaging-and-deconvolution) — how DDFacet turns
  visibilities into an image.
- [Calibration](/foundations/calibration) — how killMS measures the errors, and why
  direction-dependent calibration is hard.
- [Measurement Sets](/foundations/measurement-sets) — how the data is stored and how to
  inspect it.

## The computing

- [Computing for astronomers](/foundations/computing-for-astronomers) — processes, shared
  memory, Python environments, containers, batch schedulers, MPI and library
  threads, for readers who come from astronomy.

## Course reference

- [Fundamentals of Radio Interferometry](/foundations/fundamentals-of-interferometry) — an
  external open notebook-based course/textbook by O. Smirnov, G. Foster and
  contributors, with a chapter map to these pages.

## The software as a whole

- [How the tools fit together](/foundations/how-the-tools-fit-together) — the data flow
  between ddf-pipeline, DDFacet and killMS, the files they pass, and the
  Measurement Set columns they share.
- [Versions](/foundations/versions) — the commits this branch is validated with, the
  Python and NumPy limits in the current `pyproject.toml` files, and what has
  been run.

## Related

- [How-to guides](/ddf-pipeline/how-to), [Reference](/ddf-pipeline/reference),
  [Data](/ddf-pipeline/data), and machine notes for
  [Adastra](/ddf-pipeline/machines/adastra) and [Jean Zay](/ddf-pipeline/machines/jean-zay).
- [Quality control](/ddf-pipeline/quality-control) and
  [Run reports](/reports/lotss-big) for checking a run.
- [Bibliography](/foundations/bibliography) lists the cited papers.
- The [glossary](/glossary) defines the terms used here.

## Files

`files/` holds helpers used by the guides:

- `measure_image.py` — prints the peak, noise and dynamic range of FITS images.
- `show_images.py` — draws FITS images side by side on one brightness scale.
- `stack-requirements.txt` — pinned Python packages for `pip install -c`.
