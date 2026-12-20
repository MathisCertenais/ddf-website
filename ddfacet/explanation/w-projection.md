---
title: "W-projection and the convolution functions"
---

*Explanation · [All explanations](/ddfacet/explanation) · [DDFacet](/ddfacet)*

This page explains how DDFacet deals with the curvature of the sky, and what the *convolution functions* of
its gridder are. They decide how accurate a wide image is, and take much of the memory and start-up time of
a run. They also explain two silent traps: a visibility can be dropped without a word, and a run can stop at
start-up on an option that its own help recommends.

[Imaging and
deconvolution](/foundations/imaging-and-deconvolution)
explains gridding and the w-term in general; this page says what DDFacet does, with what constants, and why.
It builds on [Facets and tessellation](/ddfacet/explanation/facets).

## The three jobs of a kernel

*Gridding* places each visibility on a regular grid so that a fast Fourier transform can turn the grid into
an image. A visibility seldom falls on a grid point, so the gridder spreads it over a small square of cells
with weights given by a small complex array: a *convolution function*, or *kernel*. (This has no relation to
the kernel of an operating system.) A DDFacet kernel does three jobs at once.

1. It **interpolates**: it places the visibility at its true position between grid points.
2. It **suppresses aliases**: it keeps sources outside the padded image from folding back into it, the job of the *taper* below.
3. It **corrects the w-term**: it removes the phase error that comes from imaging a curved sky on a plane.

Each facet has its own kernel set, because the third job depends on the facet. The kernels are computed one
job per facet at the start of a run, in `ClassWTermModified` of `DDFacet/Imager/ModCF.py`; the job is called
`InitCF`, and the log reports `Init CFs: 5 jobs complete`.

## The taper

The gridding convolution multiplies the image by the Fourier transform of the kernel, which must be undone.
DDFacet's function for this is a *prolate spheroidal* function, a smooth bump that concentrates as much of
its energy as possible in a small support; in the code and the log it is the spheroidal, `Sphe`.
`SpheMachine` builds it in four steps: sample the function on 111 points with `ModTaper.Sphe2D()`; take the
Fourier transform; keep only the central `--CF-Support` points, 7 by default; pad this small array with zeros
to the size of the padded facet and transform back. The result is the taper that a kernel of that support
really applies, including the effect of cutting it. Two images per facet are stored, `Sphe` and its inverse
`InvSphe`.

After the Fourier transform of a grid, the image is multiplied by `InvSphe`. Where `Sphe` is under 0.001 the
image is set to zero, since dividing by a value so small would multiply the errors. This is why a facet needs
[padding](/ddfacet/explanation/facets#padding-and-the-taper).

## The correction of the w-term, facet by facet

The phase that a source receives from a baseline holds a term in $`w\,(n-1)`$, where $`w`$ is the component
of the baseline along the line of sight and $`n=\sqrt{1-l^2-m^2}`$. For a small field $`n-1`$ is close to
zero and the term vanishes; for a wide field it does not, and sources away from the centre are blurred.
[W-projection](https://doi.org/10.1109/JSTSP.2008.2005290) (Cornwell et al. 2008) corrects this during
gridding: each visibility is convolved with the Fourier transform of the phase screen
$`\exp(-2i\pi w\,(n-1))`$ that belongs to its value of $`w`$, in wavelengths.

DDFacet adapts this to its [common image plane](/ddfacet/explanation/facets#how-one-facet-is-imaged). A facet centred on
$`(l_0,m_0)`$ needs the variation of $`n`$ around that centre, written $`\delta n(\delta l,\delta m)`$.
Tasse et al. (2018, section 2.2) describe this variation by a low-order polynomial, and call the resulting
kernels *fw-kernels*. The code does the following in `Give_dn()`.

1. It samples $`\delta n`$ on a grid of 100 × 100 points around the centre of the facet. The grid has a radius of three times the half width of the padded facet, reduced if needed so that it stays on the sphere.
2. It fits a two-dimensional polynomial of order 5. The paper reports that orders 3 to 5 suffice; this code uses 5 for every facet.
3. It takes out the two first-order coefficients. These are `Cu` and `Cv` in the code.
4. It builds the phase screen from what remains of the polynomial.

For a w-plane of index $`i`$, the kernel is then the Fourier transform of

```math
W_i(l,m)=\exp\left(-2i\pi\,\frac{w_i}{\lambda}\,\tilde{n}(l,m)\right)\,\left|S_i(l,m)\right|
```

where $`\tilde{n}`$ is the polynomial without its first-order terms and $`S_i`$ is the spheroidal of the
size of that kernel. The exponential is equation 17 of Tasse et al. (2018). The code differs from the
equation in two ways: it multiplies by the spheroidal, and it computes each kernel at one wavelength
$`\lambda`$ only, the shortest of the data. The array is padded with zeros by a factor of `--CF-OverS`
before the transform, 11 by default, which gives the kernel at 11 positions between two grid points, so that
interpolation comes down to choosing one of them. Two sets are kept, one for positive and one for negative
$`w`$, called `Wplanes` and `WplanesConj`.

## The shear that makes kernels smaller

The first-order terms are removed for a reason of cost. A linear phase in $`l`$ and $`m`$ cannot be corrected
by any small kernel, because a linear phase across the image is a shift on the grid, proportional to
$`w`$. So DDFacet applies it directly to the coordinates, in `gridder.h`, for every visibility:

```math
u'=u+w\,C_u,\qquad v'=v+w\,C_v
```

This is the $`w`$-dependent change of coordinates of Tasse et al. (2018, section 2.1), which they take from
[Kogan and Greisen (2009)](http://www.aips.nrao.edu/TEXT/PUBL/AIPSMEM113.PDF), and it puts all facets on one
tangent plane. It removes the largest part of the phase error at no cost in kernel size; the kernels only
carry the curvature that is left. The coefficients are small for a central facet and larger at the edge of
the field: on the shared observation `Cu` and `Cv` reach 0.0004 in the central facet and 0.033 in the outer
ones.

## How the sizes are chosen

Each kernel has its own support, the number of grid cells that it covers along one side. The support grows
with $`w`$, because a stronger phase screen needs a wider kernel. `InitW()` estimates the largest one as
follows: it evaluates the phase screen for the largest $`w`$, with the true expression
$`\sqrt{1-l^2-m^2}-1`$, as if the facet sat at the centre of the image. The array has 501 points along each
side, covering $`\sqrt{2}`$ times the width of the padded facet. `InitW()` multiplies this screen by the
taper, takes the Fourier transform, and finds the radius at which the amplitude falls to one thousandth of
the peak; that radius is the largest support. The supports are then spaced linearly between `--CF-Support`
and that value, over `--CF-Nw` planes, and made odd.

This estimate uses the width of the facet alone, so in this code the supports depend on the size of a facet
and not on its position on the sky, although Tasse et al. (2018, section 2.2) state that the support also
depends on the location of the facet. The table shows the kernels of the run on the shared observation, from
the cached files `FM_CF/*.npz`.

| Facet | Facet size | Support of the smallest and largest kernel | Memory of its kernels |
|---|---|---|---|
| 0 | 375 × 539 | 7 and 23 | 42.4 MiB |
| 1, 2, 3 | 375 × 495 | 7 and 19 | 33.6 MiB each |
| 4 | 273 × 273 | 7 and 9 | 12.0 MiB |

A kernel holds $`(\mathrm{support}\times\mathrm{OverS})^2`$ complex numbers of 8 bytes, and there are two sets
of `Nw` of them. This is why kernels weigh more than the grids in this small run: 155 MiB for the kernels,
18.5 MiB for the image grids. With a larger image the balance reverses, since the grids grow with the number
of pixels.

## How a visibility finds its kernel

In the gridder, a block of averaged visibilities has one mean $`w`$. The index of its kernel is computed in
`gridder.h`:

```c
const int iwplane = int(lrint((NwPlanes-1)*abs(Wmean)*(WaveRefWave*recipWvl)/wmax));
if (iwplane>=NwPlanes) continue;
```

Three consequences follow. The planes are equally spaced in $`w`$, from 0 to `--CF-wmax`, with
`np.linspace(0, wmax, Nw)`. They are computed at the highest frequency of the data, the reference wavelength
`WaveRefWave`, and the index scales $`w`$ to that wavelength.

**A visibility beyond the last plane is dropped without a message.** The `continue` line skips the block, and
its weight is never counted. If `--CF-wmax` is set under the largest $`w`$ of the data, the image is made
from what remains and the run reports success. With the default `--CF-wmax=0`, DDFacet takes the value from
the data and nothing is lost. On the shared observation, whose largest $`w`$ is 1,914 m, a run with
`--CF-wmax=1000` lost its longest baselines: the log shows no warning and the run ended normally, while the
restoring beam grew from 316 by 114 arcseconds to 491 by 111, and the noise from 1.00 to 1.16 mJy/beam.

A visibility is also dropped if its kernel does not fit in the grid: the same file tests
`locx-supx<0 || locx+supx>=nGridX`. This happens to the longest baselines when the pixels are too large for
them, so that they fall outside the grid of the facet.

## What the settings cost

Each setting trades accuracy against memory, time, or both. Measured on the shared observation, on four
cores, with five facets:

| Setting | Peak of `/dev/shm` | Noise (mJy/beam) | Dynamic range |
|---|---|---|---|
| defaults: `Nw=100`, `OverS=11`, `Support=7` | 345 MiB | 1.00 | 2,990 |
| `--CF-Nw=30` | 238 MiB | 1.01 | 2,975 |
| `--CF-Nw=10` | 207 MiB | 1.11 | 2,692 |
| `--CF-OverS=5` | 223 MiB | 1.04 | 2,889 |
| `--CF-Support=15` | 457 MiB | 1.00 | 2,990 |

`--CF-Nw` sets how finely $`w`$ is sampled; 100 planes is generous for this small array. The real test is the
phase error between two neighbouring planes at the edge of the facet, which depends on the largest $`w`$, the
field of view and the frequency, so a value that suffices on a short array can be too small on a long one.
`--CF-OverS` sets how finely a visibility can be placed between grid points, and `--CF-Support` sets the
quality of the taper and of the smallest kernels; the work of a block grows as the square of the support.

To measure the effect of an uncorrected w-term, use `--CF-Nw=2`: two planes, at 0 and at `--CF-wmax`, each
block taking the nearer. A `--CF-wmax` above twice the largest $`w`$ then sends every visibility to the plane
$`w=0`$, and no curvature is corrected. The runs below use 4,000 m, for a largest $`w`$ of 1,914 m; more
facets then take over part of the job, since each facet carries its own shear.

| Facets | Time | Peak of `/dev/shm` | Noise (mJy/beam) | Dynamic range |
|---|---|---|---|---|
| 1 | 36 s | 176 MiB | 1.90 | 1,574 |
| 5, from the catalogue | 57 s | 196 MiB | 1.04 | 2,867 |
| 9 | 41 s | 204 MiB | 1.34 | 2,234 |
| 49 | 91 s | 607 MiB | 1.10 | 2,716 |
| 225 | 320 s | 2,408 MiB | 1.03 | 2,915 |

For comparison, one facet with full w-projection gives a noise of 1.00 mJy/beam with 285 MiB. On this field,
kernels reach what 225 facets reach, with an eighth of the memory, which is why DDFacet combines the two.
The field of the shared observation is modest; the error grows with the square of the field of view, so a
wider field makes the difference larger.

The first row of that table and the reference run, on one common brightness scale:

![Two square radio images side by side, on one grey scale. Both show the same five groups of dark elongated sources. In the left image, made with one facet and no w-correction, the background is covered by a pattern of fine streaks, stronger towards the edges. In the right image, made with w-projection, the background is smooth.](/images/ddfacet/images/w-projection-effect.png)

The sources keep their places and their peaks, and the damage goes to the background, as streaks that grow
towards the edges of the field.

> **Caution.** The help of `--CF-Nw` says that a value of 1 enables AIPS-style faceting, with no
> w-correction. In this version, `--CF-Nw=1` stops every run at start-up with the error `TypeError: cannot
> unpack non-iterable int object`, raised in `ZeroPad()` in `DDFacet/Imager/ModCF.py`. For the same effect,
> use `--CF-Nw=2` with `--CF-wmax` above twice the largest $`w`$, as above.

## Related

[Facets and tessellation](/ddfacet/explanation/facets) · [Smearing and baseline-dependent averaging](/ddfacet/explanation/smearing) · [Imaging and
deconvolution](/foundations/imaging-and-deconvolution) · [The options of `DDF.py`](/ddfacet/reference/ddf-options), section `CF` · Tasse et al. (2018), [A&A 611, A87](https://doi.org/10.1051/0004-6361/201731474)
