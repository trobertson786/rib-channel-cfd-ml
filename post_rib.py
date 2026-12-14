"""
post_rib.py - Project 478 Stage D post-processing straight from Fluent .cas.h5/.dat.h5
(independent of the Fluent GUI). Reads mesh + cell/face fields, computes Nu, f, fRe, ratios, eta,
floor reattachment, and saves contour/streamline PNGs.
usage: python post_rib.py CASE_BASENAME [P_mm e_mm w_mm xr_mm H_mm] [plotdir] [resultdir] [bulk_x_mm]
"""
import sys, re, json, h5py, numpy as np
from pathlib import Path
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

base = sys.argv[1]
P, e, w, xr, H = [float(a)*1e-3 for a in (sys.argv[2:7] if len(sys.argv) >= 7 else (4, .4, .4, .8, 2))]
plotdir = sys.argv[7] if len(sys.argv) >= 8 else "case01_plots"
resultdir = Path(sys.argv[8]) if len(sys.argv) >= 9 else Path(base).parent
case_name = Path(base).name
rho, mu, k, q, Dh = 998.2, 1.003e-3, 0.6, 10000.0, 4e-3
Nu0, fRe0 = 5.385, 24.0
cas, dat = h5py.File(base + ".cas.h5", "r"), h5py.File(base + ".dat.h5", "r")
m = cas["meshes/1"]
X = m["nodes/coords/1"][:]
c0 = m["faces/c0/1"][:].astype(int); c1 = m["faces/c1/1"][:].astype(int)
nn = m["faces/nodes/1/nnodes"][:]; nodes = m["faces/nodes/1/nodes"][:].astype(int)
fn = nodes.reshape(-1, 2) - 1                        # 2 nodes per face (2D)
zt = m["faces/zoneTopology"]
names = zt["name"][0].decode().split(";")
zones = {n: (int(a)-1, int(b)) for n, a, b in zip(names, zt["minId"][:], zt["maxId"][:])}
NC = int(m["cells/zoneTopology/maxId"][0])
# cell centroids = mean of the cell's (4) unique nodes
cn = [set() for _ in range(NC)]
for f in range(len(c0)):
    for c in (c0[f], c1[f] if f < len(c1) else 0):
        if c > 0: cn[c-1].update(fn[f])
cx = np.array([X[list(s), 0].mean() for s in cn]); cy = np.array([X[list(s), 1].mean() for s in cn])
cA = np.array([(np.ptp(X[list(s), 0]))*(np.ptp(X[list(s), 1])) for s in cn])
r = dat["results/1/phase-1"]
T, U, V, Pp = (r["cells/" + s + "/1"][:] for s in ("SV_T", "SV_U", "SV_V", "SV_P"))
# boundary-face arrays: all non-interior faces in face-index order
bnd = sorted([(a, b, n) for n, (a, b) in zones.items() if n != "interior-fluid"])
off, o = {}, 0
for a, b, n in bnd: off[n] = (o, o + b - a); o += b - a
walls = sorted([(a, b, n) for a, b, n in bnd if n in ("heated_wall", "top_wall")])
woff, o = {}, 0
for a, b, n in walls: woff[n] = (o, o + b - a); o += b - a
fT = r["faces/SV_T/1"][:]; tau = r["faces/SV_WALL_SHEAR/1"][:]; qf = r["faces/SV_HEAT_FLUX/1"][:]
def zf(n):  # face index list, length, midpoints
    a, b = zones[n]; idx = np.arange(a, b); p0, p1 = X[fn[idx, 0]], X[fn[idx, 1]]
    return idx, np.linalg.norm(p1 - p0, axis=1), 0.5*(p0 + p1)
hidx, hL, hM = zf("heated_wall")
Th = fT[off["heated_wall"][0]:off["heated_wall"][1]]
Tw_all = (Th*hL).sum()/hL.sum()
floor = hM[:, 1] < 1e-12
Tw_floor = (Th[floor]*hL[floor]).sum()/hL[floor].sum()
# SV_HEAT_FLUX stores a heat rate per boundary face at unit depth.
Q_heated = qf[slice(*woff["heated_wall"])].sum()
if not np.isclose(Q_heated, q*P, rtol=1e-6):
    raise ValueError(f"Heated wall supplies {Q_heated} W/m, expected {q*P} W/m")
# Interpolate signed mass and temperature transport to the same x as the Fluent line.
xm = float(sys.argv[9])*1e-3 if len(sys.argv) >= 10 else P/2
if xr <= xm <= xr+w:
    raise ValueError("The specified bulk line intersects the rib")
columns = np.unique(np.round(cx, 12))
if not columns[0] <= xm <= columns[-1]:
    raise ValueError("Bulk line falls outside the cell-centre interpolation range")
left = columns[columns <= xm][-1]
right = columns[columns >= xm][0]
def transport_at_column(x):
    cells = np.flatnonzero(np.isclose(cx, x, rtol=0, atol=1e-12))
    dy = np.array([np.ptp(X[list(cn[i]), 1]) for i in cells])
    if not np.isclose(dy.sum(), H, rtol=1e-9, atol=1e-12):
        raise ValueError("Bulk interpolation requires full-height fluid columns")
    mass = rho*U[cells]*dy
    return np.array([mass.sum(), mass @ T[cells]])
weight = (xm-left)/(right-left) if right > left else 0.0
mdot_line, temperature_flow = ((1-weight)*transport_at_column(left)
                               + weight*transport_at_column(right))
Tb_cells = temperature_flow/mdot_line
Ub = mdot_line/(rho*H)          # bulk velocity on smooth-channel height (Re definition)
s = cas["settings/Rampant Variables"][0].decode()
dpdx = -float(re.search(r"\(periodic/pressure-derivative ([-0-9.eE+]+)\)", s).group(1))
Afl = cA.sum()
res = dict(case=case_name, cells=NC, fluid_area=Afl, Tw_heated_all=Tw_all, Tw_floor=Tw_floor, Q_heated_Wpm=Q_heated,
           bulk_station_mm=xm*1e3, bulk_bracket_mm=[left*1e3,right*1e3],
           Tb_cells_midcolumn=Tb_cells, mdot_midcolumn=mdot_line, U_bulk=Ub, dpdx_Pa_per_m=dpdx)
U0 = 0.12560108
for lab, Tw in (("all", Tw_all), ("floor", Tw_floor)):
    res["Nu_" + lab] = q/(Tw - Tb_cells)*Dh/k
f = (Dh/4)*dpdx/(0.5*rho*U0**2); Re = rho*U0*Dh/mu
res.update(f=f, Re=Re, fRe=f*Re)
res["Nu_over_Nu0"] = res["Nu_all"]/Nu0; res["f_over_f0"] = res["fRe"]/fRe0
res["eta"] = res["Nu_over_Nu0"]/res["f_over_f0"]**(1/3)
# floor x-wall-shear (sign = flow direction near wall): reattachment downstream of the rib
# SV_WALL_SHEAR = force on the FLUID per face [N/m depth]; tau_x(wall) = -F/len (sign = near-wall flow direction, checked vs cell u)
txh = -tau[woff["heated_wall"][0]:woff["heated_wall"][1], 0]/hL
fx, ft = hM[floor, 0], txh[floor]; o_ = np.argsort(fx); fx, ft = fx[o_], ft[o_]
crossings = []
for i, (x0, t0) in enumerate(zip(fx, ft)):
    j = (i+1) % len(fx)
    x1 = fx[j] if j else fx[0]+P
    t1 = ft[j]
    if x0 < xr+w/2 < x1 or t0*t1 > 0 or t0 == t1 or t1 == 0:
        continue
    crossing = x0 - t0*(x1-x0)/(t1-t0)
    crossings.append((crossing, t1 > t0))
res["floor_shear_sign_changes_mm"] = [float(x%P*1e3) for x, _ in crossings]
reattach = [float((x-xr-w)%P*1e3) for x, rising in crossings if rising]
res["floor_negative_to_positive_distances_from_trailing_edge_mm"] = sorted(reattach)
res["shear_sign_note"] = "floor tau_x at x=0.9P = %+.4g Pa, at x=0.05P = %+.4g Pa" % (ft[np.argmin(np.abs(fx - 0.9*P))], ft[np.argmin(np.abs(fx - 0.05*P))])
with (resultdir / (case_name + "_results.json")).open("w") as output:
    json.dump(res, output, indent=1)
for kk, v in res.items(): print(f"{kk}: {v}")
# ---- plots on the structured grid ----
xs = np.unique(np.round(cx, 12)); ys = np.unique(np.round(cy, 12))
ii = np.searchsorted(xs, np.round(cx, 12)); jj = np.searchsorted(ys, np.round(cy, 12))
G = lambda a: (lambda g: (g.__setitem__((jj, ii), a), g)[1])(np.full((len(ys), len(xs)), np.nan))
Tg, Ug, Vg = G(T), G(U), G(V); Mg = np.hypot(Ug, Vg)
rib = np.isnan(Tg)
xu = np.linspace(0, P, 400); yu = np.linspace(0, H, 200)
def interp(gr):
    g0 = np.where(np.isnan(gr), 0.0, gr)
    a = np.array([np.interp(xu, xs, row) for row in g0]); return np.array([np.interp(yu, ys, a[:, c]) for c in range(len(xu))]).T
Ui, Vi = interp(Ug), interp(Vg)
inrib = (xu[None, :] >= xr) & (xu[None, :] <= xr + w) & (yu[:, None] <= e)
Ui[inrib] = 0; Vi[inrib] = 0
mm = 1e3
base = case_name
def ribpatch(ax): ax.add_patch(plt.Rectangle((xr*mm, 0), w*mm, e*mm, color="0.35", zorder=5))
fig, ax = plt.subplots(figsize=(10, 5.2))
cs = ax.contourf(xs*mm, ys*mm, np.ma.masked_invalid(Mg), 60, cmap="viridis")
ax.streamplot(xu*mm, yu*mm, np.ma.masked_array(Ui, inrib), np.ma.masked_array(Vi, inrib), density=2.2, color="w", linewidth=0.6, arrowsize=0.7)
ribpatch(ax); ax.set_aspect("equal"); ax.set_xlim(0, P*mm); ax.set_ylim(0, H*mm)
fig.colorbar(cs, ax=ax, label="velocity magnitude [m/s]", shrink=0.8)
ax.set_xlabel("x [mm]"); ax.set_ylabel("y [mm]")
ax.set_title(f"{base}: velocity magnitude + streamlines (Re = 500, e/H = {e/H:.2f}, P/e = {P/e:.0f})")
fig.tight_layout(); fig.savefig(f"{plotdir}/{base}_velocity_streamlines.png", dpi=200); plt.close(fig)
fig, ax = plt.subplots(figsize=(10, 5.2))
cs = ax.contourf(xs*mm, ys*mm, np.ma.masked_invalid(Tg), 60, cmap="inferno")
ribpatch(ax); ax.set_aspect("equal"); ax.set_xlim(0, P*mm); ax.set_ylim(0, H*mm)
fig.colorbar(cs, ax=ax, label="temperature [K]", shrink=0.8)
ax.set_xlabel("x [mm]"); ax.set_ylabel("y [mm]"); ax.set_title(f"{base}: temperature (q = 10 kW/m² projected, top wall adiabatic)")
fig.tight_layout(); fig.savefig(f"{plotdir}/{base}_temperature.png", dpi=200); plt.close(fig)
fig, ax = plt.subplots(2, 1, figsize=(9, 6), sharex=True)
gap = (fx > xr) & (fx < xr + w)
fxp = np.insert(fx, np.searchsorted(fx, xr + w/2), np.nan); ftp = np.insert(ft, np.searchsorted(fx, xr + w/2), np.nan)
ax[0].plot(fxp*mm, ftp, ".-", ms=3); ax[0].axhline(0, color="k", lw=0.6); ax[0].set_ylabel("floor wall shear $\\tau_x$ [Pa]")
for xx in res["floor_shear_sign_changes_mm"]: ax[0].axvline(xx, color="r", ls="--", lw=0.8)
ax[1].plot(fxp*mm, np.insert(Th[floor][o_], np.searchsorted(fx, xr + w/2), np.nan), ".-", ms=3); ax[1].set_ylabel("floor T [K]"); ax[1].set_xlabel("x [mm]")
for a_ in ax: a_.axvspan(xr*mm, (xr+w)*mm, color="0.8")
fig.suptitle(f"{base}: floor shear and temperature (rib shaded)"); fig.tight_layout()
fig.savefig(f"{plotdir}/{base}_floor_profiles.png", dpi=200); plt.close(fig)
print("plots written")
