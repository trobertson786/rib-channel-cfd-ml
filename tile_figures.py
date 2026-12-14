"""tile_figures.py - repeated-rib (periodic) figures from the solved case02 module: velocity+streamlines and temperature."""
import h5py, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
base, N = "case02_rib_v1_post", 5
P, e, w, xr, H = 4e-3, .4e-3, .4e-3, .8e-3, 2e-3
cas, dat = h5py.File(base+".cas.h5"), h5py.File(base+".dat.h5")
m = cas["meshes/1"]; X = m["nodes/coords/1"][:]; fn = m["faces/nodes/1/nodes"][:].reshape(-1,2)-1
c0 = m["faces/c0/1"][:].astype(int); c1 = m["faces/c1/1"][:].astype(int)
r = dat["results/1/phase-1/cells"]; T, U, V = r["SV_T/1"][:], r["SV_U/1"][:], r["SV_V/1"][:]; NC = len(T)
cn = [set() for _ in range(NC)]
for f in range(len(c0)):
    for c in (c0[f], c1[f] if f < len(c1) else 0):
        if c > 0: cn[c-1].update(fn[f])
cx = np.array([X[list(s),0].mean() for s in cn]); cy = np.array([X[list(s),1].mean() for s in cn])
xs = np.unique(np.round(cx,12)); ys = np.unique(np.round(cy,12))
ii = np.searchsorted(xs, np.round(cx,12)); jj = np.searchsorted(ys, np.round(cy,12))
def G(a):
    g = np.full((len(ys), len(xs)), np.nan); g[jj, ii] = a; return g
Tg, Ug, Vg = G(T), G(U), G(V)
mm = 1e3; xt = np.concatenate([xs + k*P for k in range(N)]); tile = lambda g: np.hstack([g]*N)
# uniform grid for streamlines
xu = np.linspace(0, N*P, 2001); yu = np.linspace(0, H, 300)
def interp(g):
    g0 = np.nan_to_num(tile(g)); a = np.array([np.interp(xu, xt, row) for row in g0])
    return np.array([np.interp(yu, ys, a[:, c]) for c in range(len(xu))]).T
Ui, Vi = interp(Ug), interp(Vg)
xm = np.mod(xu, P); inrib = (xm[None,:] >= xr) & (xm[None,:] <= xr+w) & (yu[:,None] <= e)
Ui[inrib] = 0; Vi[inrib] = 0
SP = [(0.05, y) for y in np.linspace(0.45, 1.95, 22)] + [((xr+w)*mm + dx + k*P*mm, y) for k in range(N) for dx in (0.3, 0.8, 1.4, 2.0) for y in (0.08, 0.15, 0.25)] + [(xr*mm - 0.2 + k*P*mm, 0.05) for k in range(N)]
def ribs(ax):
    for k in range(N): ax.add_patch(plt.Rectangle(((xr+k*P)*mm, 0), w*mm, e*mm, color="0.35", zorder=5))
for name, field, cmap, lab in (("velocity_streamlines", np.hypot(Ug, Vg), "viridis", "velocity magnitude [m/s]"),
                               ("temperature", Tg, "inferno", "temperature [K]")):
    fig, ax = plt.subplots(figsize=(14, 3.6))
    cs = ax.contourf(xt*mm, ys*mm, np.ma.masked_invalid(tile(field)), 60, cmap=cmap)
    if name.startswith("velocity"):
        ax.streamplot(xu*mm, yu*mm, np.ma.masked_array(Ui, inrib), np.ma.masked_array(Vi, inrib), start_points=SP, density=6, integration_direction='both', maxlength=60, color="w", linewidth=0.6, arrowstyle='-')
    if name.startswith('velocity'): ax.annotate('flow', xy=(3.2, 1.75), xytext=(0.6, 1.75), color='w', fontsize=11, va='center', arrowprops=dict(arrowstyle='->', color='w', lw=1.5))
    ribs(ax); ax.set_aspect("equal"); ax.set_xlim(0, N*P*mm); ax.set_ylim(0, H*mm)
    ax.set_xlabel("x [mm]"); ax.set_ylabel("y [mm]")
    fig.colorbar(cs, ax=ax, label=lab, pad=0.01, fraction=0.025, shrink=0.55)
    ax.set_title(f"Ribbed channel, {N} periodic modules (water, Re = 500, e/H = 0.2, w/e = 1, P/e = 10): " + ("velocity and streamlines" if name.startswith("velocity") else "temperature, heated floor and ribs"), fontsize=10)
    fig.savefig(f"interview_figures/10_ribbed_channel_{name}.png" if name.startswith("velocity") else f"interview_figures/11_ribbed_channel_{name}.png", dpi=200, bbox_inches="tight"); plt.close(fig)
print("ok")
