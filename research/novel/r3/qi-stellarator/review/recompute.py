"""Reviewer's independent recomputation (own formulas, no track code) of the decisive numbers from the profiles the
track reports: W, <beta>, P_fus, tau_E, tau_ISS04 and f_ren_net at the smallest passing machine (gas-cal, peaked,
R 12.74 m, B 11 T, P_aux 100 MW) and at the pellet-cal smallest machine; plus ISS04 at Stellaris point A
(paper: W 504.65 MJ, tau_E 1.46 s, P_fus 2700 MW). Composition as the track: He 10 % and W 1e-5 (Z 40) of n_e.
Usage: python recompute.py OUT.json"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "results")
E, MU0 = 1.602176634e-19, 4e-7 * np.pi


def sv_dt(T):
    """Bosch & Hale 1992 D-T, T in keV, m^3/s (coefficients from the paper's Table VII)."""
    BG, mrc2 = 34.3827, 1124656.0
    C1, C2, C3, C4, C5, C6, C7 = 1.17302e-9, 1.51361e-2, 7.51886e-2, 4.60643e-3, 1.35e-2, -1.0675e-4, 1.366e-5
    th = T / (1 - T * (C2 + T * (C4 + T * C6)) / (1 + T * (C3 + T * (C5 + T * C7))))
    xi = (BG ** 2 / (4 * th)) ** (1 / 3)
    return C1 * th * np.sqrt(xi / (mrc2 * T ** 3)) * np.exp(-3 * xi) * 1e-6


def iss04(a, R, n19, B, P, iota):
    return 0.134 * a ** 2.28 * R ** 0.64 * n19 ** 0.54 * B ** 0.84 * P ** -0.61 * iota ** 0.41


def from_profiles(row, fHe=0.10, fW=1e-5):
    s = row["spec"]; p = row["prof"]
    R, a, B, Paux = s["R"], s["a"], s["B"], s["P_aux"]
    V = 2 * np.pi ** 2 * R * a ** 2
    x = np.linspace(0, 1, 4001)[:-1] + 0.5 / 4000
    rho = np.array(p["rho"])
    f = lambda k: np.interp(x, rho, np.array(p[k]))
    ne = f("ne") * 1e20; Te = f("Te"); Ti = f("Ti")
    # extrapolate to the edge linearly beyond the last reported point
    last = rho[-1]
    for arr, k, edge in ((ne, "ne", None), (Te, "Te", 0.2), (Ti, "Ti", 0.2)):
        pass
    nHe, nW = fHe * ne, fW * ne
    ni = ne - 2 * nHe - 40 * nW
    dV = 2 * V * x * (x[1] - x[0])
    W = 1.5 * np.sum((ne * Te + (ni + nHe + nW) * Ti) * 1e3 * E * dV)
    Pfus = np.sum((ni / 2) ** 2 * sv_dt(Ti) * 17.59e6 * E * dV) / 1e6
    Palpha = 0.95 * Pfus * 3.52 / 17.59
    beta = 2 * MU0 * (W / 1.5 / V) / B ** 2
    nline = np.mean(ne)
    Pnet = Palpha + Paux - row["P_rad"]               # P_rad taken from the track
    tau = W / 1e6 / Pnet
    iota23 = 0.86 + 0.12 * (2 / 3) ** 2
    t04 = iss04(a, R, nline / 1e19, B, Pnet, iota23)
    return dict(W_MJ=W / 1e6, P_fus=Pfus, P_alpha=Palpha, beta=beta, ne_line=nline, tau_E_net=tau, tau_iss04=t04,
                f_ren_net=tau / t04, track=dict(W_MJ=row["W_MJ"], P_fus=row["P_fus"], beta=row["beta"],
                                                f_ren_net=row["f_ren_net"], tau_iss04=row["tau_iss04_net"]),
                note="profiles subsampled every 2nd cell to rho 0.953 by the track; edge cells beyond are held flat")


if __name__ == "__main__":
    out = {}
    sz = json.load(open(os.path.join(RES, "reactor_size_peaked.json")))
    pick = lambda m, R, B, P: [r for r in sz if r["spec"]["model"] == m and abs(r["spec"]["R"] - R) < 1e-6
                               and r["spec"]["B"] == B and r["spec"]["P_aux"] == P][0]
    for lab, args in (("gas-cal 12.74 m 11 T 100 MW", ("gas-cal", 12.74, 11.0, 100.0)),
                      ("gas-cal 15 m 9 T 100 MW", ("gas-cal", 15.0, 9.0, 100.0)),
                      ("pellet-cal 10 m 11 T 50 MW", ("pellet-cal", 10.0, 11.0, 50.0))):
        try:
            out[lab] = from_profiles(pick(*args))
        except IndexError:
            out[lab] = "row not found"
    # Stellaris point A self-consistent ISS04 (P = W / tau): does f_ren 1 mean tau 1.46 s?
    a, R, B, W = 1.3, 12.74, 9.0, 504.65
    # line-average density of the Table 5 shape (1 - rho^2)^0.35 with ne0 5.06e20
    x = np.linspace(0, 1, 4001)
    nl = np.mean(5.06e20 * (1 - x ** 2) ** 0.35)
    iota23 = 0.86 + 0.12 * (2 / 3) ** 2
    tau = 1.0
    for _ in range(200):
        tau = iss04(a, R, nl / 1e19, B, W / tau, iota23)
    out["stellaris_point_A_iss04"] = dict(ne_line=nl, tau_selfconsistent_s=tau, paper_tau_s=1.46, P_loss_MW=W / tau,
                                          paper_P_alpha_MW=0.95 * 2700 * 3.52 / 17.59,
                                          sv_check_10keV=sv_dt(10.0), sv_check_20keV=sv_dt(20.0))
    json.dump(out, open(sys.argv[1], "w"), indent=1, default=float)
    print(json.dumps(out, indent=1, default=float))
