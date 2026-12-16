"""One thermal-barrier tandem-mirror plant: the 1-D plug model (plug.py) and the central-cell balance (central.py) solved
together (physics), then the lab ledger (ledger) and the round-2 cost model (cost). Powers in MW unless named otherwise."""
import plug as PL
from plug import *
from central import central, solve_ignited
from common import generic_ledger
import tandem as r2t

with open(os.path.join(RES, "bench.json")) as _f:
    CAL = json.load(_f)["calibration"]          # raw model -> MINIMARS Table 3-1, one factor per channel (bench.py)

MM = dict(P_fus=1237., P_plug=13.1 + 2.10 + 1.35, P_mantle=19.9, I_trap=157., P_dp=30.0)   # MINIMARS, both ends [X]
KILL_REF = MM["P_plug"] / MM["P_fus"]                              # 0.01338: plug ECRH (a, b) + NB absorbed per MW fusion
KILL_REF_M = (MM["P_plug"] + MM["P_mantle"]) / MM["P_fus"]         # 0.0295 with the mantle ECRH
WALL_MAX = 3.3      # MW/m^2 neutron wall load cap: MINIMARS Table 3-1 design value 3.28 (UCID-20559) [X]; this formula gives 3.30 there
WALL_MAX_HI = 5.0   # MW/m^2 sensitivity: MINIMARS blanket inherent-safety (LOCA) limit "< 5 MW/m^2" (UCID-20559 ch. 18) [X]
sys.path.insert(0, os.path.join(REPO, "reactor"))
import plant                                        # reactor/plant.py, unchanged


def mirror_cryo(P_f, L, n=2, k_cryo=1.0):
    """Copy of research/novel/r2/cost-scaling cost_model.mirror_cryo (that module needs the costingfe venv, which has no
    scipy); costs.py checks the two agree. ARC heat loads scaled by cold surface: bore 2.2 m, 11.3 m^2 per throat pair."""
    A_cold_arc = plant._surface(plant.ARC_REF["R0"], plant.ARC_REF["a"], plant.ARC_REF["kappa"], 1.4)
    a = plant.Assumptions()
    ww = (a.T_amb - a.T_cold) / a.T_cold / a.f_carnot
    ww_sh = (a.T_amb - a.T_shield) / a.T_shield / a.f_carnot_shield
    s = (2 * math.pi * 2.2 * L + n * 11.3) / A_cold_arc
    q20 = a.f_coil_nuc * plant.F_NEUTRON * P_f + a.q_static_kW * 1e-3 * s
    return k_cryo * (q20 * ww + a.q_shield_kW * 1e-3 * s * ww_sh)


def physics(B_ch=25., L_c=60., B_c=3.16, a=None, Ti=26.7, RB=6.32, R_mb0=10.0, beta=0.6, W_h=212., E_nb=425., F=1.0,
            k_perp=0.0, R_o=3.74, R_pb=2.0, n_it=12, cal=None):
    """Self-consistent ignited state.
    RB = phi_b / T_e (MINIMARS 132/20.9 = 6.32). R_mb0 = B_ch / B_b vacuum (MINIMARS 24/2.4 = 10). F multiplies the absorbed
    collisional hot-electron and warm-electron plug powers (anomaly over classical). k_perp: radial pair loss over axial ion
    loss. a defaults to MINIMARS's 0.361 m at 3.16 T at constant flux. Returns dict(ok=False, why=...) when no state exists."""
    cal = cal or CAL
    a = a if a else 0.361 * math.sqrt(3.16 / B_c)
    B_b = B_ch / R_mb0
    L_p = float(np.clip(8.0 * 2.4 / B_b, 6.0, 16.0))       # MINIMARS 8 m at 2.4 T; length scales with gyro-radius
    flx, _ = flux(B_c, a, beta)
    It, Pe, Pi, bp, x = 157. * (a / .361) ** 2 * (B_c / 3.16), 15.2e6, 1.35e6, 0.33, 0.06
    hist = []
    for it in range(n_it):
        bal = central(L_c, B_c, a, beta, Ti, B_ch, lambda n, Ti_, Te: (It, Pe, Pi), C_ax=cal["ax"], x_al=cal["x_al"], k_perp=k_perp)
        s = solve_ignited(bal, (8, 70))
        if s is None:
            return dict(ok=False, why="no ignited state" + (f" (plug beta ran to {r['beta_p_calc']:.2f}, trap current {It:.0f} A)"
                                                           if it else ""), it=it)
        Te, pc, n = s["Te"], s["phi_c"], s["n"]
        phi_b = RB * Te
        nb = math.exp(-RB); R_mb = B_ch / (B_b * math.sqrt(1 - bp))
        h = lambda y: cohen_phic(Te, phi_b, y / nb, 1 / nb, R_pb, R_mb) - pc
        if h(0.6) < 0:
            return dict(ok=False, why="plug density above 0.6 n_c needed", it=it)
        xn = brentq(h, 1e-6, 0.6) if h(1e-6) < 0 else 1e-6
        x = xn if it == 0 else 0.5 * (x + xn)
        r = PL.plug(n, Ti, Te, pc, phi_b, x, flx, B_ch, B_b, R_o * B_b, L_p, beta_p=bp, R_pb=R_pb, W_h=W_h, E_nb=E_nb)
        if not r.get("ok"):
            return dict(ok=False, why="plug: " + str(r.get("why", "no warm-electron solution")), it=it)
        bp = float(np.clip(0.5 * bp + 0.5 * r["beta_p_calc"], 0.02, 0.7))
        hc, hs = cal["hot"] * F * r["P_hot_coll"], cal["hot"] * r["P_hot_sync"]
        Pw, Pnb = cal["warm"] * F * r["P_warm"], cal["nb"] * r["P_nb_abs"]
        It = 0.5 * It + 0.5 * cal["trap"] * r["I_trap_A"]
        Pe = 0.5 * Pe + 0.5 * (hc + Pw); Pi = 0.5 * Pi + 0.5 * Pnb
        hist.append((Te, pc, x, (hc + hs + Pw + Pnb) / 1e6))
    conv = abs(hist[-1][3] - hist[-2][3]) / max(hist[-1][3], 1e-9)
    MW = 1e-6
    P_fus = s["P_fus"] * MW
    Pm = MM["P_mantle"] * (a / 0.361) ** 2 * (B_c / 3.16) * (B_b / 2.4) ** 2 * (L_p / 8.0)   # mantle: same beta, sync ~ n W B^2 V
    P_rad = k_perp * s["J_ax"] * 2.5 * (Ti + Te) * KEV * MW
    P_al_eff = s["P_alpha"] * MW                          # alpha power that stays in the plasma
    P_dp = MM["P_dp"] * It / MM["I_trap"]                 # MINIMARS drift-pump antenna, 15 MW per plug at 157 A [X]
    beta_ok = bool(r["beta_p_calc"] <= 0.7)
    P_end = P_al_eff + (Pe + Pi) * MW - s["P_br"] * MW - P_rad
    return dict(ok=True, conv=conv, beta_ok=beta_ok, B_ch=B_ch, L_c=L_c, L_p=L_p, a=a, B_c=B_c, B_b=B_b, R_mb0=R_mb0, R_c=B_ch / B_c,
                beta=beta, Ti=Ti, Te=Te, n_c=n, phi_c=pc, phi_b=phi_b, RB=RB, phi_e=s["phi_e"], W_h=W_h, E_nb=E_nb, np_nc=x,
                beta_p=r["beta_p_calc"], F=F, k_perp=k_perp, P_fus=P_fus, f_prompt=s["f_prompt"],
                wall_MW_m2=0.8 * P_fus / (2 * math.pi * (a + 0.17) * L_c), I_ax=s["I_ax"], I_trap=It,
                P_hot_coll=hc * MW, P_hot_sync=hs * MW, P_warm=Pw * MW, P_nb=Pnb * MW, P_mantle=Pm, P_dp=P_dp,
                P_plug=(hc + hs + Pw + Pnb) * MW, P_alpha_eff=P_al_eff, P_alpha_wall=0.2 * P_fus - P_al_eff,
                P_br=s["P_br"] * MW, P_rad=P_rad, P_end=P_end,
                plug_per_fus=(hc + hs + Pw + Pnb) * MW / P_fus, kill_ratio=(hc + hs + Pw + Pnb) * MW / P_fus / KILL_REF,
                kill_ratio_mantle=((hc + hs + Pw + Pnb) * MW + Pm) / P_fus / KILL_REF_M,
                Q_p=P_fus / ((hc + hs + Pw + Pnb) * MW + Pm), Q_p_plug=P_fus / ((hc + hs + Pw + Pnb) * MW))


def lengths(ph, d_end=10.0):
    """overall length: central cell + 2 x (end cell + 10 m expander / direct-converter tank) [A, r2 used 97 m at L_c 60]"""
    return ph["L_c"] + 2 * (ph["L_p"] + d_end)


def ledger(ph, eta_heat=0.5, eta_dc=0.6, f_ec=0.95, f_nb=0.193, cryo_x=1.0, house=None, mantle=True, drift=True, eta_th=0.40,
           dec_heat=True):
    """Lab ledger (r2 common.generic_ledger = reactor/plant.py constants). house: the nominal design's size-set loads (MW),
    held fixed in adverse cases. dec_heat: the direct converter's reject heat (1 - eta_dc) P_end goes to the thermal cycle
    (added in attempt 6 after review; False reproduces the earlier ledger). Returns dict with Q_eng, P_net and the load
    breakdown, plus the house dict of this case."""
    P_fus = ph["P_fus"]
    Pm = ph["P_mantle"] if mantle else 0.0
    Pdp = ph["P_dp"] if drift else 0.0
    P_ec_abs = ph["P_hot_coll"] + ph["P_hot_sync"] + ph["P_warm"] + Pm
    P_ec_inj, P_nb_inj = P_ec_abs / f_ec, ph["P_nb"] / f_nb
    P_hcd_el = (P_ec_inj + P_nb_inj + Pdp) / eta_heat
    P_dc = eta_dc * ph["P_end"]
    P_th_x = (ph["P_br"] + ph["P_alpha_wall"] + ph["P_hot_sync"] + Pm + Pdp + ph["P_rad"]
              + (P_ec_inj - P_ec_abs) + (P_nb_inj - ph["P_nb"]) + ((1.0 - eta_dc) * ph["P_end"] if dec_heat else 0.0))
    L_tot = lengths(ph)
    L_cold = ph["L_c"] + 2 * ph["L_p"]
    hs = house or dict(cryo=mirror_cryo(P_fus, L_cold, 2), site=r2t.site_load(L_tot, ph["a"]))
    led = generic_ledger(P_fus, P_th_x, P_hcd_el, P_dc, P_cryo=cryo_x * hs["cryo"], P_site_fixed=hs["site"], eta_th=eta_th)
    if house:      # loads sized by the thermal plant and fuel cycle stay at the design-point size
        d = ((house["f_site_MW"] - 0.0435 * led["P_th"]) + (house["fuel"] - 15.2 / 2000 * P_fus)
             + (house["pump"] - 0.01 * led["P_th"]))
        led["P_recirc"] += d; led["P_net"] -= d; led["Q_eng"] = led["P_gross"] / led["P_recirc"]
    hs = dict(hs, f_site_MW=0.0435 * led["P_th"], fuel=15.2 / 2000 * P_fus, pump=0.01 * led["P_th"])
    return dict(led, L_tot=L_tot, P_hcd_el=P_hcd_el, P_inj=P_ec_inj + P_nb_inj + Pdp, P_dc=P_dc, P_cryo=cryo_x * hs["cryo"],
                P_site=hs["site"], house=hs, eta_heat=eta_heat, eta_dc=eta_dc, f_ec=f_ec, cryo_x=cryo_x)


if __name__ == "__main__":
    import time
    t = time.time()
    ph = physics(B_ch=24., L_c=90., B_c=3.16, a=0.361)
    print(round(time.time() - t, 1), "s", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in ph.items()})
    if ph["ok"]:
        L = ledger(ph); print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in L.items() if k != "house"})
