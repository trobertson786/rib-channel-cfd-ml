"""show_model.py - Project 478: picture of the current periodic ribbed-channel model (no solving).
Panel a: one module mesh with dimensions; b/c: the solved module tiled N times = channel with N ribs.
usage: python show_model.py CASE_BASENAME OUT.png [N]"""
import sys, h5py, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
base, out = sys.argv[1], sys.argv[2]; N = int(sys.argv[3]) if len(sys.argv) > 3 else 4
P, e, w, xr, H = 4e-3, .4e-3, .4e-3, .8e-3, 2e-3
cas, dat = h5py.File(base + ".cas.h5"), h5py.File(base + ".dat.h5")
m = cas["meshes/1"]; X = m["nodes/coords/1"][:]; fn = m["faces/nodes/1/nodes"][:].reshape(-1, 2) - 1
c0 = m["faces/c0/1"][:].astype(int); c1 = m["faces/c1/1"][:].astype(int); NC = len(dat["results/1/phase-1/cells/SV_T/1"])
cn = [set() for _ in range(NC)]
for f in range(len(c0)):
    for c in (c0[f], c1[f] if f < len(c1) else 0):
        if c > 0: cn[c-1].update(fn[f])
cx = np.array([X[list(s), 0].mean() for s in cn]); cy = np.array([X[list(s), 1].mean() for s in cn])
r = dat["results/1/phase-1/cells"]; T, U, V = r["SV_T/1"][:], r["SV_U/1"][:], r["SV_V/1"][:]
xs = np.unique(np.round(cx, 12)); ys = np.unique(np.round(cy, 12))
ii = np.searchsorted(xs, np.round(cx, 12)); jj = np.searchsorted(ys, np.round(cy, 12))
def G(a):
    g = np.full((len(ys), len(xs)), np.nan); g[jj, ii] = a; return g
Tg, Ug, Vg = G(T), G(U), G(V)
mm = 1e3
fig = plt.figure(figsize=(13, 10))
gs = fig.add_gridspec(3, 1, height_ratios=[1.25, 1, 1], hspace=0.45)
# (a) one module mesh + dimensions
ax = fig.add_subplot(gs[0]); ax.add_collection(LineCollection(X[fn]*mm, lw=0.25, color="0.45"))
ax.add_patch(plt.Rectangle((xr*mm, 0), w*mm, e*mm, color="0.25"))
ax.annotate("", (0, -0.25), (P*mm, -0.25), arrowprops=dict(arrowstyle="<->")); ax.text(P*mm/2, -0.45, f"pitch P = {P*mm:g} mm (one repeating module)", ha="center")
ax.annotate("", (-0.12, 0), (-0.12, H*mm), arrowprops=dict(arrowstyle="<->")); ax.text(-0.18, H*mm/2, f"H = {H*mm:g} mm", rotation=90, va="center", ha="right")
ax.annotate("", (xr*mm-0.08, 0), (xr*mm-0.08, e*mm), arrowprops=dict(arrowstyle="<->", color="C3")); ax.text(xr*mm-0.13, e*mm/2, f"rib height\ne = {e*mm:g} mm", color="C3", va="center", ha="right", fontsize=9, bbox=dict(fc="w", ec="none", pad=1))
ax.annotate("", (xr*mm, e*mm+0.1), ((xr+w)*mm, e*mm+0.1), arrowprops=dict(arrowstyle="<->", color="C3")); ax.text((xr+w/2)*mm, e*mm+0.17, f"rib width w = {w*mm:g} mm", color="C3", ha="center", fontsize=9, bbox=dict(fc="w", ec="none", pad=1))
ax.text(P*mm/2, H*mm+0.08, "top wall: adiabatic", ha="center", fontsize=9)
ax.plot([0, xr*mm, xr*mm, (xr+w)*mm, (xr+w)*mm, P*mm], [0, 0, e*mm, e*mm, 0, 0], color="C1", lw=3)
ax.text(P*mm+0.15, 0.05, "heated wall\n(floor + rib faces)\n10 kW/m² projected", fontsize=9, color="C1")
ax.text(0.03, 1.0, "periodic\ninlet", fontsize=8, color="C0"); ax.text(P*mm-0.03, 1.0, "periodic\noutlet", fontsize=8, color="C0", ha="right")
ax.set_xlim(-0.35, P*mm+1.6); ax.set_ylim(-0.6, H*mm+0.25); ax.set_aspect("equal"); ax.axis("off")
ax.set_title(f"(a) What Fluent solves: ONE module ({NC:,} cells). Its outlet is joined to its inlet,\nso the module acts as an endless row of identical ribs spaced P apart", fontsize=10)
# (b),(c) tiled
xt = np.concatenate([xs + k*P for k in range(N)]); tile = lambda g: np.hstack([g]*N)
for k_, (field, cmap, lab, ttl) in enumerate([(np.hypot(Ug, Vg), "viridis", "velocity [m/s]", f"(b) The same result repeated {N}×: what the channel looks like (velocity + flow direction)"),
                                             (Tg, "inferno", "temperature [K]", f"(c) Temperature, {N} modules")]):
    ax = fig.add_subplot(gs[k_+1])
    cs = ax.contourf(xt*mm, ys*mm, np.ma.masked_invalid(tile(field)), 50, cmap=cmap)
    for k in range(N):
        ax.add_patch(plt.Rectangle(((xr+k*P)*mm, 0), w*mm, e*mm, color="0.3", zorder=5))
        if k: ax.axvline(k*P*mm, color="w", ls=":", lw=0.8)
    if k_ == 0:
        sk = (slice(None, None, 2), slice(None, None, 3)); Xg, Yg = np.meshgrid(xt*mm, ys*mm)
        ax.quiver(Xg[sk], Yg[sk], np.nan_to_num(tile(Ug))[sk], np.nan_to_num(tile(Vg))[sk], color="w", scale=3, width=0.0014)
    ax.set_aspect("equal"); ax.set_xlim(0, N*P*mm); ax.set_ylim(0, H*mm); ax.set_xlabel("x [mm]"); ax.set_ylabel("y [mm]")
    fig.colorbar(cs, ax=ax, label=lab, shrink=0.9, pad=0.01); ax.set_title(ttl, fontsize=10, loc="left")
fig.suptitle("Project 478: current CFD model (case02, Re = 500, water, e/H = 0.2, w/e = 1, P/e = 10)", fontsize=12)
fig.savefig(out, dpi=170, bbox_inches="tight"); print("written", out)
