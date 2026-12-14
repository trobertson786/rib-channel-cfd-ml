import h5py, numpy as np, sys
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
def cells(base):
    c=h5py.File(base+".cas.h5"); d=h5py.File(base+".dat.h5")
    m=c["meshes/1"]; X=m["nodes/coords/1"][:]; fn=m["faces/nodes/1/nodes"][:].reshape(-1,2)-1
    c0=m["faces/c0/1"][:].astype(int); c1=m["faces/c1/1"][:].astype(int)
    NC=int(m["cells/zoneTopology/maxId"][:].max()); cn=[set() for _ in range(NC)]
    for f in range(len(c0)):
        for cc in (c0[f], c1[f] if f<len(c1) else 0):
            if cc>0: cn[cc-1].update(fn[f])
    T=np.concatenate([d["results/1/phase-1/cells/SV_T/"+k][:] for k in sorted(d["results/1/phase-1/cells/SV_T"].keys(), key=int)])
    polys=[]
    for s in cn:
        p=X[list(s)]; x0,x1,y0,y1=p[:,0].min(),p[:,0].max(),p[:,1].min(),p[:,1].max()
        polys.append([(x0,y0),(x1,y0),(x1,y1),(x0,y1)])
    return np.array(polys)*1e3, T[:len(polys)]
A=cells("case02_rib_v1_post"); B=cells("case03/case03_cht_v1_post")
lo=min(A[1].min(),B[1].min()); hi=max(A[1].max(),B[1].max())
fig,ax=plt.subplots(2,1,figsize=(10,6.5))
for a,(P,T),t in zip(ax,(A,B),("(a) Current model: rib = heated surface (no solid)",
                              "(b) Conjugate: rib = solid copper fin, heated from the base")):
    pc=PolyCollection(P,array=T,cmap="inferno",edgecolors="none"); pc.set_clim(lo,hi); a.add_collection(pc)
    if a is ax[0]: a.add_patch(plt.Rectangle((0.8,0),0.4,0.4,color="0.6"))
    else: a.add_patch(plt.Rectangle((0.8,0),0.4,0.4,fill=False,ec="c",lw=1.2))
    a.set_xlim(0,4); a.set_ylim(0,2); a.set_aspect("equal"); a.set_title(t,fontsize=9,loc="left"); a.set_ylabel("y [mm]")
ax[1].set_xlabel("x [mm]"); fig.colorbar(pc,ax=ax,label="temperature [K]",shrink=0.8)
fig.suptitle("Same rib (e/H 0.2, w/e 1, P/e 10), Re 500: heated-surface vs conducting-fin model",fontsize=11)
fig.savefig("case01_plots/case03_vs_case02_temperature.png",dpi=180,bbox_inches="tight"); print("ok")
