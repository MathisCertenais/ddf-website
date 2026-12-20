---
title: "ddf-pipeline"
---

*[Repository](https://github.com/mhardcastle/ddf-pipeline/blob/HackathonRennes_June26_Adastra_CI/README.md) · [Foundations](/foundations) · [Glossary](/glossary)*

ddf-pipeline reduces a LOFAR observation to a calibrated image in one command.
It drives **DDFacet** (`DDF.py`, `MakeMask.py`) and **killMS** (`kMS.py`,
`SmoothSols.py`) through the direction-dependent self-calibration
loop used by the LOFAR Two-metre Sky Survey (LoTSS). It is pure Python: it builds
the command lines, runs the programs in a fixed order, and stops on a failure or
a failed measurement set.

`pipeline.py` skips each step whose product already exists, so the same command
in the same directory resumes a stopped run. After a kill or a failed command a
product can exist and be incomplete; repair it first ([Restart a run](/ddf-pipeline/how-to/restart)).

Around the driver, the repository holds installers (`install/`), SLURM launchers
(`slurm/`), quality and comparison tools, and the scripts for making MS lists,
mosaics and target extractions.

## A run at a glance

```mermaid
flowchart TD
    data["Measurement Sets, one per sub-band"] --> di["First images, no direction-dependent correction"]
    di --> cluster["Find sources, group into directions"]
    cluster --> dical["Direction-independent calibration"]
    dical --> loop["Small list: direction-dependent calibration and imaging"]
    loop --> full["Full list: calibration, then imaging"]
    full --> final["Final image, at full resolution"]
```

The early rounds read the small list (`mslist`); the last rounds read all the
data (`full_mslist`). [What the pipeline does](/ddf-pipeline/explanation/pipeline-stages)
explains each stage.

## Current branch

This documentation describes `HackathonRennes_June26_Adastra_CI`, ddf-pipeline
0.1.0. It adds MPI runs with one or more ranks per node, validated on Adastra
(GENOA, Cray MPICH) and Jean Zay (cpu_p1, OpenMPI); see [Adastra](/ddf-pipeline/machines/adastra)
and [Jean Zay](/ddf-pipeline/machines/jean-zay). The pipeline rejects at startup an MS list
with fewer entries than MPI ranks (`utils/startup_checks.py`). Monitors run when
installed by DDFacet; `[control] monitor_dir` chooses where their CSV files go.
`DDF_LOCAL_DEV=1` selects the package-style imports (`utils.*`, `scripts.*`).

Some LoTSS strategy stages are not ported in this line:

| Stage or option | State |
| --- | --- |
| Self-calibration loop, final image, low-resolution image | active |
| `[control] bootstrap` | `NotImplementedError` after the first DD calibration |
| `[control] polcubes`, `spectral_restored` | `NotImplementedError` after the final image |
| `[image] do_wide`, `[control] redofrom` | `NotImplementedError` at the start |
| `[control] msss_mode` | `TypeError` at the first full-list image |
| `[offsets] method` | fails after the final image (no `facet-offset.txt`) |
| `[masking] rmsfacet` | can hang when making low-resolution extended masks |
| `[control] stokesv`, `[spectra] do_dynspec`, `[compression] compress_ms` | code after `main()` returns: never reached |
| `summary.txt`, end-of-run cache clear | never reached, same reason |

A parset accepts these options without a warning, so the stop comes only when
the run reaches that point. [Options](/ddf-pipeline/reference/options) marks each option
`active`, `no effect` or `raises`.

The defaults of `utils/parset.py` are not the survey's settings: `normalize`,
`NIterKF`, `uvmin` and `thresholds` should come from a LoTSS parset
([Start from the LoTSS parsets](/ddf-pipeline/how-to/lotss-parsets)).

## Documentation map

- **Start here**: [How-to guides](/ddf-pipeline/how-to).
- **Foundations**: [Foundations](/foundations) and the [Glossary](/glossary).
- **Look up**: [Reference](/ddf-pipeline/reference) — [options](/ddf-pipeline/reference/options),
  [scripts](/ddf-pipeline/reference/scripts), [example parsets](/ddf-pipeline/reference/example-parsets),
  [output products](/ddf-pipeline/reference/output-products), [logs](/ddf-pipeline/reference/logs),
  [environment variables](/ddf-pipeline/reference/environment-variables),
  [source layout](/ddf-pipeline/reference/source-layout).
- **Understand**: [Explanations](/ddf-pipeline/explanation) — [pipeline stages](/ddf-pipeline/explanation/pipeline-stages),
  [self-calibration loop](/ddf-pipeline/explanation/self-calibration-loop), [masks](/ddf-pipeline/explanation/masks),
  [bootstrap and astrometry](/ddf-pipeline/explanation/bootstrap-and-astrometry),
  [driving DDFacet and killMS](/ddf-pipeline/explanation/driving-ddfacet-and-killms),
  [restart logic](/ddf-pipeline/explanation/restart-logic), [LoTSS context](/ddf-pipeline/explanation/lotss-context),
  [MPI](/ddf-pipeline/explanation/mpi).

### Machine and branch documents

- [Adastra (GENOA)](/ddf-pipeline/machines/adastra) and [Jean Zay (cpu_p1)](/ddf-pipeline/machines/jean-zay):
  node layout, installers, launchers, validation.
- [Run reports — LoTSS big](/reports/lotss-big): sanitised timings, memory, I/O and energy.
- [Quality control](/ddf-pipeline/quality-control): calibrated-MS and image metrics.
- [ddf-stream](/ddf-pipeline/ddf-stream): column-free streaming pipeline on Adastra
  ([design note](/files/ddf-pipeline/streaming-ddf-pipeline-adastra.pdf)).
- [Datasets and data access](/ddf-pipeline/data), [column names](/files/ddf-pipeline/colname.txt),
  figures in [`figures/`](/reports/lotss-big).

### Legacy documents

Kept for reference, superseded by the pages above:

- [User manual](/ddf-pipeline/legacy/manual)
- [Extraction](/ddf-pipeline/legacy/extract)
- [Singularity container](/ddf-pipeline/legacy/singularity)
- [Developer notes](/ddf-pipeline/legacy/developer_notes)
- [Exa-ATOW notes](/ddf-pipeline/legacy/exa-atow)

### Sibling repositories

- DDFacet: [DDFacet documentation](/ddfacet)
- killMS: [killMS documentation](/killms)

## Citing and support

Cite [Shimwell et al. 2019](https://doi.org/10.1051/0004-6361/201833559) and
[Tasse et al. 2021](https://doi.org/10.1051/0004-6361/202038804), and link to
[https://github.com/mhardcastle/ddf-pipeline](https://github.com/mhardcastle/ddf-pipeline). Support is best-effort through
issues on that repository.
