"""NIF gain series and IFE wall-plug ledger; W7-X record-phase consistency with ISS04;
strengthen/kill table per concept family. Reads results/evidence.json, results/astra_b.json,
results/dipole.json. Writes results/families.csv, results/families.json."""
import csv, json
import numpy as np
from iss04 import iss04

ev = {r['id']: r for r in json.load(open('results/evidence.json'))}
astra = json.load(open('results/astra_b.json'))
dip = json.load(open('results/dipole.json'))


def nif():
    """Every shot on the LLNL page. Gain = page-stated value when the page gives one, else yield/laser."""
    import re
    shots = []
    ids = sorted((k for k in ev if re.fullmatch(r'nif-\d+', k) and k != 'nif-9'), key=lambda k: ev[k]['date'])
    for i in ids:
        r = ev[i]
        laser = float(r['note'].split('laser ')[1].split(' MJ')[0]) if re.search(r'laser [\d.]+ MJ', r['note']) else None
        m = re.search(r'gain (?:about )?([\d.]+\d)', r['note'])
        g_page = float(m.group(1)) if m else None
        g_calc = None if laser is None else round(r['value'] / laser, 2)
        shots.append(dict(id=i, date=r['date'], yield_MJ=r['value'], laser_MJ=laser, gain_computed=g_calc,
                          gain_page=g_page, gain=g_page if g_page is not None else g_calc))
    G = [s['gain'] for s in shots if s['gain']]
    # IFE ledger Q_eng = eta_th * M * G * eta_d (assumption ranges scanned)
    led = []
    for eta_d in (0.07, 0.10, 0.15, 0.20):
        for eta_th in (0.40, 0.45):
            M = 1.15
            led.append(dict(eta_d=eta_d, eta_th=eta_th, M=M,
                            Q_eng_at_best_G=round(eta_th * M * max(G) * eta_d, 3),
                            G_for_Qeng1=round(1 / (eta_th * M * eta_d), 1),
                            G_for_Qeng3=round(3 / (eta_th * M * eta_d), 1)))
    # simple trend: best gain to date by date
    best = []; b = 0
    for s in shots:
        if s['gain']:
            b = max(b, s['gain']); best.append((s['date'], b))
    return dict(shots=shots, best_gain=max(G), best_to_date=best, ledger=led)


def w7x_check():
    """Record phase (Grulke FEC 2025 overview, slide 16): W_dia 1.8 MJ for about 2 s after a 'steep rise'.
    The 15.5 MW is the installed ECRH 8.5 + NBI 7 MW (operation-parameters table), not a measured absorbed power.
    Absorbed P <= 15.5 MW and dW/dt >= 0, so tau_E = W/(P - dW/dt) >= W/15.5 MW: a LOWER bound.
    Solve the line density at which ISS04 with f_ren 1 gives that bound; f_ren values are lower bounds too."""
    a, R, B, iota, P = 0.53, 5.5, 2.5, 1.0, 15.5  # W7-X standard config [design values, assumption]
    tau = ev['w7x-3']['value'] / ev['w7x-5']['value']
    base = iss04(a, R, 1.0, B, P, iota, 1.0)
    n19 = (tau / base) ** (1 / 0.54)
    return dict(tau_E_lower_bound_s=round(tau, 3), n19_line_for_fren1=round(n19, 2),
                fren_lower_bound_at_n19={n: round(tau / iss04(a, R, n, B, P, iota, 1.0), 2) for n in (6, 8, 10, 12)},
                note='consistency only: P is installed power (upper bound on absorbed), so tau and f_ren are lower bounds; '
                     'line density for this phase not in the opened source')


def _rng(vals):
    return f"{min(vals):.2f}-{max(vals):.2f}"


def _stellaris_text(case='cap_fixed'):
    rows = astra['stellaris_scale']['cases'][case]
    return '; '.join(f"{_rng([r['Q_eng'] for r in rows if r['f_ren'] == fr])} at f_ren {fr}" for fr in (0.8, 1.0, 1.15))


def _dipole_text():
    h = dip['headline_V30_B3_design_beta']
    return (f"{_rng(h['flat']['Q_eng'])} flat, {_rng(h['peaked_simpsonB']['Q_eng'])} (Simpson B peaking "
            f"{h['peaked_simpsonB']['peak']}) to {_rng(h['peaked_simpsonA']['Q_eng'])} (Simpson A peaking "
            f"{h['peaked_simpsonA']['peak']}), at <beta> 4.4-4.8%, tau 0.65 s-inf, V 30 m3")


STELLARIS_Q = (_stellaris_text('cap_fixed') + ' (0-D, V 425 m3, 9 T, n_e <= 3.17e20, house load 5-15% + 20-50 MW; '
               'uncapped ' + _stellaris_text('uncapped') + ')')
DIPOLE_Q = _dipole_text()


FAMILIES = [
    # family, round-1 status, evidence ids, effect, r2 verdict, Q_eng text, note
    ('SFS Z-pinch with field recovery', 'rank 1 (1.3-3.4)', 'zap-1', 'neutral',
     'survives', '1.3-3.4 only if r >= 0.6 is shown', 'FuZE-Q >1e10 n/pulse [M, snippet]; no recovery fraction or Q published'),
    ('Centrifugal mirror + end-loss DEC', 'rank 2 (1.0-2.2)', 'wham-1;wham-2;wham-3', 'neutral-to-weakened',
     'survives', '1.0-2.2 at DEC <= 0.34-0.48', 'WHAM 17 T held [M]; DEC 34% net single stage [M] caps the converter leg below the 60%+ often assumed'),
    ('Hot-ion D-He3 ST + SyCD', 'rank 3 (0.7-2)', 'east-3', 'neutral',
     'survives', '0.7-2', 'EAST 1066 s at H98 1.3, f_bs 0.5 [M] shows long non-inductive pulses but at 0.3 MA, far from ST burn'),
    ('LiquidLine (rep-rated MagLIF)', 'rank 4 (1.3-2.1)', '', 'neutral', 'survives', '1.3-2.1', 'no new 2025-26 measured gain for magnetized liners found'),
    ('UV fast ignition', 'rank 5 (0.6-3)', 'nif-5;nif-9', 'weakened',
     'survives', '0.6-3 (needs G >= 22)', 'indirect-drive best G 4.13 [M]; G needed for Q_eng 1 at eta_d 0.1 is 22'),
    ('QI stellarator (Astra B ash-breathing)', 'rank 6 (1.81-1.90 at tau 1 s)', 'w7x-8;w7x-9;stel-1;stel-2;iss04-1', 'kills the 80 m3 point',
     'killed', '0.27-0.35 self-consistent at f_ren 0.8-1.1 (0.47-0.74 at fixed 86 MW)', 'needs f_ren 2.2-3.1 for Q_eng 1; measured 0.8-1.1'),
    ('QI stellarator at reactor scale (Stellaris/Infinity Two/Helios)', 'implicit baseline', 'w7x-1;w7x-2;stel-1;stel-2;inf2-1;inf2-2;thea-1;thea-2', 'strengthened',
     'survives', STELLARIS_Q, 'W7-X 43 s record [M] and f_ren 0.8-1.1 [M] match design assumptions 1.0-1.15; Helios assumes 1.4; tau_E must grow by at most about 10x from the W7-X record-phase lower bound 0.116 s; our ISS04 reads 14% below the paper tau at point A'),
    ('SteadyMag IFE', 'rank 7 (0.7-1.9 at G 30)', 'nif-5;nif-7', 'weakened', 'survives', '0.7-1.9 if G 30 is reached', 'best G 4.13; 2026 shots 3.8 and below'),
    ('MagFuse', 'rank 8 (0.2-1.7)', '', 'neutral', 'survives', '0.2-1.7', 'no new data'),
    ('PolAC (mirror add-on)', 'rank 9 (x1.2-1.5)', 'wham-1', 'neutral', 'survives', 'x1.2-1.5 on host', 'WHAM gives a host for the 0.857 Omega_cD check'),
    ('Garage micro-pinch ladder (D-D)', 'rank 10 (demo)', 'zap-1', 'neutral', 'survives', 'not a reactor', ''),
    ('Lock-in screening spectrometer', 'rank 11 (instrument)', '', 'neutral', 'survives', 'instrument', ''),
    ('In-injector DNP', 'rank 12 (x1.04-1.08)', '', 'neutral', 'survives', 'x1.04-1.08', ''),
    ('Greenwald-free Li-wall pulsed tokamak', 'killed (beta-limited)', 'nt-1;nt-2;nt-3', 'neutral',
     'killed', '<1 at R < 2.9 m', 'NT f_G about 2 [M] shows density is reachable, but the kill was the beta limit at f_GW 0.36; NT beta_N 1.6-2 does not lift it'),
    ('LiHF / ARC-class HTS tokamak', 'killed (collapses to ARC)', 'sparc-1;hh70-1;west-1;east-1', 'neutral',
     'killed', '1.7-2.5 = ARC baseline', 'SPARC about 80% built, no plasma [M]; HH70 11,339 s at 0.9 keV is a company claim'),
    ('DCRM (simple mirror + DEC)', 'killed (Q_p 0.75-1.3)', 'wham-2', 'confirms kill',
     'killed', '<1', 'DEC 34% [M] re-confirms'),
    ('Pulsed FRC / FRC doublet', 'round-2 track', 'hel-1;tae-1', 'neutral',
     'survives', 'unknown: no recovery or tau_E published', 'Helion D-T pulses without yield [M]; TAE Norm without tau_E [M]'),
    ('Levitated dipole (round-1 30 m3 point)', 'flagged unsupported', 'dip-1;dip-2;dip-3;dip-4;dip-5;dip-6;dip-7;dip-8', 'kills the 30 m3 point',
     'killed', DIPOLE_Q, 'tau 0.65 s and beta 0.40 are hot-electron values; designs use <beta> 4.4-4.8%; Q_eng 1 needs <beta> 0.047-0.060 even with Simpson peaking; alpha confinement at 30 m3, 3 T unchecked'),
    ('Levitated dipole at Simpson scale', 'new', 'dip-6;dip-7;dip-8', 'new design evidence',
     'survives', 'about 3.4 [X] (3.0 with 25 MW house load)', 'V 7.4e3-1.4e4 m3; tau 3.5-5.9 s and alpha heating not measured in any dipole'),
]


def main():
    out = dict(nif=nif(), w7x=w7x_check())
    rows = [dict(family=f, round1=r1, evidence=e, effect=ef, r2_verdict=v, Q_eng=q, note=n)
            for f, r1, e, ef, v, q, n in FAMILIES]
    for r in rows:
        for i in filter(None, r['evidence'].split(';')):
            assert i in ev, i
    with open('results/families.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    out['families'] = rows
    out['astra_band_SC'] = astra['band_measured_SC']; out['dipole_need'] = dip['beta_needed_V30_B3']
    json.dump(out, open('results/families.json', 'w'), indent=1)
    print('NIF shots:', out['nif']['shots'])
    print('best G:', out['nif']['best_gain'])
    for l in out['nif']['ledger']:
        print('  ', l)
    print('W7-X check:', out['w7x'])
    for r in rows:
        print(f"  {r['r2_verdict']:9s} {r['effect']:22s} {r['family']}")


if __name__ == '__main__':
    main()
