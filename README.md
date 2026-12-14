# ML-enabled optimisation of a ribbed heated channel (Project 478)

Final-year individual project, Mechanical Engineering, University of Leeds (2026–27).
Supervisor: Prof Harvey Thompson.

A scripted CFD-to-machine-learning pipeline for designing the rib geometry of a 2D liquid-cooled channel, a simplified electronics cold plate. Ribs improve heat transfer (Nusselt number, Nu) but increase pressure drop (Δp). The aim is to find geometries that give the best trade-off between the two.

![Ribbed channel temperature field](interview_figures/11_ribbed_channel_temperature.png)

## Objectives

| | Objective | Status |
|---|---|---|
| O1 | Develop and validate a heat-transfer CFD model of a 2D ribbed channel | Done |
| O2 | Define the design variables; build surrogate models of Δp and Nu | Dataset pipeline built; runs in progress |
| O3 | Single-objective optimisation using the surrogates | Planned |
| O4 | Multi-objective (Pareto) optimisation for Δp and Nu | Planned |

## Pipeline

```
make_dataset.py          Latin-hypercube sampling of the rib geometry (e/H, w/e, s/e)
   └─ mesh_rib.py        structured 2D periodic mesh, written directly as a Fluent .msh
   └─ make_case_journal.py   one Fluent journal per case, grouped into batches
Fluent (batch, journal-driven)   solve each case
post_rib.py / post_dataset.py    extract Nu, f·Re, Δp/dx, efficiency η and reattachment points → dataset/results.csv
(next) surrogate models → optimisation
```

Every case runs without the Fluent GUI: geometry, mesh, solver set-up, solution and post-processing are all scripted.

## Model

- Periodic 2D module, channel height H = 2 mm, water, laminar, Re = 500 (on Dh = 2H).
- Uniform heat flux q = 10 kW/m² on the bottom wall and rib faces; top wall adiabatic.
- Design space (Latin hypercube, 350 cases): e/H ∈ [0.1, 0.5], w/e ∈ [0.25, 2], s/e ∈ [2, 18].
- Conjugate heat-transfer variant with a solid copper rib (`case03/`).

## Verification and validation

**Smooth-channel validation** against the analytical fully developed laminar solution:

| Quantity | CFD | Analytical | Error |
|---|---|---|---|
| Nu | 5.380 | 5.385 | −0.09 % |
| Fanning f·Re | 23.86 | 24 | −0.57 % |

**Mesh independence** (Grid Convergence Index, Celik et al. 2008), using three meshes:

- **Smooth channel:** GCI_fine is 0.045 % for Nu and 0.43 % for f·Re.
- **Ribbed case:** GCI_fine is about 0.2 % for Nu, with an observed order of accuracy of 2.7.

See `stageC_results.json`, `stageD_gci_results.json` and `gci_celik.py`.

## Repository layout

| Path | Contents |
|---|---|
| `mesh_channel.py`, `mesh_rib.py`, `mesh_rib_cht.py` | Mesh generators (smooth, ribbed, conjugate) |
| `make_dataset.py`, `make_case_journal.py` | Design of experiments and journal generation |
| `post_rib.py`, `post_dataset.py`, `gci_celik.py` | Post-processing and mesh-independence analysis |
| `theo_*.jou` | Fluent journals for each stage and dataset batch |
| `dataset/cases.csv` | The 350 sampled geometries |
| `case01_plots/`, `interview_figures/` | Figures |
| `run_log.md` | Full engineering log: every setting, number and decision |

Large Fluent files (meshes, case/data files, transcripts) are not stored here. They can be regenerated from the scripts and journals.

## Tools

Ansys Fluent 2026 R1 (Student), Python 3 (standard library only for meshing and DoE). AI coding assistants were used to help write the scripts and run the solver, and every step was checked and logged in `run_log.md`.
