"""A Markdown report of one or more run logs, with an optional plot."""

import json
import os

from . import analysis, calib


def _fmt(v, digits=2):
    return "-" if v is None else f"{v:.{digits}f}"


def _mean(values):
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None


def summarise(path, gas, min_kv=None):
    """Facts about one log."""
    rows = list(analysis.read_log(path, gas))
    recs = [r for r, _, _ in rows]
    out = {"file": os.path.basename(path), "records": len(recs), "faults": [],
           "replies_refused": [], "notes": []}
    if not recs:
        return out
    prev = None
    duration, arcs = 0.0, 0
    for rec, _, stream in rows:
        if prev and prev[1] == stream:
            duration += max(0, rec["t"] - prev[0]["t"]) / 1000.0
            arcs += max(0, rec["arcs"] - prev[0]["arcs"])
        if rec["state"] == "FAULT" and (not prev or prev[0]["state"] != "FAULT"):
            out["faults"].append((rec["t"] / 1000.0, rec["fault"]))
        prev = (rec, stream)
    signal = [r for r, g, _ in rows if analysis._kind(r, g, min_kv) == "signal"]
    out.update(
        duration_s=duration, arcs=arcs,
        max_kv=max([r["kv"] for r in recs if r["kv"] is not None], default=None),
        max_ma=max([r["ma"] for r in recs if r["ma"] is not None], default=None),
        signal_kv=_mean([r["kv"] for r in signal]),
        signal_ma=_mean([r["ma"] for r in signal]),
        signal_mtorr=_mean([r["p2"] for r in signal]),
    )
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                obj = json.loads(line)
            except ValueError:
                continue
            if isinstance(obj, dict):
                if obj.get("ok") is False:
                    out["replies_refused"].append(f"{obj.get('reply')}: {obj.get('err')}")
                if isinstance(obj.get("meta"), dict) and "note" in obj["meta"]:
                    out["notes"].append(obj["meta"]["note"])
    return out


def markdown(path_gas_pairs, min_kv=None, notebook=None):
    result = analysis.analyse(path_gas_pairs, min_kv)
    lines = ["# Fusor run report", ""]
    lines += [f"**Verdict: {result['verdict']}** "
              "(MEASURED means every condition of the rule in `analysis.py` holds).", ""]
    if result["missing"]:
        lines.append("Not yet met:")
        lines += [f"- {m}" for m in result["missing"]]
        lines.append("")

    lines += ["## Neutron counts", "",
              "| window | counts | live s | counts/s |", "|---|---|---|---|"]
    for name in ("signal", "control", "background"):
        lines.append(f"| {name} | {result['counts'][name]} | {result['live_s'][name]:.0f}"
                     f" | {result['cps'][name]:.4f} |")
    lines.append("")
    point = result["operating_point"]
    for name in ("signal", "control"):
        p = point[name]
        if p["kv"] is not None:
            lines.append(f"{name.capitalize()} mean: {_fmt(p['kv'], 1)} kV, "
                         f"{_fmt(p['ma'], 1)} mA, {_fmt(p['mtorr'], 1)} mTorr.")
    lines.append("kV is the multiplier top; the cathode is lower by the current times the"
                 " 98.7 kOhm ballast (about 2 kV at 20 mA).")
    if min_kv is not None:
        lines.append(f"Signal and control count only records at {min_kv:g} kV or above."
                     " Fix that number before looking at the counts.")
    lines.append("")
    if "net_cps" in result:
        lines.append(f"Net rate: {result['net_cps']:.3f} ± {result['net_cps_err']:.3f} counts/s.")
    lines.append(f"Signal over background: {result['sigma_vs_background']:.1f} sigma "
                 f"(Li and Ma: {result['li_ma_vs_background']:.1f}).")
    if "sigma_vs_control" in result:
        lines.append(f"Signal over hydrogen control: {result['sigma_vs_control']:.1f} sigma;"
                     f" control over background: {result['sigma_control_vs_background']:.1f} sigma.")

    eff = calib.latest(notebook, "efficiency") if notebook else None
    if eff and result.get("net_cps", 0) > 0:
        s = calib.source_rate(result["net_cps"], result["net_cps_err"],
                              eff["efficiency"], eff["efficiency_err"])
        lines.append(f"Source rate with the calibration of {eff['when'][:10]}: "
                     f"{s['source_n_per_s']:.3g} ± {s['source_n_per_s_err']:.2g} neutrons/s "
                     "(valid only for the same geometry).")
        if result["verdict"] != "MEASURED":
            lines.append("That number is not a measured yield: see the verdict.")
    lines += ["", "## Runs", ""]
    for path, gas in path_gas_pairs:
        s = summarise(path, gas, min_kv)
        lines.append(f"### {s['file']}")
        if not s["records"]:
            lines += ["No telemetry.", ""]
            continue
        if s["max_kv"] is None or s["max_ma"] is None:
            peak = "no valid HV reading"
        else:
            peak = f"peak {s['max_kv']:.1f} kV and {s['max_ma']:.1f} mA"
        lines.append(f"- {s['duration_s']:.0f} s of telemetry, {s['arcs']} arcs, {peak}")
        if s["signal_kv"] is not None:
            lines.append(f"- signal window: {_fmt(s['signal_kv'], 1)} kV, "
                         f"{_fmt(s['signal_ma'], 1)} mA, {_fmt(s['signal_mtorr'], 1)} mTorr")
        for t, fault in s["faults"]:
            lines.append(f"- FAULT `{fault}` at t={t:.1f} s")
        for r in s["replies_refused"]:
            lines.append(f"- refused {r}")
        for n in s["notes"]:
            lines.append(f"- note: {n}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n", result


def png(path_gas_pairs, out_path):
    """Time series of every log. Needs matplotlib."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    n = len(path_gas_pairs)
    fig, axes = plt.subplots(4, n, figsize=(7 * n, 9), squeeze=False, sharex="col")
    for col, (path, gas) in enumerate(path_gas_pairs):
        recs = [r for r, _, _ in analysis.read_log(path, gas)]
        t = [r["t"] / 1000.0 for r in recs]
        kv, ma, pr, ct = (axes[i][col] for i in range(4))
        nan = float("nan")
        kv.plot(t, [nan if r["kv"] is None else r["kv"] for r in recs])
        ma.plot(t, [nan if r["ma"] is None else r["ma"] for r in recs])
        pr.semilogy(t, [r["p1"] or nan for r in recs], label="P1")
        pr.semilogy(t, [r["p2"] or nan for r in recs], label="P2")
        ct.plot(t, [r["n_cps"] for r in recs], label="neutron")
        ct.plot(t, [r["gm_cps"] for r in recs], label="GM")
        kv.set_title(f"{os.path.basename(path)} ({gas or 'gas not given'})")
        ct.set_xlabel("controller time, s")
        pr.legend()
        ct.legend()
    for row, label in enumerate(("kV", "mA", "mTorr", "counts/s")):
        axes[row][0].set_ylabel(label)
    fig.tight_layout()
    fig.savefig(out_path, dpi=100)
    plt.close(fig)
