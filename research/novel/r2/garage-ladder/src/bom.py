"""Costed parts lists per rung, shared groups, standalone and ladder-marginal cost. [N]

Every priced row names the page that was opened (2026-12-14) and the price as shown there.
Rows without an opened price are assumptions [A] with a low-high range; the range is carried
through to the totals. Prices are ex-tax and ex-shipping. FX: Bank of Canada 2026-12-14.

Groups are bought once: the first rung in ladder order that needs a group pays for it.
"""
import csv
import os
from common import BOM, TRACK, USD_CAD, GBP_CAD, wcsv, wjson, rjson

FX = {"USD": USD_CAD, "GBP": GBP_CAD, "CAD": 1.0}
OPENED = "2026-12-14"

U = {
    "ss": "https://www.surplussales.com/Capacitors/MaxwellList.html",
    "hof": "https://www.hofstragroup.com/triggered-spark-gaps.html",
    "uv": "https://www.electronicsdatasheets.com/parts/ultravolt/30C24-P125",
    "mag": "https://www.magnet4less.com/strong-neodymium-ring-3-in-od-x-1.75-in-id-x-1-in-rare-earth-n42",
    "epic": "https://www.epic-scintillator.com/Plastic-scintillator/diameter-50x50mm",
    "sipm": "https://www.findchips.com/search/MICROFJ-60035-TSV-TR",
    "ti": "https://www.advent-rm.com/en-GB/Products/Pure-Metals/Titanium/Form/Foil/Line/TI2275",
    "ti2": "https://www.thermofisher.com/order/catalog/product/000360.FH",
    "pd": "https://www.advent-rm.com/en-GB/Products/Pure-Metals/Palladium/Form/Foil/Line/PD1961",
    "scope": "https://www.transcat.com/rigol-dho804-70mhz-1-25gsa-s-4-channels",
}


def P(item, qty, lo, hi, cur, url, notes=""):
    """Priced row: lo/hi are the unit prices shown on the opened page (tiers or sizes)."""
    return dict(item=item, qty=qty, unit_price=lo if lo == hi else f"{lo}-{hi}", currency=cur,
                unit_low_cad=lo * FX[cur], unit_high_cad=hi * FX[cur], url=url, opened=OPENED,
                status="priced", notes=notes)


def A(item, qty, lo, hi, notes=""):
    """Assumption row [A]: CAD range scanned, no opened price."""
    return dict(item=item, qty=qty, unit_price="", currency="CAD", unit_low_cad=float(lo), unit_high_cad=float(hi),
                url="", opened="", status="assumption", notes=notes)


def R(item, lo, hi, src, notes=""):
    """Reused hardware: cost counted only in the standalone total."""
    return dict(item=item, qty=1, unit_price="", currency="CAD", unit_low_cad=float(lo), unit_high_cad=float(hi),
                url=src, opened="", status="reuse", notes=notes)


def fusor_total():
    """Fusor build cost from the lab's own fusor/BOM.csv TOTAL rows: opened prices only (low) and
    including its engineering estimates (high). Read, not recomputed, so the fusor folder stays the authority."""
    p = os.path.join(TRACK, "..", "..", "..", "..", "fusor", "BOM.csv")
    lo = hi = None
    with open(p, newline="") as f:
        for r in csv.DictReader(f):
            name = r["part"]
            if name.startswith("TOTAL new parts, opened prices only"):
                lo = float(r["unit CAD"])
            elif name.startswith("TOTAL new parts incl. estimates"):
                hi = float(r["unit CAD"])
    if lo is None or hi is None:
        raise RuntimeError("fusor/BOM.csv TOTAL rows not found")
    return lo, hi


FUS_LO, FUS_HI = fusor_total()

# ---- shared groups -------------------------------------------------------------------------
GROUPS = {
    "fusor": [R("Existing fusor: chamber, pumps, 40-50 kV supply, D2 feed, He-3 counter, survey meter, interlocks",
                FUS_LO, FUS_HI, "fusor/BOM.csv",
                "low = priced rows of fusor/BOM.csv, high = its TOTAL row with estimates")],
    "pulsed_platform": [
        P("UltraVolt 30C24-P125 capacitor charger, 30 kV 125 W, 24 V in", 1, 2246.64, 2246.64, "USD", U["uv"],
          "Arrow price on the page (DigiKey 2,774.29, Mouser 2,877.07)"),
        P("Hofstra FLASH triggered spark gap, 5-50 kV, 100 kA max, 18 nH", 1, 1678.0, 1678.0, "USD", U["hof"],
          "~1,500 C cumulative between maintenance (page); 100 kA peak each: the platform carries one, rungs "
          "that need more buy parallel gaps (switch.py, bom extra-gap rows)"),
        A("Trigger generator, 20-30 kV pulse for the spark gap", 1, 300, 1500),
        A("Dump resistor and HV relay (normally-closed crowbar to ground)", 1, 400, 1500),
        A("Parallel-plate collector, Mylar/Kapton insulation, clamps", 1, 300, 900),
        A("Rogowski coil with integrator", 1, 50, 150),
        A("HV resistive divider 30 kV", 1, 300, 1200),
        A("Enclosure, door interlock, key switch, beacon", 1, 500, 1500),
        A("24 V supply for charger and controller", 1, 100, 250),
        P("Rigol DHO804 oscilloscope, 70 MHz, 4 ch, 1.25 GSa/s", 1, 459.0, 459.0, "USD", U["scope"],
          "currency not labelled on the page, taken as USD"),
    ],
    "bank_195uF": [
        P("CFO 32349 capacitor, 195 uF measured (206 nominal), 22 kV, 40 nH, used as-is", 1, 695.0, 695.0, "USD", U["ss"],
          "nameplate 47 kJ at 22 kV; used 2.4-14 kJ at 5-12 kV; reversal rating not stated (gate before R2)"),
        A("Reversal gate: hard limit on the charger program input and an overvoltage comparator tripping the dump relay",
          1, 50, 300, "review issue E"),
    ],
    "pulsed_detectors": [
        P("EPIC plastic scintillator 50x50 mm (EJ-200/BC-408 equivalent)", 1, 145.0, 145.0, "USD", U["epic"],
          "time-resolved hard X-ray / neutron TOF on the pinch rungs"),
        P("onsemi MICROFJ-60035-TSV SiPM 6 mm", 4, 64.45, 70.77, "USD", U["sipm"], "Newark/Avnet range on findchips"),
        A("SiPM bias and summing board", 1, 50, 200),
    ],
    "demos_chamber": [R("demos #2 glow-paschen chamber, pump and 2 kV supply", 700, 1200, "demos/README.md",
                        "estimate in demos/README.md, not an opened price")],
}

# ---- rung-specific rows -------------------------------------------------------------------
RUNGS = {
    "R0": {"groups": ["fusor"], "rows": [
        A("HDPE moderator block and fixture for the fusor's He-3 counter (fixed geometry, 0.5 m)", 1, 100, 300),
        A("BTI bubble detectors, pair (cross-calibration of the He-3 efficiency)", 1, 300, 600,
          "fusor/BOM.csv lists them quote-only"),
    ]},
    "R1": {"groups": ["fusor"], "rows": [
        P("Advent TI2275 Ti foil 0.025 mm, 99.6% (50x50 GBP 118, 100x100 GBP 146)", 1, 118.0, 146.0, "GBP", U["ti"]),
        P("Advent PD1961 Pd foil 0.025 mm 99.95% (smallest size)", 1, 281.0, 281.0, "GBP", U["pd"],
          "second target: loading fraction differs from Ti, tests the loading term"),
        A("Water-cooled Cu target holder", 1, 150, 600),
        A("Secondary-electron suppressor ring and bias", 1, 100, 400),
        A("Target HV/cooling feedthrough", 1, 150, 400),
        A("Thermocouple on the target", 1, 20, 60),
    ], "alternatives": [
        P("Thermo 000360.FH Ti foil 0.025 mm, 25x75 mm", 1, 224.65, 224.65, "CAD", U["ti2"],
          "alternative to TI2275, not in totals"),
    ]},
    "R2": {"groups": ["pulsed_platform", "bank_195uF"], "rows": [
        A("Dummy load inductor, 100 nH air-core strap, with 1-25 mOhm shunt set", 1, 50, 200),
    ]},
    "R3a": {"groups": ["pulsed_platform", "pulsed_detectors"], "rows": [
        P("CFO 31161 capacitor 0.7 uF 50 kV 20 nH (315 J at 30 kV, PF-400J class)", 1, 1400.0, 1400.0, "USD", U["ss"]),
        A("DPF anode/cathode (Cu, PF-400J geometry)", 1, 200, 800),
        A("Pyrex insulator sleeve", 1, 30, 150),
    ]},
    "R3b": {"groups": ["pulsed_platform", "bank_195uF", "pulsed_detectors"], "rows": [
        A("Long-anode DPF head, 0.45-0.55 m anode, 18.5/40 mm radii", 1, 800, 2500),
        A("Pyrex insulator sleeve", 1, 30, 150),
    ]},
    "R4": {"groups": ["pulsed_platform", "bank_195uF", "pulsed_detectors"], "rows": [
        A("SFS electrodes and nozzle (Cu/W insert)", 1, 600, 2000),
        A("Insulator (alumina or Lexan)", 1, 100, 400),
        A("Fast gas-puff valve", 1, 150, 800),
        A("B-dot probes x4 (m=0/m=1 on the column)", 1, 50, 200),
        A("He cylinder and regulator (first light on He)", 1, 150, 400),
    ]},
    "R5": {"groups": ["demos_chamber"], "rows": [
        P("Magnet4less NR023 N42 ring 3 in OD x 1.75 in ID x 1 in, axial", 2, 111.0, 111.0, "USD", U["mag"],
          "1 ring per stack (mirror.py pick)"),
        A("Glass tube 40 mm ID", 1, 80, 250),
        A("Central rod and HV feedthrough", 1, 100, 400),
        A("600 V bias supply (clamp is <= 178 V)", 1, 300, 1200),
        A("H2/He/Ar lecture bottles", 1, 200, 600),
        A("Magnet fixture (non-magnetic)", 1, 100, 300),
    ]},
    "Orbitron": {"groups": ["fusor"], "rows": [
        A("Orbitron anode wire and cylindrical cathode", 1, 300, 1000),
        A("Second HV feedthrough", 1, 150, 400),
    ]},
}

LADDER_ORDER = ["R0", "R1", "R2", "R4", "R3a", "R3b", "R5", "Orbitron"]

# Extra parallel FLASH gaps (switch.py decides how many each rung needs and who pays). [N]
GAP_ROW = P("Hofstra FLASH triggered spark gap, extra unit in parallel", 1, 1678.0, 1678.0, "USD", U["hof"])
FAN_ROW = A("Per extra gap: trigger fan-out (isolation/coupling) and busbar header share", 1, 250, 900,
            "review issue A; current sharing between parallel gaps is not tested here")
GAP_LO = GAP_ROW["unit_low_cad"] + FAN_ROW["unit_low_cad"]
GAP_HI = GAP_ROW["unit_high_cad"] + FAN_ROW["unit_high_cad"]
MODES = ("need", "r4pays")


def tot(rows, key):
    return sum(r[key] * r["qty"] for r in rows)


def run():
    os.makedirs(BOM, exist_ok=True)
    header = ["rung", "item", "qty", "unit_price", "currency", "unit_low_cad", "unit_high_cad", "url", "opened",
              "status", "notes"]
    out, bought = {}, set()
    allrows = []
    sw = rjson("switch.json")["allocation"]
    for g, rows in GROUPS.items():
        rr = [dict(r, rung=f"group:{g}") for r in rows]
        allrows += rr
        with open(os.path.join(BOM, f"group_{g}.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=header); w.writeheader(); [w.writerow(r) for r in rr]
    for rung in LADDER_ORDER:
        spec = RUNGS[rung]
        own = [dict(r, rung=rung) for r in spec["rows"]]
        alt = [dict(r, rung=rung, status="alternative") for r in spec.get("alternatives", [])]
        grp_rows = {g: GROUPS[g] for g in spec["groups"]}
        own_lo, own_hi = tot(own, "unit_low_cad"), tot(own, "unit_high_cad")
        stand_lo = own_lo + sum(tot(v, "unit_low_cad") for v in grp_rows.values())
        stand_hi = own_hi + sum(tot(v, "unit_high_cad") for v in grp_rows.values())
        # marginal in ladder order: groups not yet bought, excluding reuse groups (already exist in the lab)
        new_groups = [g for g in spec["groups"] if g not in bought and g not in ("fusor", "demos_chamber")]
        marg_lo = own_lo + sum(tot(GROUPS[g], "unit_low_cad") for g in new_groups)
        marg_hi = own_hi + sum(tot(GROUPS[g], "unit_high_cad") for g in new_groups)
        # 'alone' marginal: this rung's own rows plus all its new-to-lab groups (fusor and demos chamber exist)
        alone_lo = own_lo + sum(tot(GROUPS[g], "unit_low_cad") for g in spec["groups"] if g not in ("fusor", "demos_chamber"))
        alone_hi = own_hi + sum(tot(GROUPS[g], "unit_high_cad") for g in spec["groups"] if g not in ("fusor", "demos_chamber"))
        bought |= set(spec["groups"])
        extra = {}
        for m in MODES:
            a = sw[m].get(rung, {"extra_gaps_ladder": [0, 0], "extra_gaps_alone": [0, 0]})
            el, ea = a["extra_gaps_ladder"], a["extra_gaps_alone"]
            extra[m] = {"ladder": [el[0] * GAP_LO, el[1] * GAP_HI], "alone": [ea[0] * GAP_LO, ea[1] * GAP_HI],
                        "gaps_ladder": el, "gaps_alone": ea}
        priced = sum(r["unit_low_cad"] * r["qty"] for r in own if r["status"] == "priced") + sum(
            r["unit_low_cad"] * r["qty"] for g in spec["groups"] for r in GROUPS[g] if r["status"] == "priced")
        e = extra["need"]
        out[rung] = {"own_cad": [own_lo, own_hi], "groups": spec["groups"],
                     "standalone_from_nothing_cad": [stand_lo + e["alone"][0], stand_hi + e["alone"][1]],
                     "alone_on_existing_lab_cad": [alone_lo + e["alone"][0], alone_hi + e["alone"][1]],
                     "ladder_marginal_cad": [marg_lo + e["ladder"][0], marg_hi + e["ladder"][1]],
                     "new_groups_in_ladder": new_groups,
                     "extra_gaps_ladder": e["gaps_ladder"], "extra_gaps_alone": e["gaps_alone"],
                     "extra_gap_cad_ladder": e["ladder"], "extra_gap_cad_alone": e["alone"],
                     "priced_share_of_alone_low": ((priced + e["alone"][0] - FAN_ROW["unit_low_cad"] * e["gaps_alone"][0])
                                                   / (alone_lo + e["alone"][0])) if alone_lo else None}
        # lo/hi are scenario ends (favourable / unfavourable envelope), so a rung that the earlier rungs already
        # cover at the high end can cost less there (R3b); report every interval sorted.
        out[rung]["ladder_marginal_cad_by_scenario"] = list(out[rung]["ladder_marginal_cad"])  # [favourable, unfavourable]
        for kk in ("standalone_from_nothing_cad", "alone_on_existing_lab_cad", "ladder_marginal_cad"):
            out[rung][kk] = sorted(out[rung][kk])
        e2 = extra["r4pays"]
        out[rung]["alone_on_existing_lab_cad_r4pays"] = sorted([alone_lo + e2["alone"][0], alone_hi + e2["alone"][1]])
        out[rung]["ladder_marginal_cad_r4pays"] = sorted([marg_lo + e2["ladder"][0], marg_hi + e2["ladder"][1]])
        out[rung]["extra_gaps_ladder_r4pays"] = e2["gaps_ladder"]
        out[rung]["extra_gaps_alone_r4pays"] = e2["gaps_alone"]
        n_hi = e["gaps_alone"][1]
        if n_hi:
            own = own + [dict(GAP_ROW, rung=rung, qty=n_hi, notes=f"extra gaps alone {e['gaps_alone'][0]}-{n_hi}, "
                              f"in ladder {e['gaps_ladder'][0]}-{e['gaps_ladder'][1]} (need allocation); qty = high end"),
                         dict(FAN_ROW, rung=rung, qty=n_hi)]
        allrows += own + alt
        with open(os.path.join(BOM, f"{rung}.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=header); w.writeheader(); [w.writerow(r) for r in own + alt]
    lad = ["R0", "R1", "R2", "R4"]
    out["ladder_R0_R1_R2_R4_marginal_cad"] = [sum(out[r]["ladder_marginal_cad_by_scenario"][i] for r in lad) for i in (0, 1)]
    out["ladder_R0_R1_R2_R4_marginal_cad_r4pays"] = [sum(out[r]["ladder_marginal_cad_r4pays"][i] for r in lad) for i in (0, 1)]
    out["extra_gap_unit_cad"] = [GAP_LO, GAP_HI]
    out["ladder_plus_R3a_marginal_cad"] = [out["ladder_R0_R1_R2_R4_marginal_cad"][i] + out["R3a"]["ladder_marginal_cad_by_scenario"][i] for i in (0, 1)]
    out["r1_summary_bench_estimate_cad"] = {"ringback_on_gas_puff_pinch": [8000, 14000], "full_micro_pinch": 43000,
                                            "src": "research/novel/r1/SUMMARY.md row 1"}
    out["fusor_bom_cad"] = [FUS_LO, FUS_HI]
    out["fx"] = {"USD_CAD": USD_CAD, "GBP_CAD": GBP_CAD}
    out["ladder_order"] = LADDER_ORDER
    wcsv("bom_all_rows.csv", allrows, header)
    wcsv("bom_totals.csv", [dict(rung=k, **{kk: (f"{v[kk][0]:.0f}-{v[kk][1]:.0f}" if isinstance(v[kk], list) else v[kk])
                                            for kk in ("own_cad", "alone_on_existing_lab_cad", "ladder_marginal_cad",
                                                       "standalone_from_nothing_cad")})
                             for k, v in out.items() if k in RUNGS])
    wjson("bom.json", out)
    return out


if __name__ == "__main__":
    o = run()
    for k in LADDER_ORDER:
        v = o[k]
        print(f"{k:9s} own {v['own_cad'][0]:8.0f}-{v['own_cad'][1]:8.0f}  alone {v['alone_on_existing_lab_cad'][0]:8.0f}-"
              f"{v['alone_on_existing_lab_cad'][1]:8.0f}  ladder {v['ladder_marginal_cad'][0]:8.0f}-{v['ladder_marginal_cad'][1]:8.0f}"
              f"  standalone {v['standalone_from_nothing_cad'][0]:8.0f}-{v['standalone_from_nothing_cad'][1]:8.0f}")
    print("ladder R0-R4", o["ladder_R0_R1_R2_R4_marginal_cad"], "fusor", o["fusor_bom_cad"])
