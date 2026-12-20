---
title: "Reference pages of killMS"
---

*Index · [killMS documentation](/killms)*

A reference page describes one part of killMS exactly, for a fact you need
without reading anything else. These pages describe killMS 3.3.0, commit
`eb27de4` of the development line. Where the code and the help text disagree,
the pages follow the code.

## Using the programs

- [The options of `kMS.py`](/killms/reference/kms-options): every option, by group, with
  default, type and what the code does with it, including options that have
  no effect or stop the program.
- [Helper commands](/killms/reference/helper-commands): command line of every other program
  of the package.
- [Environment variables](/killms/reference/environment-variables): variables killMS reads
  or sets.

## Using the results

- [Solution files](/killms/reference/solution-files): every field of a solution file, with
  axes and units, and what `MergeSols.py`, `SmoothSols.py` and
  `Npz2xarray.py` write.
- [Output files](/killms/reference/output-files): what a run writes inside the Measurement
  Set and beside it.

## Using the code

- [Source layout](/killms/reference/source-layout): directories, modules, and which ones a
  calibration run goes through.

## Where to start

For an option, use [the options of `kMS.py`](/killms/reference/kms-options). For a solution
file from your own code, read [Solution files](/killms/reference/solution-files) and
[Source layout](/killms/reference/source-layout).
