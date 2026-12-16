"""Shared helpers for the probe-drv doubt checks: the cited facts table
(doubts/facts.yaml), resistor lookups between nets, and the firmware's
constants. Not a check: doubtlib.library() and the ledger skip it."""
import re
from pathlib import Path

import yaml

import engcalc

HERE = Path(__file__).resolve().parent
FACTS_PATH = HERE.parent / "facts.yaml"


def facts() -> dict:
    return yaml.safe_load(FACTS_PATH.read_text()) or {}


def row(board, ref) -> dict | None:
    """The facts row for a part, matched on its MPN (then its value)."""
    for text in (board.mpn(ref), board.value(ref)):
        for r in facts().get("parts") or []:
            if re.search(r["match"], text or ""):
                return r
    return None


def project() -> dict:
    return facts().get("project") or {}


def src(r: dict) -> str:
    return " ".join(str(r.get("source", "")).split())


def ws(board) -> Path:
    return Path(board.netlist).resolve().parents[1]


def fw_dir(board) -> Path:
    return (ws(board) / facts().get("firmware", "")).resolve()


def fw_text(board, rel: str) -> str | None:
    p = fw_dir(board) / rel
    return p.read_text(errors="replace") if p.is_file() else None


def define(text: str | None, name: str) -> float | None:
    """A #define's number (float literal, f suffix allowed)."""
    if not text:
        return None
    m = re.search(rf"^\s*#define\s+{re.escape(name)}\s+\(?\s*"
                  r"([-+]?[0-9.]+(?:[eE][-+]?\d+)?)f?\b", text, re.M)
    return float(m.group(1)) if m else None


def line_of(text: str, pat: str) -> int | None:
    for i, ln in enumerate((text or "").splitlines(), 1):
        if re.search(pat, ln):
            return i
    return None


def ohms(board, ref) -> float | None:
    return engcalc.part_value(board.value(ref), "R")


def two_nets(board, ref) -> tuple[str, str] | None:
    pins = board.pins.get(ref) or {}
    if len(pins) != 2:
        return None
    a, b = (p["net"] for p in pins.values())
    return a, b


def res_between(board, a: str, b: str) -> list[str]:
    out = []
    for ref in board.refs("R"):
        nn = two_nets(board, ref)
        if nn and set(nn) == {a, b}:
            out.append(ref)
    return sorted(out)


def r_between(board, a: str, b: str) -> float | None:
    """The parallel value of the resistors straight between two nets."""
    vals = [ohms(board, r) for r in res_between(board, a, b)]
    vals = [v for v in vals if v]
    if not vals:
        return None
    return 1.0 / sum(1.0 / v for v in vals)


def pin_net(board, ref, name: str) -> str | None:
    """The net on a part's pin by name (case-insensitive, exact)."""
    for meta in (board.pins.get(ref) or {}).values():
        if meta["name"].upper() == name.upper():
            return meta["net"]
    return None


def by_mpn(board, pat: str) -> list[str]:
    return sorted(r for r in board.comps
                  if re.search(pat, board.mpn(r) or "")
                  or re.search(pat, board.value(r) or ""))


def attr(board, ref, pat: str) -> str | None:
    for a in (board.parts.get(ref) or {}).get("attributes") or []:
        if isinstance(a, dict) and re.search(pat, str(a.get("name")), re.I):
            return str(a.get("value"))
    return None


def cite(board, *refs) -> list[str]:
    """One evidence line per distinct facts row behind a check."""
    out = []
    for ref in refs:
        r = row(board, ref)
        line = f"{ref} {board.mpn(ref)}: {src(r)}" if r else None
        if line and line not in out:
            out.append(line)
    return out


def watts(text: str | None) -> float | None:
    m = re.match(r"\s*([0-9.]+)\s*(m?)W", text or "", re.I)
    return float(m.group(1)) * (1e-3 if m.group(2) else 1.0) if m else None


def amps(text: str | None) -> float | None:
    m = re.match(r"\s*([0-9.]+)\s*(m?)A", text or "", re.I)
    return float(m.group(1)) * (1e-3 if m.group(2) else 1.0) if m else None


def need(**vals) -> list[str]:
    """The names of the inputs a check could not read."""
    return [f"could not read {k.replace('_', ' ')}"
            for k, v in vals.items() if v is None]


HAL = "main/hal_esp.c"
CFG = "components/probe_core/include/pc_config.h"


def fw(board, rel: str, name: str) -> float | None:
    return define(fw_text(board, rel), name)


def fw_at(board, rel: str, pat: str) -> str:
    return f"{rel}:{line_of(fw_text(board, rel), pat)}"


def driver_line(board) -> tuple[float, float] | None:
    """(gain, offset) of VDRV = gain * V(+IN) + offset, from U7's feedback
    network: Rf VDRV-DRV_FB, Rg DRV_FB-GND, Ro DRV_FB-VREF."""
    rf = r_between(board, "/VDRV", "/DRV_FB")
    rg = r_between(board, "/DRV_FB", "GND")
    ro = r_between(board, "/DRV_FB", "/VREF")
    vref = board.rail("/VREF")
    if None in (rf, rg, ro, vref):
        return None
    return 1 + rf / rg + rf / ro, -vref * rf / ro


def swing(board) -> tuple[float, float] | None:
    """U7's output limits on its rails at a light (10 k) load."""
    r, hi, lo = row(board, "U7"), board.rail("+24V"), board.rail("/VNEG")
    if not r or hi is None or lo is None:
        return None
    return lo + r["swing_v_minus_10k"], hi - r["swing_v_plus_10k"]


def high_gain(board) -> tuple[float, float, float] | None:
    """(HIGH volts per amp, shunt, HIGH-amp gain). INA149 gain is 1."""
    rs = r_between(board, "/VDRV", "/VSH")
    ra = r_between(board, "/INA_OUT", "/HP")
    rb = r_between(board, "/HP", "/VMID")
    rc = r_between(board, "/V12", "/HN")
    rd = r_between(board, "/HN", "/HIGH")
    if None in (rs, ra, rb, rc, rd) or abs(rb / ra - rd / rc) > 1e-6:
        return None
    return rs * rb / ra, rs, rb / ra


def low_gain(board) -> float | None:
    rg = r_between(board, "/LN", "/VMID")
    rf = r_between(board, "/LN", "/LOW")
    return 1 + rf / rg if rg and rf else None


def hw_clamp_a(board) -> float | None:
    """The current the U12 clamp integrators hold: TH_P against HIGH."""
    a = r_between(board, "/VREF", "/TH_P")
    b = r_between(board, "/TH_P", "/TH_N")
    c = r_between(board, "/TH_N", "GND")
    g, vref, vmid = high_gain(board), board.rail("/VREF"), board.rail("/VMID")
    if None in (a, b, c, g, vref, vmid):
        return None
    th_p = vref * (b + c) / (a + b + c)
    th_n = vref * c / (a + b + c)
    return min(th_p - vmid, vmid - th_n) / g[0]
