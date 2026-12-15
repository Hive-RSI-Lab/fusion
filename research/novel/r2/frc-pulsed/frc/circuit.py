"""Series RLC ring-back of a theta-pinch bank, with an optional plasma energy
sink. Recovery is measured as the energy left in the capacitor at the first
current zero, E(t_1/2)/E0 = [V_C(t_1/2)/V0]^2."""
import numpy as np
from scipy.integrate import solve_ivp


def ringback_analytic(L, C, R):
    w0 = 1/np.sqrt(L*C)
    a = R/(2*L)
    wd = np.sqrt(w0**2 - a**2)
    Q = w0*L/R
    return dict(eta=np.exp(-2*a*np.pi/wd), Q=Q, T_half=np.pi/wd,
                I_peak_approx=None)


def ringback_ode(L, C, R, V0, E_sink=0.0, t_sink=(0.0, None)):
    """Integrate q, I with an extra resistance R_p switched on in the window
    t_sink (plasma formation/heating), tuned so it absorbs E_sink. Returns
    recovery at first current zero and the waveform peak current."""
    wd = 1/np.sqrt(L*C)
    t1 = np.pi/wd*1.5

    def solve(Rp):
        ta, tb = t_sink[0], (t_sink[1] if t_sink[1] is not None else t1)

        def rhs(t, y):
            q, I, Ep = y
            Rt = R + (Rp if ta <= t <= tb else 0.0)
            return [-I, (q/C - Rt*I)/L, (Rp if ta <= t <= tb else 0.0)*I*I]

        def zero(t, y):
            return y[1]
        zero.terminal = True; zero.direction = -1
        sol = solve_ivp(rhs, (0, t1), [C*V0, 0.0, 0.0], events=zero,
                        rtol=1e-9, atol=1e-12, max_step=np.pi/wd/400)
        q, I, Ep = sol.y[:, -1]
        return dict(eta=(q/(C*V0))**2, E_p=Ep, I_peak=float(np.max(sol.y[1])),
                    t_half=float(sol.t[-1]))
    if E_sink <= 0:
        return solve(0.0)
    lo, hi = 0.0, 1.0
    for _ in range(80):
        mid = 0.5*(lo+hi)
        if solve(mid)['E_p'] < E_sink:
            lo = mid
        else:
            hi = mid
    r = solve(0.5*(lo+hi)); r['R_p'] = 0.5*(lo+hi)
    return r
