---
title: "Solution files"
---

*Reference · [All reference pages](/killms/reference) · [killMS documentation](/killms)*

A solution file is a NumPy archive (`numpy.savez`) holding the gains and what
is needed to use them, as written by `kMS.py`, `MergeSols.py`, `SmoothSols.py`
and `Npz2xarray.py` in killMS 3.3.0 (commit `eb27de4`). Shapes use $`N_t`$
(time slots), $`N_f`$ (frequency blocks), $`N_s`$ (stations) and $`N_d`$
(directions).

## File names

`<MS>/killMS.<name>.sols.npz`, or `<SolsDir>/<MS name>/...`; `<name>` is
`--OutSolsName` or `--SolverType`; a name ending `.npz` is a path. Rewritten
after each chunk.

## Fields from `kMS.py`

From `ClassWirtingerSolver.GiveDicoSols`:

| Field | Type | Shape | Content |
|---|---|---|---|
| `Sols` | record array | $`(N_t)`$ | solutions, below |
| `MSName` | text | scalar | absolute MS path |
| `MSNameTime0` | `float64` | scalar | `TIME` of first row, s |
| `StationNames` | text | $`(N_s)`$ | names from `ANTENNA` |
| `ClusterCat`, `SkyModel` | record array | $`(N_d)`$ | directions (two copies; below) |
| `ModelName` | text | scalar | `--SkyModel` value (catalogue made from a FITS image, or empty) |
| `FreqDomains` | `float64` | $`(N_f, 2)`$ | block edges, Hz |
| `MeanDataFreqPerSolBand` | `float64` | $`(N_f)`$ | frequency of the model per block, Hz |
| `PreApplyTimes`, `BeamTimes` | record array `t0`,`t1` | variable | time ranges of pre-applied solutions and beam, s |
| `InactiveDirs` | `bool` | $`(N_t, N_f, N_d)`$ | optional; true where a direction was not solved (`--ThSolve`, `--ClusterAngularCutDeg`, per-interval beam) |

### `Sols` record array

| Field | Type | Shape per slot | Content | Unit |
|---|---|---|---|---|
| `t0`, `t1` | `float64` | scalar | slot start and end | s |
| `G` | `complex64` | $`(N_f, N_s, N_d, 2, 2)`$ | Jones matrix per station and direction | none |
| `Stats` | `float32` | $`(N_f, N_s, 4)`$ | four values per station | |
| `HasSolved` | `bool` | $`(N_f, N_s)`$ | station solved in block | |

`Sols["G"]` has axes [time, frequency, station, direction, polarisation,
polarisation]. Times are MJD seconds from `TIME`: slots cover `t0 &lt;= time &lt;
t1`; the first starts 1 s early and the last ends 1 s late (61 s and 62 s on
the example, others 60 s).

**Gains** follow $`\mathbf{G}_p \mathbf{M} \mathbf{G}_q^H`$; each direction
has an arbitrary common phase. Matrix content:

| `--PolMode` | `G[...,0,0]` | `G[...,1,1]` | `G[...,0,1]`, `G[...,1,0]` |
|---|---|---|---|
| `Scalar` | gain | same gain | 0 |
| `IDiag` | X gain | Y gain | 0 |
| `IFull` | full | full | full |

A removed direction keeps the identity.

**`Stats`** (last iteration):

| Index | Content | Unit | Note |
|---|---|---|---|
| 0 | residual standard deviation of station | Jy | -1 unsolved; used by `--LuckyWeights` |
| 1 | largest residual magnitude | Jy | -1 unsolved |
| 2 | $`\kappa`$ of [KAFCA](/killms/explanation/kafca) | none | NaN with CohJones; -1 KAFCA unsolved |
| 3 | noise estimate of slot (same all stations) | Jy | from cross hands, or parallel hands if zero |

All four are 0 for a station outside the solve and for skipped slots. On the
simulated observation, KAFCA with 1 Jy noise per part gave means 1.0014, 2.86,
1.0002, 0.9996.

**`HasSolved`** is false under 20 % usable visibilities and for
`--FlagAnts` stations; the gain then keeps its previous value (or 1). A
skipped slot (over 90 % flagged) copies previous gains and `HasSolved`; it can
read as solved, so test `Stats` too (index 3 is 0 there).

### `ClusterCat`

| Field | Type | Content | Unit |
|---|---|---|---|
| `Name` | 200 bytes | direction name (`D0`, `[S0_F0]`, ...) | |
| `ra`, `dec` | `float64` | position | radians |
| `SumI` | `float64` | total flux | Jy |
| `Cluster` | `int64` | direction index | |
| `l`, `m` | `float64` | direction cosines from centre | |

With `--StripATeam 1` (default), names containing `ATeam` are removed.

## Fields from `MergeSols.py`

| Field | Type | Shape | Content |
|---|---|---|---|
| `Sols` | record array | $`(N_t)`$ | `t0`, `t1`, `G`, `Stats` (no `HasSolved`); `Stats` copied where input has them |
| `MaskedSols` | `bool` | $`(N_t, N_f, N_s, N_d, 2, 2)`$ | true where no input covered block |
| `MSName` | 200 bytes | $`(N_f)`$ | MS of each frequency block |
| `ArraySolsPath` | 200 bytes | $`(N_f)`$ | input file of each frequency block |
| `ArraySolsPathAll` | 500 bytes | all inputs | sorted input list |
| `SolsFileIndices` | `int64` | $(N_{\text{files}},4)$ | time/frequency slice of each input |
| `InactiveDirs` | `bool` | $`(N_t, N_f, N_d)`$ | optional, propagated |
| `SourceCatSub` | object | scalar | usually `None`; needs `allow_pickle=True` |

`ModelName`, `StationNames`, `BeamTimes`, `ClusterCat`, `SkyModel`,
`FreqDomains` are carried over. Gains are rotated to zero phase at the first
station per block and direction. Frequencies must be equally spaced;
antennas and directions must match.

## Fields from `SmoothSols.py`

Keeps input fields (drops `MaskedSols`, filters `FreqDomains`/`InactiveDirs`
to non-masked bands), replaces `Sols["G"]`, and adds:

| Field | Type | Shape | Content | Unit |
|---|---|---|---|---|
| `SolsOrig` | record array | $`(N_t)`$ | input `Sols` | |
| `SmoothMode` | text | list | `--InterpMode` steps | |
| `SolsTEC` | `float32` | $`(N_p, N_t, N_d, N_s)`$ | TEC (only with `TEC`) | $`10^{16}`$ e/m² |
| `SolsCPhase` | `float32` | $`(N_p, N_t, N_d, N_s)`$ | constant phase (only with `TEC`) | rad |

$`N_p`$ is 1 for scalar, 2 for diagonal solutions. Phase model:
$`8.4479745 \times 10^9 \, T / \nu + c`$, $`\nu`$ in Hz. Frequencies are
`MeanDataFreqPerSolBand` if present, else `FreqDomains` centres.

## Zarr stores from `Npz2xarray.py`

Reads `SolsOrig`, `SolsTEC`, `SolsCPhase`, `SmoothMode`, `SourceCatSub`,
`MSName`, `BeamTimes`; accepts only merged files smoothed with `TEC`.

| Input | Result |
|---|---|
| `kMS.py` or `MergeSols.py` output | `KeyError: 'SolsOrig is not a file in the archive'` |
| `SmoothSols.py` on a `kMS.py` file | `NameError: name 'stop' is not defined` on the beam path |
| merged + TEC-smoothed, empty `BeamTimes` | `ValueError: Chunk size must be positive or -1, got 0`, partial store |

Intended variables: `G`, `orig_G` (time, freq, ant, dir, corr1, corr2);
`Stats`, `orig_Stats` (time, freq, ant, stat); `t0`, `t1`, `orig_t0`,
`orig_t1` (time); `SolsTEC`, `SolsCPhase` (pol, time, dir, ant);
`FreqDomains` (freq, edge); `ClusterCat_<field>`, `SkyModel_<field>` (dir).
`--TimeChunk`, `--FreqChunk` are storage chunks.

## Readers

| Program | Fields needed |
|---|---|
| `DDF.py --DDESolutions-DDSols` | `Sols`, `SkyModel`, `StationNames`, `FreqDomains`, `BeamTimes`, optional `MaskedSols` |
| `kMS.py --PreApplySols` | `Sols`, `ClusterCat`, `StationNames`, `FreqDomains` |
| `kMS.py --ExtSols` | `Sols` with `HasSolved`, `FreqDomains` |
| `kMS.py --EvolutionSolFile` | `Sols`, `FreqDomains`, `ClusterCat` |
| `PlotSols.py` | `Sols`, `StationNames`, `ClusterCat` |
| `PlotSolsIm.py` | `Sols`, `StationNames`, optional `MaskedSols` |
| `SmoothSols.py` | `Sols`, `FreqDomains`, optional `MeanDataFreqPerSolBand`, `MaskedSols`, `InactiveDirs` |

## See also

- [Output files](/killms/reference/output-files)
- [Helper commands](/killms/reference/helper-commands)
- [`kMS.py` options](/killms/reference/kms-options)
