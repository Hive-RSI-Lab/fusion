"""Hybrids as part compositions: a base confinement family plus one or more modifier parts.

A modifier is a part that changes one thing about a machine (its fuel, its energy recovery,
its ion/electron split, its fuel's spin state) and records the scalings that change leans on.
`compose(base, *mods)` returns a new Family whose model runs the base model with the modifiers'
parameters merged in, then lets each modifier adjust the Design. The new family is swept and
scored on the same ledger as everything else. Structural hybrids that need their own physics
(an FRC compressed in a pinch, a tokamak with a mirror plug) are families of their own in
the other modules or in invented.py; this file only does what can be composed honestly.

Modifier parts:
  fuel     sweep the fuel (DT, DDcat, DHe3, pB11) instead of fixing D-T
  dc       direct conversion of the charged exhaust (open systems: venetian-blind / TWDEC class;
           tori: a divertor-plasma converter, and IEC: a radial stream, both never built, so
           speculative; not offered on pulsed targets, which have no charged exhaust stream)
  hotion   Ti/Te above 1 (TFTR supershots ~2 at low density; a reactor at Ti/Te > 1.2 is speculative)
  spin     spin-polarised D-T / D-He3, 1.5x reactivity (never shown to survive a reactor plasma)
  mirrorwall  synchrotron wall reflectivity 0.9 instead of 0.6 (needed by p-B11 and D-He3)
"""
from __future__ import annotations

from dataclasses import replace
from importlib import import_module

from .. import physics as ph
from ..scaling import scaling
from ..sources import SOURCES
from .base import Family, Param

SOURCES.setdefault("MOIR", "Barr W.L. and Moir R.W., 'Test results on plasma direct converters', Nucl. Technol. Fusion 3 (1983) 98")

S_DC_OPEN = scaling("dc_open", "Direct conversion of open-field-line exhaust at eta 0.5-0.7 (Barr & Moir "
                    "venetian blind 1983 measured ~0.48-0.65 on a test stand; no reactor-scale unit)",
                    "MOIR,LAB", {"eta": (0.3, 0.7)}, "E", 1.3)
S_DC_TORUS = scaling("dc_divertor", "Direct conversion of a tokamak/stellarator divertor exhaust: no design "
                     "exists that collects a dense, cold, radiating divertor plasma", "LAB", {}, "S", 3.0)
S_DC_SPHERE = scaling("dc_radial", "Direct conversion of a radial (spherical) charged-particle stream, e.g. "
                      "IEC alphas: no guiding field to steer ions into a venetian-blind or TWDEC collector, "
                      "never built", "LAB", {}, "S", 3.0)
S_HOTION = scaling("hot_ion", "Ti/Te above 1 sustained in a burning plasma (alpha heating goes to electrons); "
                   "TFTR supershots reached ~2 at low density, transiently", "LAB",
                   {"ti_te": (0.8, 1.2)}, "E", 1.3)
S_WALLREF = scaling("sync_wall_reflectivity", "Synchrotron wall reflectivity 0.9 (0.6 is the usual design "
                    "value; 0.9 needs a clean polished metal first wall under neutron damage)", "ALBAJAR,LAB",
                    {}, "S", 1.5)

S_HE3 = scaling("he3_supply", "Helium-3 bought in reactor quantities at no cost: no such supply exists",
                "LAB", {}, "S", 3.0)

OPEN = {"cylinder"}


class Mod:
    def __init__(self, key, params, pre=None, post=None, doc=""):
        self.key, self.params, self.pre, self.post, self.doc = key, params, pre, post, doc


def _fuel_post(p, ctx, d, info):
    if p.get("fuel") == "DHe3":
        ctx.use(S_HE3, 1.0)
    return d


def _dc_post(p, ctx, d, info):
    eta = p["eta_dc"]
    f = p["f_dc"]
    if d.geom.kind in OPEN:
        eta = ctx.use(S_DC_OPEN, eta, eta=eta)
    elif d.geom.kind == "sphere":
        eta = ctx.use(S_DC_SPHERE, eta)
    else:
        # In a torus only the power that crosses the separatrix reaches the divertor; core radiation
        # (bremsstrahlung, line, synchrotron) lands on the first wall. The ledger applies f_dc to
        # P_ch + P_heat, so scale it down to the P_sep share.
        P_sep = info.get("P_loss")
        if P_sep is not None:
            f = f * min(1.0, P_sep / max((1 - d.f_n) * d.P_fus + d.P_heat, 1e-6))
        f = min(1.0, f * ctx.use(S_DC_TORUS, 1.0))
    return replace(d, f_dc=f, eta_dc=eta)


def _hotion_pre(p, ctx):
    ctx.use(S_HOTION, 1.0, ti_te=p["ti_te"])


def _spin_pre(p, ctx):
    p["spin"] = max(1.0, ctx.use(ph.S_SPIN, 1.5))     # reactivity boost; the push takes it to 1.0


def _wall_pre(p, ctx):
    p["Rw"] = min(0.99, max(0.6, ctx.use(S_WALLREF, 0.9)))   # the push takes it back to the 0.6 default


MODS = {
    "fuel": Mod("fuel", {"fuel": Param(choices=ph.FUELS)}, post=_fuel_post, doc="fuel swept"),
    "dc": Mod("dc", {"f_dc": Param(0.2, 0.9, doc="share of charged + heating exhaust sent to the converter"),
                     "eta_dc": Param(0.4, 0.7, doc="converter efficiency")}, post=_dc_post,
              doc="direct conversion of the charged exhaust"),
    "hotion": Mod("hotion", {"ti_te": Param(1.0, 2.0, doc="Ti/Te")}, pre=_hotion_pre, doc="hot-ion mode"),
    "spin": Mod("spin", {}, pre=_spin_pre, doc="spin-polarised fuel"),
    "mirrorwall": Mod("mirrorwall", {}, pre=_wall_pre, doc="synchrotron wall reflectivity 0.9"),
}


def compose(base: Family, *mods: str) -> Family:
    ms = [MODS[m] for m in mods]

    def model(p, ctx):
        p = dict(p)
        for m in ms:
            if m.pre:
                m.pre(p, ctx)
        d, info = base.model(p, ctx)
        for m in ms:
            if m.post:
                d = m.post(p, ctx, d, info)
        return d, info

    params = dict(base.params)
    for m in ms:
        params.update(m.params)
    defaults = {k: v for k, v in base.defaults.items() if k not in params}
    key = base.key + "+" + "+".join(mods)
    doc = f"{base.name} with " + ", ".join(m.doc for m in ms)
    return Family(key, doc, model, params, defaults, doc)


# Which modifiers make sense on which kind of base: dc only where charged exhaust leaves along
# open lines or as an expanding pulse; hotion and the wall only where the model has profiles.
_BASES = ["tokamak", "stellarator", "mirror", "frc", "pinch", "pulsed", "iec"]
_COMBOS = {
    "tokamak": [("fuel",), ("hotion",), ("spin",), ("fuel", "mirrorwall"), ("fuel", "dc")],
    "stellarator": [("fuel",), ("hotion",), ("spin",), ("fuel", "mirrorwall")],
    # pulsed targets have no charged exhaust stream: the products stop in the target, liner or liquid
    # wall, and an expanding pellet plasma has no guiding field for a converter
    "pulsed": [("fuel",), ("spin",)],
}
_OPEN_COMBOS = [("fuel",), ("dc",), ("fuel", "dc"), ("spin", "dc"), ("spin",)]


_PROBE = {"fuel": ("fuel", "DT", "DDcat"), "spin": ("spin", False, True), "hotion": ("ti_te", 1.0, 1.8),
          "mirrorwall": ("Rw", 0.6, 0.9, {"fuel": "DHe3"})}


def _responds(fam, mod):
    """True if the base model reads the parameter this modifier sets (its fusion power or recirculating
    power changes), so a composed copy is a real hybrid rather than the base under a new name."""
    if mod not in _PROBE:
        return True
    from ..machine import score
    from .base import Param
    import random
    key, a, b, *extra = _PROBE[mod]
    extra = extra[0] if extra else {}
    rng = random.Random(1)
    for i in range(40):
        p = fam.point() if i == 0 else {k: v.sample(rng.random()) for k, v in fam.params.items()} | fam.defaults
        ra, rb = (score(fam, {**p, **extra, key: v}, keep_info=False) for v in (a, b))
        if ra.get("ok") and rb.get("ok"):
            return any(abs((ra.get(q) or 0) - (rb.get(q) or 0)) > 1e-9 * (1 + abs(ra.get(q) or 0))
                       for q in ("P_fus", "P_net", "Q_eng", "limiting_value"))
    return False


def _families():
    out = []
    for name in _BASES:
        try:
            m = import_module(f".{name}", __package__)
        except ModuleNotFoundError as e:
            if e.name != f"{__package__}.{name}":
                raise
            continue
        for fam in getattr(m, "FAMILIES", [m.FAMILY] if hasattr(m, "FAMILY") else []):
            combos = _COMBOS.get(name, _OPEN_COMBOS)
            for c in combos:
                if "dc" in c and "f_dc" in fam.params:
                    continue            # the family already sweeps its own converter
                if "fuel" in c and "fuel" in fam.params:
                    continue
                if not all(_responds(fam, m) for m in c):
                    continue            # the base ignores this part: the copy would be the base renamed
                out.append(compose(fam, *c))
    return out


FAMILIES = _families()
