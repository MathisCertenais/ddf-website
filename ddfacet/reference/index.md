---
title: "DDFacet reference"
---

*Index · [DDFacet](/ddfacet)*

Reference pages are for looking up an exact fact: what an option does, what a file holds, what a message means. They describe and do not teach. For a task use the [how-to guides](/ddfacet/how-to); for why DDFacet works as it does, read the [explanation pages](/ddfacet/explanation).

These pages describe DDFacet version 1.0.0.0 of this tree (branch `HackathonRennes_June26_Adastra_CI`). Where `--help` or a comment differs from the code, the pages follow the code and say so.

## The pages

- [DDFacet reference](/ddfacet/reference) (this index).
- [The cache](/ddfacet/reference/cache): stored results, and how DDFacet decides to reuse them.
- [DDF.py options](/ddfacet/reference/ddf-options): every option, by section, with its default, type and effect; also options with no effect.
- [Environment variables](/ddfacet/reference/environment-variables): every variable the code reads or sets.
- [File formats](/ddfacet/reference/file-formats): DicoModel, cluster and source catalogues, solution inputs, region files and small text inputs.
- [Helper commands](/ddfacet/reference/helper-commands): `Restore.py`, `CleanSHM.py`, `MemMonitor.py`, `MultiFieldView.py` and the scripts that are not installed.
- [Log format](/ddfacet/reference/log-format): the log, the task log and the messages that say how a run ended.
- [Output products](/ddfacet/reference/output-products): every file a run writes, and the letter codes of `--Output-Images`.
- [Parset syntax](/ddfacet/reference/parset-syntax): the parameter files, the order in which settings override each other, and how a value is interpreted.
- [SkyModel commands](/ddfacet/reference/skymodel-commands): the programs that make masks, catalogues and sky models.
- [Source layout](/ddfacet/reference/source-layout): a map of the source tree.

## Where to start

- To find what an option does, go to [DDF.py options](/ddfacet/reference/ddf-options).
- To find why a setting seems ignored, read [Parset syntax](/ddfacet/reference/parset-syntax), then the entry of the option.
- To find why a file is missing, read [Output products](/ddfacet/reference/output-products), then [The cache](/ddfacet/reference/cache).
- To read a result from a program, go to [File formats](/ddfacet/reference/file-formats).
