"""1-D large-signal klystron solver (Lagrangian disk model, AJDISK / KlyC-1D class).

Physics (all SI):
  * The beam is cut into N charged disks per RF period (radius b, uniform, in a drift tube of radius a).
    The independent variable is z; each disk carries its arrival time t_j(z) and Lorentz factor g_j(z):
        dt/dz = 1/(beta c),   dg/dz = Re[ V_n e^{i h w t} ] G_n(z - z_n) / (m c^2/e)  +  space charge.
  * Gap field G_n(z): beam-averaged axial profile of a gap of length d at the tunnel radius a, from the
    standard Fourier form  E(k,r) = V sinc(k d/2) I0(tau r)/I0(tau a),  tau^2 = k^2 - (h w/c)^2
    (Branch 1961, IRE Trans. ED-8, 193; Caryotakis, "High power klystrons", SLAC-PUB-7731 (1998)),
    averaged over the beam radius:  <I0(tau r)>_{r<b} = 2 I1(tau b)/(tau b).
  * Space charge: field of a uniform charged disk in a grounded tube, beam-averaged and Lorentz
    contracted (rest-frame distance g |dz|):
        E(dz) = sign(dz) (sigma/eps0) sum_n w_n exp(-p_n g |dz| / a),
        w_n = 2 J1(p_n b/a)^2 / (p_n^2 J1(p_n)^2)       (derived here; sum 2 w_n = 1 checks the
    infinite-sheet limit).  Disk-to-disk distance at a common time:  dz_ij = v_j (t_j - t_i)
    (the AJDISK approximation; Eppley, SLAC-PUB-4790 (1988)).  Nearest periodic image only.
  * Cavities: parallel RLC, Z = (R/Q) Q_L / (1 + i tan psi), Q_L^-1 = Q0^-1 + Qext^-1.
    Induced current (from energy balance, so that 1/2 Re[V I*] is exactly the power the beam gives
    the gap):  I = -(2 I0/N) sum_j int G(z) exp(-i h w t_j) dz.  Gap voltage V = Z (I + I_gen); the
    input cavity has a matched generator, |I_gen| = sqrt(8 P_in / R_ext).  V is solved self-consistently
    for each cavity (2-real-unknown root on the gap window), cavity by cavity down the tube.
  * Output: P_out = |V|^2 / (2 R_ext); wall loss in every cavity |V|^2/(2 R_0): copper losses at 8 GHz
    enter the efficiency through Q0.
What it leaves out (stated in deep.md): radial dynamics (2-D bunch shape), multi-gap output cavities,
the beam's own space-charge potential depression, and magnetic focusing.  1-D disk codes are known to
read a few points higher than 2-D/3-D PIC for the same tube [extrapolated, see deep.md].
"""
from __future__ import annotations

import math

import numpy as np
from scipy.optimize import root
from scipy.special import i0e, i1e, j1, jn_zeros

C = 299792458.0
QE = 1.602176634e-19
EPS0 = 8.8541878128e-12
MC2 = 510998.95  # electron rest energy, eV


def beta_of(g):
    return np.sqrt(1.0 - 1.0 / (g * g))


class Tube:
    """Beam + geometry.  P_beam fixed; V0, I0 from perveance K (A/V^1.5)."""

    def __init__(self, K_uP=0.4, f=8.0e9, P_beam=0.8e6, bea=0.65, fill=0.65, theta_gap=0.9, N=32,
                 RQ=100.0, Q0=3500.0, RQ_h2=60.0, Qext_in=300.0, nmodes=24,
                 gap_win=9.0, gap_nd=14, dz_frac=160):
        self.K = K_uP * 1e-6
        self.f = f
        self.w = 2 * math.pi * f
        self.T = 1.0 / f
        self.P_beam = P_beam
        self.V0 = (P_beam / self.K) ** 0.4
        self.I0 = self.K * self.V0 ** 1.5
        self.g0 = 1.0 + self.V0 / MC2
        self.v0 = C * beta_of(self.g0)
        self.a = bea * self.v0 / self.w          # tunnel radius from beta_e a [extrapolated design rule 0.6-0.8]
        self.b = fill * self.a                    # beam radius, fill factor b/a
        self.d = theta_gap * self.v0 / self.w     # gap length: transit angle theta_gap rad
        self.N = N
        self.RQ, self.Q0, self.RQ_h2, self.Qext_in = RQ, Q0, RQ_h2, Qext_in
        # space-charge kernel table F(x) = sum w_n exp(-p_n x / a), x = rest-frame distance
        p = jn_zeros(0, nmodes)
        wn = 2 * j1(p * self.b / self.a) ** 2 / (p ** 2 * j1(p) ** 2)
        self._p, self._wn = p, wn
        self.xtab = np.linspace(0.0, 12 * self.a, 3001)
        self.Ftab = (wn[None, :] * np.exp(-p[None, :] * self.xtab[:, None] / self.a)).sum(1)
        self.Qd = self.I0 * self.T / N
        self.Ksc = self.Qd / (math.pi * self.b ** 2 * EPS0) / MC2      # 1/m per unit kernel
        # plasma reduction factor at k = w/v0 (for normalising drift lengths)
        self.Rred = self.reduction(self.w / self.v0)
        rho = self.I0 / (math.pi * self.b ** 2 * self.v0)
        wp = math.sqrt(QE * rho / (EPS0 * 9.1093837015e-31))
        self.wq = self.Rred * wp / self.g0 ** 1.5
        self.lam_q = 2 * math.pi * self.v0 / self.wq
        self._gap_cache = {}
        self.gap_win, self.gap_nd, self.dz_frac = gap_win, gap_nd, dz_frac

    def reduction(self, k):
        al = self._p * self.g0 / self.a
        return math.sqrt(float((2 * self._wn * k * k / (al ** 2 + k * k)).sum()))

    def gap_profile(self, h, d=None):
        """Beam-averaged axial profile G(z) [1/m] (int G dz -> 1 for k->0) on its window."""
        d = self.d if d is None else d
        key = (h, round(d, 9))
        if key in self._gap_cache:
            return self._gap_cache[key]
        k0 = h * self.w / C
        kmax = 60.0 / (self.a - self.b)
        k = np.linspace(0.0, kmax, 20001)
        tau = np.sqrt(np.maximum(k * k - k0 * k0, 0.0)) + 1e-12
        ratio = 2 * i1e(tau * self.b) / (tau * self.b * i0e(tau * self.a)) * np.exp(tau * (self.b - self.a))
        Ek = np.sinc(k * d / 2 / math.pi) * ratio
        zmax = d / 2 + self.gap_win * self.a / 2.405
        nz = max(21, int(2 * zmax / (d / self.gap_nd)) | 1)
        z = np.linspace(-zmax, zmax, nz)
        G = np.trapezoid(Ek[None, :] * np.cos(k[None, :] * z[:, None]), k, axis=1) / math.pi
        self._gap_cache[key] = (z, G)
        return z, G

    def coupling(self, h, beta_e_k):
        """M at wave number k (beam-averaged), analytic, for validation."""
        k0 = h * self.w / C
        tau = math.sqrt(max(beta_e_k ** 2 - k0 ** 2, 0.0)) + 1e-12
        ratio = 2 * i1e(tau * self.b) / (tau * self.b * i0e(tau * self.a)) * math.exp(tau * (self.b - self.a))
        return float(np.sinc(beta_e_k * self.d / 2 / math.pi) * ratio)

    # ------------------------------------------------------------------ integrator
    def sc_force(self, t, g):
        if self.Ksc == 0.0:
            return 0.0
        dt = t[None, :] - t[:, None]                    # t_j - t_i
        dt -= self.T * np.round(dt / self.T)            # nearest image
        v = C * beta_of(g)
        dz = v[None, :] * dt                            # z_i - z_j
        x = np.abs(dz) * g[None, :]
        F = np.interp(x, self.xtab, self.Ftab, right=0.0)
        np.fill_diagonal(F, 0.0)
        return self.Ksc * (np.sign(dz) * F).sum(1)

    def drift(self, t, g, L, dz_max):
        n = max(1, int(math.ceil(L / dz_max)))
        h = L / n
        for _ in range(n):
            a1 = self.sc_force(t, g)
            v1 = C * beta_of(g)
            tm, gm = t + 0.5 * h / v1, g + 0.5 * h * a1
            gm = np.maximum(gm, 1.0 + 1e-7)
            a2 = self.sc_force(tm, gm)
            t = t + h / (C * beta_of(gm))
            g = g + h * a2
            if g.min() < 1.0 + 2e-4:
                return t, np.maximum(g, 1 + 1e-7), True
        return t, g, False

    def gap(self, t, g, V, h, zG, G):
        """Integrate through the gap window with voltage V; return state and sum int G e^{-ihwt} dz."""
        dzs = zG[1] - zG[0]
        acc = 0j
        Gm = 0.5 * (G[:-1] + G[1:])
        refl = False
        for i in range(len(zG) - 1):
            ph = np.exp(1j * h * self.w * t)
            a1 = self.sc_force(t, g) + (V * ph).real * G[i] / MC2
            v1 = C * beta_of(g)
            tm, gm = t + 0.5 * dzs / v1, np.maximum(g + 0.5 * dzs * a1, 1 + 1e-7)
            phm = np.exp(1j * h * self.w * tm)
            a2 = self.sc_force(tm, gm) + (V * phm).real * Gm[i] / MC2
            acc += Gm[i] * dzs * np.conj(phm).sum()
            t = t + dzs / (C * beta_of(gm))
            g = g + dzs * a2
            if g.min() < 1.0 + 2e-4:
                refl = True
                g = np.maximum(g, 1 + 1e-7)
        return t, g, acc, refl


def cavity_Z(RQ, Q0, Qext, psi):
    QL = 1.0 / (1.0 / Q0 + (1.0 / Qext if Qext else 0.0))
    return RQ * QL / (1 + 1j * math.tan(psi))


def simulate(tube: Tube, cavs, drifts, P_in, keep=False, dz_drift=None):
    """cavs: list of dicts {h, psi, Qext (None for idlers), RQ, Q0}; cavs[0] = input, cavs[-1] = output.
    drifts: list of len(cavs)-1 centre-to-centre distances [m].  Returns dict of results."""
    N = tube.N
    t = np.arange(N) * tube.T / N
    g = np.full(N, tube.g0)
    dz_drift = dz_drift or min(tube.lam_q / tube.dz_frac, 2 * tube.a)
    out = dict(V=[], I=[], Pcav=[], refl=False)
    for n, cv in enumerate(cavs):
        h = cv.get("h", 1)
        zG, G = tube.gap_profile(h, cv.get("d"))
        if n > 0:
            L = drifts[n - 1] - (zG[-1] - zG[0])
            if L < 0:
                return dict(ok=False, why="overlap")
            t, g, refl = tube.drift(t, g, L, dz_drift)
            if refl:
                out["refl"] = True
                return dict(ok=False, why="reflected in drift", V=out["V"])
        RQ = cv.get("RQ", tube.RQ if h == 1 else tube.RQ_h2)
        Q0 = cv.get("Q0", tube.Q0 if h == 1 else tube.Q0 / math.sqrt(h))
        Qext = cv.get("Qext")
        Z = cavity_Z(RQ, Q0, Qext, cv.get("psi", 0.0))
        Ig = 0j
        if n == 0:
            Ig = math.sqrt(8 * P_in / (RQ * Qext))
        state = {}

        def F(x):
            V = x[0] + 1j * x[1]
            t1, g1, acc, refl = tube.gap(t, g, V, h, zG, G)
            I = -(2 * tube.I0 / N) * acc
            state.update(t=t1, g=g1, I=I, refl=refl)
            r = V - Z * (I + Ig)
            return [r.real / tube.V0, r.imag / tube.V0]

        # initial guess: fixed point from the incoming beam
        x0 = [0.0, 0.0]
        F(x0)
        Vg = Z * (state["I"] + Ig)
        x0 = [Vg.real, Vg.imag]
        sol = root(F, x0, method="hybr", options=dict(xtol=1e-7, factor=0.3))
        Vsol = sol.x[0] + 1j * sol.x[1]
        F(sol.x)
        if not sol.success and max(abs(np.array(F(sol.x)))) > 1e-4:
            return dict(ok=False, why=f"cavity {n} no convergence", V=out["V"] + [Vsol])
        if state["refl"]:
            return dict(ok=False, why=f"reflected in cavity {n}", V=out["V"] + [Vsol])
        t, g = state["t"], state["g"]
        I = state["I"]
        out["V"].append(Vsol)
        out["I"].append(I)
        out["Pcav"].append(0.5 * (Vsol * np.conj(I)).real)   # power from beam into gap (all cavities)
        out.setdefault("Pwall", []).append(abs(Vsol) ** 2 / (2 * RQ * Q0))
        if n == len(cavs) - 1:
            out["Pout"] = abs(Vsol) ** 2 / (2 * RQ * Qext)
    KE = (g - 1) * MC2                                  # spent energies, eV
    P_spent = tube.I0 * KE.mean()
    out["eta_e"] = 1 - P_spent / tube.P_beam            # electronic efficiency (beam power extracted)
    out["eta_out"] = out["Pout"] / tube.P_beam          # RF out / beam power, before collector
    out["P_in_avail"] = P_in
    # energy balance: beam loss = sum of gap powers (input gap gives power to the beam, Pcav[0] < 0)
    out["dE_balance"] = (tube.P_beam - P_spent - sum(out["Pcav"])) / tube.P_beam
    out["ok"] = True
    out["KE_eV"] = KE
    out["Vmax_over_V0"] = max(abs(v) for v in out["V"]) / tube.V0
    out["Vout_over_V0"] = abs(out["V"][-1]) / tube.V0
    out["minKE_over_V0"] = KE.min() / tube.V0
    return out
