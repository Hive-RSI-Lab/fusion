"""Thin driver for MCTrans++: write a config, run the binary, parse the report.

Paths are resolved relative to the repository root, so nothing machine-specific
is stored. Scratch runs go to $TMPDIR (falls back to the system temp dir).
"""
import os, re, subprocess, tempfile, math

HERE = os.path.dirname(os.path.abspath(__file__))
TRACK = os.path.dirname(os.path.dirname(HERE))   # src/cf -> track folder
REPO = os.path.abspath(os.path.join(TRACK, '..', '..', '..', '..'))
BIN = {
    'pristine': os.path.join(REPO, '.envs', 'mctrans', 'MCTrans-pristine', 'MCTrans++'),
    'hyb': os.path.join(REPO, '.envs', 'mctrans', 'MCTrans-r3hyb', 'MCTrans++'),
    'r2': os.path.join(REPO, '.envs', 'mctrans', 'MCTrans-r2', 'MCTrans++'),
}
SCRATCH = os.path.join(os.environ.get('TMPDIR', tempfile.gettempdir()), 'a8917-r3-hybrids', 'runs')

PREFIX = {'': 1.0, 'k': 1e3, 'M': 1e6, 'G': 1e9, 'm': 1e-3, 'µ': 1e-6, 'u': 1e-6, 'n': 1e-9}
NUM = r'([-+]?[0-9.]+(?:e[-+]?[0-9]+)?)'

# (key, regex, unit-bearing?)  values converted to SI (W, J, A, s, m, keV for T)
PATTERNS = [
    ('Te_keV', r'Electron Temperature is ' + NUM + r' ([kM]?)eV', 'T'),
    ('Ti_keV', r'Ion Temperature is ' + NUM + r' ([kM]?)eV', 'T'),
    ('rho_star', r'ρ\* = ' + NUM, False),
    ('nu_star_i', r'ν\* = ' + NUM, False),
    ('volume_m3', r'Plasma Volume is ' + NUM + ' m\\^3', False),
    ('R_inner', r'Inner radius of the plasma is ' + NUM, False),
    ('R_outer', r'Outer radius of the plasma is ' + NUM, False),
    ('r_throat_outer', r'Outer Radius of the plasma at the mirror throat is ' + NUM, False),
    ('R_exhaust', r'Exhaust radius is\s+' + NUM, False),
    ('P_alpha_heat', r'Alphas provide ' + NUM + r' ([kMG]?)W of heating', True),
    ('alpha_loss_rate', r'Alpha particles are lost directly at a rate of ' + NUM, False),
    ('P_alpha_prompt', r'Prompt Alpha Losses towards the end plates give ' + NUM + r' ([kMG]?)W', True),
    ('Mach', r'Operating Mach number is ' + NUM, False),
    ('MachA', r'Alfven Mach number is ' + NUM, False),
    ('u_ms', r'Velocity is ' + NUM + ' m/s', False),
    ('P_visc_heat', r'Viscous Heating is ' + NUM + r' ([kMG]?)W', True),
    ('P_brems', r'Bremsstrahlung losses are ' + NUM + r' ([kMG]?)W', True),
    ('P_cyc', r'Cyclotron emission losses are ' + NUM + r' ([kMG]?)W', True),
    ('P_loss_total', r'Total heat losses is ' + NUM + r' ([kMG]?)W', True),
    ('Q_perp_i', r'Heat Loss from classical ion loss\s+' + NUM + r' ([kMG]?)W', True),
    ('Q_par_i', r'Heat Loss from parallel ion loss\s+' + NUM + r' ([kMG]?)W', True),
    ('Q_cx', r'Heat loss due to charge exchange with neutrals\s+' + NUM + r' ([kMG]?)W', True),
    ('Q_par_e', r'Heat Loss from parallel electron loss\s+' + NUM + r' ([kMG]?)W', True),
    ('P_rad', r'Heat Loss from radiation\s+' + NUM + r' ([kMG]?)W', True),
    ('I_A', r'Radial Current Drawn from Power Supply ' + NUM + r' ([kMG]?)A', True),
    ('P_drive_code', r'Power Required \(at the plasma\) to support rotation ' + NUM + r' ([kMG]?)W', True),
    ('P_drive_visc', r'Power Loss from viscous torque\s+' + NUM + r' ([kMG]?)W', True),
    ('P_drive_par_code', r'Power Loss from parallel loss\s+' + NUM + r' ([kMG]?)W', True),
    ('P_drive_cx', r'Power Loss from charge exchange\s+' + NUM + r' ([kMG]?)W', True),
    ('E_kin', NUM + r' ([kMG]?)J is kinetic energy', True),
    ('E_th', NUM + r' ([kMG]?)J is thermal energy', True),
    ('tau_E', r'Energy Confinement Time is ' + NUM + r' ([kmµu]?)s', True),
    ('tau_par', r'Confinement time from parallel losses is\s+' + NUM + r' ([kmµu]?)s', True),
    ('tau_i', r'Particle \(Ion\) Confinement Time ~= ' + NUM + r' ([kmµu]?)s', True),
    ('fuel_rate', r'Plasma must be provided at a rate of ' + NUM, False),
    ('n_neutral', r'steady-state neutral density of ' + NUM, False),
    ('capacitance', r'Capacitance = ' + NUM + r' ([µum]?)F', True),
    ('beta_pct', r'β\s+=\s+' + NUM + '%', False),
    ('nTtau', r'n T τ = ' + NUM, False),
    ('P_alpha_fus', r'Fusion Power Output as Alphas:\s+' + NUM + r' ([kMG]?)W', True),
    ('P_neutron', r'as Neutrons: ' + NUM + r' ([kMG]?)W', True),
    ('P_thermal_code', r'Total Thermal Power Output is ' + NUM + r' ([kMG]?)W', True),
    ('Q_sci_code', r'Q_scientific .*= ' + NUM, False),
    ('Q_eng_code', r'Q_engineering .*= ' + NUM, False),
]


def parse(text):
    out = {}
    for key, pat, unit in PATTERNS:
        m = re.search(pat, text)
        if not m:
            continue
        v = float(m.group(1))
        if unit == 'T':
            v *= {'k': 1.0, 'M': 1e3, '': 1e-3}[m.group(2)]
        elif unit:
            v *= PREFIX[m.group(2)]
        out[key] = v
    return out


def config(V, B_mid, B_throat, n20, width, gap=1.5, length=20.0, zeff=3.0, exhaust=None, wall=None, aux=0.0, par_fudge=None, perp_fudge=None):
    wall = wall if wall is not None else gap + width + 1.25
    # TOML is typed: every number MCTrans reads as floating must carry a decimal point.
    zeff, n20, V, B_mid, B_throat, gap, width, wall, length, aux = (
        repr(float(x)) for x in (zeff, n20, V, B_mid, B_throat, gap, width, wall, length, aux))
    alg = ''
    if par_fudge is not None:   # MCTrans reads the fudge factors from [algorithm] only (BatchRunner.cpp:21-22)
        alg += f'ParallelFudgeFactor = {float(par_fudge)!r}\n'
    if perp_fudge is not None:
        alg += f'PerpFudgeFactor = {float(perp_fudge)!r}\n'
    s = f'''Mode = "SteadyState"
[algorithm]
UseAmbipolarPhi = true
IncludeChargeExchangeLosses = true
{alg}[configuration]
IonSpecies = "DT Fuel"
IonToElectronTemperatureRatio = 1.0
Zeff = {zeff}
ElectronDensity = {n20}
Voltage = {V}
CentralCellField = {B_mid}
ThroatField = {B_throat}
AxialGapDistance = {gap}
PlasmaColumnWidth = {width}
WallRadius = {wall}
PlasmaLength = {length}
AuxiliaryHeating = {aux}
IncludeAlphaHeating = true
ReportNuclearDiagnostics = true
'''
    if exhaust is not None:
        s += f'ExhaustRadius = {float(exhaust)!r}\n'
    return s


def run(conf_text, env_extra=None, binary='r2', tag='run'):
    os.makedirs(SCRATCH, exist_ok=True)
    fd, path = tempfile.mkstemp(prefix=tag + '_', suffix='.conf', dir=SCRATCH)
    with os.fdopen(fd, 'w') as f:
        f.write(conf_text)
    env = {k: v for k, v in os.environ.items() if not k.startswith('MCT_')}
    if env_extra:
        env.update({k: str(v) for k, v in env_extra.items()})
    try:
        p = subprocess.run([BIN[binary], path], capture_output=True, text=True, env=env, timeout=120)
        text = p.stdout
    except subprocess.TimeoutExpired:
        text = ''
    finally:
        os.remove(path)
    r = parse(text)
    r['_ok'] = ('Q_sci_code' in r and 'Te_keV' in r and all(math.isfinite(v) for v in r.values() if isinstance(v, float)))
    return r, text
