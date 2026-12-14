# Project 478 – CFD run log

## Stage A – Set-up (4 Nov 2026)

**Environment**
- Ansys Student 2026 R1 (v261), Workbench + Fluent, Windows laptop (theorobertsondell)
- Student licence: the cell/node limit is far above what the 2D models here need

**Problems met**
1. Workbench window looked blank. The Workbench logs showed every launch had started normally with no errors (project created, add-ins loaded). The cause was the window being placed almost entirely off-screen, probably a position remembered from another display or virtual desktop. Fix: window menu (Alt+Space) > Maximise. No settings were changed.
2. C:\CFD\478 could not be created: writing to the root of C: needs admin rights. With Theo's approval, the project went to the existing folder:
   `OneDrive - University of Leeds\year 3 Mech Eng\Computation and Structural\DISSERTATION\CFD MODELS\`
   - Risk: this folder is synced by OneDrive. Syncing during a Fluent solve can lock or corrupt files. Pause OneDrive while solving, or move the project to a non-synced folder later.
3. A standalone Fluent session (2D dp) and a duplicate Workbench were already open from earlier. Fluent was minimised but left untouched.

**A1** New project saved as `CFD MODELS\rib478.wbpj` (title bar reads "rib478 - Workbench").
**A2** Added an Analysis Systems > Fluid Flow (Fluent) system and renamed it `case01_smooth`. Cells: Geometry, Mesh, Setup, Solution, Results, all unfulfilled (?). Project saved.

**Fixed inputs agreed so far**
| Quantity | Value | Status |
|---|---|---|
| H | 2 mm | Theo asked to double-check against the literature |
| Dh = 2H | 4 mm | |
| Re (on Dh) | 500 | to double-check |
| U = Re·μ/(ρ·Dh) | 500 × 1.003e-3 / (998.2 × 0.004) = 0.1256 m/s | |
| ṁ′ = ρ·U·H | 998.2 × 0.1256 × 0.002 = 0.2507 kg/(s·m) | |
| q | 10,000 W/m² | to double-check |
| L (smooth module) | 20 mm | to double-check |
| Rib heating | fluid-only; rib faces belong to heated_wall; flux scaled so total heat per module = q × module length; h based on projected area | decided 4 Nov |
| Rib e, w, P | ranges to come from the literature | open |

**CHECKPOINT A reached.** Theo approved ("do what is best, continue").

**Project moved out of OneDrive** (4 Nov, 16:14): Save As to `C:\Users\theof\Documents\CFD_478\rib478.wbpj`, a local folder that doesn't sync. The OneDrive copy in `DISSERTATION\CFD MODELS\` is an early, empty copy (only system case01_smooth, no geometry). It was left in place, not deleted.

## Stage B – Smooth channel (validation case)

**Inputs check (literature, 4 Nov):** For fully developed laminar flow, Nu and f·Re are independent of q, H and Re, so the validation is unaffected by these choices. H = 2 mm sits in the mini-channel range used for cold plates. Microchannel heat sinks typically use 0.1–0.5 mm channels, e.g. Savino et al., *Fluids* 2026, 11(11), 276: 0.1 × 0.2 mm channels, Re 100–400, ribs at 25–100 % of channel height, pitch 0.2–0.4 mm. The values are kept as planned. Expected wall–bulk ΔT = q·Dh/(Nu·k) = 10,000 × 0.004 / (5.385 × 0.6) ≈ 12.4 K, and the bulk rise per 20 mm module ≈ q·L/(ṁ′·cp) = 10,000 × 0.02 / (0.2507 × 4182) ≈ 0.19 K. Both are small, so the constant-property assumption is reasonable.

**B1 Geometry (DesignModeler)**
- Geometry cell properties: Analysis Type = **2D**; Named Selections transfer = on, with the key cleared so all selections transfer.
- Units mm. Sketch1 on XYPlane: rectangle from the origin. Dimensions H1 = 20 mm (length), V3 = 2 mm (height).
- Concept > Surfaces From Sketches gives 1 surface body, area 40 mm² ✓. Renamed `fluid`, set to **Fluid**.
- Design parameters: `L_module` = 20 mm (H1) and `H_channel` = 2 mm (V3). The Parameter Set was created in Workbench.

**B2 Named selections (Meshing).** All are rule-based (Worksheet), so they survive geometry changes in the later parametric runs. Picking edges by mouse was unreliable in this session, which is why rules were used.
| Name | Rule | Result |
|---|---|---|
| periodic_in | Edge, Location X = 0 m | 1 edge, 2 mm |
| periodic_out | Edge, Location X = 0.02 m | 1 edge |
| heated_wall | Edge, Location Y = 0 m | 1 edge (bottom) |
| top_wall | Edge, Location Y = 0.002 m | 1 edge (top) |
| fluid | Body, Name = fluid | 1 body |

**B3 Mesh (Ansys Meshing)**
- Physics preference CFD, solver preference Fluent.
- Face Meshing on the fluid face: Mapped = Yes, Method = Quadrilaterals.
- Edge Sizing on periodic_in + periodic_out: 20 divisions; bias "fine at both ends" (smooth transition), growth rate **1.08** (≤ 1.1 ✓); capture curvature No; blend to neighbours No. Both edges carry the identical control, so the node distributions match.
- Edge Sizing 2 on heated_wall + top_wall: 100 divisions, no bias; capture curvature No; blend to neighbours No.
  - Problem: the first attempt (blend to neighbours = Yes) gave 105 × 20 = 2,100 cells. With blending off it gave exactly 100 × 20.
- **Result: 2,000 quad cells, 2,121 nodes.** Quality to be checked in Fluent (B4).
- Approximate sizes: Δx = 0.2 mm. Wall-normal: smallest Δy = 2 mm × (r − 1) / (2(r¹⁰ − 1)) with r = 1.08, ≈ 0.069 mm at the walls and ≈ 0.14 mm at the centre. Maximum aspect ratio ≈ 0.2 / 0.069 ≈ 2.9 (to confirm in Fluent).
- Mesh cell updated in Workbench ✓; project saved.

**Housekeeping:** A Mechanical Scripting tab was open in Meshing with a script ("New Script 1") that writes model info to a file in Documents. It was not written in this session and was not run or changed. A second, empty Workbench window was opened by mistake at 17:03 and will be closed without saving.

**Mesh backup:** `Documents\CFD_478\case01_smooth_mesh_v1.msh` is a copy of `rib478_files\dp0\FFF\MECH\FFF.msh` (Fluent mesh format, 100,889 bytes, written by Ansys Meshing), made for the standalone Fluent route.

**B4 – Problem: Fluent would not start from Workbench (diagnosed 17:16–17:20)**
- Workbench error at 17:16:10: "The FLUENT application failed to validate the connection."
- Root cause, from `%TEMP%\.ansys\licdebug...FLUENT.261.out`: at 17:11:17 the request was DENIED with `cfd_solve_level2` – "Maximum licensed number of demo users already reached". **Ansys Student allows only one Fluent session at a time.** An empty standalone Fluent session (PID 16480, open since before this session, on virtual Desktop 2) was holding the licence.
- Fix: that session had no case or mesh loaded and was exited with `/exit`. The licence log shows CLIENT_EXIT at 17:18:12. Fluent then launched from Workbench (2D, double precision, 1 process) and loaded the mesh ✓.
- **Remaining issue:** the Fluent window launched from Workbench is reported to the remote-control tools as an "unidentified app", so it cannot take Claude's input. Standalone Fluent can.
- **Decision (pending Theo closing the windows):** keep geometry, named selections, mesh and parameters in Workbench. Solve in **standalone Fluent**, reading `case01_smooth_mesh_v1.msh`, driven by TUI commands recorded in `theo_case01.jou`. What's lost is the Workbench Parameter Set ↔ Fluent output link; for the design study, use journals or PyFluent instead.
- Housekeeping: further extra empty Workbench windows (and one empty standalone Mechanical start screen) were opened by mistake via "open application". The Mechanical one was closed; Theo is asked to close any remaining "Unsaved Project – Workbench" without saving.

## Status at end of 4 Nov 2026 (17:24)
| Item | Status |
|---|---|
| Stage A (A1, A2, Checkpoint A) | Done |
| B1 geometry, B2 named selections, B3 mesh | Done, saved in rib478.wbpj (17:04) |
| B4–B9 (Fluent check, setup, solve, Nu/f·Re, validation) | Not started |
| Stages C, D | Not started |
| theo_case01.jou | Not started (begins at Fluent setup) |

**Next session:** Theo closes the Workbench-launched Fluent and any extra Workbench windows → open standalone Fluent 2D double precision → start the journal → read `case01_smooth_mesh_v1.msh` → B4 mesh check.

---
## Session 8 Nov 2026 – Stage B solved (standalone Fluent, journal-driven)

**Set-up notes**
- On 4 Nov the session ended because the remote link dropped. Fluent's licence log shows it closed at 17:47; a menu click most likely hit File > Exit. Nothing was lost, because all set-up lives in journal files.
- Display: with the MAG 244C external monitor attached, Fluent's GUI drew blank or partial panels; mixed display scaling is the likely cause. **Fluent must run on the laptop screen.**
- Method: the Fluent console doesn't accept Enter from remote control, so every step was written as a journal in `Documents\CFD_478` and run with File > Read > Journal. Results were read from Fluent's auto-transcript (`fluent-20261108-122136-29412.trn`).
- All commands run are combined in **`theo_case01.jou`**. The probe journals (`p3probe*.jou`) only listed prompts and changed no settings, apart from setting the periodic defaults that were then overwritten.

**B4 mesh check (Fluent)**: 2,000 quad cells, 4,120 faces, 2,121 nodes. Domain 0–0.020 × 0–0.002 m; total area 4.000e-5 m². Minimum orthogonal quality **1.000** (needs > 0.1 ✓). Maximum skewness 0 for rectangular cells (needs < 0.9 ✓). Maximum aspect ratio **3.065**. Smallest wall-normal cell 6.903e-5 m, matching the design (6.903e-5 m).

**B5 set-up**
| Item | Setting |
|---|---|
| Solver | 2D planar, double precision, pressure-based, steady, laminar, energy on |
| Fluid | water-liquid (database), constant properties: ρ = 998.2 kg/m³, cp = 4182 J/(kg·K), k = 0.6 W/(m·K), μ = 0.001003 kg/(m·s) → **Pr = μ·cp/k = 6.991** |
| Periodic | periodic_in / periodic_out translational pair; Fluent computed translation (0.020, 0) m |
| Periodic flow | mass flow **0.25075 kg/s per m depth**; dp/dx initial guess 378 Pa/m; relaxation 0.5; upstream bulk T 300 K; direction (1, 0) |
| heated_wall | heat flux **10,000 W/m²**, no slip (wall material aluminium is irrelevant: zero thickness) |
| top_wall | heat flux 0 W/m² (adiabatic), no slip |
| Case files | `case01_smooth_v1_setupA.cas.h5` (before periodic flow), `case01_smooth_v1.cas.h5` (initialised) |

**B6 methods** (Fluent 2026 R1 defaults, confirmed by /report/summary): Coupled pressure–velocity (pseudo-time); pressure second order; momentum and energy second-order upwind. Hybrid initialisation ("no inlets & no outlets", initialised with constant parameters).

**B7 convergence**
- Residual criteria: continuity, x-velocity and y-velocity 1e-6; energy 1e-9. **All met at iteration 2008.** The run then continued to 2308 with stopping disabled.
- Final residuals: continuity 2.3e-12, x-velocity 5.3e-17, y-velocity 5.1e-18, energy 2.6e-10.
- Monitors (`case01_smooth_v1_monitors.out`):
  - Area-averaged heated-wall temperature: 312.43411 K at iteration 2000 → 312.43484 K at 2308, a change of 0.0007 K (0.006 % of ΔT_w−b).
  - Wall shear on heated_wall and top_wall: both 0.37577707 Pa, unchanged from about iteration 800.
- dp/dx monitor: in fully developed flow, a force balance gives dp/dx = (τ_bottom + τ_top)/H, so wall shear on both walls serves as the periodic pressure-gradient monitor. Fluent's own periodic pressure gradient, read back afterwards, is **−375.7771 Pa/m**, matching 2 × 0.3757771 / 0.002 = 375.7771 Pa/m exactly.
- Plots: `case01_plots\case01_smooth_v1_residuals.png` and `case01_plots\case01_smooth_v1_monitors.png`, made from the transcript and monitor file. The mesh figure `case01_plots\case01_smooth_v1_mesh.png` was rebuilt from the Meshing controls; its wall Δy = 6.903e-5 m matches Fluent's minimum face area.
- Saved: **`case01_smooth_v1_run1.cas.h5` / `.dat.h5`**.

**B8 post-processing** (Fluent's Surface Nusselt Number was NOT used)
| Quantity | Value | Source |
|---|---|---|
| Mass flow | 0.25075 kg/s per m | midline and periodic_in ✓ |
| Bulk velocity U | 0.12560108 m/s | area-averaged x-velocity on midline |
| Re = ρ·U·Dh/μ | 500.00 | calculated |
| T_wall,avg (heated_wall) | 312.43484 K | area-weighted average |
| T_bulk at x = 10 mm | **300.04419 K** | ∫ρuT dA / ∫ρu dA on line `midline` (0.01, 0)–(0.01, 0.002): 75.236081 K·kg/s ÷ 0.25075 kg/s |
| T_bulk cross-check | 300.08514 K | mean of mass-weighted T on periodic_in (299.98977 K) and periodic_out (300.18050 K) |
| Bulk rise per module | 0.19073 K (CFD) vs q·L/(ṁ·cp) = 0.19072 K | energy balance ✓ |
| Heat input | 200 W per m = q·L ✓ | integral of heat flux on heated_wall |
| h = q/(T_w − T_b) | 807.06 W/(m²·K) (line); 809.74 (cross-check) | |
| **Nu = h·Dh/k** | **5.3804** (line); 5.3982 (cross-check) | |
| dp/dx | 375.777 Pa/m | Fluent periodic read-back = wall-shear balance |
| ½ρU² | 7.87362 Pa | |
| **Fanning f = (Dh/4)(dp/dx)/(½ρU²)** | **0.047726** | |
| **f·Re** | **23.863** | |
| top_wall average T | 295.77 K | below the bulk temperature, as expected for the unheated wall of a one-sided-heated channel |

**B9 validation** (fully developed laminar flow between parallel plates, one wall at uniform flux, the other adiabatic)
| | CFD | Analytical | Error |
|---|---|---|---|
| Nu (brief method: line bulk T) | 5.3804 | 5.385 | **−0.09 %** |
| Nu (cross-check: face-zone bulk T) | 5.3982 | 5.385 | +0.25 % |
| Fanning f·Re | 23.863 | 24 | **−0.57 %** |

Both are well inside ±5 %. The two bulk-temperature methods differ by 0.041 K, because the line surface uses node-interpolated temperatures. The face-zone value uses stored face fluxes. Both are reported; Stage C (the grid-convergence (GCI) study) will show how much of the difference comes from the mesh.

**CHECKPOINT B reached – waiting for Theo's approval.**

---
## Stage C – Mesh independence (Celik et al. 2008 GCI), 8 Nov 2026 (approved Checkpoint B first)

**Meshing method:** `mesh_channel.py` writes structured ASCII Fluent meshes directly. Grading uses a continuous exponential mapping clustered to both walls, y(ξ) = (H/2)(e^{aξ'}−1)/(e^a−1) mirrored, with a = 10·ln 1.08. Every cell count is therefore geometrically similar, and ny = 20 reproduces the Ansys Meshing mesh exactly.
- **Bug found and fixed:** the first version wrote faces with the wrong handedness. Fluent's /mesh/check reported negative volumes and left-handed faces, so the node order was reversed (Fluent 2D needs c0 on the LEFT of n0→n1).
- **File-transfer issue:** the first corrected files didn't reach the laptop (a cached copy was sent), so the meshes are now generated on the laptop itself.
- **Generator verified:** the medium mesh reproduced Stage B to every reported digit (T_w 312.43484 K, ∫ρuT −75.236081 K·kg/s, τ 0.37577707 Pa).
- Journals: `theo_caseC_coarse/medium/fine.jou`, with settings identical to case01. Each saves `case01_C_<mesh>_run1` and `_post` case/data files plus `case01_C_<mesh>_monitors.out`.

| Mesh | nx × ny | N | h = (A/N)^½ [mm] | wall Δy [mm] | wall growth | min OQ | max AR | converged at |
|---|---|---|---|---|---|---|---|---|
| coarse | 75 × 15 | 1,125 | 0.18856 | 0.09325 | 1.108* | 1.00 | 3.03 | 2070 |
| medium | 100 × 20 | 2,000 | 0.14142 | 0.06903 | 1.080 | 1.00 | 3.07 | 2004 |
| fine | 130 × 26 | 3,380 | 0.10879 | 0.05262 | 1.061 | 1.00 | 3.09 | 1942 |
*Kept slightly above 1.1 to stay geometrically similar; only the coarsest GCI level is affected.

Refinement ratios: r21 = 1.300, r32 = 1.333 (both ≥ 1.3 ✓). All three meshes met every residual target (energy < 1e-9). Every case gives heat input = 200 W per m and ṁ′ = 0.25075 kg/s.

| Mesh | T_w [K] | T_b,line [K] | Nu (line) | Nu (face check) | dp/dx [Pa/m] | f·Re |
|---|---|---|---|---|---|---|
| coarse | 312.44265 | 300.04296 | 5.37648 | 5.39469 | 374.120 | 23.7578 |
| medium | 312.43484 | 300.04419 | 5.38040 | 5.39824 | 375.777 | 23.8631 |
| fine | 312.43091 | 300.04439 | 5.38219 | 5.40009 | 376.654 | 23.9187 |

**Formulas used (Celik et al. 2008):** h = (A/N)^½; r = h_coarse/h_fine. The apparent order p comes from the fixed-point iteration p = |ln|ε32/ε21| + q(p)| / ln r21, with q(p) = ln((r21^p − s)/(r32^p − s)), ε = φ_coarser − φ_finer and s = sign(ε32/ε21). Extrapolated value φ_ext = (r21^p·φ1 − φ2)/(r21^p − 1). Relative error e_a21 = |(φ1−φ2)/φ1|. GCI_fine21 = 1.25·e_a21/(r21^p − 1). Asymptotic check: GCI32/(r21^p·GCI21) ≈ 1. Script: `gci_celik.py`; data: `stageC_results.json`.

| | p | Convergence | φ_ext | e_a21 | GCI_fine21 | GCI32 | Asymptotic ratio | φ_ext vs analytical |
|---|---|---|---|---|---|---|---|---|
| **Nu (line)** | 2.50 | monotonic | **5.3841** | 0.033 % | **0.045 %** | 0.087 % | 1.000 | −0.02 % vs 5.385 |
| Nu (face) | 2.01 | monotonic | 5.4028 | 0.034 % | 0.062 % | 0.105 % | 1.000 | +0.33 % |
| **f·Re** | 1.97 | monotonic | **24.0009** | 0.233 % | **0.429 %** | 0.722 % | 1.002 | +0.004 % vs 24 |

**Reading:**
- The observed order is about 2, matching the second-order schemes used.
- The asymptotic ratios are about 1, so all three meshes are in the asymptotic range.
- The Richardson-extrapolated values land on the analytical solutions: f·Re → 24.001 and Nu → 5.384. This is strong verification of the whole set-up.
- The face-based bulk temperature extrapolates to 5.403 (+0.33 %), so the line-based bulk temperature (the brief's method) is the more accurate one. Keep the line method.

**Recommendation:** carry the **medium** resolution forward (Δx = 0.2 mm, 20 cells across H, wall Δy = 0.069 mm, growth 1.08).
- Its numerical uncertainty is GCI32 = 0.09 % (Nu) and 0.72 % (f·Re). Its error against the extrapolated values is 0.07 % (Nu) and 0.57 % (f·Re).
- It costs 2,000 cells and about 3 min per case on this laptop, which is affordable for a few-hundred-case design study.
- **Caveat:** ribs add separated flow and sharp corners, so a separate GCI check on one representative rib geometry should be repeated in Stage D before the design study.

Figure: `case01_plots\caseC_gci.png`.

**CHECKPOINT C reached – waiting for Theo's approval.**

---
## Stage D – started 8 Nov 2026 (Checkpoint C approved; brief's rib values used for the first case)
- case02 geometry: P = 4 mm, H = 2 mm, rib e = 0.4 mm, w = 0.4 mm at x = 0.8–1.2 mm (centred P/4, so the bulk line at x = 2 mm is clear of the rib).
- Heated wall = floor + rib top + 2 sides (4.8 mm). q′ = 10000·P/(P+2e) = 8333.333 W/m², heat input 40 W/m = q·P. h will be based on the projected q.
- `mesh_rib.py` (structured tensor grid with rib cells removed):
  - 3,816 cells; fluid area 7.84e-6 m² = PH − ew ✓; 0 orientation errors; heated length = P + 2e ✓; periodic nodes match ✓.
  - Wall cells 0.03 mm; maximum adjacent growth 1.096 (x), 1.065 (y); 32 cells across H − e; 12 across the rib top.
  - The first draft (14/10/40 × 10/24, growth 1.35) was rejected.
  - The cached-copy transfer problem recurred, so the mesh was generated on the laptop (sha1 verified).
- Journal `theo_case02_rib.jou` written, NOT yet run. At 13:25 the OpenAI Codex app was in front and operating the computer, so Claude stopped to avoid two agents driving Fluent at once and wrote `HANDOVER_to_ChatGPT_StageD.md`.

### Stage D – case02 solved and post-processed, 8 Nov 2026 (~13:24–14:20)
- **Run:** `theo_case02_rib.jou`, with settings identical to the validated case01 except heated_wall q′ = 8333.333 W/m².
  - Mesh check passed: min orthogonal quality 1.0, max aspect ratio 2.75, volume 7.84e-6 m².
  - Converged at iteration 3440 (continuity/momentum < 1e-6, energy < 1e-9), then ran 300 more.
  - Monitors flat: T_w changed by 0.0023 K over the last 300 iterations; wall shear constant from about iteration 400.
  - No sign of unsteadiness.
  - Files: `case02_rib_v1_run1`, `case02_rib_v1_post` (.cas/.dat.h5), `case02_rib_monitors.out`.
- **Checks:**
  - Heat-flux integral on heated_wall = 40 W/m = q·P ✓.
  - ṁ′ = 0.25075 kg/s ✓; U = 0.125601 m/s ✓.
  - Periodic-face temperature rise 0.0381 K = 40/(ṁ′c_p) ✓.
- **dp/dx:** the periodic pressure derivative is read directly from the case file (`periodic/pressure-derivative` in `case02_rib_v1_post.cas.h5`) and also shown by the console read-back: **−608.2969 Pa/m**.
  - Cross-check: net x wall force 0.0047636 N/m ÷ A_f 7.84e-6 m² = 607.6 Pa/m (−0.11 %) ✓. Of this, 51 % is rib pressure (form) drag.
  - The earlier read-back of 376.65 was a stale value from Stage C; the prompt only prints once the next journal starts.
- **New post-processing route – `post_rib.py`:** reads the Fluent .cas.h5/.dat.h5 directly (h5py, installed with pip --user) and avoids the GUI entirely.
  - It reconstructs cell centroids from the mesh and computes T_w (area-weighted over the faces), T_b (∫ρuT dy/∫ρu dy over the cell column at x = P/2), Nu, f, f·Re and the ratios.
  - It also finds floor shear sign changes and writes PNGs plus `<case>_results.json`.
  - **Verified against Fluent's own reports:** T_w 312.70763 (Fluent 312.70762), T_b 300.01071 (Fluent line 300.0107), ṁ′ 0.2507500.
  - Note: SV_WALL_SHEAR in the .dat file is the force on the fluid per face [N/m]; τ_x = −F/length.

**Results (case02, e/H = 0.2, w/e = 1, P/e = 10, Re = 500), using the analytical references Nu0 = 5.385 and f0·Re = 24:**

| Quantity | Value |
|---|---|
| T_w (all heated faces) / T_w floor only | 312.7076 / 312.6841 K |
| T_b (x = 2 mm) | 300.0107 K |
| Nu (all heated faces, projected q) | **5.2506** (floor only 5.2604) |
| dp/dx | 608.30 Pa/m |
| f / f·Re | 0.07726 / **38.629** |
| Nu/Nu0 | **0.975** (0.976 vs the CFD smooth value 5.380) |
| f/f0 | **1.610** (1.619 vs the CFD smooth value 23.86) |
| η = (Nu/Nu0)/(f/f0)^(1/3) | **0.832** (0.830 with CFD smooth references) |

**Flow structure** (`case01_plots\case02_rib_v1_post_velocity_streamlines.png`, `_temperature.png`, `_floor_profiles.png`):
- A large primary recirculation sits behind the rib. Floor shear is negative from 1.23 mm to about 4.0 mm, so **reattachment is about 2.8 mm (≈7e) behind the rib**, just before the periodic boundary.
- There is a short attached region at x = 0–0.46 mm, a corner vortex in front of the rib (0.46–0.77 mm) and small corner eddies at the rib's rear foot.
- The floor is hottest at the rib feet (≈316.7 K at the rear foot), inside the slow recirculation.
- **Interpretation:** at Re = 500 and P/e = 10 the recirculation fills most of the cavity, so the floor sits in slow reversed flow. Heat transfer therefore falls slightly below the smooth channel while pressure loss rises by 61 % (η < 1). This agrees with the low-Re laminar literature trend and is not a set-up error.

**Ribbed GCI (Celik 2008), levels 0.77 / 1.0 / 1.3:**
- Meshes: `case02_rib_e04_w04_P4_L0.77.msh` (2,265 cells, growth 1.125) and `_L1.3.msh` (6,530 cells, growth 1.074). Journal `theo_case02_gci.jou` (both runs in one journal; converged at 3591 and 3294 iterations).
- Script: `gci_celik.py` with A = 7.84e-6 m². Results: `stageD_gci_results.json`.

| | coarse 2265 | medium 3816 | fine 6530 | p | φ_ext | GCI_fine21 | GCI32 (medium) | asym. |
|---|---|---|---|---|---|---|---|---|
| Nu | 5.26811 | 5.25062 | 5.24176 | 2.69 | 5.2334 | 0.20 % | 0.41 % | 0.998 |
| f·Re | 38.5260 | 38.6288 | 38.7148 | 0.78 | 39.082 | 1.18 % | 1.47 % | 1.002 |
| η | 0.83552 | 0.83200 | 0.82998 | 2.21 | 0.8275 | 0.38 % | 0.68 % | 0.998 |

r21 = 1.308, r32 = 1.298. All converge monotonically and lie in the asymptotic range.
- The low apparent order for f·Re (0.78) is expected from the pressure singularities at the sharp rib corners.
- **Conclusion:** the level-1.0 mesh (3,816 cells) is adequate for the design study. Its numerical uncertainty is about 0.4 % on Nu, 1.5 % on f·Re and 0.7 % on η, far smaller than the design effects being studied.
- Fine-mesh reattachment ≈ 4.02 mm (0.024 mm into the next module), consistent with the medium mesh.

**Combined journal:** `theo_case02.jou` (= `theo_case02_rib.jou` + `theo_case02_gci.jou`).

**CHECKPOINT D reached – waiting for Theo's approval.**

## Stage D independent continuation check (8 Nov 2026)

- The original medium Fluent result supplies 40 W/m. Corrected the automated export to sum face heat rates directly. Coarse, medium and fine exports now each give 39.9999999984 W/m.
- Interpolated signed mass and temperature transport to x = 2.000 mm. Medium-grid T_bulk = 300.010523 K (Fluent line about 300.0107 K), Nu = 5.25054, fRe = 38.62880. Medium GCI is 0.407% for Nu and 1.465% for fRe.
- Interpolated the floor shear zero crossing across the periodic seam. Primary reattachment distance downstream of the trailing edge is 2.7853, 2.8130 and 2.8310 mm on coarse, medium and fine grids respectively. The medium-grid crossing is 0.0130 mm into the next pitch. This is an interpolated estimate.
- Continued a copy of the medium solution from iteration 3740 through 3940. Periodic dp/dx was -608.29686 Pa/m throughout at the written precision. Heated-wall temperature changed by +0.000874 K. Final scaled residuals (continuity, x momentum, y momentum, energy) were 3.38e-14, 5.39e-17, 1.40e-17, 3.38e-10. Histories are in case02_rib_dpdx_3740_3940.csv and case02_rib_continuation_3740_3940.out. This is a steady convergence check, not a transient stability test.
- Replaced fixed segment sizing for varied ribs while reproducing all original case02 grid coordinates and connectivity. Tested mesh generation only at P/e = 4, e/H = 0.5: w/P = 0.25 and 0.95 gave maximum adjacent growth of 1.109 and 1.119 with 32 cells across each gap. For the wide test the rib was centred and the bulk line explicitly set at x = 3.95 mm. prepare_rib_case.py derives the heat flux and journal line from the specified geometry. These two tests do not establish solution accuracy for other geometries.

---
## Stage D2 – faster solver, rib ranges, and the dataset (8 Nov 2026, evening)
**Speed-up (needed for the ~350-case dataset):** the energy equation was the bottleneck. The flow converges by about iteration 400, then T converges slowly under the pseudo-time step sized for the flow.
- Test 1: freeze the flow (`/solve/set/equations/flow no`) and solve T only. The answer is identical (constant properties mean one-way coupling), but there is no speed-up; it still needs ~3,440 iterations.
- Test 2: global pseudo-time with an aggressive length scale, factor 10. It converged in 205 iterations on case02, but **diverged on e = 0.2 mm, P = 2 mm** (continuity residual grew to 1e120+). Rejected.
- **Adopted:** pseudo-time for temperature only, `/solve/set/pseudo-time-method/advanced-options/temperature yes 20`, plus `/solve/set/pseudo-time-method/relaxation-factors/temperature 1`. The flow keeps Fluent's default (conservative) time step. Energy target is 1e-11, followed by 100 extra iterations as a flatness check.
  - Check on case02 (`examples/ex00_case02_check_v2`): converged at **251 iterations** (vs 3,440). T_w = 312.71011 K, Nu = 5.24951, f·Re = 38.62880, η = 0.8318. T_w drifted by 4e-5 K over the final 100 iterations.
  - **Finding:** the original 3,440-iteration run had stopped 0.0024 K short of the asymptote. Extrapolation of both runs gives T_w → 312.7100 K. The corrected baseline Nu is 5.2495 instead of 5.2506 (−0.02 %), which is negligible next to the 0.4 % GCI.
- Fluent's pseudo-time menu: `global-time-step-settings` (prompts: automatic? / length-scale method 0 aggressive, 1 conservative, 2 user / scale factor); `relaxation-factors/{body-force,density,temperature}`; `advanced-options/temperature` (prompts: enable? / scale factor). Equation names in `/solve/set/equations` are `flow` and `temperature`.
- Journal generator: `make_case_journal.py`. It uses absolute paths, because Fluent's working directory had been changed to a OneDrive folder by another session.

**Codex session (14:16–15:15):** it independently re-checked Stage D and agreed with the results. It also generalised `mesh_rib.py` (verified: it still reproduces `case02_rib_e04_w04_P4_L1.msh` byte for byte) and extended `post_rib.py` (bulk station argument, interpolation).

**Rib ranges (literature pass; approved by TR):**
- Primary source: Meharzi, Nonino, Filali & Savino (2026), *Fluids* 11(11) 276. Laminar water, Re 100–400, Fluent, periodic module. Their periodic module matched the full-length channel within 0.7 % on Nu and 1.6 % on f, which supports our periodic approach. Their performance factors were 1.04–2.40, best with tall, closely spaced ribs. Blockage 12.5–37.5 %.
- Supporting: the arXiv 2208.09683 ML surrogate study for microchannel heat sinks (LHS → ANN → NSGA-II; parameter bounds "arbitrarily chosen") and Zhang et al. 2022 (*Sci. Rep.*).
- **Design space:** e/H ∈ [0.1, 0.5], w/e ∈ [0.25, 2], s/e ∈ [2, 18] with s = P − w, so P/e spans 2.7–19.7 and P ≥ w + 2e always holds. Re = 500 fixed.

**Dataset (`make_dataset.py`, `dataset/cases.csv`):**
- 300 training cases (LHS, seed 478) and 50 held-out test cases (independent LHS, seed 479), named d001–d350.
- Rib centred at P/2; bulk station at x = (P − w)/4.
- Meshes: streamwise cells refined until max Δx ≤ 0.13 mm (the validated baseline value). Cells 1,472–14,500 (median 5,414); max adjacent growth 1.12; all orientation, area and periodic checks pass.
- Journals: `theo_dataset_batch01..14.jou` (25 cases each), all chained by `theo_dataset_ALL.jou`. Started 17:55 on 8 Nov; estimated 10–12 h.
- Post-processing: `post_dataset.py` → `dataset/results.csv`. Converged/steady flag = iterations < 3,100 and T_w drift over the last 100 iterations < 1e-4 of (T_w − T_b).

---
## 11 Nov 2026 – status + conjugate (solid copper rib) demo for the HT meeting
- The dataset master run stopped during d011 (10 cases done). Fluent then ended abnormally (process exit, 11 Nov ~10:53). The dataset is ON HOLD pending HT's answer on the rib heating model.
- **case03 (conjugate demo):** `mesh_rib_cht.py` → `case03/case03_cht_e04_w04_P4.msh`.
  - Same 3,816 fluid cells as case02, plus 144 solid cells in a `rib` zone (copper).
  - Zones: rib_interface (coupled two-sided wall, length 1.2 mm), heated_floor + heated_ribbase (y = 0, 4 mm), q = 10 kW/m² uniform (no scaling).
  - Journal `theo_case03_cht.jou`, fast settings. Converged at about 232 iterations; base T drifted <1e-6 K over the final 100.
  - Checks: Q_in = 40 W/m ✓ (floor 36 + rib base 4); heat through the rib interface 4.0 W/m. dp/dx = 608.297 Pa/m, identical to case02 because the flow is unchanged.
  - T_b = 300.00753 K. T_base,avg = 312.74045 K (floor 312.91931, rib base 311.13068), so **Nu_base = 5.236, η = 0.830**.
  - Comparison, case02 fluid-only: Nu = 5.248 (all heated faces), 5.259 (floor); η = 0.832.
  - **Reading:** with no conducting base plate, the copper rib only carries the heat applied directly under it (10 % of the total). Its effect on Nu is therefore <0.5 %; the rib runs cooler and the floor slightly hotter. Real heat-sink (fin) behaviour needs a solid base plate so heat can spread into the rib. That is the question for HT: base-plate thickness and material.
  - Figure: `case01_plots/case03_vs_case02_temperature.png`.
