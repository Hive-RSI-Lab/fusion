"""Convergence version of deep/transport.py (imported, not edited).

Changes against deep/transport.py, nothing else touched (sources, neoclassics, current diffusion, sawteeth,
L-H, schedule and flux accounting are inherited unchanged):
 1. Stiff mask fixed and stiff chi made implicit. The energy equation is solved by Newton iteration with an
    analytic tridiagonal Jacobian. Face flux F = g_f chi_f (T_L - T_R), where
        chi_f = chi0 + 0.02 + chi_stiff * w * ln(1 + exp((R/L_T,f - R/L_Tc)/w))   (softplus, w = 0.25)
    and R/L_T,f = R0 (T_L - T_R) / (d a sqrt(kappa) (T_L+T_R)/2) on the same face.
    The stiff term acts on every face with rho_f <= rho_ped, including the face that couples the last core
    cell to the pedestal top. That face was excluded by the strict `<` mask in deep.
    There is no lag, no relaxation and no 9-point smoothing.
 2. The pedestal comes from eped.py. p_ped is held fixed, T_ped(t) = p_ped / (2 n_e(rho_ped, t)), and
    rho_ped = 1 - Delta_rho. In H-mode T is a Dirichlet value at the exact rho_ped, coupled to the last core
    cell over the distance rho_ped - r_k. Cells outside rho_ped get the linear T_ped -> T_sep profile.
    T_ped_now still relaxes with tau_ped 3 s, as in deep.
 3. Calibration rule (one rule, identical at every N), chosen with chi_rule:
      "H98"   : as deep. In H-mode chi0 in [1e-3, 50] is bisected so W follows dW/dt = P_net - W/(H98 tau_IPB98),
                with H98 fixed (not recalibrated per N). Floor hits are counted.
      "floor" : in H-mode chi0 = 1e-3. The core is then set by the stiff term plus the pedestal: no
                confinement-scaling target at all.
    L-mode and ramp use the ITER89-P bisection of deep in both rules.
 4. Access ends when the plasma is in H-mode, n_avg >= n_flat, and either P_fus >= 0.95 x 525 MW or 60 s
    have passed since n_flat was reached. The run then continues to flux exhaustion, so a low burn is
    reported rather than aborted.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "deep"))
sys.path.insert(0, HERE)
import transport as tr  # noqa: E402
from transport import E1, MU0, neo, tridiag_solve, n_shape, ph  # noqa: E402
import eped  # noqa: E402

W_SOFT = 0.25


def softplus(x, w):
    z = x / w
    return w * np.where(z > 30, z, np.log1p(np.exp(np.minimum(z, 30))))


def sigmoid(x, w):
    return 0.5 * (1 + np.tanh(0.5 * x / w))


class PulseC(tr.Pulse):
    def __init__(self, chi_rule="H98", ped=None, **kw):
        if ped is None:
            ped = eped.eped(R0=kw.get("R0", 4.40), a=kw.get("a", 1.13), kappa=kw.get("kappa_sep", 1.84),
                            delta=kw.get("delta", 0.375), B0=kw.get("B0", 9.2), Ip=kw.get("Ip", 7.8),
                            n_avg=kw.get("n_flat", 1.30))
        self.ped = ped
        kw.setdefault("rho_ped", float(ped["rho_ped"]))
        kw.setdefault("T_ped", float(ped["T_ped"]))
        super().__init__(**kw)
        self.chi_rule = chi_rule
        self.p_ped = float(ped["p_ped"])
        self.n_floor = 0
        self.n_Hsteps = 0
        self.t_nflat = None
        self.H98_out = None
        self.newton_fail = 0
        self.chi_s = np.zeros(self.g.N + 1)

    def T_ped_target(self):
        ne_ped = self.n_avg * 1e20 * n_shape(self.p["rho_ped"])
        return self.p_ped / (2 * ne_ped * E1)

    # ------------------------------------------------------------ implicit energy solve
    def solve_T(self, c0, A, rhs0, nf_core, T_start):
        p, g = self.p, self.g
        N = g.N
        ac = p["a"] * np.sqrt(p["kappa"])
        H = self.mode == "H"
        rp = p["rho_ped"]
        if H:
            k = int(np.searchsorted(g.r, rp)) - 1          # last core cell (r_k < rho_ped)
            Tb, db, Vb = self.T_ped_now, rp - g.r[k], 4 * np.pi ** 2 * p["R0"] * p["kappa"] * p["a"] ** 2 * rp
        else:
            k = N - 1
            Tb, db, Vb = p["T_sep"], g.h / 2, g.Vpf[-1]
        nb = float(np.interp(rp if H else 1.0, g.rf, nf_core))
        # interior faces 1..k (between cells f-1 and f), plus the boundary face of cell k
        fi = np.arange(1, k + 1)
        gi = E1 * g.Vpf[fi] * g.G * nf_core[fi] / g.h
        gb = E1 * Vb * g.G * nb / db
        stiff_i = g.rf[fi] <= rp
        stiff_b = H or (1.0 <= rp)
        T = np.maximum(T_start[:k + 1].copy(), 0.03)
        Ai, R0 = A[:k + 1], p["R0"]
        rhs = rhs0[:k + 1]

        def face(TL, TR, d, on):
            Tm = np.maximum(0.5 * (TL + TR), 0.05)
            x = R0 * (TL - TR) / (d * ac * Tm) - p["RLTc"]
            cs = p["chi_stiff"] * softplus(x, W_SOFT) * on
            dcs = p["chi_stiff"] * sigmoid(x, W_SOFT) * on
            dxL = R0 / (d * ac) * (1 / Tm - (TL - TR) / (2 * Tm ** 2))
            dxR = R0 / (d * ac) * (-1 / Tm - (TL - TR) / (2 * Tm ** 2))
            chi = c0 + 0.02 + cs
            return chi, cs, dcs * dxL, dcs * dxR

        ok = False
        for it in range(60):
            TL, TR = T[:-1], T[1:]
            chi, cs, dL, dR = face(TL, TR, g.h, stiff_i)
            F = gi * chi * (TL - TR)                       # outward flux through faces 1..k
            dFL = gi * (chi + (TL - TR) * dL)
            dFR = gi * (-chi + (TL - TR) * dR)
            chib, csb, dLb, _ = face(T[-1:], np.array([Tb]), db, stiff_b)
            Fb = gb * chib * (T[-1] - Tb)
            dFbL = gb * (chib + (T[-1] - Tb) * dLb)
            Res = Ai * T - rhs
            Res[:-1] += F
            Res[1:] -= F
            Res[-1] += Fb[0]
            di = Ai.copy()
            up = np.zeros(k + 1)
            lo = np.zeros(k + 1)
            di[:-1] += dFL
            up[:-1] += dFR
            lo[1:] -= dFL
            di[1:] -= dFR
            di[-1] += dFbL[0]
            dT = tridiag_solve(lo, di, up, -Res)
            lam = 1.0
            rel = np.max(np.abs(dT) / np.maximum(T, 0.1))
            if rel > 0.3:
                lam = 0.3 / rel
            T = np.maximum(T + lam * dT, 0.02)
            if rel < 1e-7 and lam == 1.0:
                ok = True
                break
        if not ok:
            self.newton_fail += 1
        Tn = np.empty(N)
        Tn[:k + 1] = T
        if H:
            ro = g.r[k + 1:]
            Tn[k + 1:] = Tb + (p["T_sep"] - Tb) * (ro - rp) / (1 - rp)
        chs = np.zeros(N + 1)
        chs[fi] = cs
        self.chi_s = chs
        return Tn

    # ------------------------------------------------------------ one step (deep step with new energy solve)
    def step(self, dt, energy_only=False):
        p, g = self.p, self.g
        ne_old = self.ne()
        self.update_schedule(dt)
        ne = self.ne()
        ntot = ne * (1 + p["f_dil"])
        ntot_old = ne_old * (1 + p["f_dil"])
        pf = self.psi_prime_face()
        eta, jbs, q = neo(p, g, self.T, ne, pf)
        I_f, j = self.current_profile()
        jni = jbs + self.j_ec
        pfus, palpha, q_ohm, q_aux, q_br, q_syn = self.sources(self.T, ne, eta, j, jni)
        Q = palpha + q_ohm + q_aux - q_br - q_syn
        nf = np.interp(g.rf, g.r, ntot)
        A = 1.5 * E1 * ntot * g.dV / dt
        rhs0 = 1.5 * E1 * ntot_old * self.T * g.dV / dt + Q * g.dV
        if self.mode == "H":
            self.T_ped_now += (self.T_ped_target() - self.T_ped_now) * min(dt / p["tau_ped"], 1.0)

        W_old = float(np.sum(1.5 * E1 * ntot_old * self.T * g.dV))
        Pin = np.sum((palpha + q_ohm + q_aux) * g.dV)
        Prad = np.sum((q_br + q_syn) * g.dV)
        P_net = (Pin - Prad) / 1e6
        self.Pl_s = P_net if self.Pl_s is None else self.Pl_s + (P_net - self.Pl_s) * min(dt / 1.0, 1.0)

        def Wof(Tn):
            return float(np.sum(1.5 * E1 * ntot * Tn * g.dV))

        T0 = self.T
        if self.mode == "H" and self.chi_rule == "floor":
            c0 = 1e-3
            Tn = self.solve_T(c0, A, rhs0, nf, T0)
            W = Wof(Tn)
        else:
            tau_t = self.tau_target(max(P_net, 1.0))
            W_goal = W_old + (tau_t * max(P_net, 0.0) * 1e6 - W_old) * dt / (tau_t + dt)
            lo_c, hi_c = 1e-3, 50.0
            c0 = min(max(self.chi0, lo_c), hi_c)
            floor_hit = False
            for _ in range(40):
                Tn = self.solve_T(c0, A, rhs0, nf, T0)
                W = Wof(Tn)
                if abs(W / W_goal - 1) < 2e-3:
                    break
                if W > W_goal:
                    lo_c = c0
                else:
                    hi_c = c0
                    if c0 <= 1.0001e-3:
                        floor_hit = True
                        break
                if hi_c < 49.9:
                    c0 = np.sqrt(lo_c * hi_c)
                else:
                    c0 = min(c0 * 3, 50.0)
                if hi_c / lo_c < 1.001:
                    break
                if lo_c <= 1e-3 and hi_c <= 1.0001e-3 * 1.001:
                    break
                if W < W_goal and c0 > 1e-3 and lo_c == 1e-3 and hi_c < 2e-3:
                    pass
            if self.mode == "H":
                self.n_Hsteps += 1
                if floor_hit or c0 <= 1.01e-3:
                    self.n_floor += 1
        if self.mode == "H" and self.chi_rule == "floor":
            self.n_Hsteps += 1
            self.n_floor += 1
        self.chi0 = float(c0)
        dWdt = (W - W_old) / dt
        self.W_prev = W
        P_lh_loss = (Pin - dWdt) / 1e6
        P_L = (Pin - Prad - dWdt) / 1e6
        tau_ipb = ph.tau_ipb98(self.Ip(self.t), p["B0"], max(P_L, 1.0), self.n_avg * 10, 2.5, p["R0"], p["a"],
                               p["kappa"])
        H98 = W / max(P_L * 1e6, 1e6) / tau_ipb
        self.H98_out = H98 if self.H98_out is None else self.H98_out + (H98 - self.H98_out) * min(dt / 5.0, 1.0)
        self.T = Tn
        Plh = self.p_lh()
        if self.mode == "L" and P_lh_loss > Plh and self.Ip(self.t) >= 0.95 * p["Ip"]:
            self.mode = "H"
            self.T_ped_now = float(np.interp(p["rho_ped"], g.r, self.T))
            self.t_LH = self.t if self.t_LH is None else self.t_LH
        elif self.mode == "H" and not self.lock_H and P_lh_loss < p["hyst"] * Plh and self.Pl_s < p["hyst"] * Plh:
            self.mode = "L"
        # --- poloidal flux: identical to deep
        N = g.N
        if not energy_only:
            eta, jbs, q = neo(p, g, self.T, ne, pf)
            self.update_ec(q)
            jni = jbs + self.j_ec
            D = eta * g.SI / (p["kappa"] ** 2 * p["a"] ** 2 * MU0)
            psi_b_old = self.psi_edge()
            self.t += dt
            pf_edge = p["kappa"] * MU0 * p["R0"] * self.Ip(self.t) * 1e6 / g.SI
            k = D / (g.r * g.h ** 2)
            lo = np.zeros(N)
            up = np.zeros(N)
            di = np.ones(N) / dt
            rhs = self.psi / dt - 2 * np.pi * p["R0"] * eta * jni
            di[:-1] += k[:-1] * g.rf[1:-1]
            up[:-1] = -k[:-1] * g.rf[1:-1]
            di[1:] += k[1:] * g.rf[1:-1]
            lo[1:] = -k[1:] * g.rf[1:-1]
            rhs[-1] += D[-1] * pf_edge * 1.0 / (g.r[-1] * g.h)
            self.psi = tridiag_solve(lo, di, up, rhs)
            V_edge = (self.psi_edge() - psi_b_old) / dt
        else:
            self.t += dt
            V_edge = 0.0
        crash = None
        self.last = dict(q=q, eta=eta, jbs=jbs, j=j, ne=ne, ntot=ntot, T=self.T.copy(), palpha=palpha, W=W)
        if p["sawteeth"] and not energy_only:
            crash = self.sawtooth(ne, palpha)
        I_f, j = self.current_profile()
        Ip = I_f[-1]
        Ibs = np.sum(jbs * g.dA)
        Iec = np.sum(self.j_ec * g.dA)
        Pfus = np.sum(pfus * g.dV) / 1e6
        flux = self.flux0 + (self.psi_edge() - self.psi_b0) + self.L_ext * (self.Ip(self.t) - p["Ip0"]) * 1e6
        Vtot = np.sum(g.dV)
        pav = np.sum(ntot * self.T * E1 * g.dV) / Vtot
        Bp_a = MU0 * Ip / (2 * np.pi * p["a"] * np.sqrt((1 + p["kappa"] ** 2) / 2))
        betap = 2 * MU0 * pav / Bp_a ** 2
        betaN = 100 * 2 * MU0 * pav / p["B0"] ** 2 * p["a"] * p["B0"] / (Ip / 1e6)
        _, _, qq = neo(p, g, self.T, ne, self.psi_prime_face())
        pfc = self.psi_prime_face()
        Bp2 = pfc[1:] ** 2 * g.G / (4 * np.pi ** 2 * p["R0"] ** 2)
        Bp2c = 0.5 * (Bp2 + np.roll(Bp2, 1))
        Bp2c[0] = Bp2[0] / 2
        li3 = 2 * np.sum(Bp2c * g.dV) / (MU0 ** 2 * Ip ** 2 * p["R0"])
        self.hist.append((self.t, Ip / 1e6, V_edge, flux, Pfus, self.P_aux, 1 if self.mode == "H" else 0,
                          self.n_avg, self.T[0], W / 1e6, Ibs / Ip, (Ibs + Iec) / Ip, qq[0], li3, betap, betaN,
                          self.chi0, self.Pl_s, Plh, 1.0 if crash else 0.0, self.H98_out,
                          self.T_ped_now if self.T_ped_now is not None else 0.0))
        self.last = dict(q=qq, eta=eta, jbs=jbs, j=j, ne=ne, ntot=ntot, T=self.T.copy(), palpha=palpha, W=W)
        return V_edge

    # ------------------------------------------------------------ schedule: new access-end rule
    def update_schedule(self, dt):
        p = self.p
        if self.phase != "access":
            return super().update_schedule(dt)
        t = self.t
        self.P_aux = p["P_access"]
        self.E_aux_access += self.P_aux * dt
        if self.mode == "H":
            self.n_avg = min(p["n_flat"], self.n_avg + p["dndt_H"] * dt)
        if self.n_avg >= p["n_flat"] - 1e-6 and self.t_nflat is None:
            self.t_nflat = t
        Pfus = self.hist[-1][4] if self.hist else 0.0
        if self.mode == "H" and self.n_avg >= p["n_flat"] - 1e-6 and \
                (Pfus >= 0.95 * p["P_fus_target"] or t - self.t_nflat >= 60.0):
            self.phase = "flat"
            self.t_access_end = t
            self.flux_at_access = self.hist[-1][3]

    def run(self, verbose=False, t_stop=None):
        p = self.p
        while True:
            dt = p["dt_ramp"] if self.phase != "flat" else p["dt_flat"]
            self.step(dt)
            flux = self.hist[-1][3]
            if self.phase == "flat" and flux >= p["flux_budget"]:
                self.t_flat_end = self.t
                break
            if t_stop is not None and self.t >= t_stop:
                break
            if self.t > p["t_max"]:
                break
            if self.phase == "access" and self.t - self.t_ramp_end > 1200:
                break                                   # never reached H-mode at n_flat
        s = self.summary()
        h = np.array(self.hist)
        s["hist_cols"] = s["hist_cols"] + ["H98out", "Tped"]
        if self.t_access_end is not None:
            fl = h[:, 0] >= self.t_access_end + 1500.0
            if np.sum(fl) < 10:
                fl = h[:, 0] >= self.t_access_end
            s["H98_flat"] = float(np.mean(h[fl, 20]))
            s["Tped_flat"] = float(np.mean(h[fl, 21]))
            s["fH_flat"] = float(np.mean(h[fl, 6]))
            s["T0_flat"] = float(np.mean(h[fl, 8]))
            s["chi0_flat"] = float(np.median(h[fl, 16]))
        s["floor_frac_H"] = self.n_floor / max(self.n_Hsteps, 1)
        s["newton_fail"] = self.newton_fail
        s["chi_rule"] = self.chi_rule
        s["ped"] = {k: float(v) for k, v in self.ped.items()}
        return s


if __name__ == "__main__":
    import argparse
    import json
    import time
    ap = argparse.ArgumentParser()
    ap.add_argument("--N", type=int, default=100)
    ap.add_argument("--rule", default="H98")
    ap.add_argument("--H98", type=float, default=1.976)
    ap.add_argument("--t_stop", type=float, default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    t0 = time.time()
    P = PulseC(chi_rule=a.rule, N=a.N, H98=a.H98)
    s = P.run(t_stop=a.t_stop)
    print(f"wall {time.time()-t0:.0f} s  N {a.N} rule {a.rule} H98in {a.H98}")
    for k in ("t_LH", "t_access", "t_flat", "flux_at_access", "V_flat", "fbs_flat", "fni_flat", "Pfus_flat",
              "li_flat", "H98_flat", "Tped_flat", "fH_flat", "T0_flat", "chi0_flat", "floor_frac_H",
              "newton_fail", "n_crash", "st_period"):
        print(f"  {k:15s} {s.get(k)}")
    if a.out:
        np.save(a.out + "_hist.npy", s["hist"])
        with open(a.out + "_summary.json", "w") as f:
            json.dump(dict({k: v for k, v in s.items() if k not in ("hist",)}, H98_in=a.H98, crashes=P.crashes),
                      f, default=float, indent=1)
        tr.save_final(P, a.out + "_final.npz")
