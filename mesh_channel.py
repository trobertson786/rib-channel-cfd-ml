"""
mesh_channel.py  -  Project 478 (T. Robertson)
Structured 2D channel mesh written as an ASCII Fluent .msh file.

Geometry : rectangle 0 <= x <= L, 0 <= y <= H
Zones    : fluid (cells), interior-fluid, heated_wall (y=0), top_wall (y=H),
           periodic_in (x=0), periodic_out (x=L)  -> make periodic in Fluent
Grading  : x uniform; y clustered towards BOTH walls with a continuous
           exponential mapping, so every cell count gives a geometrically
           similar mesh (needed for the GCI study).  With ny=20 and a=10*ln(1.08)
           it reproduces the Ansys Meshing mesh exactly (geometric, growth 1.08).

usage: python mesh_channel.py NX NY OUTFILE [L_m H_m]
"""
import sys, math

def y_coords(ny, H, a=10*math.log(1.08)):
    # xi uniform on [0,1]; lower half maps with g(s)=(e^{a s}-1)/(e^a-1), mirrored above
    ys = []
    for j in range(ny + 1):
        xi = j / ny
        if xi <= 0.5:
            s = 2 * xi
            ys.append(0.5 * H * (math.exp(a * s) - 1) / (math.exp(a) - 1))
        else:
            s = 2 * (1 - xi)
            ys.append(H - 0.5 * H * (math.exp(a * s) - 1) / (math.exp(a) - 1))
    ys[0], ys[-1] = 0.0, H
    return ys

def write_msh(nx, ny, fname, L=0.02, H=0.002):
    xs = [L * i / nx for i in range(nx + 1)]
    ys = y_coords(ny, H)
    nid = lambda i, j: j * (nx + 1) + i + 1          # node ids 1..N
    cid = lambda i, j: j * nx + i + 1                 # cell ids 1..C (i<nx, j<ny)
    N, C = (nx + 1) * (ny + 1), nx * ny

    # Faces are first built with c0 to the RIGHT of n0->n1, then the node order is
    # reversed on output, because Fluent 2D expects c0 on the LEFT of n0->n1
    # (right-handed faces; verified with /mesh/check on 8 Nov 2026). Boundary faces: c1 = 0.
    interior, bottom, top, left, right = [], [], [], [], []
    # vertical faces (constant x)
    for i in range(nx + 1):
        for j in range(ny):
            a, b = nid(i, j), nid(i, j + 1)          # upward: right side = +x
            if i == 0:
                left.append((a, b, cid(0, j), 0))               # cell at +x  -> right of upward
            elif i == nx:
                right.append((b, a, cid(nx - 1, j), 0))         # downward: right side = -x
            else:
                interior.append((a, b, cid(i, j), cid(i - 1, j)))
    # horizontal faces (constant y)
    for j in range(ny + 1):
        for i in range(nx):
            a, b = nid(i, j), nid(i + 1, j)          # +x direction: right side = -y
            if j == 0:
                bottom.append((b, a, cid(i, 0), 0))             # -x direction: right side = +y
            elif j == ny:
                top.append((a, b, cid(i, ny - 1), 0))           # +x: right side = -y (cell below)
            else:
                interior.append((a, b, cid(i, j - 1), cid(i, j)))

    zones = [  # (id, bc type code, name, type-name, faces)
        (3, 2, "interior-fluid", "interior", interior),
        (5, 3, "periodic_in", "wall", left),
        (6, 3, "periodic_out", "wall", right),
        (7, 3, "heated_wall", "wall", bottom),
        (8, 3, "top_wall", "wall", top),
    ]
    F = sum(len(z[4]) for z in zones)
    h = lambda n: format(n, "x")
    out = []
    out.append(f'(0 "Project 478 structured channel  nx={nx} ny={ny}  L={L} H={H}")')
    out.append("(2 2)")
    out.append(f"(10 (0 1 {h(N)} 0 2))")
    out.append(f"(12 (0 1 {h(C)} 0))")
    out.append(f"(13 (0 1 {h(F)} 0))")
    out.append(f"(10 (1 1 {h(N)} 1 2)(")
    for j in range(ny + 1):
        for i in range(nx + 1):
            out.append(f"{xs[i]:.12e} {ys[j]:.12e}")
    out.append("))")
    out.append(f"(12 (2 1 {h(C)} 1 3))")
    start = 1
    for zid, bc, name, tname, faces in zones:
        end = start + len(faces) - 1
        out.append(f"(13 ({h(zid)} {h(start)} {h(end)} {h(bc)} 2)(")
        for n0, n1, c0, c1 in faces:
            out.append(f"{h(n1)} {h(n0)} {h(c0)} {h(c1)}")  # reversed: c0 on LEFT
        out.append("))")
        start = end + 1
    out.append("(39 (2 fluid fluid)())")
    for zid, bc, name, tname, faces in zones:
        out.append(f"(39 ({zid} {tname} {name})())")
    open(fname, "w").write("\n".join(out) + "\n")
    return xs, ys, zones, N, C, F

if __name__ == "__main__":
    nx, ny, fn = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    L = float(sys.argv[4]) if len(sys.argv) > 4 else 0.02
    H = float(sys.argv[5]) if len(sys.argv) > 5 else 0.002
    xs, ys, zones, N, C, F = write_msh(nx, ny, fn, L, H)
    print(f"{fn}: nodes={N} cells={C} faces={F} dy_wall={ys[1]:.6e} m dy_max={max(b-a for a,b in zip(ys,ys[1:])):.6e} m")
