---
title: "Add a beam model"
---

*How-to guide · [Developer guides](/ddfacet/how-to/develop) · [All guides](/ddfacet/how-to) · [DDFacet](/ddfacet)*

This guide adds a station beam (primary beam) to DDFacet, for a telescope that is not supported or to test an idea about beams; "beam" here never means the synthesised beam, the point spread function. The worked example is `Gauss`: a Gaussian pattern that follows the pointing direction and shrinks as frequency rises. It needs no external data, and its result can be computed by hand.

A beam class does one task: given a time and a list of directions, it returns a Jones matrix for each station and band. DDFacet asks at the centre of each facet, applies the matrices in the gridder, and normalises the images, as [Applying direction-dependent corrections](/ddfacet/explanation/applying-corrections) explains.

## Before you start

You need an editable install of DDFacet built from a private source checkout you can write to, with its environment active ([Install DDFacet](/ddfacet/how-to/install)); a Measurement Set and a parset you can image; and a clean source tree (`git status` reports no changes).

The commands use a checkout at `~/ddf-dev/DDFacet`, an environment at `~/ddf-dev/env`, a working directory `~/ddf-dev/work`, a parset `test.parset` naming your Measurement Set `my.ms`, and the data column `DATA`. Replace these names with your own. No step needs administrator rights. In every block the environment is active:

```sh
source ~/ddf-dev/env/bin/activate
```

## 1. Learn the contract

Required reading. `ClassJones` in `DDFacet/Data/ClassJones.py` calls these methods.

| Method | Called | What it must do |
|---|---|---|
| constructor `(MS, GD)` | once per data chunk | keep the Measurement Set object and the section `[Beam]` of the options |
| `getBeamSampleTimes(times, **kw)` | once | give the edges of the time intervals, in seconds, from the times of the chunk |
| `getFreqDomains()` | once | give an array of shape (domains, 2), the lower and upper frequency of each band of the beam |
| `GiveInstrumentBeam(time, ras, decs)` | once per interval | give the matrices for that time, at the given directions, in radians |

The result of the last method has the shape (directions, stations, domains, 2, 2). `ClassJones` stores it for all intervals in an array of complex numbers, then guards against zeros: a diagonal value with absolute value under $`10^{-6}`$ is replaced by $`10^{-6}`$, so a matrix never vanishes.

`GiveInstrumentBeam()` may run in a worker process, in a pool that `EstimateBeam()` creates when there are many time intervals (one job per interval). It may be called in several processes at once, so it must not rely on state set after the constructor.

## 2. Write the beam class

Required. The pattern depends on the distance $`\theta`$ from the pointing direction. With a width $`F`$ at half power, the power pattern is $`\exp(-4\ln 2\,\theta^2/F^2)`$. A Jones matrix acts on a voltage, the square root of power, so the diagonal holds $`\exp(-2\ln 2\,\theta^2/F^2)`$. The width varies as the inverse of the frequency.

```sh
cd ~/ddf-dev/DDFacet/DDFacet/Data
cat > ClassGaussBeam.py <<'END'
"""A toy station beam: a Gaussian that follows the pointing direction."""
import numpy as np


class ClassGaussBeam():
    def __init__(self, MS, GD):
        self.MS = MS
        self.GD = GD  # the section [Beam] of the options
        self.CalcFreqDomains()

    def CalcFreqDomains(self):
        """Cuts the band into --Beam-NBand domains, or one per channel."""
        freqs = self.MS.ChanFreq.flatten()
        width = self.MS.ChanWidth.ravel()[0]
        ndomains = self.GD["NBand"] or self.MS.NSPWChan
        edges = np.linspace(freqs.min() - width / 2., freqs.max() + width / 2., ndomains + 1)
        self.FreqDomains = np.stack([edges[:-1], edges[1:]], axis=1)

    def getFreqDomains(self):
        return self.FreqDomains

    def getBeamSampleTimes(self, times, **kwargs):
        """Gives the edges of the time intervals, in seconds, one per DtBeamMin."""
        tmin, tmax = times[0], times[-1] + 1
        edges = np.arange(tmin, tmax, self.GD["DtBeamMin"] * 60.).tolist()
        if tmax not in edges:
            edges.append(tmax)
        return edges

    def GiveInstrumentBeam(self, time, ras, decs):
        """Gives the Jones matrices, of shape (directions, stations, domains, 2, 2)."""
        l, m = self.MS.radec2lm_scalar(ras, decs)
        theta = np.arcsin(np.sqrt(l ** 2 + m ** 2))
        centres = self.FreqDomains.mean(axis=1)
        fwhm = np.radians(self.GD["GaussFWHM"]) * centres.mean() / centres
        # voltage pattern: its square, the power, is 1/2 at a distance of fwhm/2
        gain = np.exp(-2. * np.log(2.) * (theta[:, np.newaxis] / fwhm) ** 2)
        Beam = np.zeros((ras.size, self.MS.na, centres.size, 2, 2), np.complex64)
        Beam[..., 0, 0] = gain[:, np.newaxis, :]
        Beam[..., 1, 1] = gain[:, np.newaxis, :]
        return Beam
END
```

## 3. Connect it to the program

Required. The patch adds the value to the help of `--Beam-Model`, adds the option `--Beam-GaussFWHM`, and adds a branch to `InitBeamMachine()`. It imports the class inside the branch, which keeps the import cost and any library the class needs out of runs that do not use it. `ClassNenuBeam` and `ClassEveryBeam` are handled the same way.

```sh
cd ~/ddf-dev/DDFacet
patch -l -p1 <<'END'
--- a/DDFacet/Parset/DefaultParset.cfg
+++ b/DDFacet/Parset/DefaultParset.cfg
@@ -215,7 +215,8 @@
 
 [Beam]
 _Help            = Apply E-Jones (beam) during imaging
-Model		     = None     # Beam model to use. #options:None|LOFAR|FITS|GMRT|ATCA|NENUFAR|Everybeam
+Model		     = None     # Beam model to use. #options:None|LOFAR|FITS|GMRT|ATCA|NENUFAR|Everybeam|Gauss
+GaussFWHM		 = 6.        # Width of the Gauss beam at half power, at the mean frequency. #metavar:DEG #type:float
 At			     = facet	# when DDESolutions are enabled, compute
                             # beam per facet, or per larger solution tessel #options:facet|tessel
 PhasedArrayMode	 = A	    # PhasedArrayMode beam mode. #options:A|AE
--- a/DDFacet/Data/ClassJones.py
+++ b/DDFacet/Data/ClassJones.py
@@ -1224,6 +1224,10 @@
         elif GD["Beam"]["Model"] == "ATCA":
             self.BeamMachine = ClassATCABeam.ClassATCABeam(self.MS,GD["Beam"])
             self.GiveInstrumentBeam = self.BeamMachine.GiveInstrumentBeam
+        elif GD["Beam"]["Model"] == "Gauss":
+            from DDFacet.Data import ClassGaussBeam
+            self.BeamMachine = ClassGaussBeam.ClassGaussBeam(self.MS, GD["Beam"])
+            self.GiveInstrumentBeam = self.BeamMachine.GiveInstrumentBeam
         elif GD["Beam"]["Model"].lower() == "nenufar":
             from DDFacet.Data import ClassNenuBeam as ClassNenuBeam
             self.BeamMachine = ClassNenuBeam.ClassNenuBeam(self.MS,GD["Beam"])
END
```

The section `[Beam]` is part of the cache key of the images, so changing the width of the beam correctly makes a new dirty image.

## 4. Run it and read the result

Required. A dirty image is enough. If your observation has no beam, the correction tests the mechanism without improving the image; the numbers in step 5 can be predicted from the formula.

```sh
cd ~/ddf-dev/work
DDF.py test.parset --Data-ColName=DATA --Output-Mode=Dirty --Beam-Model=Gauss --Beam-GaussFWHM=6 --Output-Also=N \
    --Output-Name=beam > beam.out 2>&1
grep 'ended successfully' beam.out | cut -c13-
grep -E 'Init E-Jones|beam-times|VisToJones' beam.out | cut -c13-100
ls beam*.fits
```

The log shows the beam being computed, and `ls` lists `beam.Norm.fits`, `beam.dirty.fits` and `beam.dirty.corr.fits`. The two images differ as [Two flux scales](/ddfacet/explanation/applying-corrections#two-flux-scales) describes: `beam.dirty.fits` is on the apparent scale, and `beam.dirty.corr.fits` on the intrinsic scale.

## 5. Check the numbers against the formula

Optional, and it shows that the matrices went where they should. The image `Norm` holds the value that the gridder accumulated for each facet, which for this beam is the fourth power of the gain at the centre of the facet: a gain enters on each of two stations, and the measure is squared. The script compares the two, facet by facet.

```sh
cat > check_beam.py <<'END'
"""Compares the image Norm of a run with the fourth power of a Gaussian gain."""
import sys

import numpy as np
from astropy.io import fits
from DDFacet.Other import MyPickle

name, fwhm_deg = sys.argv[1], float(sys.argv[2])
facets = MyPickle.Load(name + ".DicoFacet")
norm = fits.getdata(name + ".Norm.fits").squeeze()
for iFacet in sorted(facets):
    l0, m0 = facets[iFacet]["l0m0"]
    x, y = facets[iFacet]["pixCentral"]
    theta = np.arcsin(np.hypot(l0, m0))
    expected = np.exp(-2. * np.log(2.) * (theta / np.radians(fwhm_deg)) ** 2) ** 4
    print("facet %d: %.2f deg from the centre, expected %.4f, measured %.4f"
          % (iFacet, np.degrees(theta), expected, norm[y, norm.shape[1] - 1 - x]))
END
python check_beam.py beam 6 2>/dev/null | grep -v -E 'shm dict|ClassFITSBeam|ClassMS|mpi4py|Warning|importing'
```

Each line prints a facet, its distance from the centre, and the expected and measured values. They should agree, so the matrices reached the gridder for the right direction. The centre of the field is near 1.

Inside a facet the beam is constant. So the map of `Norm` has one flat level per facet, blended over the borders. To correct the flux scale smoothly, use `--Beam-Smooth=1`.

## Variations

- **A beam that depends on time.** Use the argument `time`, in seconds, as the existing classes do. For a beam fixed to the ground, the sky rotates across it, and a short `--Beam-DtBeamMin` follows the rotation.
- **Different stations.** Fill each station of the second axis with its own values. `ClassLOFARBeam` does this.
- **Polarisation.** Fill the off-diagonal terms. The gridder applies the full matrix.
- **A beam from files.** `ClassFITSBeam` reads eight FITS files with interpolation, and its option `--Beam-FITSFile` needs no new code.

## If something goes wrong

- **`Unknown keyword for Beam-Model`.** The branch of step 3 did not reach the running code.
- **A shape error in `EstimateBeam()`.** The third axis of your array differs from the number of rows of `getFreqDomains()`.
- **`Compute Beam: ... jobs returned an error`.** The real error is printed by the worker, higher in the log.

To undo the changes of this guide:

```sh
cd ~/ddf-dev/DDFacet
git checkout .
rm -f DDFacet/Data/ClassGaussBeam.py
```

## Related

- [Applying direction-dependent corrections](/ddfacet/explanation/applying-corrections)
- [Apply beams](/ddfacet/how-to/apply-beams)
- [The options of `DDF.py`](/ddfacet/reference/ddf-options), section `Beam`
