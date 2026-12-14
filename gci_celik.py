"""
gci_celik.py - Project 478 Stage C: grid convergence index (Celik et al. 2008, J. Fluids Eng. 130, 078001)
Mesh 1 = fine, 2 = medium, 3 = coarse.
"""
import math

A, H, Dh, k, q, rho, mu = 0.02 * 0.002, 0.002, 0.004, 0.6, 10000.0, 998.2, 0.001003

def derived(d):
    Tb = d["flowT"] / d["mdot"]                     # bulk T on midline = int(rho u T)/int(rho u)
    Tb_face = 0.5 * (d["Tin"] + d["Tout"])
    U = d["U"]
    Re = rho * U * Dh / mu
    Nu = q / (d["Tw"] - Tb) * Dh / k
    Nu_face = q / (d["Tw"] - Tb_face) * Dh / k
    f = (Dh / 4) * d["dpdx"] / (0.5 * rho * U ** 2)
    return dict(Tb=Tb, Nu=Nu, Nu_face=Nu_face, fRe=f * Re)

def gci(phi1, phi2, phi3, N1, N2, N3):
    h1, h2, h3 = (A / N1) ** 0.5, (A / N2) ** 0.5, (A / N3) ** 0.5
    r21, r32 = h2 / h1, h3 / h2
    e21, e32 = phi2 - phi1, phi3 - phi2
    s = 1 if e32 / e21 > 0 else -1
    p = 2.0
    for _ in range(200):                             # fixed-point iteration (Celik eq. 3)
        qp = math.log((r21 ** p - s) / (r32 ** p - s))
        p_new = abs(math.log(abs(e32 / e21)) + qp) / math.log(r21)
        if abs(p_new - p) < 1e-12:
            break
        p = p_new
    phi_ext = (r21 ** p * phi1 - phi2) / (r21 ** p - 1)
    ea21 = abs((phi1 - phi2) / phi1)
    eext21 = abs((phi_ext - phi1) / phi_ext)
    gci21 = 1.25 * ea21 / (r21 ** p - 1)
    phi_ext32 = (r32 ** p * phi2 - phi3) / (r32 ** p - 1)
    gci32 = 1.25 * abs((phi2 - phi3) / phi2) / (r32 ** p - 1)
    return dict(h1=h1, h2=h2, h3=h3, r21=r21, r32=r32, s=s, p=p, phi_ext=phi_ext, ea21=ea21,
                eext21=eext21, gci21=gci21, gci32=gci32, asym=gci32 / (r21 ** p * gci21),
                oscillatory=(s < 0))

if __name__ == "__main__":
    import json, sys
    data = json.load(open(sys.argv[1]))
    m = {k_: dict(v, **derived(v)) for k_, v in data.items()}
    N = {k_: v["N"] for k_, v in data.items()}
    for k_ in ("coarse", "medium", "fine"):
        v = m[k_]
        print(f"{k_:7s} N={v['N']:5d} h={(A/v['N'])**.5*1e3:.5f} mm  Tb={v['Tb']:.5f} K  Nu={v['Nu']:.5f}  Nu_face={v['Nu_face']:.5f}  fRe={v['fRe']:.5f}")
    for name in ("Nu", "Nu_face", "fRe"):
        g = gci(m["fine"][name], m["medium"][name], m["coarse"][name], N["fine"], N["medium"], N["coarse"])
        print(f"\n{name}: r21={g['r21']:.4f} r32={g['r32']:.4f} p={g['p']:.3f} {'(oscillatory)' if g['oscillatory'] else '(monotonic)'}")
        print(f"   phi1={m['fine'][name]:.5f} phi2={m['medium'][name]:.5f} phi3={m['coarse'][name]:.5f} phi_ext={g['phi_ext']:.5f}")
        print(f"   e_a21={g['ea21']*100:.4f}%  e_ext21={g['eext21']*100:.4f}%  GCI_fine21={g['gci21']*100:.4f}%  GCI32={g['gci32']*100:.4f}%  asymptotic ratio={g['asym']:.4f}")
