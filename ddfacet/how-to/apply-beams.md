---
title: "Apply beams"
---

*How-to guide · [All guides](/ddfacet/how-to) · [DDFacet](/ddfacet)*

Each station has a sensitivity that falls away from the pointing direction:
its *station beam*, or primary beam. DDFacet can correct for it with several
beam models. Here, *beam* always means the station beam, not the synthesised
beam (PSF).

## Before you start

| What | Required? | Who provides it |
|---|---|---|
| DDFacet, installed by [Install DDFacet](/ddfacet/how-to/install) | Required | You or your administrator |
| One beam library or set of files | Required | You |
| A Measurement Set | Required | You |

## Choose a model

`--Beam-Model` selects the model. The default `None` fits a small part of
the beam or simulated data with no beam.

| `--Beam-Model` | For | Needs |
|---|---|---|
| `LOFAR` | LOFAR | LOFARBeam and an MS with its LOFAR tables |
| `Everybeam` | LOFAR and telescopes known to EveryBeam | the Python module `everybeam` and its data files |
| `FITS` | any telescope with a measured or simulated beam | eight FITS files and `fits-beam-support` |
| `GMRT` | GMRT, analytic | nothing further |
| `ATCA` | ATCA, analytic | nothing further |
| `NENUFAR` | NenuFAR | the Python module `nenupy` |

For `GMRT`, `ATCA` and `NENUFAR`, compare the corrected image with the
apparent one before trusting it.

> **Caution.** A beam model that does not fit the telescope can end with
> exit status 0 and a corrected image many orders of magnitude too bright.
> Compare `<name>.dirty.corr.fits` with `<name>.dirty.fits`.

## Understand the two flux scales

With a beam, each run has two scales.

- The *apparent* scale (`app`) is the sky as the telescope saw it. Noise is
  even across the image, so deconvolution works on this scale.
- The *intrinsic* scale (`int`) divides the beam out. Flux densities are
  true, and noise grows towards the edge of the image where the beam is
  small.

The factor between the scales is the *beam power*, averaged over stations
and time. `<name>.Norm.fits`, requested with `--Output-Also=N`, holds its
square; the factor is the square root of that image. For a dirty image,
`<name>.dirty.corr.fits` is the intrinsic product.

DDFacet computes one beam value per facet, at its centre, so
`<name>.Norm.fits` looks like a set of tiles and sources away from facet
centres get the wrong correction. Use more facets or `--Beam-Smooth=1`,
which computes a smooth version of the beam.

## Apply the LOFAR model

```text
DDF.py lofar.parset --Beam-Model=LOFAR --Output-Name=beam > beam.out 2>&1
grep -E "LOFAR beam|Compute Beam" beam.rank0.log
```

`lofar.parset` is the parset of
[Image a LOFAR field](/ddfacet/how-to/image-a-lofar-field). The table comes from that
real LOFAR observation (2 hours at 135 MHz, 48 stations). The source is
2.3 degrees from the centre, where the beam power is 0.46.

| Options, with `--Beam-Model=LOFAR` | Source, corrected (Jy/beam) | Norm at the centre | Time |
|---|---|---|---|
| none | 6.85 | 0.96 | 66 s |
| `--Beam-NBand=1 --Beam-DtBeamMin=10` | 6.85 | 0.96 | 18 s |
| `--Beam-CenterNorm=1` | 6.71 | 1.00 | 20 s |
| `--Beam-PhasedArrayMode=AE --Beam-CenterNorm=1` | 6.41 | 1.00 | 17 s |
| `--Beam-PhasedArrayMode=AE` | 1,751 | 0.002 | 33 s |

The later runs reused cached data, so compare times with care. Fewer beam
evaluations changed nothing, and the first three corrections agree to 2 %.

The options that matter for `LOFAR` and `Everybeam`:

- `--Beam-PhasedArrayMode` chooses what the model holds. `A`, the default,
  is the array factor; `AE` adds the element beam. With `LOFAR`, `AE` needs
  `--Beam-CenterNorm=1`: alone it gave a flux density 250 times too high, as
  the last line shows, with no warning. With `Everybeam`, `AE` stops the run
  with `TypeError: element_response(): incompatible function arguments`.
- `--Beam-DtBeamMin` (default 5) is the time between evaluations, in minutes.
- `--Beam-NBand` is the number of frequency bands over which the beam is
  computed. The default 0 means every channel; ddf-pipeline uses 1.
- `--Beam-CenterNorm=1` scales the beam to 1 at the phase centre.
- `--Beam-At` (`facet`, the default, or `tessel`) chooses where the beam is
  evaluated when solutions are applied. The value `tessel` rests on the code.
- `--Beam-CutoffFactor` sets the beam to the identity beyond
  `Factor*lambda/D` from the pointing centre. The default 0 disables it.

## Apply the EveryBeam model

```text
export EVERYBEAM_DATADIR=/path/to/share/everybeam
DDF.py lofar.parset --Beam-Model=Everybeam --Output-Name=everybeam > everybeam.out 2>&1
```

EveryBeam reads its coefficients from data files. `EVERYBEAM_DATADIR` tells
it where they are, and is needed when the library and Python module are
installed in different places. It is the folder holding
`HamakerHBACoeff.h5` inside the EveryBeam installation. Without it, a run
can stop with `H5Fopen(): unable to synchronously open file`, followed by
`RuntimeError: Caught an unknown exception!`.

On the observation above, the two models differ by 3 % at the source's
position. At the field centre, the norm is 1.0 with EveryBeam and 0.96 with
LOFARBeam. Do not mix flux scales from the two libraries.

## Apply a beam from FITS files

`FITS` reads the voltage response of a station from eight images: real and
imaginary parts for each of XX, XY, YX and YY. `--Beam-FITSFile` gives the
name pattern: `$(corr)` stands for `xx`, `xy` and so on, and `$(reim)` for
`re` and `im`. Quote the pattern in a shell so that `$(corr)` is not run as
a command.

The files need a frequency axis of at least two planes; without it the run
stops with `AttributeError: 'LMVoltageBeam' object has no attribute
'_freqgrid'`. The axis names are set by `--Beam-FITSLAxis` and
`--Beam-FITSMAxis`: their defaults, `-X` and `Y`, expect `CTYPE1 = 'X'` and
`CTYPE2 = 'Y'`, with the first axis reversed. A beam that differs per
station takes a JSON configuration file; see the entry of `--Beam-FITSFile`
in [Options of DDF.py](/ddfacet/reference/ddf-options).

`--Beam-FITSFrame` says how the beam moves on the sky. `altaz`, the default,
is for an alt-azimuth mount: the beam is centred on the pointing and turns
with the parallactic angle. `equatorial` is for an equatorial mount, where
the beam does not turn. `zenith` measures positions from the zenith. With a
beam centred on the pointing, `zenith` gives near-zero beam values and
intrinsic images a million million times too bright, with no error.

## If something goes wrong

**`H5Fopen(): unable to synchronously open file`**, with a path ending in
`HamakerHBACoeff.h5`: set `EVERYBEAM_DATADIR`.

**`Unknown keyword for Beam-Model`**: the value is misspelt. `LOFAR`,
`FITS`, `GMRT` and `ATCA` are case-sensitive; `Everybeam` and `NENUFAR` are
not.

**The intrinsic image has huge values near its edge.** The beam is close to
zero there. Limit the image, or read fluxes only where the beam power is
above about 0.1.

**The beam does not match what killMS used.** DDFacet lists differences as
`!!! kMS parameter ...` lines. Use the same beam settings in both programs.

**A corrected image many orders of magnitude too bright.** The model does
not fit the telescope, or an option is wrong: see `--Beam-PhasedArrayMode`,
`--Beam-CenterNorm` and `--Beam-FITSFrame` above.

## Related

- [Image a LOFAR field](/ddfacet/how-to/image-a-lofar-field)
- [Applying direction-dependent corrections](/ddfacet/explanation/applying-corrections)
- [Options of DDF.py](/ddfacet/reference/ddf-options), section `Beam`
