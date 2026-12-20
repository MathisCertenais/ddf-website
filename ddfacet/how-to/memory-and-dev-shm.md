---
title: "Manage memory and shared memory"
---

*How-to guide · [All guides](/ddfacet/how-to) · [DDFacet](/ddfacet)*

DDFacet's largest arrays do not live in the private memory of a process. They live in *shared memory*, a region of memory that several processes can read at once. On Linux it appears as a file system at `/dev/shm`, and a process that fills it dies with the signal SIGBUS. This guide shows how to check how much you have, how to estimate what a run needs, how to make more room, and how to clean up after a crash. Read it before your first large image, and when a run dies. [Computing for astronomers](/foundations/computing-for-astronomers) explains shared memory, and [The process pool and shared memory](/ddfacet/explanation/process-pool-and-shared-memory) explains how DDFacet uses it.

## Before you start

| What | Required? | Who provides it |
|---|---|---|
| DDFacet, installed by [Install DDFacet](/ddfacet/how-to/install) | Required | You, or whoever manages your computer |
| A Linux computer | Required: `DDF.py` needs `/dev/shm`, which macOS lacks | You |
| Administrator rights | Optional, only to enlarge `/dev/shm` on a host. Inside a container you set the size when you start it | An administrator |

## Check what you have
Required. Two numbers matter: the memory of the computer, and the size of `/dev/shm`. Both count against any limit set by a container or a batch system.

```sh
free -h
df -h /dev/shm
```
DDFacet makes the same check at the start of each run, and it warns if `/dev/shm` is below 60 % of the memory.

```text
WARNING: max shared memory size is only 13% of total RAM size.
```
Other limits are not visible in that way. A per-user quota on `/dev/shm`, as some shared machines have, escapes the check, and a run then dies at the quota.

## Estimate what a run needs
Required before a large run. Memory follows the number of pixels. The table measures the peak of the whole run and of `/dev/shm` for a small simulated 6-degree observation, imaged at several sizes over the same six degrees: 187,200 rows, 8 channels, 9 facets, four processes, one image band. The deconvolution is HMP with an automatic mask and up to three major cycles.

| Image | Million pixels | Dirty: memory | Dirty: `/dev/shm` | Clean: memory | Clean: `/dev/shm` |
|---|---|---|---|---|---|
| 729 × 729 | 0.5 | 638 MiB | 247 MiB | 826 MiB | 309 MiB |
| 1,485 × 1,485 | 2.2 | 781 MiB | 320 MiB | 1,327 MiB | 491 MiB |
| 2,835 × 2,835 | 8.0 | 1,734 MiB | 799 MiB | 3,310 MiB | 1,417 MiB |
| 4,375 × 4,375 | 19.1 | 2,879 MiB | 1,793 MiB | 7,208 MiB | 2,928 MiB |
These points fit two simple rules, for this data and these settings.

- A dirty image needs about 0.5 GiB, plus 0.13 GiB per million pixels.
- A deconvolution needs about 0.6 GiB, plus 0.34 GiB per million pixels, of which about 0.15 GiB per million pixels is in `/dev/shm`.

Use them as a first estimate, and allow a quarter more. Beyond the table they are an extrapolation: the rule gives about 140 GiB for a deconvolution of 20,000 pixels.

Three other things add to this.

- **Data.** The visibilities of a chunk sit in shared memory. The real LOFAR example of [Image a LOFAR field](/ddfacet/how-to/image-a-lofar-field), with 1,012,944 rows of 20 channels and an image of only 1.5 million pixels, needed 2.4 GiB for a dirty image, of which 1.4 GiB in `/dev/shm`.
- **Facets.** Each facet has its own grids, each padded by `--Facets-Padding`. On an image of 8 million pixels, a dirty image used this `/dev/shm`:

  | `--Facets-NFacets` | Memory | `/dev/shm` | Time |
  |---|---|---|---|
  | 1 | 2,514 MiB | 832 MiB | 23 s |
  | 3 | 1,547 MiB | 799 MiB | 11 s |
  | 7 | 1,634 MiB | 1,161 MiB | 15 s |
  | 11 | 2,446 MiB | 2,039 MiB | 27 s |
- **Image bands, and algorithm.** On the same image of 729 pixels, the three-band runs used 1.0 GiB with HMP, 1.9 GiB with HMP with scales, and 1.7 to 2.0 GiB with the `SSD` family.

## Reduce what a run needs
Choose among these, from the cheapest in quality.

| Setting | Effect |
|---|---|
| fewer pixels: `--Image-NPix`, or larger `--Image-Cell` | the strongest lever, since memory follows the number of pixels |
| fewer image bands: `--Freq-NBand` | each band holds its own images |
| `--Misc-ConserveMemory=1` | releases some arrays between major cycles, at some cost in time. ddf-pipeline uses it |
| `--Data-ChunkHours` | loads the data in pieces of that many hours. It reduces the memory for visibilities |
| `--Selection-*`, a shorter span or fewer channels | less data |
On the real LOFAR example, `--Data-ChunkHours=0.5` brought the memory of a dirty image from 2.4 GiB to 1.3 GiB, and `/dev/shm` from 1.4 GiB to 0.8 GiB. The peak of the image did not change, and the noise of the corrected image changed by less than 1 %. `--Misc-ConserveMemory=1` changed little on a small image: 1,298 MiB against 1,327 MiB at 1,485 pixels.

## Make more room
Optional, when the estimate exceeds `/dev/shm`.

**On a host, with administrator rights.** This takes effect at once, and it lasts until the next start of the computer. The value 90 % is what DDFacet recommends.

```text
sudo mount -o remount,size=90% /dev/shm
```
To keep it, add a line to `/etc/fstab`.

```text
tmpfs /dev/shm tmpfs defaults,size=90% 0 0
```
The file `README.rst` of the source tree and a message of `DDF.py` give another recipe, through `/etc/default/tmpfs` and `SHM_SIZE`. That applies to older systems. On a system that uses systemd, use the lines above.

**In a Docker container, with no rights on the host.** Set the size when you start the container, and set its memory limit above it, since shared memory counts against that limit.

```text
docker run --shm-size=20g --memory=30g ...
```
**Under a batch system.** Ask for enough memory for the job, including `/dev/shm`. The size of `/dev/shm` itself belongs to your administrator. The limit of a job usually counts what the job puts there.

**Without any rights.** Reduce what the run needs, as above.

## Follow a run
Optional. `--Log-Memory=1` adds the memory in use to each line of the log. To watch a run from outside, use the system's tools.

```text
watch -n 5 df -h /dev/shm
```
`MemMonitor.py --Mode=Dump` writes a record of memory use that ddf-pipeline uses for its monitoring. [Helper commands](/ddfacet/reference/helper-commands) describes it.

## Clean up after a crash
Required after a run that was killed. DDFacet removes its shared memory at the end of a normal run, and also after an error it catches. A process killed by a signal has no chance to do that, so its arrays stay.

```sh
ls /dev/shm | head
```
`CleanSHM.py` removes the shared memory and the semaphores that DDFacet leaves, for your user. It removes everything of yours on that computer, so run it only when no other run of yours is active.

```text
CleanSHM.py
```
After a killed run, `/dev/shm` held 307 MB in 3,376 entries. `CleanSHM.py` brought it down to two small files, which it leaves: one of the OpenMP library and one of the communication library.

## If something goes wrong
- **`worker 'comp02' killed by signal SIGBUS`**: `/dev/shm` is full.
- **`worker 'comp00' killed by signal SIGKILL`**: memory is full.
- **The log stops at `Deconvolve small islands`, and one core stays busy.** The memory limit killed a process of the SSD deconvolution, and `DDF.py` waits for ever with no message.
- **`file exists` errors on `/dev/shm`**: the limit `vm.max_map_count` of the system is too low for the number of arrays. An administrator raises it, by setting `vm.max_map_count=1000000` in `/etc/sysctl.conf`. DDFacet warns when the value is below 500,000.
- **A small image uses a lot of memory.** Very coarse pixels make large w-kernels.

## Related
- [The process pool and shared memory](/ddfacet/explanation/process-pool-and-shared-memory)
- [Environment variables](/ddfacet/reference/environment-variables)
- [Image a LOFAR field](/ddfacet/how-to/image-a-lofar-field)
- [ddf-pipeline](/)
