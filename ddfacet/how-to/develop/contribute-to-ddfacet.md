---
title: "Contribute to DDFacet"
---

*How-to guide · [Developer guides](/ddfacet/how-to/develop) · [All guides](/ddfacet/how-to) · [DDFacet](/ddfacet)*

This guide says what to check before you propose a change to DDFacet, and where a change goes. The project sets few formal rules; what follows comes from what its files show.
## Before you start
| What | Required? | Who provides it |
|---|---|---|
| A working change, in a clone of the repository | Required | You |
| An editable install and its tests (see [Install DDFacet](/ddfacet/how-to/install) and step 2) | Required | You |
| An account on the hosting service of the project | Required to open a pull request | You |

No step needs administrator rights.
## 1. Find the right repository
Required. The public project is [github.com/saopicc/DDFacet](https://github.com/saopicc/DDFacet), named as home page in `pyproject.toml`. This documentation describes branch `HackathonRennes_June26_Adastra_CI` (version 1.0.0.0), which can hold code absent from published releases. Check that the code you changed exists in the branch you target, and open issues and pull requests there.

DDFacet is released under the GNU General Public License, version 2 or later (`LICENSE.md` and each file header). A contribution falls under the same license.
## 2. Check your change
Required. Run these in your clone.

- **Unit tests.** `pynose DDFacet/Tests/FastUnitTests` must pass (about a minute). Install the `testing-requirements` extra so `pynose` is available.
- **Acceptance tests, if you have the data.** `Jenkinsfile.sh` is the continuous integration: it builds `docker.2404` with `DDFACET_TEST_DATA_DIR` and `DDFACET_TEST_OUTPUT_DIR` set and runs `pynose` on `DDFacet/Tests`. The reference data is not in the repository; without it, run an image of your own data and measure it.
- **A real image.** Run `DDF.py` on an image of your own data and measure it. A change in the gridder or deconvolution should leave peak, noise and dynamic range alone, unless changing them was its purpose. A success message proves nothing; measure the image.
- **Both paths of a change.** If you touch the gridder, try `--Freq-NBand=2` and a run with a beam or solutions. If you touch shared memory, try `--Parallel-NCPU=1` (all jobs in the main process) and four CPUs.
## 3. Update what depends on it
Required when your change touches these.

| If you changed | Also update |
|---|---|
| `DefaultParset.cfg` | the Stimela schema, as in [Add a parset option](/ddfacet/how-to/develop/add-a-parset-option#variations) |
| an option name | a migration step in `DDFacet/Parset/ReadCFG.py` |
| the content of a cached item | the options in its cache key, so that old caches are not reused |
| a dependency | its bounds in `pyproject.toml`, and `uv.lock` |
| a compiled extension | nothing else, but check a clean build with `pip install -e .` |

The tree is formatted by hand and no style is enforced: keep to the style of the file you edit. Use `print(..., file=log)` with a `logger.getLogger()` so messages reach the log file.
## 4. Propose it
Required. In the pull request, say what changes for a user and how you tested it, with the numbers of a run. For a change in image quality, state the data, the command and the measured result: reviewers cannot judge an image from a diff.
## Related
- [Find your way around the source](/ddfacet/how-to/develop/source-tour)
- [Install DDFacet](/ddfacet/how-to/install)
- [Versions](/foundations/versions)
