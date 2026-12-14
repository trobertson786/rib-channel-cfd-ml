"""mesh_rib_cht.py - Project 478: CONJUGATE version of the ribbed module (rib = solid cell zone).
Same grid as mesh_rib.build (identical fluid cells to case02), but the rib cells are kept as a solid zone "rib".
Zones: fluid, rib (solid), interior-fluid, interior-rib, rib_interface (two-sided wall fluid|solid, c0 = fluid),
heated_floor (y=0 under fluid), heated_ribbase (y=0 under rib), top_wall, periodic_in, periodic_out.
Heat flux q goes on BOTH bottom zones (the chip side), so total heat = q*P with no flux scaling.
usage: python mesh_rib_cht.py OUTFILE [P_mm e_mm w_mm xr_mm H_mm]"""
import sys
from mesh_rib import build

def write(fname, P, e, w, xr, H):
    xs, ys, nxs, nys = build(P, e, w, xr, H)
    NX, NY = len(xs)-1, len(ys)-1
    i0, i1, j1 = nxs[0], nxs[0]+nxs[1], nys[0]
    rib = lambda i, j: i0 <= i < i1 and j < j1
    order = [(i, j) for j in range(NY) for i in range(NX) if not rib(i, j)] + [(i, j) for j in range(NY) for i in range(NX) if rib(i, j)]
    cid = {k: n+1 for n, k in enumerate(order)}; Cf = sum(1 for k in order if not rib(*k)); C = len(order)
    nid = {}
    for (i, j) in order:
        for k in ((i, j), (i+1, j), (i+1, j+1), (i, j+1)): nid.setdefault(k, None)
    for n, k in enumerate(sorted(nid, key=lambda t: (t[1], t[0]))): nid[k] = n+1
    Z = {k: [] for k in ("interior-fluid", "interior-rib", "rib_interface", "periodic_in", "periodic_out", "heated_floor", "heated_ribbase", "top_wall")}
    for (i, j) in order:
        c = cid[(i, j)]; solid = rib(i, j)
        for n0, n1, nb in (((i, j), (i+1, j), (i, j-1)), ((i+1, j), (i+1, j+1), (i+1, j)),
                           ((i+1, j+1), (i, j+1), (i, j+1)), ((i, j+1), (i, j), (i-1, j))):
            if nb in cid:
                nsolid = rib(*nb)
                if solid == nsolid:
                    if cid[nb] > c: Z["interior-rib" if solid else "interior-fluid"].append((nid[n0], nid[n1], c, cid[nb]))
                elif not solid:  # fluid|solid interface, written once from the fluid side (c0 = fluid on the left)
                    Z["rib_interface"].append((nid[n0], nid[n1], c, cid[nb]))
                continue
            x0, y0 = xs[n0[0]], ys[n0[1]]; x1, y1 = xs[n1[0]], ys[n1[1]]
            if x0 == x1 == 0: z = "periodic_in"
            elif abs(x0-P) < 1e-12 and abs(x1-P) < 1e-12: z = "periodic_out"
            elif abs(y0-H) < 1e-12 and abs(y1-H) < 1e-12: z = "top_wall"
            elif y0 == y1 == 0: z = "heated_ribbase" if solid else "heated_floor"
            else: raise RuntimeError("unclassified boundary face")
            Z[z].append((nid[n0], nid[n1], c, 0))
    h = lambda n: format(n, "x"); N = len(nid); F = sum(map(len, Z.values()))
    zl = [(3, 2, "interior-fluid", "interior"), (4, 2, "interior-rib", "interior"), (10, 3, "rib_interface", "wall"),
          (5, 3, "periodic_in", "wall"), (6, 3, "periodic_out", "wall"), (7, 3, "heated_floor", "wall"),
          (11, 3, "heated_ribbase", "wall"), (8, 3, "top_wall", "wall")]
    out = [f'(0 "Project 478 CONJUGATE ribbed module P={P} e={e} w={w} xr={xr} H={H}")', "(2 2)",
           f"(10 (0 1 {h(N)} 0 2))", f"(12 (0 1 {h(C)} 0))", f"(13 (0 1 {h(F)} 0))", f"(10 (1 1 {h(N)} 1 2)("]
    out += [f"{xs[a]:.12e} {ys[b]:.12e}" for (a, b), _ in sorted(nid.items(), key=lambda kv: kv[1])]
    out += ["))", f"(12 (2 1 {h(Cf)} 1 3))", f"(12 (9 {h(Cf+1)} {h(C)} 1 3))"]
    s = 1
    for zid, bc, name, _ in zl:
        f = Z[name]; out.append(f"(13 ({h(zid)} {h(s)} {h(s+len(f)-1)} {h(bc)} 2)(")
        out += [f"{h(a)} {h(b)} {h(c0)} {h(c1)}" for a, b, c0, c1 in f]; out.append("))"); s += len(f)
    out += ["(39 (2 fluid fluid)())", "(39 (9 solid rib)())"] + [f"(39 ({zid} {t} {name})())" for zid, bc, name, t in zl]
    open(fname, "w").write("\n".join(out) + "\n")
    # checks
    X = {v: (xs[a], ys[b]) for (a, b), v in nid.items()}
    cen = {cid[(i, j)]: ((xs[i]+xs[i+1])/2, (ys[j]+ys[j+1])/2) for (i, j) in order}
    bad = 0
    for f in Z.values():
        for a, b, c0, c1 in f:
            (x0, y0), (x1, y1) = X[a], X[b]; mx, my = (x0+x1)/2, (y0+y1)/2
            cr = lambda c: (x1-x0)*(cen[c][1]-my) - (y1-y0)*(cen[c][0]-mx)
            bad += cr(c0) <= 0; bad += bool(c1) and cr(c1) >= 0
    import math
    L = lambda z: sum(math.dist(X[a], X[b]) for a, b, *_ in Z[z])
    return dict(cells_fluid=Cf, cells_rib=C-Cf, orientation_errors=bad, interface_len=L("rib_interface"), base_len=L("heated_floor")+L("heated_ribbase"),
                zone_faces={k: len(v) for k, v in Z.items()})

if __name__ == "__main__":
    v = [float(a)*1e-3 for a in (sys.argv[2:7] if len(sys.argv) >= 7 else (4, .4, .4, .8, 2))]
    print(write(sys.argv[1], *v))
