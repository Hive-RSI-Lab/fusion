"""FLiBe -> sCO2 printed-circuit heater: 1-D counterflow model, steady march and 200-cell transient
with a Stefan frozen-salt layer on the salt-side wall.

Geometry (per channel pair; the plant is N identical pairs)  [invented: a typical PCHE layout]
  semicircular etched channels, radius 1.0 mm, both sides: flow area 1.571e-6 m2, wetted perimeter
  5.142e-3 m, hydraulic diameter 1.222 mm; heat-transfer perimeter = wetted perimeter on each side;
  effective wall thickness between the streams 0.6 mm; metal cross-section 4.5e-6 m2 per pair.
  CO2 mass flux 600 kg/m2/s at design sets N; the length is solved so CO2 leaves at the design TIT.
Alloy 617 wall: k 22 W/m/K, rho 8360 kg/m3, cp 500 J/kg/K near 800 K  [extrapolated: Special Metals
  Inconel 617 data sheet, values not re-read].
Salt film: laminar (Re ~ 50), fully developed Nu = 4.09 for a semicircular duct, constant flux
  (Shah and London 1978, Laminar Flow Forced Convection in Ducts, ch. on semicircular ducts)
  [extrapolated: the thermal entry region gives higher Nu, so this is the cold-wall (conservative)
  side; Nu_T = 2.92 is run as a sensitivity].  Laminar friction fRe = 64  [extrapolated].
CO2 film: Gnielinski (1976), Int. Chem. Eng. 16, 359, with the Petukhov friction factor
  f = (0.79 ln Re - 1.64)^-2, local HEOS properties  [measured correlation, +-10-20 %].
Frozen layer: one-phase Stefan model.  Interface at the liquidus 732 K; salt film delivers
  q_in = h_s P (T_s - T_f); conduction through the crust and half wall carries q_out; the front moves
  at (q_out - q_in)/(rho_sol L_f P).  The film/crust switch is blended over delta_1 = 2 um to keep the
  ODEs smooth.  The salt channel is called plugged when the layer reaches 0.5 mm (the inscribed radius
  of the 1 mm semicircle).  Validated against Neumann's analytic solution in validate.py.
"""
import numpy as np
from scipy.integrate import solve_ivp
from scipy.sparse import lil_matrix

import co2

R_CH = 1.0e-3
A_CH = np.pi * R_CH ** 2 / 2
P_CH = np.pi * R_CH + 2 * R_CH
DH = 4 * A_CH / P_CH
T_WALL = 0.6e-3
K_WALL = 22.0
A_METAL = 4.5e-6
RHO_W, CP_W = 8360.0, 500.0
NU_SALT = 4.09
G_DESIGN = 600.0
DELTA_PLUG = 0.5e-3
DELTA_1 = 2e-6


def gnielinski(Re, Pr):
    Re = np.maximum(Re, 1.0)
    f = (0.79 * np.log(np.maximum(Re, 2300.0)) - 1.64) ** -2
    nu_t = (f / 8) * (Re - 1000) * Pr / (1 + 12.7 * np.sqrt(f / 8) * (Pr ** (2 / 3) - 1))
    w = np.clip((Re - 2300.0) / 1700.0, 0.0, 1.0)          # linear blend 2300-4000
    return np.where(Re < 2300, 4.09, (1 - w) * 4.09 + w * np.maximum(nu_t, 4.09)), f


class Heater:
    def __init__(self, table, N_pairs, L, nz=200, nu_salt=NU_SALT, t_wall=T_WALL, fc=1.0):
        self.tab = table
        self.fc = fc                                       # CO2 film multiplier (sensitivity)
        self.N = N_pairs
        self.L = L
        self.nz = nz
        self.dz = L / nz
        self.h_s = nu_salt * co2.K_SALT / DH
        self.Rs = 1.0 / (self.h_s * P_CH)                  # K m / W per pair
        self.Rwh = t_wall / (2 * K_WALL * P_CH)           # half wall
        self._slice_P = None

    def props(self, P):
        if self._slice_P != P:
            self._sl = self.tab.at(P); self._slice_P = P
        return self._sl

    def co2_film(self, h, P, mdot_pair):
        s = self.props(P)
        T = np.interp(h, s["h"], s["T"])
        mu = np.interp(T, s["T"], s["mu"]); k = np.interp(T, s["T"], s["k"])
        cp = np.interp(T, s["T"], s["cp"]); rho = np.interp(T, s["T"], s["rho"])
        Re = abs(mdot_pair) / A_CH * DH / mu
        Nu, f = gnielinski(Re, mu * cp / k)
        return T, self.fc * Nu * k / DH, rho, f, Re

    # ---------------------------------------------------------------- steady march
    def march(self, m_c, h_in, P, m_s, Ts_cold, nz=None, profiles=False):
        """March from the cold end (CO2 in, salt out) with total flows m_c, m_s (kg/s).  Returns the salt
        temperature reached at the hot end, CO2 outlet enthalpy, and (optionally) profiles."""
        nz = self.nz if nz is None else nz
        dz = self.L / nz
        mc, ms = m_c / self.N, m_s / self.N
        h, Ts = h_in, Ts_cold
        rows = []
        dp = 0.0

        def deriv(h, Ts):
            Tc, hc, rho, f, Re = self.co2_film(h, P, mc)
            Rc = 1.0 / (hc * P_CH)
            q = (Ts - Tc) / (self.Rs + 2 * self.Rwh + Rc)          # W/m per pair
            return q / mc, q / (ms * co2.CP_SALT), q, Tc, rho, f
        for i in range(nz):
            k1 = deriv(h, Ts)
            k2 = deriv(h + 0.5 * dz * k1[0], Ts + 0.5 * dz * k1[1])
            if profiles:
                q = k1[2]
                rows.append((i * dz, Ts, k1[3], Ts - q * self.Rs, q))
            G = mc / A_CH
            dp += k2[5] * dz / DH * G * G / (2 * k2[4])
            h += dz * k2[0]; Ts += dz * k2[1]
        out = dict(Ts_hot=Ts, h_out=h, dP_co2=dp)
        if profiles:
            a = np.array(rows)
            out.update(z=a[:, 0], Ts=a[:, 1], Tc=a[:, 2], Tws=a[:, 3], q=a[:, 4])
        return out

    def wall_profile(self, m_c, h_in, P, m_s, Ts_cold):
        """Steady salt-side wall surface temperature along the heater (no crust)."""
        r = self.march(m_c, h_in, P, m_s, Ts_cold, profiles=True)
        return r

    def salt_dP(self, m_s, T=850.0):
        ms = m_s / self.N
        mu = co2.mu_salt(T); rho = co2.rho_salt(T)
        Re = ms / A_CH * DH / mu
        return 64.0 / Re * self.L / DH * (ms / A_CH) ** 2 / (2 * rho)

    # ---------------------------------------------------------------- transient
    def transient(self, t_end, drive, y0=None, P=None, t_eval=None, max_step=np.inf, rtol=1e-6,
                  stop_on_plug=True, recirc=0.0, loop=None):
        """200-cell transient.  drive(t) -> (m_c, h_in, m_s, Ts_in) totals.  State per cell:
        Ts (salt), Tw (wall mid-plane), h (CO2), delta (frozen layer).
        recirc r: heater CO2 flow is (1+r) m_c, inlet the mix of h_in and r parts of heater outlet.
        loop: None or (M_cp J/K, P_blanket(t) W): the salt inlet temperature is then one extra state,
        a well-mixed salt loop heated by the blanket and cooled by the heater return."""
        nz, dz = self.nz, self.dz
        sl = self.props(P)
        Tf, Lf, ks, rsol = co2.T_FREEZE, co2.L_FUSION, co2.K_SOLID, co2.RHO_SOLID
        Cw = RHO_W * CP_W * A_METAL * dz
        Rs, Rwh = self.Rs, self.Rwh
        N = self.N

        def unpack(y):
            return y[0:nz], y[nz:2 * nz], y[2 * nz:3 * nz], y[3 * nz:4 * nz]

        def fluxes(t, y):
            Ts, Tw, h, d = unpack(y)
            m_c, h_in, m_s, Ts_in = drive(t)
            if recirc > 0:
                h_in = (h_in + recirc * h[-1]) / (1 + recirc)
                m_c = m_c * (1 + recirc)
            if loop is not None:
                Ts_in = y[4 * nz]
            mc, ms = m_c / N, m_s / N
            Tc = np.interp(h, sl["h"], sl["T"])
            mu = np.interp(Tc, sl["T"], sl["mu"]); kk = np.interp(Tc, sl["T"], sl["k"])
            cp = np.interp(Tc, sl["T"], sl["cp"]); rho = np.interp(Tc, sl["T"], sl["rho"])
            Re = abs(mc) / A_CH * DH / mu
            Nu, _ = gnielinski(Re, mu * cp / kk)
            Rc = 1.0 / (self.fc * Nu * kk / DH * P_CH)
            dpos = np.maximum(d, 0.0)
            w = dpos / (dpos + DELTA_1)
            q0 = (Ts - Tw) / (Rs + Rwh)
            q_in = (Ts - Tf) / Rs
            q_out = (Tf - Tw) / (dpos / (ks * P_CH) + Rwh)
            q_salt = (1 - w) * q0 + w * q_in
            q_wall = (1 - w) * q0 + w * q_out
            q_c = (Tw - Tc) / (Rwh + Rc)
            rate = (q_out - q_in) / (rsol * Lf * P_CH)
            ddelta = np.where(rate > 0, rate, rate * w)
            ddelta = np.where((q_out - q_in > 0) | (d > 0), ddelta, 0.0)
            # salt-side wall surface temperature (crust-free part)
            Tws = Tw + q0 * Rwh
            return dict(Ts=Ts, Tw=Tw, h=h, d=d, Tc=Tc, rho=rho, q_salt=q_salt, q_wall=q_wall,
                        q_c=q_c, ddelta=ddelta, Tws=Tws, mc=mc, ms=ms, h_in=h_in, Ts_in=Ts_in)

        def rhs(t, y):
            F = fluxes(t, y)
            Ts, h = F["Ts"], F["h"]
            Ts_up = np.append(Ts[1:], F["Ts_in"])          # salt flows from cell nz-1 to 0
            h_up = np.append(F["h_in"], h[:-1])
            Csalt = co2.rho_salt(Ts) * co2.CP_SALT * A_CH * dz
            dTs = (F["ms"] * co2.CP_SALT * (Ts_up - Ts) - F["q_salt"] * dz) / Csalt
            dTw = (F["q_wall"] - F["q_c"]) * dz / Cw
            dh = (F["mc"] * (h_up - h) + F["q_c"] * dz) / (F["rho"] * A_CH * dz)
            parts = [dTs, dTw, dh, F["ddelta"]]
            if loop is not None:
                Mcp, Pblk = loop
                parts.append([(F["ms"] * N * co2.CP_SALT * (Ts[0] - F["Ts_in"]) + Pblk(t)) / Mcp])
            return np.concatenate(parts)

        ny = 4 * nz + (1 if loop is not None else 0)
        S = lil_matrix((ny, ny), dtype=int)
        if recirc > 0:
            S[2 * nz, 3 * nz - 1] = 1
            S[2 * nz, 0:4 * nz] = 1
        if loop is not None:
            S[4 * nz, :] = 1
            S[:, 4 * nz] = 1
        for b in range(4):
            for c in range(4):
                for off in (-1, 0, 1):
                    i = np.arange(nz); j = i + off
                    ok = (j >= 0) & (j < nz)
                    S[b * nz + i[ok], c * nz + j[ok]] = 1
        events = []
        if stop_on_plug:
            def plug(t, y):
                return DELTA_PLUG - y[3 * nz:4 * nz].max()
            plug.terminal = True; plug.direction = -1
            events.append(plug)
        sol = solve_ivp(rhs, (0.0, t_end), y0, method="BDF", jac_sparsity=S.tocsr(), rtol=rtol,
                        atol=np.concatenate([np.full(2 * nz, 1e-4), np.full(nz, 1e-2),
                                             np.full(nz, 1e-10), np.full(ny - 4 * nz, 1e-4)]),
                        t_eval=t_eval, events=events or None, max_step=max_step)
        sol.fluxes = fluxes
        return sol

    def steady_state_y(self, m_c, h_in, P, m_s, Ts_in, recirc=0.0):
        """Initial state: integrate the transient model at constant drive to steady state."""
        nz = self.nz
        s = self.props(P)
        Tc0 = np.interp(h_in, s["h"], s["T"])
        y0 = np.concatenate([np.full(nz, Ts_in - 50.0), np.full(nz, 0.5 * (Ts_in + Tc0)),
                             np.full(nz, h_in), np.zeros(nz)])
        drive = lambda t: (m_c, h_in, m_s, Ts_in)  # noqa: E731
        sol = self.transient(1200.0, drive, y0=y0, P=P, t_eval=[1200.0], stop_on_plug=False,
                             recirc=recirc)
        return sol.y[:, -1]
