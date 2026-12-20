---
title: "How-to guides of killMS"
---

*Index · [killMS documentation](/killms)*

A how-to guide reaches one goal for a reader who knows the basics of `kMS.py`.
Most guides report measurements from one small simulated observation whose
true gains are known; those numbers show mechanisms, not portable values.

## Start here

- [Tell a good calibration from a bad one](/killms/how-to/judge-a-calibration): the
  checks, with and without known truth.
- [Install killMS](/killms/how-to/install): system packages, virtual environment, build,
  optional beam and MPI support.

## Prepare and run a solve

- [Regularise](/killms/how-to/regularise): options that keep a solver stable when the data
  alone cannot decide.
- [Solve with a beam](/killms/how-to/solve-with-a-beam): put a known station beam model
  in the solve and in the image.

## Realistic cases

- [Calibrate several Measurement Sets](/killms/how-to/several-measurement-sets): batch
  mode, or a virtually concatenated solve with `--ConcatMSs`.
- [Merge, smooth and interpolate solutions](/killms/how-to/smooth-merge-interpolate):
  `MergeSols.py` and `SmoothSols.py` across frequency bands.

## Run it well

- [Troubleshooting](/killms/how-to/troubleshooting): messages, hangs and wrong results.

## Develop

- [Developer guides](/killms/how-to/develop) and the
  [source tour](/killms/how-to/develop/source-tour).

## With a real LOFAR observation

To run the whole chain, use
[ddf-pipeline](/ddf-pipeline).
To run `kMS.py` yourself, these observations from trial runs apply:

- **There is no truth.** Use [Tell a good calibration from a bad one](/killms/how-to/judge-a-calibration);
  image noise alone can rank two solution sets wrongly.
- **The sky model comes from an image.** Use `--BaseImageName` and
  `--NodesFile`. Check the directions before a long solve; see
  [Troubleshooting](/killms/how-to/troubleshooting) for unsolved stations.
- **The beam comes from the telescope.** See [Solve with a beam](/killms/how-to/solve-with-a-beam)
  and its LOFAR measurements.
- **Weight columns differ.** A first run has no `IMAGING_WEIGHT` to read;
  `--WeightInCol WEIGHT_SPECTRUM` does not have the per-channel shape the code
  expects.
- **The data is larger.** Plan chunks, `/dev/shm` and `--NCPU`; see
  [`kMS.py` options](/killms/reference/kms-options) for `--TChunk`,
  `--ConcatMSs` and `--ConcatSplitGap`.

The measured tables stay examples: redo the comparison that matters on your
own data.
