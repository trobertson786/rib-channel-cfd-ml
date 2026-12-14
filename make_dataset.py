"""make_dataset.py - Project 478 design-of-experiments (O3).
Design variables (approved 8 Nov 2026): e/H in [0.1, 0.5], w/e in [0.25, 2], s/e in [2, 18]
where s = P - w is the gap between ribs (so P/e = w/e + s/e spans 2.25-20 and P >= w + 2e always holds,
with no rejection sampling, so the Latin hypercube stays intact). H = 2 mm, Re = 500 fixed.
Rib centred at x = P/2; bulk-temperature station in the middle of the upstream gap, x = (P - w)/4.
Mesh: mesh_rib.build with streamwise nominal counts raised until max dx <= DXMAX (validated cases ~0.13 mm).
usage: python make_dataset.py N_TRAIN N_TEST BATCH_SIZE
"""
import sys, csv, json, math, random
from pathlib import Path
from mesh_rib import build, write_msh
import mesh_rib
import make_case_journal as mcj

H, DXMAX = 2.0, 0.13e-3
BOUNDS = dict(eH=(0.1, 0.5), we=(0.25, 2.0), se=(2.0, 18.0))

def lhs(n, seed):
    rng = random.Random(seed); cols = {}
    for k, (lo, hi) in BOUNDS.items():
        u = [(i + rng.random())/n for i in range(n)]; rng.shuffle(u)
        cols[k] = [lo + (hi - lo)*v for v in u]
    return [dict(eH=cols["eH"][i], we=cols["we"][i], se=cols["se"][i]) for i in range(n)]

def mesh_case(path, P, e, w):
    xr = (P - w)/2
    base = dict(nx=[18, 12, 60], ny=(12, 32), d=3.0e-5)
    for _ in range(60):
        xs, ys, nx, ny = build(P*1e-3, e*1e-3, w*1e-3, xr*1e-3, H*1e-3, base=dict(base, nx=tuple(base["nx"])))
        b = [0.0, xr*1e-3, (xr+w)*1e-3, P*1e-3]; bad = False
        for k in range(3):
            seg = [x for x in xs if b[k] - 1e-15 <= x <= b[k+1] + 1e-15]
            if max(q - p for p, q in zip(seg, seg[1:])) > DXMAX: base["nx"][k] = math.ceil(base["nx"][k]*1.15); bad = True
        if not bad: break
    # write with the same counts via a temporary default
    old = mesh_rib.build.__defaults__
    mesh_rib.build.__defaults__ = old[:-1] + (dict(base, nx=tuple(base["nx"])),)
    try: chk = write_msh(str(path), P*1e-3, e*1e-3, w*1e-3, xr*1e-3, H*1e-3)
    finally: mesh_rib.build.__defaults__ = old
    return xr, chk

if __name__ == "__main__":
    ntr, nte, bs = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    out = Path("dataset"); out.mkdir(exist_ok=True)
    rows = [dict(r, split="train") for r in lhs(ntr, 478)] + [dict(r, split="test") for r in lhs(nte, 479)]
    for i, r in enumerate(rows):
        r["name"] = f"d{i+1:03d}"
        e = r["eH"]*H; w = r["we"]*e; s = r["se"]*e; P = w + s
        xr, chk = mesh_case(out/f"{r['name']}.msh", P, e, w)
        assert chk["orientation_errors"] == 0 and chk["periodic_match"] and abs(chk["area"]-chk["area_exact"]) < 1e-12
        r.update(e_mm=e, w_mm=w, P_mm=P, xr_mm=xr, bulk_x_mm=(P - w)/4, Pe=P/e, cells=chk["cells"],
                 max_growth=chk["max_adjacent_growth"], max_dx_mm=chk["max_dx"]*1e3, min_d_mm=min(chk["min_dx"], chk["min_dy"])*1e3,
                 q_flux=10000*P/(P + 2*e))
    with open(out/"cases.csv", "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys())); wr.writeheader(); wr.writerows(rows)
    for b in range(0, len(rows), bs):
        chunk = rows[b:b+bs]; jn = f"theo_dataset_batch{b//bs+1:02d}.jou"
        txt = f"; Project 478 dataset batch {b//bs+1}: {chunk[0]['name']}-{chunk[-1]['name']} (make_dataset.py)\n"
        txt += "".join(mcj.case(r["name"], r["P_mm"], r["e_mm"], sub="dataset/") for r in chunk)
        Path(jn).write_text(txt)
    import statistics as st
    print("cases", len(rows), "cells min/median/max", min(r["cells"] for r in rows), st.median(r["cells"] for r in rows), max(r["cells"] for r in rows))
    print("max growth", max(r["max_growth"] for r in rows), "max dx mm", max(r["max_dx_mm"] for r in rows), "P/e range", min(r["Pe"] for r in rows), max(r["Pe"] for r in rows))
