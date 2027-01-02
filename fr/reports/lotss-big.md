---
title: "Rapports d'exécution — LoTSS big"
---

Enregistrements assainis des exécutions réalistes LoTSS pour les rapports. Aucun compte de
projet, utilisateur, nom d'hôte, chemin interne ou dump brut `sacct --json` n'y figure.

Conventions :

- tailles en **Gio** (1 Gio = 1 024³ octets) ; le total exact d'un répertoire est mesuré avec
  `du -sb` en fin d'exécution ;
- `elapsed` / `elapsed_s` proviennent de la ligne `sacct` du job, `maxrss_gib` / `averss_gib`
  / `total_cpu_s` de l'étape `<jobid>.0`, et `energy_j` de `ConsumedEnergyRaw` au niveau job ;
- la mémoire est par rang MPI (un rang par nœud = la valeur du nœud) ; pour plusieurs rangs par
  nœud, lire le total par nœud avec `ntasks_per_node` ;
- `cpu_capacity_threads = nœuds × ntasks_per_node × cpus_per_task`,
  `cpu_cores_avg = total_cpu_s / elapsed_s`,
  `cpu_efficiency_pct = 100 × cpu_cores_avg / cpu_capacity_threads` ;
- `scripts/perf_report.py --json` produit une ligne depuis `sacct` avec ces champs.

## Jeu de données et configuration

### Entrée — Données

| Champ | Valeur |
| --- | --- |
| Jeu de données | LoTSS L234026 « big » |
| Liste MS | 24 Measurement Sets, 121–166 MHz (pas de 2 MHz) |
| Listes | `mslist = full_mslist = big-mslist.txt` (24 MS) ; l'archive source contient aussi le sous-ensemble `mslist.txt` de 6 MS |
| Volume extrait avant exécution | **133 Gio** (24 MS), à partir d'archives gzip de 45 Gio |

### Entrée — Configuration applicative

Configuration `examples/lotss_mpi-no_low.cfg` ; paramètres clés :

| Section | Paramètres |
| --- | --- |
| `data` | `mslist = full_mslist = big-mslist.txt`, `colname = DATA` |
| `image` | `imsize = 10000`, `cellsize = 3`, `robust = -0.15`, `psf_arcsec = 12.0`, `final_robust = -0.5`, `final_psf_arcsec = 6.0`, `low_imsize = 6000`, `low_robust = -0.25`, `flux_threshold = 0.001`, `final_rmsfactor = 1.0`, `do_decorr = True` |
| `solutions` | `ndir = 45`, `uvmin = 0.1`, `NIterKF = [6, 6, 6, 6, 6, 6, 6]`, `dt_slow = 1.0`, `dt_fast = 0.5`, `dt_di = 0.2`, `di_cal_mode = Scalar` |
| `masking` | `tgss = $$/TGSSADR1_7sigma_catalog.fits`, `extended_size = 2000`, `thresholds = [15, 5, 5, 5]`, `rmsfacet = True`, `force_disable_extmask = True` |
| `control` | `restart = True`, `bootstrap = False`, `polcubes = False`, `spectral_restored = False`, `clearcache = False`, `monitor_dir = .` |
| `machine` | le cfg fixe `NCPU_DDF = NCPU_killms = 40` ; surchargé par exécution ci-dessous |
| versions du code | ddf-pipeline `e2c37cc` (run 1) / `468df91` (run 2, même code pipeline) / `5ad6460` (runs 3–6) ; DDFacet `9342496d` (`58543529` commit CI docs-seulement aux runs 3–6), killMS `eb27de4` (runs 1–2) / `58fa22b` (runs 3–6) |

## Jean Zay

Deux rangs par nœud ne sont pas retenus sur Jean Zay : les deux rangs dépassent la capacité de mémoire partagée du nœud et DDFacet s'arrête sur `SIGBUS`.

### Comparaison inter-sites — 6 nœuds × 1 rang

![Comparaison temps, mémoire par rang, efficacité CPU et énergie entre Adastra et Jean Zay à 6 nœuds × 1 rang](/images/reports/lotss-6nodes-sites-comparison.svg)

| Site | Temps écoulé | Efficacité CPU | Cœurs moyens | MaxRSS/rang | Énergie |
| --- | ---: | ---: | ---: | ---: | ---: |
| Adastra | 07:38:36 | 21,27 % | 245,1 | 209,15 Gio | 66,90 MJ |
| Jean Zay | 14:43:24 | 53,31 % | 127,9 | 112,61 Gio | 70,60 MJ |

### Montée en charge Jean Zay (1 rang/nœud)

![Temps, efficacité CPU, cœurs moyens et énergie pour les runs Jean Zay validés à 1 rang/nœud](/images/reports/lotss-jean-zay-scaling.svg)

| Run | Temps écoulé | Efficacité CPU | Cœurs moyens | MaxRSS/rang | Énergie |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 nœud × 1 rang (2 jobs) | 71:00:00 + 03:37:15 = 74:37:15 | 63,31 % | 25,3 | 62,7 Gio | 62,66 MJ |
| 3 nœuds × 1 rang | 1-01:58:25 | 59,92 % | 71,9 | 227,31 Gio | 63,09 MJ |
| 6 nœuds × 1 rang | 14:43:24 | 53,31 % | 127,9 | 112,61 Gio | 70,60 MJ |
| 12 nœuds × 1 rang | 08:59:17 | 43,38 % | 208,2 | 52,35 Gio | 79,68 MJ |
| 24 nœuds × 1 rang | 06:05:40 | 31,64 % | 303,7 | 27,68 Gio | 95,60 MJ |

Le run 1 nœud Jean Zay a été exécuté en **deux jobs**, pas en une seule exécution :
le job `533885` a atteint la limite de 71 h (`TIMEOUT`, 255 600 s), puis le job
`774434` a repris le répertoire existant et terminé en `03:37:15` (13 035 s). Son
temps écoulé, son efficacité CPU, son énergie et son répertoire agrègent les deux
jobs ; le pic mémoire retenu est le maximum des deux tentatives.

### Run 3 — Jean Zay, 6 nœuds, 1 rang MPI/nœud

#### Entrée — Configuration SLURM

| Champ | Valeur |
| --- | --- |
| machine | Jean Zay (cpu_p1) |
| partition | cpu_p1 |
| date | 2026-12-22 |
| jobid | 219573 |
| lanceur | `slurm/jean-zay-big.slurm` |
| nœuds | 6 |
| ntasks_per_node | 1 |
| cpus_per_task | 40 |
| threads_per_core | 1 |
| exclusive | true |
| time_limit | 20:00:00 |
| CPU par nœud | 40 physiques (`NCPU_DDF = NCPU_killms = 40` dans le cfg) |

#### Sortie — sacct

| Champ | Valeur |
| --- | --- |
| state | `COMPLETED` |
| exit_code | `0:0` |
| elapsed | `14:43:24` |
| elapsed_s | 53 004 |
| maxrss_gib | 675,66 Gio (valeur `sacct` du step sur 6 rangs ; ~112,6 Gio par rang/nœud) |
| averss_gib | 672,86 Gio (~112,1 Gio par rang/nœud) |
| total_cpu_s | 6 781 181 s |
| cpu_capacity_threads | 240 (6 × 1 × 40) |
| cpu_cores_avg | 127,94 (21,32 par nœud) |
| cpu_efficiency_pct | 53,31 % |
| energy_j | 70 600 607 J (70,60 MJ, 19,61 kWh ; 1,33 kW en moyenne sur 53 004 s) |

Les deux images restaurées finales sont `image_full_ampphase_di_m.NS.app.restored.fits` et
`image_full_ampphase_di_m.NS.int.restored.fits` (392 Mio chacune) ; aucun `Traceback`
n'apparaît dans `logs/`, et le smoke check contre `tests/data/smoke_reference_lotss.json`
est `PASS` (mean 6,3395e-06 vs 6,2951e-06 ; std rel 3,59 % ; p1/p99 abs
1,35e-08/1,11e-07 ; max rel 1,22 %). Le fallback `AsyncPredict` de killMS `58fa22b` s'est
déclenché à `DDS3_full_slow` (39,7–40,1 Go demandés pour 63–64 Go disponibles) et a
basculé sur la prédiction par antenne sans `SIGBUS`.

#### Sortie — Taille du répertoire de données

Total `du -sb` : **1 147,04 Gio** (`1 231 629 497 415` octets ; `du -sh` arrondit à 1,2 To).

| Poste | Taille | Détail |
| --- | ---: | --- |
| MS après exécution | 472,13 Gio | 24 répertoires `.ms` (133 Gio à l'extraction ; colonnes/solutions ajoutées par le pipeline) |
| Cache DDFacet | 352,75 Gio | 54 répertoires `*.ddfcache` |
| `SOLSDIR` | 173,13 Gio | solutions et produits d'étalonnage |
| Images FITS intermédiaires | 133,68 Gio | 339 fichiers `*.fits` hors images restaurées finales |
| Images restaurées finales | 0,76 Gio | 2 fichiers (392 Mio chacune) |
| Solutions `.npz` | 13,98 Gio | `DDS*_merged.npz` / `*_smoothed.npz` |
| CSV de monitoring | 0,16 Gio | 18 fichiers : 6 `DDF_monitor`, 6 `DDF_io_monitor`, 6 `DDF_register` |
| Logs | 0,12 Gio | `logs/` |
| Autres | 0,34 Gio | DicoModel, parset, fichiers de contrôle |

#### Sortie — Profil mémoire et I/O

![Monitoring CPU, mémoire et I/O du run LoTSS 6 nœuds sur Jean Zay](/images/ddf-pipeline/figures/lotss-big-jean-zay-6nodes.png)

Généré par `MemMonitor.py --Mode PlotOnce:3` depuis une copie anonymisée des CSV de
monitoring (hôtes remplacés par `node0`…`node5` ; les CSV bruts restent dans le répertoire de
run). De haut en bas : CPU par nœud (rang 0, médiane et bande 10–90 % des autres), mémoire
par nœud et I/O agrégé.

### Run 4 — Jean Zay, 12 nœuds, 1 rang MPI/nœud

#### Entrée — Configuration SLURM

| Champ | Valeur |
| --- | --- |
| machine | Jean Zay (cpu_p1) |
| partition | cpu_p1 |
| date | 2026-12-24 |
| jobid | 314673 |
| lanceur | `slurm/jean-zay-big.slurm` |
| nœuds | 12 |
| ntasks_per_node | 1 |
| cpus_per_task | 40 |
| threads_per_core | 1 |
| exclusive | true |
| time_limit | 13:00:00 |
| CPU par nœud | 40 physiques (`NCPU_DDF = NCPU_killms = 40` dans le cfg) |

#### Sortie — sacct

| Champ | Valeur |
| --- | --- |
| state | `COMPLETED` |
| exit_code | `0:0` |
| elapsed | `08:59:17` |
| elapsed_s | 32 357 |
| maxrss_gib | 628,22 Gio (valeur `sacct` du step sur 12 rangs ; ~52,35 Gio par rang/nœud) |
| averss_gib | 623,61 Gio (~51,97 Gio par rang/nœud) |
| total_cpu_s | 6 738 163 s |
| cpu_capacity_threads | 480 (12 × 1 × 40) |
| cpu_cores_avg | 208,24 (17,35 par nœud) |
| cpu_efficiency_pct | 43,38 % |
| energy_j | 79 679 203 J (79,68 MJ, 22,13 kWh ; 2,46 kW en moyenne sur 32 357 s) |

Les deux images restaurées finales sont `image_full_ampphase_di_m.NS.app.restored.fits` et
`image_full_ampphase_di_m.NS.int.restored.fits` (392 Mio chacune) ; aucun `Traceback`
n'apparaît dans `logs/`, et le smoke check contre `tests/data/smoke_reference_lotss.json`
est `PASS` (mean 6,3562e-06 vs 6,2951e-06 ; std rel 1,49 % ; p1/p99 abs
3,92e-06/3,67e-06 ; max rel 7,14 %).

#### Sortie — Taille du répertoire de données

Total `du -sb` : **1 315,81 Gio** (`1 412 838 926 807` octets ; `du -sh` arrondit à 1,3 To).

| Poste | Taille | Détail |
| --- | ---: | --- |
| MS après exécution | 472,13 Gio | 24 répertoires `.ms` (133 Gio à l'extraction ; colonnes/solutions ajoutées par le pipeline) |
| Cache DDFacet | 521,85 Gio | 60 répertoires `*.ddfcache` |
| `SOLSDIR` | 172,76 Gio | solutions et produits d'étalonnage |
| Images FITS intermédiaires | 133,68 Gio | 339 fichiers `*.fits` hors images restaurées finales |
| Images restaurées finales | 0,76 Gio | 2 fichiers (392 Mio chacune) |
| Solutions `.npz` | 13,98 Gio | `DDS*_merged.npz` / `*_smoothed.npz` |
| CSV de monitoring | 0,19 Gio | 36 fichiers : 12 `DDF_monitor`, 12 `DDF_io_monitor`, 12 `DDF_register` |
| Logs | 0,12 Gio | `logs/` |
| Autres | 0,34 Gio | DicoModel, parset, fichiers de contrôle |

#### Sortie — Profil mémoire et I/O

![Monitoring CPU, mémoire et I/O du run LoTSS 12 nœuds sur Jean Zay](/images/ddf-pipeline/figures/lotss-big-jean-zay-12nodes.png)

Généré par `MemMonitor.py --Mode PlotOnce:3` depuis une copie anonymisée des CSV de
monitoring (hôtes remplacés par `node0`…`node11` ; les CSV bruts restent dans le répertoire
de run). De haut en bas : CPU par nœud (rang 0, médiane et bande 10–90 % des autres),
mémoire par nœud et I/O agrégé.

### Run 5 — Jean Zay, 3 nœuds, 1 rang MPI/nœud

#### Entrée — Configuration SLURM

| Champ | Valeur |
| --- | --- |
| machine | Jean Zay (cpu_p1) |
| partition | cpu_p1 |
| date | 2026-12-26 |
| jobid | 350208 |
| lanceur | `slurm/jean-zay-big.slurm` |
| nœuds | 3 |
| ntasks_per_node | 1 |
| cpus_per_task | 40 |
| threads_per_core | 1 |
| exclusive | true |
| time_limit | 1-16:00:00 |
| CPU par nœud | 40 physiques (`NCPU_DDF = NCPU_killms = 40` dans le cfg) |

#### Sortie — sacct

| Champ | Valeur |
| --- | --- |
| state | `COMPLETED` |
| exit_code | `0:0` |
| elapsed | `1-01:58:25` |
| elapsed_s | 93 505 |
| maxrss_gib | 681,94 Gio (valeur `sacct` du step sur 3 rangs ; ~227,3 Gio par rang/nœud) |
| averss_gib | 666,52 Gio (~222,2 Gio par rang/nœud) |
| total_cpu_s | 6 723 544 s |
| cpu_capacity_threads | 120 (3 × 1 × 40) |
| cpu_cores_avg | 71,91 (23,97 par nœud) |
| cpu_efficiency_pct | 59,92 % |
| energy_j | 63 085 447 J (63,09 MJ, 17,52 kWh ; 0,67 kW en moyenne sur 93 505 s) |

Les deux images restaurées finales sont `image_full_ampphase_di_m.NS.app.restored.fits` et
`image_full_ampphase_di_m.NS.int.restored.fits` (392 Mio chacune) ; aucun `Traceback`
n'apparaît dans `logs/`, et le smoke check contre `tests/data/smoke_reference_lotss.json`
est `PASS` (mean 6,3565e-06 vs 6,2951e-06 ; std rel 2,86 % ; p1/p99 abs
4,6e-07/4,71e-07 ; max rel 3,50 %).

#### Sortie — Taille du répertoire de données

Total `du -sb` : **1 055,43 Gio** (`1 133 256 260 000` octets ; `du -sh` arrondit à 1,1 To).

| Poste | Taille | Détail |
| --- | ---: | --- |
| MS après exécution | 472,13 Gio | 24 répertoires `.ms` (133 Gio à l'extraction ; colonnes/solutions ajoutées par le pipeline) |
| Cache DDFacet | 261,15 Gio | 51 répertoires `*.ddfcache` |
| `SOLSDIR` | 173,13 Gio | solutions et produits d'étalonnage |
| Images FITS intermédiaires | 133,68 Gio | 339 fichiers `*.fits` hors images restaurées finales |
| Images restaurées finales | 0,76 Gio | 2 fichiers (392 Mio chacune) |
| Solutions `.npz` | 13,98 Gio | `DDS*_merged.npz` / `*_smoothed.npz` |
| CSV de monitoring | 0,14 Gio | 9 fichiers : 3 `DDF_monitor`, 3 `DDF_io_monitor`, 3 `DDF_register` |
| Logs | 0,12 Gio | `logs/` |
| Autres | 0,34 Gio | DicoModel, parset, fichiers de contrôle |

#### Sortie — Profil mémoire et I/O

![Monitoring CPU, mémoire et I/O du run LoTSS 3 nœuds sur Jean Zay](/images/ddf-pipeline/figures/lotss-big-jean-zay-3nodes.png)

Généré par `MemMonitor.py --Mode PlotOnce:3` depuis une copie anonymisée des CSV de
monitoring (hôtes remplacés par `node0`…`node2` ; les CSV bruts restent dans le répertoire
de run). De haut en bas : CPU par nœud (rang 0, médiane et bande 10–90 % des autres),
mémoire par nœud et I/O agrégé.

### Run 6 — Jean Zay, 24 nœuds, 1 rang MPI/nœud

#### Entrée — Configuration SLURM

| Champ | Valeur |
| --- | --- |
| machine | Jean Zay (cpu_p1) |
| partition | cpu_p1 |
| date | 2026-12-27 |
| jobid | 492069 |
| lanceur | `slurm/jean-zay-big.slurm` |
| nœuds | 24 |
| ntasks_per_node | 1 |
| cpus_per_task | 40 |
| threads_per_core | 1 |
| exclusive | true |
| time_limit | 09:00:00 |
| CPU par nœud | 40 physiques (`NCPU_DDF = NCPU_killms = 40` dans le cfg) |

#### Sortie — sacct

| Champ | Valeur |
| --- | --- |
| state | `COMPLETED` |
| exit_code | `0:0` |
| elapsed | `06:05:40` |
| elapsed_s | 21 940 |
| maxrss_gib | 664,20 Gio (valeur `sacct` du step sur 24 rangs ; ~27,68 Gio par rang/nœud) |
| averss_gib | 648,57 Gio (~27,02 Gio par rang/nœud) |
| total_cpu_s | 6 664 149 s |
| cpu_capacity_threads | 960 (24 × 1 × 40) |
| cpu_cores_avg | 303,74 (12,66 par nœud) |
| cpu_efficiency_pct | 31,64 % |
| energy_j | 95 600 313 J (95,60 MJ, 26,56 kWh ; 4,36 kW en moyenne sur 21 940 s) |

Les deux images restaurées finales sont `image_full_ampphase_di_m.NS.app.restored.fits` et
`image_full_ampphase_di_m.NS.int.restored.fits` (392 Mio chacune) ; aucun `Traceback`
n'apparaît dans `logs/`, et le smoke check contre `tests/data/smoke_reference_lotss.json`
est `PASS` (mean 6,3379e-06 vs 6,2951e-06 ; std rel 1,23 % ; p1/p99 abs
8,47e-07/1,02e-06 ; max rel 1,11 %).

#### Sortie — Taille du répertoire de données

Total `du -sb` : **1 637,15 Gio** (`1 757 878 030 686` octets ; `du -sh` arrondit à 1,6 To).

| Poste | Taille | Détail |
| --- | ---: | --- |
| MS après exécution | 472,13 Gio | 24 répertoires `.ms` (133 Gio à l'extraction ; colonnes/solutions ajoutées par le pipeline) |
| Cache DDFacet | 844,20 Gio | 72 répertoires `*.ddfcache` |
| `SOLSDIR` | 171,67 Gio | solutions et produits d'étalonnage |
| Images FITS intermédiaires | 133,68 Gio | 339 fichiers `*.fits` hors images restaurées finales |
| Images restaurées finales | 0,76 Gio | 2 fichiers (392 Mio chacune) |
| Solutions `.npz` | 13,98 Gio | `DDS*_merged.npz` / `*_smoothed.npz` |
| CSV de monitoring | 0,26 Gio | 72 fichiers : 24 `DDF_monitor`, 24 `DDF_io_monitor`, 24 `DDF_register` |
| Logs | 0,12 Gio | `logs/` |
| Autres | 0,35 Gio | DicoModel, parset, fichiers de contrôle |

#### Sortie — Profil mémoire et I/O

![Monitoring CPU, mémoire et I/O du run LoTSS 24 nœuds sur Jean Zay](/images/ddf-pipeline/figures/lotss-big-jean-zay-24nodes.png)

Généré par `MemMonitor.py --Mode PlotOnce:3` depuis une copie anonymisée des CSV de
monitoring (hôtes remplacés par `node0`…`node23` ; les CSV bruts restent dans le répertoire
de run). De haut en bas : CPU par nœud (rang 0, médiane et bande 10–90 % des autres),
mémoire par nœud et I/O agrégé.

## Adastra

### Comparaison 6×1 vs 6×2 (LoTSS big)

![Comparaison temps, mémoire, efficacité CPU et énergie pour les deux runs LoTSS 6 nœuds](/images/reports/lotss-6nodes-comparison.svg)

| Run | Temps écoulé | Efficacité CPU | Cœurs moyens | MaxRSS/rang | Énergie |
| --- | ---: | ---: | ---: | ---: | ---: |
| 6 nœuds × 1 rang | 07:38:36 | 21,27 % | 245,1 | 209,15 Gio | 66,90 MJ |
| 6 nœuds × 2 rangs | 05:12:43 | 28,32 % | 326,2 | 139,21 Gio | 48,66 MJ |

Les deux exécutions Adastra ont passé le smoke check LoTSS ; seules les mesures validées sont
publiées ici.

### Montée en charge Adastra (1 rang/nœud)

![Temps, efficacité CPU, cœurs moyens et énergie pour les runs Adastra validés à 1 rang/nœud](/images/reports/lotss-adastra-scaling.svg)

| Run | Temps écoulé | Efficacité CPU | Cœurs moyens | MaxRSS/rang | Énergie |
| --- | ---: | ---: | ---: | ---: | ---: |
| 6 nœuds × 1 rang | 07:38:36 | 21,27 % | 245,1 | 209,15 Gio | 66,90 MJ |
| 12 nœuds × 1 rang | 05:00:49 | 16,25 % | 374,3 | 201,56 Gio | 82,12 MJ |

### Run 1 — Adastra, 6 nœuds, 1 rang MPI/nœud

#### Entrée — Configuration SLURM

| Champ | Valeur |
| --- | --- |
| machine | Adastra (GENOA) |
| partition | genoa |
| date | 2026-12-18 |
| jobid | 6300245 |
| lanceur | `slurm/adastra.slurm` |
| nœuds | 6 |
| ntasks_per_node | 1 |
| cpus_per_task | 192 |
| threads_per_core | 1 |
| exclusive | true |
| time_limit | 17:00:00 |
| CPU par nœud | 192 physiques (`NCPU_DDF = NCPU_killms = 192` dans le cfg) |

#### Sortie — sacct

| Champ | Valeur |
| --- | --- |
| state | `COMPLETED` |
| exit_code | `0:0` |
| elapsed | `07:38:36` |
| elapsed_s | 27 516 |
| maxrss_gib | 209,15 Gio |
| averss_gib | 193,59 Gio |
| total_cpu_s | 6 743 679 s |
| cpu_capacity_threads | 1 152 (6 × 1 × 192) |
| cpu_cores_avg | 245,1 (40,85 par nœud) |
| cpu_efficiency_pct | 21,27 % |
| energy_j | 66 902 190 J (66,90 MJ, 18,58 kWh ; 2,43 kW en moyenne sur 27 516 s) |

Pour référence, l'étape `6300245.0` rapporte seule 27 510 s écoulées, 6 743 679 s CPU et
66 891 320 J ; la valeur au niveau job inclut le wrapper batch. Les deux images restaurées
finales sont `image_full_ampphase_di_m.NS.app.restored.fits` et
`image_full_ampphase_di_m.NS.int.restored.fits` (392 Mio chacune) ; aucun `Traceback`
n'apparaît dans `logs/`.

#### Sortie — Taille du répertoire de données

Total `du -sb` : **1 150,17 Gio** (`1 234 989 994 817` octets ; `du -sh` arrondit à 1,2 To).

| Poste | Taille | Détail |
| --- | ---: | --- |
| MS après exécution | 472,13 Gio | 24 répertoires `.ms` (133 Gio à l'extraction ; colonnes/solutions ajoutées par le pipeline) |
| Cache DDFacet | 355,94 Gio | 6 répertoires `big-mslist.txt.rank_*.ddfcache` |
| `SOLSDIR` | 173,13 Gio | solutions et produits d'étalonnage |
| Images FITS intermédiaires | 133,68 Gio | 339 fichiers `*.fits` hors images restaurées finales |
| Images restaurées finales | 0,76 Gio | 2 fichiers (392 Mio chacun) |
| Solutions `.npz` | 13,98 Gio | `DDS*_merged.npz` / `*_smoothed.npz` |
| CSV de monitoring | 0,09 Gio | 18 fichiers : 6 `DDF_monitor`, 6 `DDF_io_monitor`, 6 `DDF_register` |
| Logs | 0,13 Gio | `logs/` |
| Autres | 0,34 Gio | DicoModel, parset, fichiers de contrôle |

#### Sortie — Profil mémoire et I/O

![Monitoring CPU, mémoire et I/O du run LoTSS 6 nœuds](/images/ddf-pipeline/figures/lotss-big-adastra-6nodes.png)

Généré par `MemMonitor.py --Mode PlotOnce:3` depuis une copie anonymisée des CSV de
monitoring (hôtes remplacés par `node0`…`node5` ; les CSV bruts restent dans le répertoire de
run). De haut en bas : CPU par nœud (rang 0, médiane et bande 10–90 % des autres), mémoire par
nœud et I/O agrégé.

### Run 2 — Adastra, 6 nœuds, 2 rangs MPI/nœud

#### Entrée — Configuration SLURM

| Champ | Valeur |
| --- | --- |
| machine | Adastra (GENOA) |
| partition | genoa |
| date | 2026-12-20 |
| jobid | 6324418 |
| lanceur | `slurm/adastra.slurm` |
| nœuds | 6 |
| ntasks_per_node | 2 |
| cpus_per_task | 96 |
| threads_per_core | 1 |
| exclusive | true |
| time_limit | 10:00:00 |
| CPU par nœud | 192 physiques (`NCPU_DDF = NCPU_killms = 96` par rang dans le cfg) |

#### Sortie — sacct

| Champ | Valeur |
| --- | --- |
| state | `COMPLETED` |
| exit_code | `0:0` |
| elapsed | `05:12:43` |
| elapsed_s | 18 763 |
| maxrss_gib | 139,21 Gio par rang |
| averss_gib | 129,79 Gio par rang |
| total_cpu_s | 6 120 374 s |
| cpu_capacity_threads | 1 152 (6 × 2 × 96) |
| cpu_cores_avg | 326,2 (54,37 par nœud) |
| cpu_efficiency_pct | 28,32 % |
| energy_j | 48 662 850 J (48,66 MJ, 13,52 kWh ; 2,59 kW en moyenne sur 18 763 s) |

Les deux images restaurées finales sont présentes (392 Mio chacune), aucun `Traceback`
n'apparaît dans `logs/`, et le smoke check manuel contre
`tests/data/smoke_reference_lotss.json` est `PASS` (mean 6.3313e-06 vs 6.2951e-06, abs
3.62e-08 ; std rel 1,93 % ; p1/p99 abs 1.12e-06 ; max rel 3,28 %).

#### Sortie — Taille du répertoire de données

Total `du -sb` : **1 310,31 Gio** (`1 406 930 020 794` octets ; `du -sh` arrondit à 1,3 To).

| Poste | Taille | Détail |
| --- | ---: | --- |
| MS après exécution | 472,13 Gio | 24 répertoires `.ms` |
| Cache DDFacet | 516,47 Gio | 60 répertoires `*.ddfcache` |
| `SOLSDIR` | 172,76 Gio | solutions et produits d'étalonnage |
| Images FITS intermédiaires | 133,68 Gio | 339 fichiers `*.fits` hors images restaurées finales |
| Images restaurées finales | 0,76 Gio | 2 fichiers (392 Mio chacun) |
| Solutions `.npz` | 13,98 Gio | `DDS*_merged.npz` / `*_smoothed.npz` |
| CSV de monitoring | 0,06 Gio | 24 fichiers : 6 `DDF_monitor`, 6 `DDF_io_monitor`, 12 `DDF_register` |
| Logs | 0,13 Gio | `logs/` |
| Autres | 0,34 Gio | DicoModel, parset, fichiers de contrôle |

#### Sortie — Profil mémoire et I/O

![Monitoring CPU, mémoire et I/O du run LoTSS 6 nœuds × 2 rangs](/images/ddf-pipeline/figures/lotss-big-adastra-6nodes-2rank.png)

Généré par `MemMonitor.py --Mode PlotOnce:3` depuis une copie anonymisée des CSV de
monitoring (hôtes remplacés par `node0`…`node5`).

### Run 7 — Adastra, 12 nœuds, 1 rang MPI/nœud

#### Entrée — Configuration SLURM

| Champ | Valeur |
| --- | --- |
| machine | Adastra (GENOA) |
| partition | genoa |
| date | 2026-12-31 |
| jobid | 6334097 |
| lanceur | `slurm/adastra.slurm` |
| nœuds | 12 |
| ntasks_per_node | 1 |
| cpus_per_task | 192 |
| threads_per_core | 1 |
| exclusive | true |
| time_limit | 13:00:00 |
| CPU par nœud | 192 physiques (`NCPU_DDF = NCPU_killms = 192` dans le cfg) |

#### Sortie — sacct

| Champ | Valeur |
| --- | --- |
| state | `COMPLETED` |
| exit_code | `0:0` |
| elapsed | `05:00:49` |
| elapsed_s | 18 049 |
| maxrss_gib | 201,56 Gio |
| averss_gib | 184,94 Gio |
| total_cpu_s | 6 755 958 s |
| cpu_capacity_threads | 2 304 (12 × 1 × 192) |
| cpu_cores_avg | 374,3 (31,19 par nœud) |
| cpu_efficiency_pct | 16,25 % |
| energy_j | 82 117 807 J (82,12 MJ, 22,81 kWh ; 4,55 kW en moyenne sur 18 049 s) |

Les deux images restaurées finales sont `image_full_ampphase_di_m.NS.app.restored.fits`
et `image_full_ampphase_di_m.NS.int.restored.fits` (392 Mio chacune) ; aucun `Traceback`
n'apparaît dans `logs/`, et le smoke check contre `tests/data/smoke_reference_lotss.json`
est `PASS` (mean 6.3188e-06 vs 6.2951e-06, abs 2.37e-08 ; std 0.0013145 vs 0.0013136,
rel 0,06 % ; p1/p99 abs 2.65e-06/2.73e-06 ; max rel 2,43 %).

#### Sortie — Taille du répertoire de données

Total `du -sb` : **1 305,81 Gio** (`1 402 104 287 875` octets ; `du -sh` arrondit à 1,3 To).

| Poste | Taille | Détail |
| --- | ---: | --- |
| MS après exécution | 472,13 Gio | 24 répertoires `.ms` (133 Gio à l'extraction ; colonnes/solutions ajoutées par le pipeline) |
| Cache DDFacet | 511,91 Gio | 60 répertoires `*.ddfcache` |
| `SOLSDIR` | 172,76 Gio | solutions et produits d'étalonnage |
| Images FITS intermédiaires | 133,68 Gio | 339 fichiers `*.fits` hors images restaurées finales |
| Images restaurées finales | 0,76 Gio | 2 fichiers (392 Mio chacun) |
| Solutions `.npz` | 13,98 Gio | `DDS*_merged.npz` / `*_smoothed.npz` |
| CSV de monitoring | 0,11 Gio | 36 fichiers : 12 `DDF_monitor`, 12 `DDF_io_monitor`, 12 `DDF_register` |
| Logs | 0,13 Gio | `logs/` |
| Autres | 0,35 Gio | DicoModel, parset, fichiers de contrôle |

#### Sortie — Profil mémoire et I/O

Pic mémoire surveillé par nœud : **169,4–189,9 Gio** (moyenne 180,4 Gio), sur
`DDF_monitor` ; les CSV bruts restent dans le répertoire de run.

### Run 8 — Jean Zay, 1 nœud, 1 rang MPI/nœud (deux jobs)

#### Entrée — Configuration SLURM

| Champ | Valeur |
| --- | --- |
| machine | Jean Zay (cpu_p1) |
| partition | cpu_p1 |
| date | 2026-12-29 (job 1), 2027-01-01 (job 2) |
| jobid | 533885 (job 1, TIMEOUT) + 774434 (job 2, reprise) |
| lanceur | `slurm/jean-zay-big.slurm` |
| nœuds | 1 |
| ntasks_per_node | 1 |
| cpus_per_task | 40 |
| threads_per_core | 1 |
| exclusive | true |
| time_limit | 71:00:00 (job 1), 100:00:00 (job 2) |
| CPU par nœud | 40 physiques (`NCPU_DDF = NCPU_killms = 40` dans le cfg) |

#### Sortie — sacct

| Champ | Valeur |
| --- | --- |
| state | job 1 `TIMEOUT` ; job 2 `COMPLETED` |
| exit_code | job 1 `0:0` (TIMEOUT) ; job 2 `0:0` |
| elapsed | `71:00:00 + 03:37:15 = 74:37:15` |
| elapsed_s | 255 600 + 13 035 = 268 635 |
| maxrss_gib | 692,80 Gio (job 1) / 328,81 Gio (job 2) — anomalie d'agrégat `sacct`, pas physique |
| averss_gib | 692,80 Gio (job 1) / 328,81 Gio (job 2) |
| total_cpu_s | 6 803 139 s (steps `.0` : 6 418 689 + 384 450 s) |
| cpu_capacity_threads | 40 (1 × 1 × 40) |
| cpu_cores_avg | 25,3 |
| cpu_efficiency_pct | 63,31 % |
| energy_j | 62 660 509 J (62,66 MJ, 17,41 kWh ; 0,233 kW en moyenne sur 268 635 s) |

Le run 1 nœud a été exécuté en deux jobs : le premier (`533885`) a atteint la limite
de 71 h et a été annulé ; le second (`774434`) a repris le répertoire existant et
terminé en `03:37:15`. Le temps écoulé, l'efficacité CPU et l'énergie agrègent les
deux jobs ; le pic mémoire est le maximum des deux tentatives. Les deux images
restaurées finales sont `image_full_ampphase_di_m.NS.app.restored.fits` et
`image_full_ampphase_di_m.NS.int.restored.fits` (392 Mio chacune) ; aucun `Traceback`
n'apparaît dans `logs/`, et le smoke check contre `tests/data/smoke_reference_lotss.json`
est `PASS` (mean 6.3711e-06 vs 6.2951e-06, abs 7.6e-08 ; std rel 3,11 % ; p1/p99 abs
1.73e-06/2.27e-06 ; max rel 2,94 %).

#### Sortie — Taille du répertoire de données

Total `du -sb` : **1 002,72 Gio** (`1 076 665 846 876` octets ; `du -sh` arrondit à 1,0 To).

| Poste | Taille | Détail |
| --- | ---: | --- |
| MS après exécution | 472,13 Gio | 24 répertoires `.ms` (133 Gio à l'extraction ; colonnes/solutions ajoutées par le pipeline) |
| Cache DDFacet | 208,41 Gio | 26 répertoires `*.ddfcache` |
| `SOLSDIR` | 173,13 Gio | solutions et produits d'étalonnage |
| Images FITS intermédiaires | 133,68 Gio | 339 fichiers `*.fits` hors images restaurées finales |
| Images restaurées finales | 0,76 Gio | 2 fichiers (392 Mio chacun) |
| Solutions `.npz` | 13,98 Gio | `DDS*_merged.npz` / `*_smoothed.npz` |
| CSV de monitoring | 0,13 Gio | 6 fichiers : 2 `DDF_monitor`, 2 `DDF_io_monitor`, 2 `DDF_register` |
| Logs | 0,16 Gio | `logs/` |
| Autres | 0,34 Gio | DicoModel, parset, fichiers de contrôle |

Inodes : `find | wc -l` = `du --inodes -s` = **6 163** entrées
(5 386 fichiers, 561 répertoires, 216 liens symboliques).

#### Sortie — Profil mémoire et I/O

Pic `DDF_monitor` par nœud : **62,69 Gio** (job `533885`, `r2i7n29`) et **57,16 Gio**
(job `774434`, `r1i6n7`) ; maximum sur les deux jobs **62,7 Gio/nœud**. `memTotal`
vaut 186,78 Gio ; le swap reste à 0. Les CSV bruts restent dans le répertoire de run.

*Version anglaise : [Run reports — LoTSS big](/reports/lotss-big).*
