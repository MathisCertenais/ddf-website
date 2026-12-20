---
title: "Install DDFacet"
---

*How-to guide · [All guides](/ddfacet/how-to) · [DDFacet](/ddfacet)*

This guide installs DDFacet and its SkyModel tools on Linux, from the source
tree, and lists the optional parts. DDFacet runs on Linux only: it creates
files under `/dev/shm` when imported, so even `DDF.py --help` fails on macOS.

`pip install DDFacet` from the Python Package Index installs a published
release, not this tree. The current tree is version 1.0.0.0.

## Before you start

| What | Required? | Notes |
|---|---|---|
| Linux (Ubuntu 24.04 is the tested base) | Required | DDF.py needs `/dev/shm` |
| Python 3.11 or 3.12 | Required | `pyproject.toml` sets `requires-python = ">=3.11,<3.13"` |
| A C++ compiler, CMake and Ninja | Required to build the C++ gridder | Installed below |
| System libraries for Casacore, FFTW, CFITSIO, WCSLIB and Boost | Required | Installed below |
| A writable source tree | Required | The build writes `DDFacet/cbuild` |
| 2 GB free disk space | Required | |

The full package list of the tested Ubuntu 24.04 build is in `docker.2404`
at the root of the source tree.

## Install

1. **Install the system packages.** These need administrator rights.

   ```sh
   sudo apt-get update
   sudo apt-get install -y build-essential gfortran cmake git pkg-config \
       python3-dev python3-venv \
       casacore-dev casacore-data wcslib-dev libcfitsio-dev \
       libfftw3-dev liblapack-dev libblas-dev \
       libboost-python-dev libboost-numpy-dev
   ```

2. **Get the source tree.**

   ```sh
   git clone https://github.com/cyriltasse/DDFacet.git
   cd DDFacet
   ```

   These pages describe branch `HackathonRennes_June26_Adastra_CI`. Check out
   the branch you want before installing.

3. **Create an environment.** A virtual environment keeps DDFacet separate
   from the system Python. With `uv` installed:

   ```sh
   uv venv ~/ddf-env --python 3.11
   source ~/ddf-env/bin/activate
   ```

   Or with the standard library:

   ```sh
   python3.11 -m venv ~/ddf-env
   source ~/ddf-env/bin/activate
   pip install -U pip wheel setuptools
   ```

   Add `export OPENBLAS_NUM_THREADS=1` to `~/ddf-env/bin/activate` so that
   numerical libraries use one thread per process; DDFacet starts one process
   per core itself.

4. **Install DDFacet.** This compiles the C++ gridder with
   scikit-build-core, CMake and Ninja, and installs the Python packages
   declared in `pyproject.toml`.

   ```sh
   uv pip install -e .
   ```

   With `pip` instead:

   ```sh
   pip install -e .
   ```

   If the environment already holds NumPy and build isolation fails against
   it, install the build tools first and build against that NumPy:

   ```sh
   pip install scikit-build-core pybind11 cython cmake
   pip install --no-deps --no-build-isolation -e .
   ```

   An editable install (`-e`) uses the source files directly for Python
   changes; C++ changes need the install command run again.

5. **Check that it starts.**

   ```sh
   DDF.py --help 2>/dev/null | grep -c -- "^ *--[A-Z]"
   command -v MakeMask.py MakeModel.py MakeCatalog.py Restore.py
   ```

   The first command prints the number of options. The second prints four
   paths. Lines printed by `DDF.py` about its `/dev/shm` folder are normal.

## Optional parts

Each extra adds one ability. Install the ones you need into the same
environment.

| Extra or library | What it adds | Without it |
|---|---|---|
| `fits-beam-support` (Cattery) | `--Beam-Model=FITS` | warning at start-up |
| `kms-support` (PyBDSF) | source finding with `MakeCatalog.py` | `MakeCatalog.py` fails at import |
| `dft-support` (Montblanc) | direct Fourier prediction, `--RIME-ForwardMode=Montblanc` | that mode unavailable |
| `moresane-support` | PyMORESANE deconvolution | that mode unavailable |
| `alternate-data-backends` (dask-ms, xarray) | formats other than Measurement Sets | start-up line only |
| `mpi-support` (mpi4py, fasteners) | one run across several computers | one computer only |
| `testing-requirements` (pynose, owlcat) | the test suite and acceptance harness | tests unavailable |
| LOFARBeam | `--Beam-Model=LOFAR` | import error for that beam |
| EveryBeam | `--Beam-Model=Everybeam` | import error for that beam |

Install an extra with, for example:

```sh
uv pip install -e ".[mpi-support]"
```

### LOFARBeam

Needed for `--Beam-Model=LOFAR`. It provides the Python module
`lofar.stationresponse` and compiles against Casacore.

```sh
pip install --no-deps "git+https://github.com/dguibert/LOFARBeam@v0.1-10-gc49afaf"
python -c "import lofar.stationresponse; print('LOFARBeam loads')"
```

Use this model on LOFAR data only. A beam model that does not fit the
telescope can finish with exit status 0 and a corrected image many orders of
magnitude too bright; compare the corrected and apparent images.

### EveryBeam

Needed for `--Beam-Model=Everybeam`. Install the Python module:

```sh
pip install --no-deps everybeam==0.5.8
```

EveryBeam reads its coefficient tables from a data folder, normally
`~/ddf-env/share/everybeam`. If the library and the Python module find
different folders, set `EVERYBEAM_DATADIR` to the folder holding the
coefficient files. EveryBeam also needs the Measurement Set to describe the
stations (for LOFAR, the table `LOFAR_ANTENNA_FIELD`).

### MPI

Needed to spread one run across several computers. Install Open MPI and
mpi4py, and install the `mpi-support` extra of DDFacet.

```sh
sudo apt-get install -y libopenmpi-dev openmpi-bin
pip install --no-binary mpi4py mpi4py==4.1.2 fasteners==0.19
mpirun -n 2 python -c "from mpi4py import MPI; print('rank', MPI.COMM_WORLD.rank, 'of', MPI.COMM_WORLD.size)"
```

Without `mpirun`, DDFacet prints
`mpi4py properly initialised, but size=1, not using MPI mode` and runs
normally. Under `mpirun`, `--Data-MS` must name a text file listing at
least one Measurement Set per rank; see [DDFacet and MPI](/ddfacet/explanation/mpi).

## Shared memory

DDFacet keeps its large arrays in `/dev/shm`. When a run fills it, a worker
dies and the log shows:

```text
AsyncProcessPool          | worker 'comp00' killed by signal SIGBUS
DDFacet                   | A worker process has died on us unexpectedly. This probably indicates a bug:
```

This is a lack of shared memory, not a bug. Check the size with
`df -h /dev/shm`. On a host an administrator can enlarge it with
`sudo mount -o remount,size=90% /dev/shm`. In a container set `--shm-size`.
[Manage memory and shared memory](/ddfacet/how-to/memory-and-dev-shm) gives the full
procedure.

## Update and uninstall

To install a changed tree:

```sh
pip install --no-deps --force-reinstall -e .
```

To uninstall DDFacet:

```text
pip uninstall DDFacet
```

To remove everything, delete `~/ddf-env`. DDFacet also leaves FFTW wisdom in
`~/.fftw_wisdom`; a killed run can leave files in `/dev/shm` until you run
`CleanSHM.py`.

## If something goes wrong

- **`ModuleNotFoundError: No module named 'xarray'`** — install the
  `alternate-data-backends` extra.
- **`RuntimeError: PycArray: failed to load the numpy API`** — NumPy 2 is
  used with a Casacore built for NumPy 1. Install a matching NumPy and
  python-casacore, or use a Casacore built for NumPy 2.
- **`Could NOT find ...` while building** — a system package is missing;
  `docker.2404` lists the packages for Ubuntu 24.04.
- **CMake reports that `CMakeCache.txt` belongs to another directory** —
  the tree was moved after a build. Delete `DDFacet/cbuild` and install
  again.
- **Warnings about `vm.max_map_count` or memory locks** — these concern
  large jobs. Raise the limits in a sysctl or limits file.

## Related

- [Manage memory and shared memory](/ddfacet/how-to/memory-and-dev-shm)
- [Environment variables](/ddfacet/reference/environment-variables)
- [DDFacet and MPI](/ddfacet/explanation/mpi)
