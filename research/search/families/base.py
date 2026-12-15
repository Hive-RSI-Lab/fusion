"""What every family model looks like to the harness.

A family is a function `model(p, ctx) -> (Design, info)`:
  p     a flat dict of parameters (the family's PARAMS, plus any modifier parameters);
  ctx   a scaling.Ctx: the model calls ctx.use(...) for every scaling it leans on and
        ctx.margin(name, x) for every hard limit (x = share of the limit used; > 1 = broken);
  Design  goes to ledger.evaluate, the same whole-plant ledger every concept passes;
  info  physics numbers worth reporting (Q_sci, n tau T, H needed, ...).

PARAMS maps name -> Param. The sweep samples continuous parameters in [lo, hi] (log-uniform
when log=True) and picks choices uniformly.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import math


@dataclass(frozen=True)
class Param:
    lo: float = 0.0
    hi: float = 1.0
    log: bool = False
    choices: tuple = ()
    doc: str = ""

    def sample(self, u):
        """Map u in [0, 1) to a value."""
        if self.choices:
            return self.choices[min(int(u * len(self.choices)), len(self.choices) - 1)]
        if self.log:
            return math.exp(math.log(self.lo) + u * (math.log(self.hi) - math.log(self.lo)))
        return self.lo + u * (self.hi - self.lo)

    def unit(self, x):
        """Inverse of sample for continuous parameters."""
        if self.log:
            return (math.log(x) - math.log(self.lo)) / (math.log(self.hi) - math.log(self.lo))
        return (x - self.lo) / (self.hi - self.lo)


@dataclass
class Family:
    key: str
    name: str
    model: callable
    params: dict
    defaults: dict = field(default_factory=dict)   # values for parameters the sweep does not vary
    doc: str = ""

    def point(self, **kw):
        """A full parameter dict: defaults, then mid-range values, then the caller's."""
        p = {k: (v.choices[0] if v.choices else (math.sqrt(v.lo * v.hi) if v.log else (v.lo + v.hi) / 2))
             for k, v in self.params.items()}
        p.update(self.defaults)
        p.update(kw)
        return p
