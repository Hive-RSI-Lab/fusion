"""Confinement families. Each module defines FAMILY (a base.Family) or FAMILIES (a list), and may
define VALIDATION, a list of published cases (see validation.py for the format)."""
from importlib import import_module

NAMES = ["tokamak", "stellarator", "mirror", "frc", "pinch", "pulsed", "iec", "hybrids", "invented"]


def modules():
    out = []
    for n in NAMES:
        try:
            out.append(import_module(f".{n}", __name__))
        except ModuleNotFoundError as e:
            if e.name != f"{__name__}.{n}":
                raise
    return out


def all_families():
    out = []
    for m in modules():
        out.extend(getattr(m, "FAMILIES", [m.FAMILY] if hasattr(m, "FAMILY") else []))
    return out


def get(key):
    for f in all_families():
        if f.key == key:
            return f
    raise KeyError(key)
