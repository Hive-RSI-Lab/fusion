"""Hybrids invented by the proposal swarm (see ../../INVENT.md). Each module here defines
FAMILIES (a list of base.Family) built from the existing parts plus any new part it needs,
every new scaling with a source and a trust level. A module that fails to import is skipped
and listed in ERRORS, so one bad proposal cannot stop the sweep."""
from importlib import import_module
import pkgutil
import traceback

FAMILIES = []
ERRORS = {}
for _m in sorted(m.name for m in pkgutil.iter_modules(__path__)):
    try:
        mod = import_module(f".{_m}", __name__)
        FAMILIES.extend(getattr(mod, "FAMILIES", []))
    except Exception:
        ERRORS[_m] = traceback.format_exc(limit=3)
