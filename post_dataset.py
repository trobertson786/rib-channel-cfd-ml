"""post_dataset.py - Project 478: collect results for every finished dataset case into dataset/results.csv.
Convergence flags from the monitor file: iterations used (cap 3000 + 100) and the drift of T_w over the
last 100 iterations relative to (T_w - T_b). Steady/converged if drift < 1e-4 and the cap was not hit.
usage: python post_dataset.py   (safe to re-run; skips cases already processed)"""
import csv, json, subprocess, sys
from pathlib import Path
D = Path("dataset"); rows = list(csv.DictReader(open(D/"cases.csv"))); out = []
(D/"plots").mkdir(exist_ok=True)
for r in rows:
    n = r["name"]; base = D/f"{n}_post"; res = D/f"{n}_post_results.json"
    if not Path(str(base)+".dat.h5").exists(): continue
    if not res.exists():
        subprocess.run([sys.executable, "post_rib.py", str(base), r["P_mm"], r["e_mm"], r["w_mm"], r["xr_mm"], "2",
                        str(D/"plots"), str(D), r["bulk_x_mm"]], check=True, capture_output=True)
    j = json.load(open(res))
    mon = [l.split() for l in open(D/f"{n}_monitors.out") if l[:1].isdigit()]
    it = int(float(mon[-1][0])); T = [float(m[1]) for m in mon]
    drift = abs(T[-1] - T[-101])/(j["Tw_heated_all"] - j["Tb_cells_midcolumn"]) if len(T) > 101 else 1
    out.append(dict(name=n, split=r["split"], eH=r["eH"], we=r["we"], se=r["se"], Pe=r["Pe"], e_mm=r["e_mm"], w_mm=r["w_mm"], P_mm=r["P_mm"],
                    cells=r["cells"], iterations=it, Tw_drift_rel=drift, converged=int(it < 3100 and drift < 1e-4),
                    Nu=j["Nu_all"], Nu_floor=j["Nu_floor"], fRe=j["fRe"], f=j["f"], Nu_ratio=j["Nu_over_Nu0"], f_ratio=j["f_over_f0"], eta=j["eta"],
                    dpdx=j["dpdx_Pa_per_m"], reattach_mm=";".join(f"{x:.3f}" for x in j.get("floor_shear_sign_changes_mm", []))))
if out:
    with open(D/"results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
print(f"{len(out)} cases processed, {sum(o['converged'] for o in out)} converged/steady")
