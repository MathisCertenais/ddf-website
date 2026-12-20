---
title: "Developing ddf-pipeline"
---

*[All guides](/ddf-pipeline/how-to) · [ddf-pipeline](/)*

For people who change ddf-pipeline. You need Python and shell; no radio
astronomy. Read [Source tour](/ddf-pipeline/how-to/develop/source-tour), then [Contribute](/ddf-pipeline/how-to/develop/contribute-a-change).

## Checks before reporting a change

```bash
source init_dev_venv.sh
python -m pytest -q                         # 55 unit tests; no DDFacet/killMS import
python -m compileall -q utils scripts       # syntax check (CI runs this too)
bash -n install/*.sh slurm/*.sh slurm/*.slurm   # after touching shell scripts
```

The unit suite needs numpy, psutil, pytest and future only. A changed step
must also be exercised on a small run; see the notes on restart and MPI
behaviour in [Restart logic](/ddf-pipeline/explanation/restart-logic) and
[MPI](/ddf-pipeline/explanation/mpi).

## Guides

| Guide | Goal |
| --- | --- |
| [Source tour](/ddf-pipeline/how-to/develop/source-tour) | Find your way through the code in reading order |
| [Contribute](/ddf-pipeline/how-to/develop/contribute-a-change) | Propose the change to the project |

## Read alongside

- [What the pipeline does](/ddf-pipeline/explanation/pipeline-stages)
- [How the pipeline drives DDFacet and killMS](/ddf-pipeline/explanation/driving-ddfacet-and-killms)
- [Restart logic](/ddf-pipeline/explanation/restart-logic)
- [MPI](/ddf-pipeline/explanation/mpi)
- [Source layout](/ddf-pipeline/reference/source-layout)
