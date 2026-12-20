---
title: "Wideband imaging"
---

*Explanation · [All explanations](/ddfacet/explanation) · [DDFacet](/ddfacet)*

This page explains how DDFacet handles an observation that spans a wide band of frequencies. A radio source
does not have the same brightness at all frequencies, and the pattern of the telescope changes with frequency
as well. An imager that averaged the band into one image would blur the two effects and bias the
deconvolution. DDFacet keeps a small number of image bands and fits a spectrum to each source; this page says
what is computed at which frequency, and what each setting costs.

Tasse et al. (2018, section 4) give the design. [Imaging and
deconvolution](/foundations/imaging-and-deconvolution)
gives the general background.

## The two kinds of band

A *channel* of data is a narrow band of frequency (the word has no relation to a communication channel
between processes). A Measurement Set holds tens to thousands of them, and DDFacet maps them onto two
coarser sets of bands in `ClassVisServer.Init()`.

**Gridding bands** are the slices of the image cube. Their number is `--Freq-NBand`, or it follows from a
width with `--Freq-BandMHz`; all the channels that fall in one band are gridded on one grid. **Degridding
bands** are the frequencies at which a model is evaluated to predict visibilities; their number is
`--Freq-NDegridBand`, or it follows from `--Freq-DegridBandMHz`, and the default of 0 means one band per
channel.

The two serve opposite purposes. A gridding band must be wide enough to hold signal and narrow enough for
sources and the PSF to change little inside it. A degridding band must be narrow enough for the predicted
visibilities to match the data, since the subtraction is done per channel. A model is cheap to evaluate at
many frequencies, while each gridding band costs memory. The log gives the mapping; for a run of the shared
observation with `--Freq-NBand=2`:

```text
ClassVisServer            | MultiFrequency Mode: ON, 2x0.78125 MHz bands
ClassVisServer            | Image band 0: 119.902 to 120.684 MHz contains 4 MS channels from 120 to 120.586 MHz
ClassVisServer            | Image band 1: 120.684 to 121.465 MHz contains 4 MS channels from 120.781 to 121.367 MHz
ClassVisServer            | Grid band mapping: [0, 0, 0, 0, 1, 1, 1, 1], (len = 8)
ClassVisServer            | Degrid chan mapping: [0, 1, 2, 3, 4, 5, 6, 7], (len = 8)
```

The first mapping sends four channels to each of the two image bands; the second keeps all eight channels
apart when predicting.

## The image cube

With $`N`$ gridding bands, each facet has $`N`$ grids, and each stitched product becomes a cube of $`N`$
images. The sum of weights per band gives one weight per band, and the *mean image* is the sum of the bands
with those weights; it is what the search for peaks uses.

This is the main design choice. The data is gridded once, into frequency chunks of an image cube. Tasse et
al. (2018) contrast this with multi-term multi-scale CLEAN (MTMS-CLEAN), which grids the data once per term
of a Taylor series in frequency: a cube of $`N`$ bands costs $`N`$ grids, whatever the order of the spectral
fit, and it keeps the spectral information for a fit in the minor cycle. With `--Freq-NBand=1`, the default,
wideband machinery turns off: DDFacet prints `MultiFrequency Mode: OFF`, sets `--HMP-Alpha` to a single value
of zero, and removes the spectral index, the exponent of a power-law spectrum, from the parameters of
subspace deconvolution (SSD). The default run then assumes a flat spectrum across the band.

## The spectral models

Each deconvolution algorithm has its own description of a spectrum; [Deconvolution
algorithms](/ddfacet/explanation/deconvolution-algorithms) gives the details and this table the summary.

| Algorithm | Spectrum of a component | Options |
|---|---|---|
| HMP | a power law with spectral index from a fixed list | `--HMP-Alpha`, default from −1 to 1 in 11 steps |
| SSD | a flux and a spectral index per pixel of an island | `--SSDClean-SSDSolvePars` |
| SSD2, SSD3 | a polynomial in frequency per pixel | `--SSD2-PolyFreqOrder`, `--SSD3-PolyFreqOrder` |
| Hogbom | a polynomial, fitted at each iteration | `--Hogbom-PolyFitOrder` |
| WSCMS | a polynomial, fitted at each iteration | `--WSCMS-NumFreqBasisFuncs` |
| MultiSlice | a polynomial through independent images of the bands | `--MultiSliceDeconv-PolyFitOrder` |

A power law, with spectral index $`\alpha`$ at reference frequency $`\nu_0`$, is
$`S(\nu)=S_0(\nu/\nu_0)^\alpha`$; the reference frequency of a run is the mean of all channel frequencies.
The order of a polynomial cannot exceed what the data supports: SSD2 stops with an error if its order is
larger than the number of bands, so with its default order of 2 it needs `--Freq-NBand=2` at least.

The spectrum is estimated from a narrow part of the radio spectrum, and a spectral index measured on a small
fractional band is poorly constrained. The shared observation spans 1.56 MHz at 120 MHz, which is 1.3 %; it
tells nothing about true spectra, and is used below only to measure costs.

## How the beam enters

A spectrum in the cube is not the spectrum of the source. Each image band averages many channels, each with
its own beam or solutions, so a source in band $`b`$ of facet $`\phi`$ is seen through an effective factor.
Tasse et al. (2018, section 4) express this through a spectral transfer function, which the code has in
`ClassSpectralFunctions`. For a pixel with flux $`S_0`$ and index $`\alpha`$, `IntExpFunc()` computes the
expected value in band $`b`$; this is the formula of the code, and the paper leaves it out:

```math
S_b=\frac{S_0}{\sqrt{\bar{N}_b}}\,
\sqrt{\frac{\sum_c N_c\,(\nu_c/\nu_0)^{2\alpha}}{\sum_c W_c}}
```

Here $`c`$ runs over the channels of the band, $`N_c`$ is the Jones norm that the gridder accumulated for
that channel, with the weights, in `SumJonesChan`, $`W_c`$ is the sum of those weights, and $`\bar{N}_b`$ is
the mean norm of the band. With no beam and no solutions this comes down to the root mean square of the power
law over the band.

The fit in the minor cycle uses these functions, so that a source near the edge of a beam, attenuated more at
high frequency than at low, does not appear to have a steeper spectrum. The bias that a frequency-dependent
beam would cause is removed at this point.

## What the settings cost

More gridding bands raise the memory of the grids and of the PSF in proportion, and add one Fourier transform
per band and per facet. Measured on the shared observation, with four cores:

| `--Freq-NBand` | `--Freq-NDegridBand` | Time | Peak of `/dev/shm` | Compression, grid | Compression, degrid | Noise (mJy/beam) |
|---|---|---|---|---|---|---|
| 1 | 0 | 42 s | 345 MiB | 92.64 % | 87.14 % | 1.00 |
| 2 | 0 | 77 s | 425 MiB | 92.37 % | 87.14 % | 1.05 |
| 4 | 2 | 97 s | 542 MiB | 91.41 % | 92.37 % | 1.06 |

The time grows mainly because HMP then fits a list of 11 spectra at each iteration, and each band splits the
data. The noise rises a little, since this band is too narrow to give the fit anything to measure. Four rules
follow from this.

- Choose the number of gridding bands from the fractional bandwidth: a band of a few per cent needs no spectral fit, and `--Freq-NBand=1` is the fast choice there.
- Each band should still hold enough signal to find sources; on a faint field, too many bands leave each with little signal.
- `--Freq-NDegridBand` can be lowered to save time in the degridder, when a model varies smoothly over the band; this also lets the [averaging blocks](/ddfacet/explanation/smearing#how-a-block-is-formed) span more channels, so the compression of the degridder improves.
- `--Weight-MFS` decides whether [weighting](/ddfacet/explanation/weighting#the-case-of-several-bands) treats the bands together.

## Related

[Deconvolution algorithms](/ddfacet/explanation/deconvolution-algorithms) · [Applying direction-dependent corrections](/ddfacet/explanation/applying-corrections) · [The options of `DDF.py`](/ddfacet/reference/ddf-options), section `Freq` · Tasse et al. (2018), [A&A 611, A87](https://doi.org/10.1051/0004-6361/201731474)
