"""Scalings with a source, a validity range and a trust level, and the context that records
which ones a candidate leaned on.

Every reduced-physics formula in this package is a `Scaling`. A family model calls
`ctx.use(SCALING, value, var=x, ...)`: the context checks each variable against the
scaling's validity range, flags any that fall outside, applies a sensitivity multiplier if one
is set (used by the least-certain-assumption analysis), and remembers the scaling.

Trust levels:
  M  fitted to or checked against measurements on built machines, in this package's tests or
     in the cited database (IPB98 on the ITER H-mode database, ISS04, Bosch-Hale, ...)
  E  taken from a published design study or extrapolated from one measured system; checked
     against that study's own numbers here
  S  speculative: no measurement or design study backs it at the point it is used

A candidate is *speculative* when it uses any S scaling, or any scaling outside its validity
range. Speculative candidates are ranked separately and never reported as wins.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import math

from .sources import SOURCES


@dataclass(frozen=True)
class Scaling:
    key: str
    what: str
    src: str                       # key(s) in SOURCES, comma separated
    valid: dict = field(default_factory=dict)   # variable -> (lo, hi)
    trust: str = "M"               # M, E or S (see module docstring)
    unc: float = 1.2               # one-sigma multiplicative uncertainty on the value
    note: str = ""

    def __post_init__(self):
        for s in self.src.split(","):
            if s.strip() and s.strip() not in SOURCES:
                raise KeyError(f"scaling {self.key}: unknown source {s.strip()!r}")
        if self.trust not in ("M", "E", "S"):
            raise ValueError(self.trust)


REGISTRY: dict[str, Scaling] = {}


def scaling(key, what, src, valid=None, trust="M", unc=1.2, note="") -> Scaling:
    """Define and register a scaling (module-level constants in the family files)."""
    s = Scaling(key, what, src, dict(valid or {}), trust, unc, note)
    if key in REGISTRY and REGISTRY[key] != s:
        raise KeyError(f"scaling {key} defined twice with different content")
    REGISTRY[key] = s
    return s


class Ctx:
    """Per-evaluation record: scalings used, range flags, assumptions, constraint margins."""

    __slots__ = ("used", "flags", "mult", "notes", "margins")

    def __init__(self, mult: dict | None = None):
        self.used: dict[str, Scaling] = {}
        self.flags: list[str] = []
        self.mult = mult or {}
        self.notes: list[str] = []
        self.margins: dict[str, float] = {}

    def use(self, s: Scaling, value, **vars):
        self.used[s.key] = s
        for k, x in vars.items():
            lo, hi = s.valid.get(k, (-math.inf, math.inf))
            if not (lo <= x <= hi) or (isinstance(x, float) and math.isnan(x)):
                self.flags.append(f"{s.key}: {k}={x:.3g} outside [{lo:g}, {hi:g}]")
        m = self.mult.get(s.key)
        return value * m if m is not None else value

    def margin(self, name: str, used_fraction: float):
        """Record how much of a hard limit the point uses (1 = at the limit)."""
        self.margins[name] = used_fraction

    @property
    def speculative(self) -> bool:
        return bool(self.flags) or any(s.trust == "S" for s in self.used.values())

    def speculative_reasons(self) -> list[str]:
        r = [f"{s.key} is unvalidated (S)" for s in self.used.values() if s.trust == "S"]
        return r + self.flags

    def least_certain(self) -> str:
        """Cheap proxy used in sweeps: the used scaling with the widest uncertainty
        (an S scaling counts double). `analysis.sensitivity` replaces this for the ranked table."""
        if not self.used:
            return ""
        s = max(self.used.values(), key=lambda s: math.log(s.unc) * (2 if s.trust == "S" else 1))
        return s.key
