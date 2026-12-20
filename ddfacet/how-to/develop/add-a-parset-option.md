---
title: "Add a parset option"
---

*How-to guide · [Developer guides](/ddfacet/how-to/develop) · [All guides](/ddfacet/how-to) · [DDFacet](/ddfacet)*

This guide adds an option to `DDF.py`, from the file that declares it to the line of code that reads it. The worked example adds `--Deconv-LogStep`, which sets how often the minor cycle prints a line; it changes two files, and its effect shows in the log. A DDFacet option needs no argument parser of its own: one line in one file creates it for the parset, the command line and the help. The real decision is the cache, which step 5 covers.
## Before you start
| What | Required? | Who provides it |
|---|---|---|
| An editable install of a private source checkout, active (see [Install DDFacet](/ddfacet/how-to/install)) | Required | You |
| A Measurement Set `my.ms` and a parset `test.parset` for it, in `~/ddf-dev/work` | Required | You |
| A clean state of the copy, which `git status` confirms | Required: this guide changes two files | You |

An editable install is required so that `DDF.py` imports the code you edit: from your checkout, run `pip install -e .` as [Install DDFacet](/ddfacet/how-to/install) describes. The commands assume `~/ddf-dev/DDFacet` is that checkout; `~/ddf-dev/env` is its virtual environment, active in every block (`source ~/ddf-dev/env/bin/activate`); and `~/ddf-dev/work` holds `my.ms`, a Measurement Set that you can image, and `test.parset`, a parset for it that names `my.ms` in its `[Data]` section (`MS = my.ms`). No step needs administrator rights.
```sh
source ~/ddf-dev/env/bin/activate
```
## 1. Make a run to compare with
Required. This gives a log with the default behaviour, and a cache that step 5 tests.
```sh
cd ~/ddf-dev/work
DDF.py test.parset --Cache-Dir=opt.cache --Output-Name=opt0 > opt0.out 2>&1
grep 'ended successfully' opt0.out | cut -c13-
grep -c 'iter=' opt0.out
```
The first `grep` prints `DDFacet ended successfully after ...`. The second prints the number of lines that the minor cycle printed; keep that count for step 4.
## 2. Declare the option
Required. All options live in `DDFacet/Parset/DefaultParset.cfg`, in sections. A section `[Deconv]` with an entry `LogStep` gives the option `--Deconv-LogStep`, and the code reads it as `GD["Deconv"]["LogStep"]`. An entry has this form:
```ini
Name = default-value   # Help text. #attribute:value #attribute:value
```
Everything after the first `#` is the help, and tokens of the form `#attribute:value` are taken out of it. The notes at the end of the file describe them; these are the ones in use.

| Attribute | Effect |
|---|---|
| `#type:int`, `float`, `bool`, `str` | forces the type. Without it, the value is read as a Python expression, or kept as a string if that fails |
| `#metavar:WORD` | the word that the help shows for the value |
| `#options:A\|B\|C` | lists the allowed values |
| `#cmdline_only:1` | the option cannot be set in a parset |
| `#no_cmdline:1` | the option cannot be set on the command line |

Two warnings apply. The notes at the end of the file spell `#cmdline-only:1`, and that spelling does nothing: the parser accepts only letters, digits and underscores in a name, so write `#cmdline_only:1`. And `#options` is checked for the default value when the file is read, not for a value passed on the command line, so the code must reject a bad value by itself.

A continuation line of the help must be indented. The type matters too: without `#type:str`, a value such as `all` would be read as the Python built-in of that name. Add the line, and the use of it in the next step, with this patch:
```sh
cd ~/ddf-dev/DDFacet
patch -l -p1 <<'END'
--- a/DDFacet/Parset/DefaultParset.cfg
+++ b/DDFacet/Parset/DefaultParset.cfg
@@ -337,6 +337,7 @@
 PeakFactor          = 0.15   # Set minor cycle stopping threshold to X*{peak residual at start of major cycle}  (HMP, Hogbom, SSD). #metavar:X #type:float
 PrevPeakFactor      = 0      # Set minor cycle stopping threshold to X*{peak residual at end of previous major cycle} (HMP). #metavar:X #type:float
 NumRMSSamples       = 10000  # How many samples to draw for RMS computation. Use 0 to use all pixels (most precise). #metavar:N #type:int
+LogStep             	= 0      # Log one line every N minor iterations (HMP). 0 selects the automatic steps. #metavar:N #type:int
 ApproximatePSF      = 0      # when --Comp-Sparsification is on, use approximate (i.e. central facet) PSF for cleaning while
     			  	         # operating above the given sparsification factor (SF). This speeds up HMP reinitialization in major cycles. A value
     				         # of 1-10 is sensible. Set to 0 to always use precise per-facet PSF. #metavar:SF
--- a/DDFacet/Imager/MSMF/ClassImageDeconvMachineMSMF.py
+++ b/DDFacet/Imager/MSMF/ClassImageDeconvMachineMSMF.py
@@ -923,6 +923,7 @@
                                         10 if i<200 else ( 
                                             100 if i < 2000 
                                                 else 1000 ))
+                rounded_iter_step = self.GD["Deconv"]["LogStep"] or rounded_iter_step
                 # min(int(10**math.floor(math.log10(i))), 10000)
                 if i >= 10 and i % rounded_iter_step == 0:
                     # if self.GD["Debug"]["PrintMinorCycleRMS"]:
END
```
The patch adds one line to each of two files. The second hunk belongs to step 4. If your tree has moved, `patch -l` applies it at an offset.
## 3. Check that the option exists
Required, and it takes a second. The command line is built from the file each time `DDF.py` starts, so no compilation is involved.
```sh
DDF.py --help 2>/dev/null | grep -A1 'Deconv-LogStep'
```
```text
    --Deconv-LogStep=N  Log one line every N minor iterations (HMP). 0 selects
                        the automatic steps. (default: 0)
```
Three behaviours of the option machinery hide mistakes:

- **On the command line**, an unknown option stops `DDF.py` at once, with `DDF.py: error: no such option: --Deconv-Nothing`.
- **In a parset**, an unknown option is ignored without a message: `Parset.update_values()` only copies keys that the defaults hold. A test with `MaxMajorIterr = 1` left `MaxMajorIter` at its default of 20.
- **The file `<name>.parset`** that a run writes holds all options with their final values; it is the way to check what a run really used.
## 4. Read the option in the code, and see the effect
Required. The patch of step 2 added this line to the minor cycle of HMP, in `DDFacet/Imager/MSMF/ClassImageDeconvMachineMSMF.py`:
```python
rounded_iter_step = self.GD["Deconv"]["LogStep"] or rounded_iter_step
```
Every class that receives `GD` can read any option this way. Machines of a [deconvolution algorithm](/ddfacet/how-to/develop/add-a-deconvolution-algorithm) also receive each option of the section `Deconv` as a keyword argument of their constructor, since `ClassImagerDeconv.Init()` passes that dictionary. This is why those constructors end with `**kw`.

Run it with a value, and with the same cache as before:
```sh
cd ~/ddf-dev/work
DDF.py test.parset --Cache-Dir=opt.cache --Deconv-LogStep=500 --Output-Name=opt1 > opt1.out 2>&1
grep 'ended successfully' opt1.out | cut -c13-
grep -c 'iter=' opt1.out
grep LogStep opt1.parset
```
The count of `iter=` lines is lower than in step 1, `opt1.parset` contains `LogStep = 500`, and the run ends with the success line. Confirm that the image is unchanged by comparing the peak and background noise of the two restored images:
```sh
python3 - <<'END'
from astropy.io import fits
import numpy as np
for name in ("opt0.app.restored.fits", "opt1.app.restored.fits"):
    data = np.squeeze(fits.getdata(name))
    print(name, "peak %.4g Jy/beam, rms %.4g Jy/beam" % (data.max(), data.std()))
END
```
Both files must print the same peak and rms: changing `LogStep` must not change the image.
## 5. Decide what happens to the cache
Required for each option that you add, and the step people forget. DDFacet caches expensive results and decides whether an item is still valid by comparing stored options with those of the run. The keys are whole sections of the options, as these examples from the code show.

| Cached item | Sections in its key |
|---|---|
| dirty image and PSF | `Data`, `Beam`, `Selection`, `Freq`, `Image`, `Comp`, `CF`, `RIME`, `Facets`, `Weight`, `DDESolutions`, and `--Predict-InitDicoModel` |
| imaging weights | `Data`, `Selection`, `Freq`, `Image`, `Weight`, `DDESolutions` |
| kernels | `CF`, `Image`, `Facets`, `RIME`, and the option `DDSols` |
| averaging mappings | `Data`, `Comp`, `Freq`, `Selection` (without `--Data-ColName`), and the FoV derived from image and facet shape |

The section `Deconv` is in none of these, so the run of step 4 reused the first run's cache. Its log says so:
```sh
grep 'Loading cached' opt1.out | cut -c13-90
```
The output contains `Loading cached dirty image` and `Loading cached PSF`. This is right here, since `LogStep` cannot change an image. Two other cases need thought.

**An option that changes a result, in a section outside the keys.** The cache is reused and the result is stale. For an option in `Deconv` this is fine, because deconvolution happens after the cache. For an option that changes how a dirty image is made, the option has to go in a section of the key of that item, or the key has to be extended where `checkCache()` is called.

**An option added to a section inside the keys.** Merely adding it changes the stored dictionary, so the existing caches of every user become invalid once, even at the default value; this costs one rebuild and does no harm. See it by adding a line to the section `Image`:
```sh
cd ~/ddf-dev/DDFacet
sed -i '/^\[Image\]/a MyOption = 0  # An option that does nothing. #type:int' DDFacet/Parset/DefaultParset.cfg
cd ~/ddf-dev/work
DDF.py test.parset --Cache-Dir=opt.cache --Output-Name=opt2 > opt2.out 2>&1
grep -A2 'Dirty.hash does not match' opt2.out | cut -c13-100
sed -i '/^MyOption = 0/d' ~/ddf-dev/DDFacet/DDFacet/Parset/DefaultParset.cfg
```
The log names the `Dirty.hash` of `my.ms` in `opt.cache`, then prints `differences in parameters (Param: this vs cached):` and `- Image.MyOption: 0 vs missing`: the option is present on one side and missing on the other.
## Variations
- **An option that takes a list.** Write `[1, 2, 3]` as the default. Without `#type`, the value is parsed into a Python list.
- **An option that replaces another one.** Older parsets go through `_migrate_ancient_0_1()` and `_migrate_0_1_0_2()` in `DDFacet/Parset/ReadCFG.py`. If you rename an option, add a step there, and raise `ParsetVersion` in the section `Misc`.
- **The schema for Stimela.** `DDFacet/Parset/ddfacet_stimela_inputs_schema.yaml` and `DDFacet/Parset/ddfacet_stimela_inputs_tweaks.yaml` describe the options to the Stimela workflow system. `DDFacet/Parset/generate_stimela_schema.py` regenerates them after a change of the defaults; it needs the package `scabha`, which this guide did not install or run.
## If something goes wrong
- **`DDF.py` stops with `no such option`.** The running code is not your copy. Check the line `Using python package located at:` at the start of the output; it must name your editable checkout (see [Install DDFacet](/ddfacet/how-to/install)).
- **`KeyError` in the code.** The name in `GD[...][...]` differs from the file, and case counts.
- **The option has no effect, with no message.** It is misspelt in a parset; look for its name in `<name>.parset`.

To undo the changes of this guide:
```sh
cd ~/ddf-dev/DDFacet
git checkout .
```
## Related
- [The options of `DDF.py`](/ddfacet/reference/ddf-options)
- [Parset syntax](/ddfacet/reference/parset-syntax)
- [The cache](/ddfacet/reference/cache)
- [Add a deconvolution algorithm](/ddfacet/how-to/develop/add-a-deconvolution-algorithm)
