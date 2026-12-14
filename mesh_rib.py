"""
mesh_rib.py  -  Project 478 (T. Robertson)
Structured 2D periodic module with ONE rectangular rib on the heated (bottom) wall,
written as an ASCII Fluent .msh file.

Domain   : 0 <= x <= P, 0 <= y <= H, rib = [xr, xr+w] x [0, e] removed (void, not meshed)
Zones    : fluid, interior-fluid, heated_wall (floor + rib top + 2 rib sides),
           top_wall (y=H), periodic_in (x=0), periodic_out (x=P)
Mesh     : tensor-product grid; every segment boundary (rib faces, walls) gets
           exponential clustering at both ends with a fixed mapping strength, so
           scaling all cell counts by one factor gives geometrically similar meshes
           (needed for a ribbed GCI study).
Faces    : written with c0 on the LEFT of n0->n1 (Fluent 2D convention, verified 8 Nov 2026).

usage: python mesh_rib.py OUTFILE [P_mm e_mm w_mm xr_mm H_mm level]
       level = refinement factor applied to every cell count (1.0 = baseline)
"""
import sys, math

def seg(x0, x1, n, a):
    """n cells on [x0,x1], clustered at both ends; a = mapping strength (a->0 uniform)."""
    L = x1 - x0
    pts = []
    for j in range(n + 1):
        xi = j / n
        if a < 1e-9:
            pts.append(x0 + L * xi); continue
        if xi <= 0.5:
            s = 2 * xi
            pts.append(x0 + 0.5 * L * (math.exp(a * s) - 1) / (math.exp(a) - 1))
        else:
            s = 2 * (1 - xi)
            pts.append(x1 - 0.5 * L * (math.exp(a * s) - 1) / (math.exp(a) - 1))
    pts[0], pts[-1] = x0, x1
    return pts

def a_for_first(L, n, d1):
    """mapping strength a giving first-cell size d1 for n cells on length L (both ends)."""
    if d1 >= L / n: return 0.0
    lo, hi = 1e-6, 50.0
    f = lambda a: 0.5 * L * (math.exp(2 * a / n) - 1) / (math.exp(a) - 1) - d1
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if f(mid) > 0: lo = mid
        else: hi = mid
    return 0.5 * (lo + hi)

def build(P=4e-3, e=0.4e-3, w=0.4e-3, xr=0.8e-3, H=2e-3, level=1.0,
          base=None):
    if not (0 < e < H and 0 < xr < xr+w < P and level > 0):
        raise ValueError("Require 0 < e < H and both rib ends strictly inside the pitch.")
    # baseline segment cell counts and target first-cell sizes (level 1.0)
    # x: [0,xr] [xr,xr+w] [xr+w,P] ; y: [0,e] [e,H]
    if base is None:
        base = dict(nx=(18, 12, 60), ny=(12, 32), d=3.0e-5)   # max adjacent growth 1.096 (x), 1.065 (y)
    xb = [0.0, xr, xr + w, P]; yb = [0.0, e, H]
    lengths = [b-a for bounds in (xb, yb) for a,b in zip(bounds,bounds[1:])]
    minima = (4, 12, 4, 12, 32)
    d = min(base["d"], *(L/n for L,n in zip(lengths,minima)))
    counts = []
    strengths = []
    for L, nominal, minimum in zip(lengths, (*base["nx"], *base["ny"]), minima):
        n = max(minimum, min(nominal, int(L/d+1e-9)))
        strength = a_for_first(L, n, d)
        while math.exp(2*strength/n) > 1.12:
            n += 1
            strength = a_for_first(L, n, d)
        counts.append(max(2, round(n*level)))
        strengths.append(strength)
    nxs, nys = counts[:3], counts[3:]
    # mapping strength fixed at the BASELINE (level 1) so refined meshes are similar
    ax, ay = strengths[:3], strengths[3:]
    xs = [0.0]
    for k in range(3): xs += seg(xb[k], xb[k+1], nxs[k], ax[k])[1:]
    ys = [0.0]
    for k in range(2): ys += seg(yb[k], yb[k+1], nys[k], ay[k])[1:]
    return xs, ys, nxs, nys

def write_msh(fname, P=4e-3, e=0.4e-3, w=0.4e-3, xr=0.8e-3, H=2e-3, level=1.0):
    xs, ys, nxs, nys = build(P, e, w, xr, H, level)
    NX, NY = len(xs) - 1, len(ys) - 1
    i0, i1 = nxs[0], nxs[0] + nxs[1]          # rib cells: i0 <= i < i1
    j1 = nys[0]                               #             j < j1
    rib = lambda i, j: (i0 <= i < i1) and (j < j1)
    # cell numbering (fluid only)
    cid = {}
    for j in range(NY):
        for i in range(NX):
            if not rib(i, j): cid[(i, j)] = len(cid) + 1
    # nodes used by fluid cells
    nid = {}
    for (i, j) in cid:
        for (a, b) in ((i, j), (i+1, j), (i+1, j+1), (i, j+1)):
            if (a, b) not in nid: nid[(a, b)] = None
    for k, key in enumerate(sorted(nid, key=lambda t: (t[1], t[0]))): nid[key] = k + 1
    tol = 1e-12
    zones = {"interior-fluid": [], "periodic_in": [], "periodic_out": [], "heated_wall": [], "top_wall": []}
    for (i, j), c in cid.items():
        # CCW edges: fluid cell is on the LEFT of each directed edge
        edges = [((i, j), (i+1, j), (i, j-1)),          # bottom
                 ((i+1, j), (i+1, j+1), (i+1, j)),      # right
                 ((i+1, j+1), (i, j+1), (i, j+1)),      # top
                 ((i, j+1), (i, j), (i-1, j))]          # left
        for n0, n1, nb in edges:
            if nb in cid:
                if cid[nb] > c:  # write each interior face once, c0 = current cell (left)
                    zones["interior-fluid"].append((nid[n0], nid[n1], c, cid[nb]))
                continue
            x0, y0 = xs[n0[0]], ys[n0[1]]; x1, y1 = xs[n1[0]], ys[n1[1]]
            if abs(x0) < tol and abs(x1) < tol: z = "periodic_in"
            elif abs(x0 - P) < tol and abs(x1 - P) < tol: z = "periodic_out"
            elif abs(y0 - H) < tol and abs(y1 - H) < tol: z = "top_wall"
            else: z = "heated_wall"   # floor (y=0) and rib top/sides
            zones[z].append((nid[n0], nid[n1], c, 0))
    zlist = [(3, 2, "interior-fluid", "interior"), (5, 3, "periodic_in", "wall"),
             (6, 3, "periodic_out", "wall"), (7, 3, "heated_wall", "wall"), (8, 3, "top_wall", "wall")]
    N, C, F = len(nid), len(cid), sum(len(v) for v in zones.values())
    h = lambda n: format(n, "x")
    coords = sorted(nid.items(), key=lambda kv: kv[1])
    out = [f'(0 "Project 478 ribbed module P={P} e={e} w={w} xr={xr} H={H} level={level}")', "(2 2)",
           f"(10 (0 1 {h(N)} 0 2))", f"(12 (0 1 {h(C)} 0))", f"(13 (0 1 {h(F)} 0))",
           f"(10 (1 1 {h(N)} 1 2)("]
    out += [f"{xs[a]:.12e} {ys[b]:.12e}" for (a, b), _ in coords]
    out += ["))", f"(12 (2 1 {h(C)} 1 3))"]
    start = 1
    for zid, bc, name, _t in zlist:
        faces = zones[name]; end = start + len(faces) - 1
        out.append(f"(13 ({h(zid)} {h(start)} {h(end)} {h(bc)} 2)(")
        out += [f"{h(a)} {h(b)} {h(c0)} {h(c1)}" for a, b, c0, c1 in faces]
        out.append("))"); start = end + 1
    out.append("(39 (2 fluid fluid)())")
    out += [f"(39 ({zid} {t} {name})())" for zid, bc, name, t in zlist]
    # ---- self-checks ----
    X = {v: (xs[a], ys[b]) for (a, b), v in nid.items()}
    area = sum((xs[i+1]-xs[i])*(ys[j+1]-ys[j]) for (i, j) in cid)
    bad = 0
    # orientation: c0 on left  -> cross((n1-n0),(cent-mid)) > 0
    cent = {c: ((xs[i]+xs[i+1])/2, (ys[j]+ys[j+1])/2) for (i, j), c in cid.items()}
    for name, faces in zones.items():
        for a, b, c0, c1 in faces:
            (x0, y0), (x1, y1) = X[a], X[b]; mx, my = (x0+x1)/2, (y0+y1)/2
            cx, cy = cent[c0]
            if (x1-x0)*(cy-my) - (y1-y0)*(cx-mx) <= 0: bad += 1
            if c1:
                cx, cy = cent[c1]
                if (x1-x0)*(cy-my) - (y1-y0)*(cx-mx) >= 0: bad += 1
    heated_len = sum(math.dist(X[a], X[b]) for a, b, *_ in zones["heated_wall"])
    pin = sorted({X[n][1] for f in zones["periodic_in"] for n in f[:2]})
    pout = sorted({X[n][1] for f in zones["periodic_out"] for n in f[:2]})
    dx = [b2 - a2 for a2, b2 in zip(xs, xs[1:])]; dy = [b2 - a2 for a2, b2 in zip(ys, ys[1:])]
    grow = max(max(max(dx[k+1]/dx[k], dx[k]/dx[k+1]) for k in range(len(dx)-1)),
               max(max(dy[k+1]/dy[k], dy[k]/dy[k+1]) for k in range(len(dy)-1)))
    ar = max(max(a2, b2)/min(a2, b2) for a2 in dx for b2 in dy)
    if bad or pin != pout or len(pin) != NY+1 or not math.isclose(area, P*H-e*w) or not math.isclose(heated_len, P+2*e):
        raise ValueError("Mesh orientation, periodic pairing, fluid area or heated length failed.")
    normal_sizes = [dy[0], dy[j1], dx[i0-1], dx[i1]]
    if grow > 1.2 or (level >= 1 and max(normal_sizes) > 0.069e-3):
        raise ValueError(f"Mesh growth {grow:.4f}, heated-face first layers {normal_sizes} m.")
    with open(fname, "w") as output:
        output.write("\n".join(out) + "\n")
    return dict(nodes=N, cells=C, faces=F, area=area, area_exact=P*H-e*w, orientation_errors=bad,
                heated_length=heated_len, heated_exact=P+2*e,
                periodic_match=(pin == pout and len(pin) == NY + 1), nx=nxs, ny=nys,
                min_dx=min(dx), min_dy=min(dy), max_dx=max(dx), max_dy=max(dy),
                max_adjacent_growth=grow, cells_over_rib=NY - j1, cells_across_rib_top=nxs[1],
                max_heated_first_layer=max(normal_sizes), max_aspect_ratio=ar,
                zone_faces={k: len(v) for k, v in zones.items()})

if __name__ == "__main__":
    fn = sys.argv[1]
    v = [float(a) for a in sys.argv[2:7]] if len(sys.argv) >= 7 else [4, 0.4, 0.4, 0.8, 2]
    level = float(sys.argv[7]) if len(sys.argv) >= 8 else 1.0
    P, e, w, xr, H = [a * 1e-3 for a in v]
    r = write_msh(fn, P, e, w, xr, H, level)
    for k, val in r.items(): print(f"{k}: {val}")
