---
title: "Add a data backend"
---

*How-to guide · [Developer guides](/ddfacet/how-to/develop) · [All guides](/ddfacet/how-to) · [DDFacet](/ddfacet)*

This guide teaches DDFacet to read visibilities from something other than a Measurement Set. Use it when your data lives in another format, or to feed the imager from an experiment of your own. A *backend* here is a class that hides the storage format from the rest of the program.

The worked example, `ClassNpyMS`, reads an observation stored as a directory of NumPy files. It is deliberately naive, which makes the contract visible: the same observation goes through the backend and through the normal path, and the two images are compared.

Three examples exist in the tree. `ClassMS` in `DDFacet/Data/ClassMS.py` is the default, on top of python-casacore. `ClassDaskMS` in `DDFacet/Data/ClassDaskMS.py` is a subclass, selected by `--Data-Dask=1`, which reads through the dask-ms library and reaches Zarr stores and katdal archives. `ClassZarrColMachine` in `DDFacet/Data/ClassZarrCol.py` stores one column-shaped array next to a Measurement Set; `ClassMS` uses it for a weight column whose name ends in `.zarr`.

## Before you start

You need an editable install of DDFacet built from a private source checkout you can write to, with its environment active ([Install DDFacet](/ddfacet/how-to/install)); a Measurement Set and a parset you can image; a clean source tree (`git status` reports no changes); and 200 MB of free disk space, since the export duplicates the data.

The commands use a checkout at `~/ddf-dev/DDFacet`, an environment at `~/ddf-dev/env`, a working directory `~/ddf-dev/work`, a parset `test.parset` naming your Measurement Set `my.ms` and the data column `DATA`. Replace these names with your own. No step needs administrator rights. In every block the environment is active:

```sh
source ~/ddf-dev/env/bin/activate
```

## 1. Learn the contract

Required reading. A backend is a subclass of `ClassMS` and replaces the methods that touch storage. `ClassVisServer` holds a list of such objects, one per data set, and never looks inside them.

| Method | Called by | What it must do |
|---|---|---|
| `ReadMSInfo()` | the constructor of `ClassMS` | read the metadata, fill the attributes below, and split the data into chunks |
| `ReadData(DATA, ichunk, ...)` | the I/O job of a chunk, through `GiveChunk()` | fill the shared dictionary `DATA` |
| `readWeights(ichunk, weightcols, uvw_only)` | the weights job | give the coordinates, flags and data weights of a chunk |
| `readUVWs(ichunk)` | the weights job | give the coordinates of a chunk |
| `get_obs_details()` | the visibility server | give a dictionary of keywords for the FITS headers |
| `PutVisColumn(...)` | a run that writes visibilities | store a column, if your backend supports writing |

`ReadMSInfo()` has the largest list of duties. These attributes are read by other classes. Note that `dFreq` is one number, while `ChanWidth` is an array with one value per channel.

| Group | Attributes |
|---|---|
| telescope | `StationNames`, `StationPos`, `na`, `nbl` |
| correlations | `CorrelationIds`, `CorrelationNames`, `Ncorr` |
| frequency | `ChanFreq`, `ChanWidth`, `dFreq`, `Nchan`, `NSPWChan`, `NSPW`, `_spwid`, `wavelength_chan`, `_reverse_channel_order` |
| pointing | `radec`, `rac`, `decc`, `rarad`, `decrad`, `PointingRadec`, `OriginalRadec`, `lm_PhaseCenter` |
| time | `F_nrows`, `F_T0`, `F_T1`, `F_tstart`, `dt`, `DTs`, `DTh` |
| chunks | `Nchunk`, `_chunk_r0r1`, `_chunk_caches`, `empty` |

`ReadData()` fills `DATA` with these entries.

| Entry | Content |
|---|---|
| `data` | complex64, of shape (rows, channels, correlations), in shared memory |
| `flags` | boolean, of the same shape |
| `uvw` | float64, of shape (rows, 3), in metres |
| `A0`, `A1` | the two stations of each row, as int32 |
| `times`, `uniq_times`, `nrows`, `dt`, `dnu` | the times and their steps |
| `datashape`, `datatype`, `sort_index`, `lm_PhaseCenter` | bookkeeping |

The gridder checks the types of `data`, `flags` and `uvw`, and stops with a clear message if they differ.

Rows do not have to be in any given order, and each baseline has to appear with its rows in order of time, since the [averaging blocks](/ddfacet/explanation/smearing#how-a-block-is-formed) are built by walking along them. Chunks must also be in order of time. The existing backends sort by `--Data-Sort`, if asked.

## 2. Export the observation

Required. The script writes each column as one array, plus a small JSON file, reading the Measurement Set once. It writes `A0.npy`, `A1.npy`, `DATA.npy`, `FLAG.npy`, `TIME.npy`, `UVW.npy`, `WEIGHT.npy` and `meta.json`. It averages `WEIGHT` over correlations and repeats it for every channel, so the runs below pass `--Weight-ColName=WEIGHT` to both routes.

```sh
cd ~/ddf-dev/work
cat > ms2npy.py <<'END'
"""Exports a Measurement Set to the directory format of ClassNpyMS."""
import json
import os
import sys

import numpy as np
from casacore.tables import table

msname, outname, columns = sys.argv[1], sys.argv[2], sys.argv[3:]
os.makedirs(outname, exist_ok=True)
ms = table(msname, ack=False)
for name, column in [("A0", "ANTENNA1"), ("A1", "ANTENNA2"), ("UVW", "UVW"), ("TIME", "TIME"),
                     ("FLAG", "FLAG")] + [(c, c) for c in columns]:
    np.save(os.path.join(outname, name + ".npy"), ms.getcol(column))
# one weight per row and per channel, the mean over the correlations
nchan = ms.getcell("DATA", 0).shape[0]
weight = ms.getcol("WEIGHT").mean(axis=1)
np.save(os.path.join(outname, "WEIGHT.npy"),
        np.repeat(weight[:, np.newaxis], nchan, axis=1).astype(np.float32))

antenna = table(msname + "/ANTENNA", ack=False)
spw = table(msname + "/SPECTRAL_WINDOW", ack=False)
pol = table(msname + "/POLARIZATION", ack=False)
field = table(msname + "/FIELD", ack=False)
meta = dict(StationNames=list(antenna.getcol("NAME")),
            StationPos=antenna.getcol("POSITION").tolist(),
            CorrelationIds=pol.getcol("CORR_TYPE")[0].tolist(),
            ChanFreq=spw.getcol("CHAN_FREQ")[0].tolist(),
            ChanWidth=spw.getcol("CHAN_WIDTH")[0].tolist(),
            radec=field.getcol("PHASE_DIR")[0, 0].tolist(),
            dt=float(ms.getcell("INTERVAL", 0)))
with open(os.path.join(outname, "meta.json"), "w") as stream:
    json.dump(meta, stream)
END
python ms2npy.py my.ms my.npyms DATA
ls my.npyms
```

## 3. Write the backend

Required. The class reads each array through a memory map, so a chunk costs only its own memory. `UpdateFlags()` is inherited: it applies the data selection, so a backend gets `--Selection-UVRangeKm` and the others at no cost.

This toy holds one chunk and ignores `--Data-ChunkHours`. To add chunks, compute the row limits in `ReadMSInfo()` and create one `CacheManager` per chunk, as `ClassMS` does.

```sh
cd ~/ddf-dev/DDFacet/DDFacet/Data
cat > ClassNpyMS.py <<'END'
"""A toy data backend: an observation stored as a directory of NumPy files."""
import json
import os
from typing import List

import numpy as np
from DDFacet.Data.ClassMS import ClassMS
from DDFacet.Other.CacheManager import CacheManager


class ClassNpyMS(ClassMS):
    def _load(self, name, ichunk):
        """Gives one chunk of a stored array, read from disk on demand."""
        row0, row1 = self._chunk_r0r1[ichunk]
        return np.load(os.path.join(self.MSName, name + ".npy"), mmap_mode="r")[row0:row1]

    def ReadMSInfo(self, first_ms=None, DoPrint=True):
        """Fills in the attributes that the rest of DDFacet reads."""
        with open(os.path.join(self.MSName, "meta.json")) as stream:
            meta = json.load(stream)
        self.empty = False
        # the telescope
        self.StationNames = meta["StationNames"]
        self.StationPos = np.array(meta["StationPos"])
        self.na = len(self.StationNames)
        self.nbl = self.na * (self.na - 1) // 2 + self.na
        # the correlations
        self.CorrelationIds = np.array(meta["CorrelationIds"], np.int32)
        self.CorrelationNames = [self.MS_STOKES_ENUMS[c] for c in self.CorrelationIds]
        self.Ncorr = len(self.CorrelationIds)
        # the frequencies
        self.ChanFreq = np.array(meta["ChanFreq"], np.float64)
        self.ChanFreqOrig = self.ChanFreq.copy()
        self.ChanWidth = np.array(meta["ChanWidth"], np.float64)
        self.dFreq = float(self.ChanWidth[0])  # a single number
        self.Nchan = self.NSPWChan = self.ChanFreq.size
        self.NSPW = 1
        self._spwid = 0
        self.wavelength_chan = 299792458. / self.ChanFreq
        self.Freq_Mean = self.reffreq = np.mean(self.ChanFreq)
        self._reverse_channel_order = False
        # the pointing
        self.radec = self.PointingRadec = self.OriginalRadec = tuple(meta["radec"])
        self.rarad, self.decrad = self.rac, self.decc = self.radec
        self.lm_PhaseCenter = (0., 0.)
        # the times, and one chunk holding all rows
        times = np.load(os.path.join(self.MSName, "TIME.npy"), mmap_mode="r")
        self.F_nrows = times.size
        self.F_T0, self.F_T1 = float(times[0]), float(times[-1])
        self.F_tstart = self.F_T0
        self.dt = meta["dt"]
        self.DTs = self.F_T1 - self.F_T0
        self.DTh = self.DTs / 3600.
        self.Nchunk = 1
        self._chunk_r0r1 = [[0, self.F_nrows]]
        self._chunk_caches[0] = CacheManager(os.path.join(self.maincache.dirname, "ch0"),
                                             reset=False)

    def get_obs_details(self):
        return {}

    def LoadLOFAR_ANTENNA_FIELD(self):
        self.LOFAR_ANTENNA_FIELD = None

    def ReadData(self, DATA, ichunk, ReadWeight=False, use_cache=False, read_data=True,
                 sort_by_baseline=True):
        """Fills the shared dictionary of a chunk."""
        row0, row1 = self._chunk_r0r1[ichunk]
        self.ROW0, self.ROW1, self.nRowRead = row0, row1, row1 - row0
        shape = (self.nRowRead, self.Nchan, self.Ncorr)
        DATA["datashape"] = shape
        DATA["datatype"] = np.complex64
        A0 = np.array(self._load("A0", ichunk), np.int32)
        A1 = np.array(self._load("A1", ichunk), np.int32)
        times = np.array(self._load("TIME", ichunk), np.float64)
        DATA["uvw"] = uvw = np.array(self._load("UVW", ichunk), np.float64)
        flags = DATA.addSharedArray("flags", shape, bool)
        flags[...] = self._load("FLAG", ichunk)
        visdata = None
        if read_data:
            visdata = DATA.addSharedArray("data", shape, np.complex64)
            visdata[...] = self._load(self.ColName, ichunk)
        self.UpdateFlags(flags, uvw, visdata, A0, A1, times)
        DATA["lm_PhaseCenter"] = self.lm_PhaseCenter
        DATA["sort_index"] = None
        DATA["times"] = times
        DATA["uniq_times"] = np.unique(times)
        DATA["nrows"] = times.size
        DATA["A0"] = A0
        DATA["A1"] = A1
        DATA["dt"] = self.dt
        DATA["dnu"] = self.ChanWidth

    def readUVWs(self, ichunk):
        return np.array(self._load("UVW", ichunk), np.float64)

    def readWeights(self, ichunk, weightcols: List[str], uvw_only=False):
        """Gives uvw, flags per channel, flags per row, weights and their signs."""
        uvw = self.readUVWs(ichunk)
        flags = np.array(self._load("FLAG", ichunk)).max(axis=2)
        rowflags = flags.min(axis=1)
        if rowflags.all():
            return None, None, None, None, None
        if uvw_only:
            return uvw, flags, rowflags, None, None
        weights = np.array(self._load("WEIGHT", ichunk), np.float32)
        return uvw, flags, rowflags, weights, np.ones(flags.shape, np.int8)
END
```

## 4. Select it

Required. `ClassVisServer.Init()` picks the class of each data set. The existing rule is one line, on the option `--Data-Dask`. This patch adds a rule on the extension of the name, so that `--Data-MS` can name a `.npyms` directory.

```sh
cd ~/ddf-dev/DDFacet
patch -l -p1 <<'END'
--- a/DDFacet/Data/ClassVisServer.py
+++ b/DDFacet/Data/ClassVisServer.py
@@ -245,7 +245,10 @@
             else:
                 msname, ddid, field, column = msspec, self.DicoSelectOptions["DDID"], self.DicoSelectOptions["Field"], self.ColName
                 
-            MS = CMS(
+            ThisCMS = CMS
+            if msname.endswith(".npyms"):
+                from DDFacet.Data.ClassNpyMS import ClassNpyMS as ThisCMS
+            MS = ThisCMS(
                 msname,
                 Col=column or self.ColName,
                 SubCol=self.SubColName,
END
```

## 5. Run it, and compare with a Measurement Set

Required. The two runs differ only in `--Data-MS`; each has its own cache directory, because a cache is tied to the name of the data. The dirty images should differ by rounding in single precision, below a millionth of the peak, and the largest difference changes from one run to the next. The log line comes from the visibility server, which does not know that the source has changed.

```sh
cd ~/ddf-dev/work
DDF.py test.parset --Data-ColName=DATA --Weight-ColName=WEIGHT --Output-Mode=Dirty --Cache-Dir=ms.cache --Output-Name=viams > viams.out 2>&1
grep 'ended successfully' viams.out | cut -c13-
DDF.py test.parset --Data-ColName=DATA --Weight-ColName=WEIGHT --Output-Mode=Dirty --Cache-Dir=npy.cache \
    --Data-MS=my.npyms --Output-Name=vianpy > vianpy.out 2>&1
grep 'ended successfully' vianpy.out | cut -c13-
grep 'loading ms' vianpy.out | cut -c13-90
cat > compare.py <<'END'
import sys
import numpy as np
from astropy.io import fits
a = fits.getdata(sys.argv[1])
b = fits.getdata(sys.argv[2])
print("peak %.4f Jy, largest difference %.3g Jy" % (a.max(), np.abs(a - b).max()))
END
python compare.py viams.dirty.fits vianpy.dirty.fits
```

Then run a full deconvolution, which exercises the path where a chunk is read and restored between major cycles. Run it on the backend and on the Measurement Set, and compare the restored images with the same script:

```sh
DDF.py test.parset --Data-ColName=DATA --Weight-ColName=WEIGHT --Cache-Dir=npy.cache --Data-MS=my.npyms --Output-Name=vianpy2 > vianpy2.out 2>&1
DDF.py test.parset --Data-ColName=DATA --Weight-ColName=WEIGHT --Cache-Dir=ms.cache --Output-Name=viams2 > viams2.out 2>&1
grep 'ended successfully' vianpy2.out viams2.out | cut -c13-
python compare.py viams2.app.restored.fits vianpy2.app.restored.fits
```

## Variations

- **Reading through dask.** `ClassDaskMS` shows a backend for lazy, chunked stores. It needs the optional package set `alternate-data-backends` of `pyproject.toml`, and without it the log says `Dask-MS alternative backend not available`.
- **Writing.** A run that writes a prediction column (`--Predict-ColName`) or a weight column (`--Weight-OutColName`) calls `PutVisColumn()`. The toy inherits the method of `ClassMS`, which needs a real table, so it would fail. Override it to support writing.
- **Beams and calibration solutions.** `ClassJones` and the beam classes read some attributes, and `ClassFITSBeam` opens the tables of a Measurement Set directly. A backend without tables supports only what those classes need of it.
- **Only one array elsewhere.** If most of an observation fits a Measurement Set and one column does not, use `ClassZarrColMachine`, which keeps the column next to the Measurement Set with an interface like casacore's.

## If something goes wrong

- **`AttributeError` from another class.** An attribute of the table in step 1 is missing. The traceback names it.
- **A dirty image of zeros, and a run that reports success.** A job that computes the averaging mappings failed. Such a job reports its error only in the log, so look for `exception raised processing job` in it. With `dFreq` given as an array, every one of those jobs fails. Fix the cause, then delete the cache directory: the empty mappings are saved there, and a later run reuses them.
- **`NameError: vis.dtype` or a similar check.** An array has the wrong type. See the table of `ReadData()`.
- **A shifted or empty image.** The order of correlations or the direction of the frequency axis differs from the metadata.

To undo the changes of this guide:

```sh
cd ~/ddf-dev/DDFacet
git checkout .
rm -f DDFacet/Data/ClassNpyMS.py
```

## Related

- [Measurement Sets](/foundations/measurement-sets)
- [The process pool and shared memory](/ddfacet/explanation/process-pool-and-shared-memory)
- [Find your way around the source](/ddfacet/how-to/develop/source-tour)
