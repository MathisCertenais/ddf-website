---
title: "Add a deconvolution algorithm"
---

*How-to guide · [Developer guides](/ddfacet/how-to/develop) · [All guides](/ddfacet/how-to) · [DDFacet](/ddfacet)*

This guide adds a new minor cycle to DDFacet and runs it on your observation. Use it when you want to try an idea in deconvolution with the rest of DDFacet at your disposal: the facets, the point spread functions, the corrections and the major cycles. The worked example is called `Toy`. It picks the brightest pixel, moves a part of it into a model of point sources, and repeats, on one frequency band.

An algorithm in DDFacet is a pair of classes. A *deconvolution machine* runs the minor cycle, and a *model machine* holds the sky model. The rest of the program talks to them through a small set of methods, and no base class enforces it, so this guide states the contract. The file `DDFacet/Imager/ClassImageDeconvMachine.py` looks like a base class, and it cannot be imported by Python 3. The practical reference is `DDFacet/Imager/HOGBOM/ClassImageDeconvMachineHogbom.py`, and its docstring says so.

## Before you start

You need an editable install of DDFacet built from a private source checkout you can write to, with its environment active ([Install DDFacet](/ddfacet/how-to/install)); a Measurement Set and a parset you can image; and a clean source tree (`git status` reports no changes). Reading [Major and minor cycles](/ddfacet/explanation/major-and-minor-cycles) first is recommended, for the meaning of the return values.

The commands use a checkout at `~/ddf-dev/DDFacet`, an environment at `~/ddf-dev/env`, a working directory `~/ddf-dev/work`, a parset `test.parset` naming your Measurement Set `my.ms`, and the data column `DATA`. Replace these names with your own. No step needs administrator rights. In every block the environment is active:

```sh
source ~/ddf-dev/env/bin/activate
```

## 1. Learn the contract

Required reading. `ClassImagerDeconv` calls these methods during a run, in this order.

| Called on | Method | When | What it must do |
|---|---|---|---|
| deconvolution machine | constructor | at start-up | accept the options of the section `Deconv` as keywords, along with `GD`, `ModelMachine`, `NCPU`, `RefFreq` and others, and absorb the rest with `**kw` |
| deconvolution machine | `setMaskMachine(mm)` | at start-up | keep it: `mm.CurrentNegMask` is the mask at each cycle, or `None` |
| deconvolution machine | `Init(PSFVar=..., PSFAve=..., ...)` | once, when the PSFs exist | prepare access to the PSFs |
| deconvolution machine | `Update(DicoDirty)` | at the start of each major cycle | take the new residual |
| deconvolution machine | `Deconvolve()` | in each major cycle | run the minor cycle, and return three values |
| deconvolution machine | `GiveModelImage(freqs)` | after `Deconvolve()` | give the model as an image |
| deconvolution machine | `ToFile(name)` | at the end of a major cycle | save the model |
| deconvolution machine | `Reset()` | optional | free memory, if the machine has this method |
| model machine | `setRefFreq(f)` | at start-up | the base class does this |
| model machine | `GiveModelImage(freqs, out=None)` | at each major cycle, and in `Restore()` | evaluate the model at these frequencies |
| model machine | `ToFile(name)`, `FromFile(name)`, `FromDico(d)` | at each save, and to continue from a model | the base class does this, given `ListScales` and `ModelShape` |

Three values matter most. `Deconvolve()` returns a tuple of a status string, whether another major cycle is wanted, and whether the model has changed. If the third is false, the run stops.

The residual comes in `DicoDirty`, a shared dictionary. Its entry `ImageCube` has the shape (bands, polarisations, x, y). Its entry `MeanImage` is the mean over the bands, and with one band the two are the same array. A minor cycle subtracts from these arrays in place.

The image holds *apparent* flux, and the model must hold *intrinsic* flux. [Applying direction-dependent corrections](/ddfacet/explanation/applying-corrections#two-flux-scales) explains the difference. So a component is divided by the square root of the image `JonesNorm` at its pixel, and the subtraction keeps the apparent value. Forgetting this gives correct results when no beam is applied, and wrong ones as soon as one is.

## 2. Write the model machine

Required. The class stores a dictionary of pixels and fluxes. A real algorithm stores whatever its components need in the dictionary `DicoSMStacked`, which `ToFile()` writes to `<name>.DicoModel`. That dictionary must hold the key `Type`, since a file is later matched to a class through it.

```sh
mkdir -p ~/ddf-dev/DDFacet/DDFacet/Imager/TOY
cd ~/ddf-dev/DDFacet/DDFacet/Imager/TOY
touch __init__.py
cat > ClassModelMachineToy.py <<'END'
"""The sky model of the toy minor cycle: point sources with a flat spectrum."""
import numpy as np
from DDFacet.Imager import ClassModelMachine as ClassModelMachineBase
from DDFacet.Other import logger, MyPickle

log = logger.getLogger("ClassModelMachineToy")


class ClassModelMachine(ClassModelMachineBase.ClassModelMachine):
    def __init__(self, *args, **kwargs):
        ClassModelMachineBase.ClassModelMachine.__init__(self, *args, **kwargs)
        self.DicoSMStacked["Type"] = "Toy"
        self.ListScales = "Delta"
        self.ModelShape = None

    def setModelShape(self, ModelShape):
        self.ModelShape = ModelShape

    def AppendComponent(self, x, y, flux):
        """Adds flux, in Jy of true sky, to the pixel (x, y)."""
        comps = self.DicoSMStacked["Comp"]
        comps[(x, y)] = comps.get((x, y), 0.) + flux

    def GiveModelImage(self, FreqIn=None, out=None):
        """Returns the model, one image per frequency of FreqIn."""
        nfreq = 1 if FreqIn is None else np.size(FreqIn)
        _, npol, nx, ny = self.ModelShape
        image = np.zeros((nfreq, npol, nx, ny), np.float32) if out is None else out
        for (x, y), flux in self.DicoSMStacked["Comp"].items():
            image[:, 0, x, y] += flux
        return image
END
```

## 3. Write the deconvolution machine

Required. `Deconvolve()` holds the loop of the method. It looks for the peak of the residual outside the mask, adds a tenth of it to the model, and subtracts the PSF scaled by that amount.

`ClassPSFServer` gives the PSF of the facet that holds a pixel, so the algorithm automatically uses the right PSF for each direction. `GiveEdgesDissymetric()` computes the overlap of the PSF and the image near the image's edges.

```sh
cd ~/ddf-dev/DDFacet/DDFacet/Imager/TOY
cat > ClassImageDeconvMachineToy.py <<'END'
"""A toy minor cycle: one band, Stokes I, one point source at each step."""
import numpy as np
from DDFacet.Imager.ClassPSFServer import ClassPSFServer
from DDFacet.Other import logger
from DDFacet.ToolsDir.GiveEdges import GiveEdgesDissymetric

log = logger.getLogger("ClassImageDeconvMachineToy")


class ClassImageDeconvMachine():
    def __init__(self, Gain=0.1, MaxMinorIter=1000, PeakFactor=0.15,
                 FluxThreshold=0., GD=None, ModelMachine=None, **kw):
        self.Gain = Gain
        self.MaxMinorIter = MaxMinorIter
        self.PeakFactor = PeakFactor
        self.FluxThreshold = FluxThreshold
        self.GD = GD
        self.ModelMachine = ModelMachine
        self.MaskMachine = None
        self._niter = 0

    def setMaskMachine(self, MaskMachine):
        self.MaskMachine = MaskMachine

    def Init(self, PSFVar=None, **kw):
        """Called once, when the point spread functions exist."""
        self.PSFServer = ClassPSFServer(self.GD)
        self.PSFServer.setDicoVariablePSF(PSFVar, NormalisePSF=True)
        self.NpixPSF_x, self.NpixPSF_y = self.PSFServer.NPSF

    def Update(self, DicoDirty, **kw):
        """Called at the start of each major cycle, with the new residual."""
        self.DicoDirty = DicoDirty
        self._Dirty = DicoDirty["ImageCube"]
        if self._Dirty.shape[0] != 1:
            raise NotImplementedError("the toy minor cycle needs --Freq-NBand=1")
        self.ModelMachine.setModelShape(self._Dirty.shape)

    def GiveModelImage(self, *args):
        return self.ModelMachine.GiveModelImage(*args)

    def ToFile(self, fname):
        self.ModelMachine.ToFile(fname)

    def _subtract(self, x, y, flux):
        """Takes flux times the local PSF out of the residual, in place."""
        self.PSFServer.setLocation(x, y)
        PSF, _ = self.PSFServer.GivePSF()
        _, _, nx, ny = self._Dirty.shape
        Aedge, Bedge = GiveEdgesDissymetric(x, y, nx, ny,
                                            self.NpixPSF_x // 2, self.NpixPSF_y // 2,
                                            self.NpixPSF_x, self.NpixPSF_y)
        x0d, x1d, y0d, y1d = Aedge
        x0p, x1p, y0p, y1p = Bedge
        self._Dirty[0, 0, x0d:x1d, y0d:y1d] -= flux * PSF[0, 0, x0p:x1p, y0p:y1p]

    def Deconvolve(self, **kw):
        """Returns (status, another major cycle wanted, model changed)."""
        dirty = self._Dirty[0, 0]
        mask = self.MaskMachine.CurrentNegMask
        search = np.abs(dirty) if mask is None else np.abs(dirty) * (1 - mask[0, 0])
        stop = max(search.max() * self.PeakFactor, self.FluxThreshold)
        print("  Toy minor cycle from %.4g Jy down to %.4g Jy" % (search.max(), stop), file=log)
        changed = False
        while self._niter < self.MaxMinorIter:
            search = np.abs(dirty) if mask is None else np.abs(dirty) * (1 - mask[0, 0])
            x, y = np.unravel_index(np.argmax(search), search.shape)
            x, y = int(x), int(y)
            if search[x, y] <= stop:
                print("  Toy minor cycle stops at %.4g Jy after %d iterations in total"
                      % (search[x, y], self._niter), file=log)
                return "MinFlux", stop > self.FluxThreshold, changed
            flux = self.Gain * dirty[x, y]
            sqrtnorm = np.sqrt(self.DicoDirty["JonesNorm"][0, 0, x, y])
            self.ModelMachine.AppendComponent(x, y, flux / sqrtnorm)
            self._subtract(x, y, flux)
            self._niter += 1
            changed = True
        print("  Toy minor cycle stops at the limit of %d iterations" % self.MaxMinorIter, file=log)
        return "MaxIter", False, changed
END
```

This minor cycle runs in the main process, in plain NumPy. A real algorithm would spread work over the [job pool](/ddfacet/how-to/develop/use-the-job-pool-and-shared-memory), which the constructor receives as the keyword `APP`, as HMP does when it prepares its basis functions.

## 4. Connect the two to the program

Required. Four places name the algorithms, and the patch below changes all four:

- `DDFacet/Parset/DefaultParset.cfg` lists the value in the help of `--Deconv-Mode`;
- `GiveMM()` in `DDFacet/Imager/ModModelMachine.py` creates the model machine, from the option or from the `Type` of a saved model;
- `giveImageDeconvMachineSingleField()` in `DDFacet/Imager/MultiFields/ClassImageDeconvMachineMultiFields.py` creates the deconvolution machine (called by `ClassImagerDeconv.Init()` in `DDFacet/Imager/ClassDeconvMachine.py`);
- the constructor of `ClassImageNoiseMachine`, in `DDFacet/Imager/ClassImageNoiseMachine.py`, chooses the machine that serves automatic masks. It stops on an unknown algorithm, even with the mask turned off, so `Toy` joins the list of names that use HMP for this.

```sh
cd ~/ddf-dev/DDFacet
patch -l -p1 <<'END'
--- a/DDFacet/Parset/DefaultParset.cfg
+++ b/DDFacet/Parset/DefaultParset.cfg
@@ -325,7 +325,7 @@
 
 [Deconv]
 _Help               = Common deconvolution options. Not all of these apply to all deconvolution modes
-Mode		        = HMP    # Deconvolution algorithm. #options:HMP|Hogbom|SSD|WSCMS|SSD2
+Mode		        = HMP    # Deconvolution algorithm. #options:HMP|Hogbom|SSD|WSCMS|SSD2|Toy
 MaxMajorIter     	= 20     # Max number of major cycles. #type:int #metavar:N
 MaxMinorIter    	= 20000  # Max number of (overall) minor cycle iterations (HMP, Hogbom). #type:int #metavar:N
 AllowNegative		= 1      # Allow negative components (HMP, Hogbom). #type:bool
--- a/DDFacet/Imager/ModModelMachine.py
+++ b/DDFacet/Imager/ModModelMachine.py
@@ -157,6 +157,9 @@
             else:
                 print("HOGBOM model machine already initialised", file=log)
             return self.HOGBOMMM
+        elif Mode == "Toy":
+            from DDFacet.Imager.TOY import ClassModelMachineToy
+            return ClassModelMachineToy.ClassModelMachine(self.GD)
         elif Mode == "WSCMS":
             if self.WSCMSMM is None or self.MultiField:
                 print("Initialising WSCMS model machine", file=log)
--- a/DDFacet/Imager/MultiFields/ClassImageDeconvMachineMultiFields.py
+++ b/DDFacet/Imager/MultiFields/ClassImageDeconvMachineMultiFields.py
@@ -102,6 +102,10 @@
             from DDFacet.Imager.MultiSliceDeconv import ClassImageDeconvMachineMultiSlice
             DeconvMachine=ClassImageDeconvMachineMultiSlice.ClassImageDeconvMachine(MainCache=self.VS.maincache, **MinorCycleConfig)
             print("Using MultiSlice algorithm", file=log)
+        elif GD["Deconv"]["Mode"]=="Toy":
+            from DDFacet.Imager.TOY import ClassImageDeconvMachineToy
+            DeconvMachine=ClassImageDeconvMachineToy.ClassImageDeconvMachine(**MinorCycleConfig)
+            print("Using Toy algorithm", file=log)
         elif GD["Deconv"]["Mode"]=="WSCMS":
             if MinorCycleConfig["ImagePolDescriptor"] != ["I"]:
                 raise NotImplementedError("Multi-polarization is not supported in WSCMS")
--- a/DDFacet/Imager/ClassImageNoiseMachine.py
+++ b/DDFacet/Imager/ClassImageNoiseMachine.py
@@ -101,7 +101,7 @@
         # MinorCycleConfig["RefFreq"] = self.RefFreq
         # MinorCycleConfig["CleanMaskImage"]=None
         self.MinorCycleConfig = MinorCycleConfig
-        if self.GD["Deconv"]["Mode"] in ["HMP", "SSD", "SSD2", "SSD3", "MultiSlice"]:
+        if self.GD["Deconv"]["Mode"] in ["HMP", "SSD", "SSD2", "SSD3", "MultiSlice", "Toy"]:
             # for SSD we need to set up the HMP ModelMachine.
             self.GD["Deconv"]["Mode"] = "HMP"
             ModConstructor = ClassModModelMachine(self.GD)
END
```

## 5. Run the algorithm, and check that it ran

Required. The HMP run asks for an automatic mask (`--Mask-Auto=1`), which supports only HMP and the SSD family, so the Toy command turns it off. A minor cycle without a mask would clean noise until its iteration limit, so the commands first run HMP and hand its last mask to `Toy` as an external mask. Use the last `hmp.maskNN.fits` your run wrote; the command uses `hmp.mask02.fits`, from the second major cycle.

```sh
cd ~/ddf-dev/work
DDF.py test.parset --Data-ColName=DATA --Mask-Auto=1 --Output-Name=hmp > hmp.out 2>&1
ls hmp.mask*.fits
DDF.py test.parset --Data-ColName=DATA --Deconv-Mode=Toy --Mask-Auto=0 --Mask-External=hmp.mask02.fits \
    --Output-Name=toy > toy.out 2>&1
grep 'ended successfully' toy.out | cut -c13-
grep -E 'Using Toy algorithm|Toy minor cycle' toy.out | cut -c13-
```

Each `Toy minor cycle` line comes from your code, and confirms that it ran. A final message of success is not enough: those lines are the evidence. When the peak reaches the absolute `--Deconv-FluxThreshold`, or the iteration limit is reached, `Deconvolve()` returns `False` as its second value and the run stops.

## 6. Compare it with HMP

Optional, and it is the check that matters. An algorithm that runs has shown nothing yet: compare `toy.app.restored.fits` with `hmp.app.restored.fits` in your FITS viewer or with the image statistics of your choice. The toy should recover the same peak as HMP, with noise close to HMP's; the agreement depends on your data and settings.

The toy took its mask from a run of HMP. Without a mask, on the same settings, it can use its whole iteration budget in the first major cycle and degrade the image; see [Deconvolution algorithms](/ddfacet/explanation/deconvolution-algorithms#a-comparison-on-one-observation) for what happens when a clean runs without a mask.

## Variations

- **Automatic masking.** To use it with `Toy`, add the name to the list in `updateMask()` of `DDFacet/Imager/ClassMaskMachine.py`. The patch of step 4 has already done the rest.
- **Several bands.** With `--Freq-NBand` above 1, the residual has one image per band, and the model needs a spectrum. See how `Hogbom` calls `ClassFrequencyMachine`, and read [Wideband imaging](/ddfacet/explanation/wideband-imaging).
- **Continuing from a model.** `--Predict-InitDicoModel` loads a model at the start. It needs `Type` to be known to `GiveMM()`, and `FromDico()` to restore all attributes.
- **Options of your own.** Add a section `[Toy]` to the defaults, as in [Add a parset option](/ddfacet/how-to/develop/add-a-parset-option), and read it from `GD`.

## If something goes wrong

- **`Unknown --Deconvolution-Mode setting 'Toy'`.** The patch of step 4 did not reach the running code, or the name differs. Check the line `Using python package located at:`.
- **`Automasking only supported under HMP and SSD`.** Add `--Mask-Auto=0`, or apply the first variation.
- **`Mode Toy not compatible with automasking`.** The change to `ClassImageNoiseMachine` of step 4 is missing.
- **The restored image is wrong only with a beam.** The model holds apparent flux. See step 1.

To undo the changes of this guide:

```sh
cd ~/ddf-dev/DDFacet
git checkout .
rm -rf DDFacet/Imager/TOY
```

## Related

- [Major and minor cycles](/ddfacet/explanation/major-and-minor-cycles)
- [Deconvolution algorithms](/ddfacet/explanation/deconvolution-algorithms)
- [Add a parset option](/ddfacet/how-to/develop/add-a-parset-option)
- [File formats](/ddfacet/reference/file-formats), for `DicoModel`
