---
title: "Explanations"
---

*[ddf-pipeline](/) · [How-to](/ddf-pipeline/how-to) · [Reference](/ddf-pipeline/reference)*

How ddf-pipeline works and why it is built this way. These pages ask for no
action; they explain the reasons and name the real functions, options and
files so you can read them with the code open. They describe version 0.1.0 of
branch `HackathonRennes_June26_Adastra_CI`, including stages it cannot run.

## Understanding a run

| Page | Question |
| --- | --- |
| [What the pipeline does](/ddf-pipeline/explanation/pipeline-stages) | What are the stages, in which order, and why? |
| [The self-calibration loop](/ddf-pipeline/explanation/self-calibration-loop) | Why does the loop work, and what keeps it from going wrong? |
| [Masks](/ddf-pipeline/explanation/masks) | What are the masks, and how does each lead to the next? |
| [Bootstrap and astrometry](/ddf-pipeline/explanation/bootstrap-and-astrometry) | How are flux scale and positions corrected, and what happens here? |

## Understanding the machinery

| Page | Question |
| --- | --- |
| [How the pipeline drives DDFacet and killMS](/ddf-pipeline/explanation/driving-ddfacet-and-killms) | How does a line of `main()` become a command line? |
| [Restart logic](/ddf-pipeline/explanation/restart-logic) | What does a rerun skip, and when is that safe? |
| [MPI](/ddf-pipeline/explanation/mpi) | How is a run spread over nodes and ranks? |

## Understanding the context

| Page | Question |
| --- | --- |
| [The LoTSS context](/ddf-pipeline/explanation/lotss-context) | What was the pipeline made for, and how does this tree compare with the papers? |

Start with [What the pipeline does](/ddf-pipeline/explanation/pipeline-stages). If radio astronomy
is new, read the [foundations](/foundations) first.
