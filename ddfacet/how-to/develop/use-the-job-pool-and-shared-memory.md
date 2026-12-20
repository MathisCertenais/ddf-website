---
title: "Use the job pool and shared memory"
---

*How-to guide · [Developer guides](/ddfacet/how-to/develop) · [All guides](/ddfacet/how-to) · [DDFacet](/ddfacet)*

This guide shows how to spread a computation of your own over DDFacet's worker processes, and how to pass large arrays to them without copying. You need it when a feature of yours loops over facets, chunks or islands and a run becomes slow. It has two parts: a small script that uses the pool alone, so that each call can be read in isolation, then a feature that computes statistics per facet, in jobs, during a real run. A *job* here is a work item of this pool, and has nothing to do with a batch scheduler's job; [The process pool and shared memory](/ddfacet/explanation/process-pool-and-shared-memory) explains the design.
## Before you start
| What | Required? | Who provides it |
|---|---|---|
| An editable install of a private source checkout, active (see [Install DDFacet](/ddfacet/how-to/install)) | Required | You |
| A Measurement Set `my.ms` and a parset `test.parset` for it, in `~/ddf-dev/work` | Required for step 3 | You |
| A clean state of the copy, which `git status` confirms | Required for step 3 | You |
| A Linux system with `/dev/shm` | Required | You, or your administrator |

An editable install is required so that `DDF.py` imports the code you edit: from your checkout, run `pip install -e .` as [Install DDFacet](/ddfacet/how-to/install) describes. The commands assume `~/ddf-dev/DDFacet` is that checkout; `~/ddf-dev/env` is its virtual environment, active in every block (`source ~/ddf-dev/env/bin/activate`); and `~/ddf-dev/work` holds `my.ms`, a Measurement Set that you can image, and `test.parset`, a parset for it that names `my.ms` in its `[Data]` section (`MS = my.ms`). No step needs administrator rights.
```sh
source ~/ddf-dev/env/bin/activate
```
## 1. Run a small pool on its own
Required. The script sums the rows of a table in eight jobs on four workers. Each job reads from one shared dictionary, writes to another, and returns a number.
```sh
mkdir -p ~/ddf-dev/pool && cd ~/ddf-dev/pool
cat > pool_demo.py <<'END'
"""Spreads a small computation over four workers, without the imager."""
import numpy as np
from DDFacet.Array import shared_dict
from DDFacet.Other import AsyncProcessPool, Multiprocessing


class Summer():
    def _sum_worker(self, index, inputs, outputs):
        """Runs in a worker: reads one row, writes one key, returns one number."""
        total = inputs["table"][index].sum()
        outputs[index] = np.array([total])
        return index


handler = Summer()
APP = AsyncProcessPool.init(ncpu=4)
APP.registerJobHandlers(handler)

inputs = shared_dict.create("inputs")
inputs["table"] = np.arange(32.).reshape((8, 4))
outputs = shared_dict.create("outputs")

APP.startWorkers()
for index in range(8):
    APP.runJob("sum:%d" % index, handler._sum_worker,
               args=(index, inputs.readonly(), outputs.writeonly()))
returned = APP.awaitJobResults("sum:*", progress="Sum")
outputs.reload()
print("returned:", sorted(returned))
print("stored:", [float(outputs[index][0]) for index in range(8)])

APP.terminate()
APP.shutdown()
Multiprocessing.cleanupShm()
END
python pool_demo.py 2>&1 | grep -E 'returned|stored|Sum:'
```
```text
 - 11:21:21 AsyncProcessPool          | Sum: 8 jobs complete, average single-core time 0.00s per job
returned: [0, 1, 2, 3, 4, 5, 6, 7]
stored: [6.0, 22.0, 38.0, 54.0, 70.0, 86.0, 102.0, 118.0]
```
The numbers show that the data travelled in both directions: through shared memory, and through the result queue. The order of the results is not the order of the jobs, since workers take jobs as they become free.
## 2. Learn the rules that it shows
Required reading. The script follows the order that every use of the pool must follow.

- **Register handlers, then start the workers.** A worker is forked from the parent by `startWorkers()`, and finds a handler by the identity of the object in a table that it inherited. So `APP.registerJobHandlers(obj)` has to come first; called later, it raises `Workers already started. This is a bug.`
- **A handler sees the object as it was at the fork.** In the worker, `self` is a copy from that moment: an attribute set in the parent afterwards is unknown to it, and an attribute set in the worker never returns. Workers can also be replaced between two major cycles. So a handler should use `self` as read-only, and receive everything else by its arguments.
- **Large data goes through a shared dictionary.** An argument of a job is pickled and sent through a queue, which is fine for numbers and short lists, and slow for arrays. A SharedDict passes a name instead. It must be passed with one of three methods, which state the intent:

| Call | The job can | Loaded at attach? |
|---|---|---|
| `dd.readonly()` | read | yes |
| `dd.writeonly()` | add keys | no |
| `dd.readwrite()` | read and write | yes |

Passing `dd` itself raises `TypeError: positional argument 2 is a SharedDict. This is a bug! Use readonly()/readwrite()/writeonly()`.

- **After writers finish, reload.** A dictionary in a process is only a view of the files in `/dev/shm`, and does not see keys added by others until `dd.reload()`.
- **Nothing locks a dictionary.** Three patterns are safe: many jobs read; one job creates a dictionary and fills it while the parent waits; many jobs each add a different key, as here. Two processes must never write the same key.
- **Job names are unique while they run.** Starting a job with the name of one that has an uncollected result raises an error. `awaitJobResults("sum:*")` takes a wildcard and returns a list of results, in the order in which they arrived. If any job failed, it raises `RuntimeError: some distributed jobs have failed`, and the traceback of the worker is earlier in the output.
- **Clean up.** The directory `/dev/shm/ddf.<pid>` survives a process that forgets it, so `DDF.py` and this script call `Multiprocessing.cleanupShm()`.
- To debug a handler, pass `serial=True` to `runJob()`, which runs that job in the parent. An exception then appears where a debugger can catch it.
## 3. Add a feature to a real run
Optional, and it shows where such code goes in the program. The class below reports the peak and the noise of the residual, per facet, after each major cycle, over one job per facet. For a job this small a loop would do: the point is the structure.
```sh
cd ~/ddf-dev/DDFacet/DDFacet/Imager
cat > ClassFacetStats.py <<'END'
"""Statistics of the residual image per facet, computed in worker processes."""
import numpy as np
from DDFacet.Array import shared_dict
from DDFacet.Other import logger

log = logger.getLogger("ClassFacetStats")


class ClassFacetStats():
    def __init__(self, APP):
        self.APP = APP
        self.APP.registerJobHandlers(self)

    def _stats_worker(self, iFacet, images, stats, centres):
        """Runs in a worker: reads the residual, writes one key of stats."""
        residual = images["MeanImage"][0, 0]
        nx, ny = residual.shape
        x, y = np.mgrid[0:nx, 0:ny]
        distances = np.array([(x - xc) ** 2 + (y - yc) ** 2 for xc, yc in centres])
        mine = np.argmin(distances, axis=0) == iFacet
        stats[iFacet] = np.array([residual[mine].max(), residual[mine].std(), mine.sum()])

    def run(self, DicoDirty, DicoImager, iMajor):
        """Runs in the main process: starts one job per facet, then reports."""
        stats = shared_dict.create("FacetStats")
        facets = sorted(DicoImager.keys())
        centres = [DicoImager[iFacet]["pixCentral"] for iFacet in facets]
        for iFacet in facets:
            self.APP.runJob("FacetStats:%d" % iFacet, self._stats_worker,
                            args=(iFacet, DicoDirty.readonly(), stats.writeonly(), centres))
        self.APP.awaitJobResults("FacetStats:*", progress="Facet statistics")
        stats.reload()
        for iFacet in facets:
            peak, rms, npix = stats[iFacet]
            print("  cycle %d, facet %d: peak %.4f Jy, rms %.2f mJy, %d pixels"
                  % (iMajor, iFacet, peak, rms * 1e3, npix), file=log)
        stats.delete()
END
```
The patch makes two changes to `ClassDeconvMachine.py`: in `Init()` it creates the object before the workers start, which registers its handler; in `main()` it calls the object after each new residual. The example passes field 0 (`self.DicoDirty[0]`, `self.FacetMachine.LFM[0].DicoImager`); in single-field mode that is the whole image.
```sh
cd ~/ddf-dev/DDFacet
patch -l -p1 <<'END'
--- a/DDFacet/Imager/ClassDeconvMachine.py
+++ b/DDFacet/Imager/ClassDeconvMachine.py
@@ -394,6 +394,8 @@
             self.VS.setFacetMachine(self._anyFM())
         else:
             self.VS.setFacetMachine(self._anyFM().LFM[0])
+        from DDFacet.Imager.ClassFacetStats import ClassFacetStats
+        self.FacetStats = ClassFacetStats(self.APP)
 
         self.DoSmoothBeam=(self.GD["Beam"]["Smooth"] and self.GD["Beam"]["Model"]) and self.FacetMachine is not None
         if self.DoSmoothBeam:
@@ -1707,6 +1709,7 @@
             self.FacetMachine.releaseModelImage()
             # create new residual image
             self.DicoDirty = self.FacetMachine.FacetsToIm(NormJones=True)
+            self.FacetStats.run(self.DicoDirty[0], self.FacetMachine.LFM[0].DicoImager, iMajor)
             # the facet grids are not used in the minor cycle; they are re-allocated by the next pass
             self.FacetMachine.releaseGrids()
 
END
```
Run it on your Measurement Set:
```sh
cd ~/ddf-dev/work
DDF.py test.parset --Output-Name=stats > stats.out 2>&1
grep 'ended successfully' stats.out | cut -c13-
grep -E 'ClassFacetStats|Facet statistics:' stats.out | cut -c13-100
```
The first `grep` prints the success line. The second prints one `Facet statistics: <N> jobs complete` line from `AsyncProcessPool`, then one `ClassFacetStats` line per facet per major cycle with its peak, RMS and pixel count. The values depend on your data. The job `FacetStats:*` passes the residual as `DicoDirty.readonly()`: it needs no copy, whatever the size of the image, because each worker maps the same pages of memory.
## 4. Check the feature against an independent measurement
Optional. The residual of the last cycle is written to a FITS file, so its noise can be measured by other means:
```sh
python3 - <<'END'
from astropy.io import fits
import numpy as np
data = np.squeeze(fits.getdata("stats.residual02.fits"))
print("peak %.4g Jy/beam, rms %.4g Jy/beam" % (data.max(), data.std()))
END
```
If your run has another number of major cycles, replace `02` in the file name with the number of the last cycle. Compare the printed peak and RMS with the per-facet values in the log: the scales must agree. The per-facet standard deviation can be higher, since it also counts what is left of the sources.
## Variations
- **Jobs with no result.** Pass `collect_result=False` and a `counter` from `APP.createJobCounter()`, and wait with `APP.awaitJobCounter()`. The averaging mappings do this: their results are all in shared memory. The cost is that nobody hears of a failure: the exception goes to the log, and the run goes on. In a test, a failed mapping job gave a dirty image of zeros and a run that ended with its success message. Use this form only for jobs whose absence you can detect.
- **I/O.** Pass `io=0` to `runJob()` for a job that reads or writes files: it runs in the I/O worker, one job at a time, and does not take a compute worker.
- **Two writers on one array.** Protect the array with a semaphore, or split it. `DDFacet/Gridder/Semaphores.cc` holds the set that the degridder uses.
- **A second pool.** `ClassJones.EstimateBeam()` creates a pool of its own with `AsyncProcessPool.init(Name="APP_Beam_MS0", ...)`, inside a worker, and shuts it down when the beam is ready.
## If something goes wrong
- **`Job '...': unregistered handler`.** The object was never registered; register it before `startWorkers()`.
- **`Workers already started`.** The object was created too late; in `ClassImagerDeconv`, create it before `APP.startWorkers()` in `Init()`.
- **`SharedDict entry ... exists, possibly added by another process`.** Two jobs wrote one key, or a key was left by a job that the dictionary had not reloaded.
- **`KeyError` on a key that a job wrote.** The dictionary was not reloaded after the jobs ended.
- **A bus error.** `/dev/shm` is full. See [Manage memory and shared memory](/ddfacet/how-to/memory-and-dev-shm).
- **Memory stays in use after a crash.** List `/dev/shm`, and see [The process pool and shared memory](/ddfacet/explanation/process-pool-and-shared-memory#how-a-run-cleans-up).

To undo the changes of this guide:
```sh
cd ~/ddf-dev/DDFacet
git checkout .
rm -f DDFacet/Imager/ClassFacetStats.py
```
## Related
- [The process pool and shared memory](/ddfacet/explanation/process-pool-and-shared-memory)
- [Computing for astronomers](/foundations/computing-for-astronomers)
- `DDFacet/Other/README-APP.md` in the source tree, a longer note on the pool
