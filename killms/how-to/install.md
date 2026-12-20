---
title: "Install killMS"
---

*How-to guide · [All guides](/killms/how-to) · [killMS documentation](/killms)*

killMS needs DDFacet in the same environment for its process pool, shared
memory, Measurement Set readers, sky-model classes and beam models. This tree
needs Python 3.11 or 3.12 and builds C extensions with scikit-build-core and
CMake.

## Before you start

Linux with `/dev/shm`, Python 3.11/3.12 (`uv` manages it), a C/C++ compiler
and system libraries (Casacore, WCSLIB, CFITSIO, FFTW, BLAS/LAPACK,
Boost.Python), network access.

```sh
sudo apt-get update
sudo apt-get install -y build-essential gfortran cmake git pkg-config \
    python3-dev python3-venv casacore-dev casacore-data wcslib-dev libcfitsio-dev \
    libfftw3-dev liblapack-dev libblas-dev libboost-python-dev libboost-numpy-dev
```

## 1. Source and environment

```sh
git clone -b HackathonRennes_June26_Adastra_CI https://github.com/cyriltasse/killMS.git
cd killMS
uv venv --python 3.12
source .venv/bin/activate
echo 'export OPENBLAS_NUM_THREADS=1' >> .venv/bin/activate
echo 'export OMP_NUM_THREADS=1' >> .venv/bin/activate
```

The thread settings matter: `kMS.py` starts one worker per core, so
multi-threaded BLAS makes runs many times slower. Reactivate in each terminal.

## 2. Install

```sh
uv pip install -e .
```

`pyproject.toml` declares `DDFacet[kms-support] >= 0.7.0` and `toml`. Optional
MPI extras: `uv pip install -e ".[mpi-support]"`. For non-editable use
`uv pip install .`; `uv sync` uses `uv.lock`, whose killMS version entry is
stale (`3.2.2`) while `pyproject.toml` says 3.3.0.

Optional LOFAR beam (`--BeamModel LOFAR`):

```sh
uv pip install --no-deps "git+https://github.com/dguibert/LOFARBeam@v0.1-10-gc49afaf"
python -c "import lofar.stationresponse; print('LOFARBeam loads')"
```

FITS, EveryBeam, ATCA, NENUFAR and GMRT beams come from DDFacet.

## 3. Check

```sh
kMS.py --help 2> /dev/null | grep -c -- "^ *--[A-Z]"
command -v ClipCal.py SmoothSols.py PlotSols.py MergeSols.py
```

The first prints 118 (option count in this tree), the second four paths.
Starting is not calibrating; check results with
[Tell a good calibration from a bad one](/killms/how-to/judge-a-calibration).

## Update and uninstall

```sh
uv pip install --no-deps --force-reinstall .
uv pip uninstall killMS
```

## If something goes wrong

- **`No module named 'DDFacet'`**: install both in one environment.
- **Huge load, apparent hang**: set `OPENBLAS_NUM_THREADS=1`,
  `OMP_NUM_THREADS=1`, reactivate.
- **Shared-memory errors / `SIGBUS`**: `/dev/shm` full; see
  [Troubleshooting](/killms/how-to/troubleshooting).
- **DDFacet install errors**: [Install DDFacet](/ddfacet/how-to/install).

## Related

- [Environment variables](/killms/reference/environment-variables)
- [Versions](/foundations/versions)
