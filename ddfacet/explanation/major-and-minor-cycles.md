---
title: "Major and minor cycles"
---

*Explanation · [All explanations](/ddfacet/explanation) · [DDFacet](/ddfacet)*

This page explains the two nested loops of a DDFacet run, and above all why a run stops when it does. These
loops decide the quality of the image and most of the running time: a log that ends deconvolution after two
cycles, out of the twenty allowed, is explained here. The word *cycle* means one pass of a loop, and has
nothing to do with a cycle of a processor. [Imaging and
deconvolution](/foundations/imaging-and-deconvolution)
gives the idea of deconvolution; the algorithms themselves are in [Deconvolution
algorithms](/ddfacet/explanation/deconvolution-algorithms).

## Two loops

A *minor cycle* works in the image: it finds a source in the residual image, adds it to the sky model, and
subtracts the point spread function (PSF), scaled by the source's flux, from the residual. It is fast, since
it works on arrays in memory, and approximate, since a PSF is only a local description of the instrument. A
*major cycle* goes back to the data: it takes the sky model made so far, predicts the visibilities it would
produce, subtracts them from the measured ones, and makes a new residual image from what remains. It is exact
as far as the Jones matrices are, and slow, since it degrids and grids all the data for all the facets. The
two loops have complementary errors: the minor cycle accumulates a small error with each subtraction, and the
major cycle removes it, which is why deconvolution alternates between them.

## One major cycle, step by step

The loop is in `ClassImagerDeconv.main()`, in `DDFacet/Imager/ClassDeconvMachine.py`. The first residual is
the dirty image, made by `GiveDirty()`, together with the PSF. Then, for each major cycle:

1. **The mask is updated.** With an automatic mask, this runs a small deconvolution of its own ([The mask](#the-mask)).
2. **The worker processes are restarted if needed**, at most once every 600 seconds, to work around memory leaks.
3. **The minor cycle runs.** `Deconvolve()` of the chosen algorithm works on the stitched residual, in the main process or in jobs depending on the algorithm, and returns three values: a status string, whether another major cycle is wanted, and whether the model has changed.
4. **The model is saved** in `<name>.DicoModel`.
5. **The decision is taken.** If the model did not change, or this is the cycle numbered `--Deconv-MaxMajorIter`, this is the last cycle and the log says `This is the last major cycle`. It is also the last if the minor cycle asked for no other, and the log says nothing at this point.
6. **The data is made ready again.** With a single chunk, the original visibilities are copied back from a saved array; with several chunks, each chunk is read again.
7. **The whole model is subtracted.** For each chunk the model is evaluated at the frequencies of the degridding bands; degrid jobs, one per facet, subtract its visibilities from the data in shared memory.
8. **The residual visibilities are gridded**, by one job per facet, and each facet is Fourier-transformed and stitched into a new residual image.
9. **Intermediate products are written**: `<name>.residualNN.fits`, `<name>.NN.DicoModel`, and the `LastResidual` element of the cache.

Step 7 subtracts the total model each time, never only the increment of the last minor cycle, so a model is
always consistent with the data, whatever a previous cycle did. The last major cycle also goes through steps 6
to 8, so a run of $`N`$ cycles degrids $`N`$ times and grids $`N+1`$ times, counting the gridding of the first
dirty image. It ends with a residual made after the last model; after the loop, `Restore()` writes the final
images.

## The thresholds of the minor cycle

Each minor cycle of the algorithms that pick one peak at a time starts by computing a *stopping flux*, a
level at which it hands over to the major cycle. *Hybrid matching pursuit* (HMP), the default algorithm,
prints it with its ingredients; here from a run on the shared observation with the settings of the first
journey:

```text
ClassImageDeconvMachineMS |     Dirty image peak           =   0.289807 Jy [(min, max) = (-0.0665, 0.29) Jy]
ClassImageDeconvMachineMS |       RMS-based threshold      =          0 Jy [rms = 0.00594 Jy; RMS factor 0.0]
ClassImageDeconvMachineMS |       Sidelobe-based threshold =          0 Jy [sidelobe  = 0.172 of peak; cycle factor 0.0]
ClassImageDeconvMachineMS |       Peak-based threshold     = 0.00289807 Jy [0.010 of peak]
ClassImageDeconvMachineMS |       Previous peak-based thr  =          0 Jy [0.000 of previous minor cycle peak]
ClassImageDeconvMachineMS |       Absolute threshold       =      0.003 Jy
ClassImageDeconvMachineMS |     Stopping flux              =      0.003 Jy [0.010 of peak ]
```

The stopping flux is the largest of five candidates, each with an option.

| Candidate | Option | Value | Default |
|---|---|---|---|
| peak-based | `--Deconv-PeakFactor` | factor × peak of this residual | 0.15 |
| RMS-based | `--Deconv-RMSFactor` | factor × noise of this residual | 0 |
| sidelobe-based | `--Deconv-CycleFactor` | from the level of the PSF's sidelobes | 0, which disables it |
| previous peak | `--Deconv-PrevPeakFactor` | factor × peak of the previous residual (HMP) | 0 |
| absolute | `--Deconv-FluxThreshold` | a value in Jy | 0 |

The first four are relative and end one minor cycle; only the absolute one ends the deconvolution. Reaching
the stopping flux sends the run back to a major cycle, and reaching `--Deconv-FluxThreshold` ends it. The
sidelobe-based value protects against a known failure of image-plane subtraction: with a cycle factor $`c`$
and $`s`$ the level of the highest sidelobe, it is $`\left(\tfrac{c-1}{4}(1-s)+s\right)`$ times the peak, so
the minor cycle stops before the residual reaches the level at which a PSF sidelobe could pass for a source.

## The ways for deconvolution to end

The default number of major cycles is 20, and a typical run stops far earlier. The status string tells why,
and the log has a matching line. The cases below are those of HMP, in `Deconvolve()` of
`DDFacet/Imager/MSMF/ClassImageDeconvMachineMSMF.py`; other algorithms have their own, usually simpler,
versions.

| Status | What happened | Another major cycle? |
|---|---|---|
| `MinFluxRms` | the peak reached the stopping flux | yes, unless it is below `--Deconv-FluxThreshold` |
| `FluxThreshold` | the peak was already under the stopping flux at the start | no, and the model is unchanged |
| `MaxIter` | the total count reached `--Deconv-MaxMinorIter` | no |
| `Diverging` | the peak rose above the lowest peak so far by more than `--HMP-AllowResidIncrease` | no |
| `Stuck` | the same pixel gave the same peak twice | no |
| `Stalled` | the same pixel recurred with almost no change of flux | no |

Two points are often misread. `--Deconv-MaxMinorIter` counts over the whole run, across major cycles: it is a
total, despite the word *minor*. And a second test runs at the start of each minor cycle: if the peak of the
residual exceeds `--HMP-MajorStallThreshold`, 0.8 by default, times the peak at the start of the previous
cycle, the log prints `STALL!` and this minor cycle becomes the last one. Each major cycle must therefore
lower the peak by at least 20 %.

A run on column `DATA` of the shared observation, which holds uncorrected errors, shows the case of a real
stop. Its second major cycle ended with:

```text
ClassImageDeconvMachineMS |     [iter=1664] peak of 0.0225 Jy diverging w.r.t. floor of 0.0199 Jy
```

The errors in the data cannot be represented by any sky, so the residual stopped falling, and DDFacet stopped
there after two of the five allowed cycles. The same settings on the column without errors go on until the
absolute threshold of 3 mJy:

```text
ClassImageDeconvMachineMS |     [iter=3090] absolute flux threshold of 0.003 Jy has been reached, PNR 0.822
```

A comment in the code calls the signal `SIGUSR1` a graceful stop. In this version it stops nothing: `DDF.py`
imports two modules that both install a handler for it, and the second handler sets a flag that the ordinary
imaging loop never reads. A run therefore cannot be stopped early with its final images. A killed run writes
no final image, and leaves what the last finished major cycle wrote: `<name>.residualNN.fits` and
`<name>.NN.DicoModel`. To limit a run in advance, set `--Deconv-MaxMajorIter`.

## The mask

A *mask* limits the minor cycle to some regions of the image, preventing the algorithm from taking sidelobes
and noise for sources (the word has no relation to a bit mask). The rule is stated in the options as
$`\mathrm{Mask}_{i+1}=\mathrm{External}\,|\,\mathrm{Residual}\,|\,\mathrm{Mask}_i`$: a mask only grows from
one major cycle to the next.

`--Mask-External` gives a fixed FITS mask. `--Mask-Auto=1` builds one automatically, in
`ClassMaskMachine.updateMask()`, in three steps.

1. **A quick deconvolution.** A small HMP machine, with a single scale and a gain of 0.1, deconvolves the residual; the log calls it `Running Brutal deconvolution`. It stops at `--Mask-AutoRMSFactor` times the noise, 3 by default, or at 1 % of the peak. Its model, convolved with the restoring beam and added to the residual, gives a restored image.
2. **A noise map.** `giveMinStatNoiseMap()` takes the minimum of that image in a sliding box, of 60 pixels by default, and converts it to an estimate of the noise. The method rests on a statistical fact: the sources are all positive, so the negative extreme of an area measures the noise alone.
3. **A threshold.** The convolved model is compared with `--Mask-SigTh` times the noise map, and pixels above it join the mask; `--Mask-FluxImageType=Restored` makes the test on the restored image instead.

Automatic masking works with HMP and with *subspace deconvolution* (SSD), in versions SSD, SSD2 and SSD3; with
any other algorithm the run stops, with the message `Automasking only supported under HMP and SSD`. SSD and
its successors depend on a mask, automatic or external, because they find their islands in it. An *island* is
a connected region of the image.

In the first major cycle the quick deconvolution of step 1 searches for peaks in flux. In later cycles a noise
map of the residual comes first, and the quick deconvolution works on the map of signal to noise, down to
`--Mask-SigTh`, so a faint source in a quiet region is not passed over in favour of a bright artefact. The
minor cycle proper keeps searching in flux.

## What the settings cost

The main trade-off is how deep each minor cycle goes. A low `--Deconv-PeakFactor` makes each minor cycle long
and relies on the PSF for longer; a high one makes more major cycles, each costing a full degrid and grid. The
default of 0.15 favours accuracy, and the first journey's 0.01 favours a short run on a small simulated field,
where the PSF is accurate.

In the run of the shared observation, one major cycle took about 7 seconds, of which 4 for degridding, and the
two minor cycles took 3 and 5 seconds, mask included. On a large observation the ratio shifts towards major
cycles, which scale with the amount of data; this is why [sparsification](/ddfacet/explanation/smearing#sparsification) exists,
since it makes the first major cycles cheap.

`--Deconv-Gain`, the *loop gain*, is the fraction of a peak taken at each iteration, 0.1 by default; a higher
gain is faster and less stable around bright sources. `--Deconv-PSFBox` sets how much of the PSF each
iteration subtracts: `auto` and `sidelobe` limit it to a box and are faster, and `full` subtracts it all.

## Related

[The imaging run from start to end](/ddfacet/explanation/imaging-run) · [Deconvolution algorithms](/ddfacet/explanation/deconvolution-algorithms) · [Facets and tessellation](/ddfacet/explanation/facets), for the PSF of each facet · [The options of `DDF.py`](/ddfacet/reference/ddf-options), section `Deconv`
