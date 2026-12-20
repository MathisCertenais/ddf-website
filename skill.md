---
name: ddf-pipeline-docs
description: Use the DDF Pipeline documentation to run, configure, extend or troubleshoot the LOFAR direction-dependent self-calibration pipeline, DDFacet and killMS.
---

# DDF Pipeline documentation skill

This site documents **DDF Pipeline** (`ddf-pipeline`), **DDFacet** and **killMS** for
LOFAR/LoTSS calibration and imaging. Use it when a task involves installing,
configuring, running, measuring, debugging or changing these tools.

## Access

- Documentation site: [https://ddf.mathiscertenais.com/](https://ddf.mathiscertenais.com/)
- Every page is available as Markdown by appending `.md` to its URL; for example
  `https://ddf.mathiscertenais.com/ddf-pipeline/index.md`.
- Full index: [https://ddf.mathiscertenais.com/llms.txt](https://ddf.mathiscertenais.com/llms.txt);
  concatenated text:
  [https://ddf.mathiscertenais.com/llms-full.txt](https://ddf.mathiscertenais.com/llms-full.txt).
- MCP server (Streamable HTTP): `https://ddf.mathiscertenais.com/mcp`.
- Public run report: [https://ddf.mathiscertenais.com/reports/lotss-big](https://ddf.mathiscertenais.com/reports/lotss-big).

## How to work

1. Start with `/ddf-pipeline` for the driver, `/ddfacet` for imaging and
   deconvolution, `/killms` for direction-dependent calibration, `/foundations`
   for background including the open *Fundamentals of Radio Interferometry*
   course, and `/glossary` for vocabulary.
2. Check the options reference (`/ddf-pipeline/reference/options`) and the
   machine notes for Adastra (`/ddf-pipeline/machines/adastra`) and Jean Zay
   (`/ddf-pipeline/machines/jean-zay`) before proposing a parset change.
3. Reproduce a run with `init_dev_venv.sh` / `slurm/` launchers; validate a run
   with `scripts/smoke_check.py` and the quality-check guides.
4. Treat published measurements as validated only for their stated dataset,
   configuration and machine. Do not extrapolate 6-node results to other
   layouts.

## Boundaries

- The site is documentation and reports, not a job-submission service.
- The three tools are open-source research software; the documentation
  describes the repository branches named on its pages. Check the repository
  and its `VERSIONS.md` for the code actually installed.
- If the documentation and source disagree, source code and tests are
  authoritative; report the discrepancy rather than guessing.
