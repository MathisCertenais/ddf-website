---
title: "Image a LOFAR field"
---

*How-to guide · [All guides](/ddfacet/how-to) · [DDFacet](/ddfacet)*

Take one real observation from a Measurement Set to a deconvolved image with the station beam corrected. Use it as the pattern for your first wide-field image of LOFAR data, or of any telescope with a wide field of view. For a whole LOFAR observation, with calibration, use [ddf-pipeline](/). It runs DDFacet many times with settings like these, around killMS. The runs used four processor cores; your times will differ, and your field will have other sources. In the commands below, `my.ms` stands for your Measurement Set (MS). **The example.** All numbers come from one real data set, a LOFAR high-band observation, already averaged and through a first direction-independent calibration:

| Property | Value |
|---|---|
| Stations | 48, the two halves of each core station. The MS also lists 13 remote stations, which hold no data |
| Longest baseline | 3.5 km, in projection |
| Duration | 2 hours, with 898 time steps of 8 s |
| Frequency | 133.9 to 135.8 MHz, 20 channels |
| Rows | 1,012,944, one per baseline and time step, with 63 % of the data flagged |
| Size on disk | 1.6 GB |

## Before you start
| What | Required? | Who provides it |
|---|---|---|
| DDFacet, installed by [Install DDFacet](/ddfacet/how-to/install) | Required | You, or whoever manages your computer |
| A beam library: LOFARBeam or EveryBeam | Required for the beam | You, as [Install DDFacet](/ddfacet/how-to/install) describes |
| A calibrated Measurement Set | Required | You |
| 4 GB of memory and 2 GB of `/dev/shm` for this example | Required. Plan far more for a full survey image | You, or your administrator for `/dev/shm` |
| 2 GB of free disk space, for the cache | Required | You |

## The steps
1. Read what the data holds.
2. Write a parset.
3. Make a dirty image.
4. Add the station beam.
5. Deconvolve.
6. Judge the result.

## 1. Read what the data holds
Required. Look at the columns and find the longest baseline. On this data:

| Quantity | Value | What it decides |
|---|---|---|
| columns | `DATA`, `WEIGHT_SPECTRUM`, `MODEL_DATA` | `--Data-ColName`, `--Weight-ColName` |
| longest projected baseline | 3,484 m, or 1,578 wavelengths | the resolution, about 130 arcseconds |
| largest `w` | 2,463 m | `--CF-wmax` |
| wavelength | 2.2 m | |

## 2. Write a parset
Required. Here are the choices for this data, with the reason for each.

- **Pixel.** The deconvolution of step 5 has a PSF of 144 by 100 arcseconds. Five pixels across its small axis give 20 arcseconds.
- **Field.** The station beam is about 4.6 degrees wide at half power, measured from the beam image of step 4, and a bright source lies 2.3 degrees from the centre. A field of 6.7 degrees holds both: 1,200 pixels.
- **Facets.** Five by five gives facets of 1.3 degrees, small enough for one beam value to hold across each.
- **W-planes.** The default of 100 is fine. `wmax = 0` takes the largest w of the data, so nothing is dropped.
```ini
[Data]
MS = my.ms
ColName = DATA

[Weight]
ColName = WEIGHT_SPECTRUM
Mode = Briggs
Robust = 0

[Image]
NPix = 1200
Cell = 20

[Facets]
NFacets = 5

[CF]
wmax = 0

[Output]
Mode = Dirty
Also = N

[Parallel]
NCPU = 4

[Cache]
Dir = .

[Log]
Boring = 1

[Misc]
ParsetVersion = 0.2
```
Save it as `lofar.parset`. [Parset syntax](/ddfacet/reference/parset-syntax) explains the format.

## 3. Make a dirty image
Required: this checks that DDFacet reads your data, and shows the field before you spend time on it.
```text
DDF.py lofar.parset --Output-Name=dirty > dirty.out 2>&1
grep -E "Total bandwidth|Fraction of flagged|max w|Main field|ended successfully" dirty.rank0.log
```
```text
 - 11:25:32 ClassVisServer            | Total bandwidth is 1.95312 MHz (133.885 to 135.838 MHz), with 20 channels
 - 11:25:32 ClassFacetMachineTessel   |    - Main field :   [1215 x 1215] pix
 - 11:25:47 ClassFacetMachine         | max w=2462.59 from MS (--CF-wmax=0)
 - 11:26:04 ClassMS                   | Fraction of flagged data: 63.29 %
 - 11:26:49 DDFacet                   | DDFacet ended successfully after 1m20.0s
```
The image has 1,215 pixels a side and not 1,200, because DDFacet moves the size to a close value that a fast Fourier transform handles well. The run took 80 seconds, and used 2.4 GiB of memory, of which 1.4 GiB in `/dev/shm`. Most of the time goes to reading the data the first time, and the cache then holds 1.4 GB on disk. The later runs were faster. The image shows one strong source, of 3.2 Jy/beam, 2.3 degrees from the centre, with rings around it. The noise is 11.9 mJy/beam, and that value holds the sidelobes of this source.

## 4. Add the station beam
Required for true flux densities. A station is most sensitive at the centre of the field, and it sees sources further out as fainter. DDFacet can compute this *station beam*, and apply it to each facet. The word *beam* here means the sensitivity of a station on the sky, and differs from the synthesised beam, the PSF.
```text
DDF.py lofar.parset --Beam-Model=LOFAR --Output-Name=beam > beam.out 2>&1
```
The program reports success whether or not the correction is right, so compare the two images each time, as the table does. A ratio far from what the beam allows shows the wrong model. On simulated data the same option gave an image $`10^{12}`$ times too bright, with no error.

| Model | Library | Time | Source, apparent | Source, corrected | Beam power at the source |
|---|---|---|---|---|---|
| `LOFAR` | LOFARBeam | 66 s | 3.17 Jy/beam | 6.85 Jy/beam | 0.46 |
| `Everybeam` | EveryBeam | 43 s | 3.17 Jy/beam | 7.06 Jy/beam | 0.45 |
Each value comes from two images: `<name>.dirty.fits` holds the apparent sky, and `<name>.dirty.corr.fits` the sky with the beam divided out. The beam power is the ratio of the two. The file `<name>.Norm.fits`, which `Also = N` saves, holds the square of that power across the image. The bright source lies on the flank of the beam, where the power is below one half, so its flux density is twice what the apparent image suggests. The noise grows towards the edge of the corrected image in the same way. [Apply beams](/ddfacet/how-to/apply-beams) gives the other options, and explains the difference of 3 % between the models.

> **Note.** `Everybeam` needs the data files of the EveryBeam library. If the run stops on `HamakerHBACoeff.h5` with `RuntimeError: Caught an unknown exception!`, set the environment variable `EVERYBEAM_DATADIR` to the `share/everybeam` folder of your EveryBeam installation.

## 5. Deconvolve
Required. The strongest source sets how the deconvolution goes, and a threshold near three to five times the expected noise keeps the model clean. An automatic mask handles the rest. A value of `--Weight-Robust` of -0.5 sharpens the PSF, as ddf-pipeline does for its final images.
```text
DDF.py lofar.parset --Beam-Model=LOFAR --Output-Mode=Clean --Deconv-Mode=HMP \
    --Weight-Robust=-0.5 --Deconv-MaxMajorIter=6 --Deconv-FluxThreshold=0.02 \
    --Mask-Auto=1 --Mask-SigTh=6 --Output-Also=Nr --Misc-RandomSeed=1 \
    --Output-Name=clean > clean.out 2>&1
grep -E "Running major|has been reached|ended successfully" clean.rank0.log
```
```text
 - 11:30:32 ClassImagerDeconv         | ========================== Running major cycle 0 =========================
 - 11:31:07 ClassImagerDeconv         | ========================== Running major cycle 1 =========================
 - 11:31:43 ClassImagerDeconv         | ========================== Running major cycle 2 =========================
 - 11:31:44 ClassImageDeconvMachineMS |     [iter=218] absolute flux threshold of 0.02 Jy has been reached, PNR 3.31
 - 11:32:20 DDFacet                   | DDFacet ended successfully after 3m11.1s
```
The run took 3 minutes and 11 seconds, and 2.9 GiB of memory, of which 1.5 GiB in `/dev/shm`.

| Image | Peak (Jy/beam) | Noise (mJy/beam) | Dynamic range |
|---|---|---|---|
| dirty, robust 0 | 3.19 | 11.88 | 268 |
| restored, apparent, robust -0.5 | 3.12 | 4.59 | 680 |
| restored, intrinsic, robust -0.5 | 6.73 | 10.66 | 631 |
The same run with `--Deconv-Mode=SSD` took 2 minutes and 33 seconds for three major cycles and gave a noise of 4.55 mJy/beam, so on this field the two algorithms gave the same noise. What limits this image is the residual around the bright source. The largest value of the residual, -115 mJy/beam, lies 0.14 degrees from that source, and neither algorithm removed it. To save memory on a long observation, add `--Data-ChunkHours`. Here a value of 0.5 brought the memory of a dirty image from 2.4 GiB to 1.3 GiB. The peak of the image did not change, and the noise of the corrected image changed by less than 1 %.

## 6. Judge the result
Required. Three checks tell a good image from a bad one, since there is no truth to compare with.

- **The residual.** Open `clean.app.residual.fits`. It should look like noise. Rings around a bright source show errors that deconvolution cannot remove: they call for direction-dependent calibration.
- **The noise.** Compare it with the expected thermal noise of your observation. This guide has no value of the thermal noise for this data, so the residual is the evidence here: its largest value, in size, is 25 times its noise. This calibration was direction-independent, which is the likely reason.
- **The model.** Look at `clean.app.model.fits`, and at the number of negative components. A clean model holds few of them.

The next step on real data is calibration against this model: the [killMS documentation](/killms) covers it.

## Scale to a survey image
The field above is modest. A survey image of LOFAR uses the same kinds of setting at a larger scale. The values below are the defaults of ddf-pipeline, given for comparison: this guide has no measurement at that size. The image of the pipeline holds about 280 times as many pixels as the one above.

| Setting | This guide | ddf-pipeline, final image |
|---|---|---|
| `--Image-NPix` | 1,200 | 20,000 |
| `--Image-Cell` | 20 | 1.5 |
| `--Facets-NFacets` | 5 | 11 before direction-dependent calibration. With solutions, the facets follow the directions, 45 by default |
| `--Weight-Robust` | -0.5 | -0.5 |
| `--CF-wmax` | 0, the largest w of the data | 50,000 |
| `--Deconv-Mode` | HMP | SSD |
| `--Beam-Model` | `LOFAR` | `LOFAR` |
Before going larger, read [Manage memory and shared memory](/ddfacet/how-to/memory-and-dev-shm).

## If something goes wrong
- **The dirty image is empty or absurd.** Check `--Data-ColName`: a column of zeros gives an image of zeros, and no error.
- **`Fraction of flagged data` is near 100 %.** Your selection, or an earlier step, flagged everything.
- **The bright source does not clean.** It may lie outside the image, or it may be affected by errors that vary with direction.

## Related
- [Apply beams](/ddfacet/how-to/apply-beams)
- [Manage memory and shared memory](/ddfacet/how-to/memory-and-dev-shm)
- [Options of DDF.py](/ddfacet/reference/ddf-options)
- [ddf-pipeline](/)
