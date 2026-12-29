#!/usr/bin/env python3
"""Write the lab's slides as one HTML page. deck.sh prints it to media/deck/fusion-lab.pdf.

    python3 media/src/deck.py OUT.html [REF]

Numbers and graphs come from site/build.py, so the slides say what the site says.
They're read from REF (HEAD unless you name one). Pictures come from media/ in this checkout.
"""
import datetime, importlib.util, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("build", os.path.join(ROOT, "site", "build.py"))
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)

CSS = """
@page { size: 1280px 720px; margin: 0; }
body { font-size: 25px; line-height: 1.42; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
section { position: relative; width: 1280px; height: 720px; padding: 54px 64px 0; overflow: hidden; break-after: page; }
section:last-child { break-after: auto; }
h1 { margin: 0 0 12px; font-size: 80px; }
h2 { margin: 0 0 38px; font-size: 44px; }
h3 { margin: 18px 0 6px; font-size: 25px; }
p, dd { text-wrap: pretty; }
img { object-fit: cover; }
.from { position: absolute; left: 64px; bottom: 26px; margin: 0; font-size: 15px; color: #555; }
.from a { color: inherit; }
.front { position: absolute; left: 0; top: 218px; width: 1280px; height: 502px; max-height: none; object-position: 50% 52%; }
.when { position: absolute; right: 64px; top: 151px; margin: 0; }
.pair { grid-template-columns: minmax(0, 5fr) minmax(0, 7fr); gap: 60px; }
.stack .graph { margin-top: 46px; }
.row { grid-template-columns: 250px minmax(0, 1fr) 56px; min-height: 58px; font-size: 21px; }
.many .row { min-height: 52px; }
.graph figcaption { font-size: 20px; }
.graph .note { font-size: 19px; }
.row.scale { min-height: 0; font-size: 18px; }
.point { width: 16px; height: 16px; margin: -8px 0 0 -8px; }
.side { position: absolute; right: 0; top: 0; width: 760px; height: 720px; }
.beside { width: 396px; }
.half { display: grid; grid-template-columns: 1fr 1fr; gap: 32px; }
.half img { width: 100%; height: 340px; margin-bottom: 20px; }
.third { display: grid; grid-template-columns: repeat(3, 1fr); gap: 28px; font-size: 20px; line-height: 1.38; }
.third img { width: 100%; height: 243px; }
.third p { margin: 0; }
.care { margin: 26px 0 0; font-size: 20px; }
.days { width: 650px; }
.days div { grid-template-columns: 170px 1fr; padding: 24px 0; }
.board { position: absolute; right: 56px; top: 132px; width: 440px; }
"""


def link(path, text=None):
    return f'<a href="{b.GITHUB}/blob/main/{path}">{b.esc(text or path)}</a>'


def pic(path, cls="", style=""):
    b.need(os.path.isfile(os.path.join(ROOT, path)) or None, path)
    return f'<img src="file://{ROOT}/{path}" alt=""' + (f' class="{cls}"' if cls else "") + (f' style="{style}"' if style else "") + ">"


def slides(repo):
    p, best, over = b.plant(repo), b.scan(repo), {k: b.about(v, 10) for k, v in b.benchmark(repo).items()}
    volts, cost, tests = b.fusor_volts(repo), b.fusor_cost(repo), b.experiments(repo)
    q = dict(zip(p["cases"], p["q"]))
    b.need(best["heaters"] < best["heaters_pass"] <= p["heaters"] or None, "a closest design that passes with ARC 2026's heaters")
    out = []

    def slide(body, *files):
        src = f'<p class="from">{", ".join(link(f) for f in files)}</p>' if files else ""
        out.append(f"<section>{body}{src}</section>")

    slide(f'<h1>Fusion lab</h1><p>{b.ABOUT}</p><p class="when">{datetime.date.today():%B %Y}</p>' + pic(b.HERO[0], "front"))

    slide(f'<h2>Our closest design makes {best["q"]:.1f} times the electricity it uses</h2><div class="stack"><div>'
          f'<p>We want at least {b.PASS}. The design is a tokamak, {best["radius"]:g} m from the centre of the machine to the middle of the plasma.</p>'
          f'<p>If the plasma, heaters and magnet cooling all do worse than we assumed, the best we can get it back to is {best["worse"]:.1f}.</p></div>'
          + b.graph("Electricity made for each unit used",
                    [(n, v, f"{v:.1f}") for n, v in (("ARC 2015", q["ARC 2015"]), ("ARC 2026", q["ARC 2026"]), ("Our closest design", best["q"]))],
                    4, range(5), line=b.PASS, note=f"The black line is our target of {b.PASS}.", others=("ARC 2015", "ARC 2026")) + "</div>",
          "reactor/scan.md", "reactor/plant.md")

    loads = sorted(((b.LOADS[n], v) for n, v in p["loads"] if v > 0), key=lambda x: -x[1])
    slide('<h2>ARC 2015 spends over half its own electricity on heating</h2><div class="pair"><div>'
          '<p>ARC is a power plant design from MIT and Commonwealth Fusion Systems.</p>'
          f'<p>Our own design would reach {b.PASS} with heaters as good as the ones in ARC 2026.</p>'
          f'<p>We also ran our model on SPARC and ITER, two tokamaks that are being built now. It gave about {over["SPARC"]}% too much fusion power for SPARC and about {over["ITER"]}% too much for ITER.</p></div>'
          '<div class="many">' + b.graph("Our estimate of what ARC 2015 uses its own electricity for, in MW", [(n, v, f"{v:.0f}") for n, v in loads], 100, range(0, 101, 25)) + "</div></div>",
          "reactor/plant.md", "reactor/scan.md", "reactor/benchmark.md")

    slide('<h2>A pinch ripples less when the plasma flows</h2><div class="stack"><div>'
          '<p>A pinch is a column of plasma that gets squeezed by its own current, and it tends to ripple.</p>'
          '<p>These are our first runs, at a much lower current than a power plant would need. When there’s flow, the edge moves faster than the middle.</p></div>'
          + b.dots("How big the longest ripple gets, in % of the column’s radius",
                   list(zip(("No flow", "Slower flow", "Faster flow"), [runs for _, runs in b.pinch(repo)])), 8, range(0, 9, 2), "Each dot is one run.") + "</div>",
          "sim/runs/sfs_m0/README.md")

    slide(pic("media/fusor/fusor_cutaway.jpg", "side") + '<div class="beside"><h2>Fusor</h2>'
          '<p>The fusor is a steel vacuum chamber with a small wire grid in the middle.</p>'
          f'<p>The grid is at −{volts:,.0f} volts and pulls in deuterium ions, and a few of them fuse.</p>'
          '<p>It uses far more power than it makes.</p></div>',
          "fusor/INTERFACES.md", "feasibility/README.md")

    slide('<h2>Building the fusor</h2><div class="half"><div>' + pic("media/fusor/fusor_machine.jpg")
          + '<p>The firmware and parts list are done. We still have to finish the circuit boards and redraw two parts that get in the way of the bolts. '
          f'We expect the parts to cost at least C${b.about(cost, 1000)} delivered.</p></div><div>' + pic("media/fusor/fusor_cage.jpg", style="object-position: 50% 40%")
          + f'<p>{volts:,.0f} volts can kill you, even after it’s switched off. The fusor gives off X‑rays and neutrons, uses flammable gas and may need a licence, '
          f'so read the {link("fusor/safety.md", "safety plan")} before buying parts.</p></div></div>',
          "fusor/BUILD.md")

    short = {"hts-coil": "Two coils wound from superconducting tape, cooled in liquid nitrogen.",
             "glow-paschen": "Measures the voltage it takes to make air, argon and helium glow.",
             "mirror-probe": "A strong magnet at each end of the glow discharge tube, and a probe that measures how hot and dense the glow is."}
    cards = "".join(f'<div>{pic(x["img"])}<h3>{b.esc(b.EXPERIMENTS[x["slug"]][0])}</h3><p>{short[x["slug"]]} '
                    f'{b.EXPERIMENTS[x["slug"]][3].format(b.about(x["cost"], 100))}</p></div>' for x in tests["picks"])
    slide(f'<h2>{b.NUMBERS[len(tests["picks"])]} experiments for a workbench</h2><div class="third">{cards}</div>'
          '<p class="care">The high voltage and the gases can kill, and the magnets can crush fingers and upset pacemakers, so read each safety plan first. The prices are before shipping and tax.</p>',
          *(f'demos/{x["slug"]}/safety.md' for x in tests["picks"]))

    slide('<h2>What’s left</h2><dl class="days">'
          f'<div><dt>Power plant</dt><dd>Get from {best["q"]:.1f} to {b.PASS}. Heaters as good as the ones in ARC 2026 would do it.</dd></div>'
          '<div><dt>Fusor</dt><dd>Finish the circuit boards, and redraw two parts that get in the way of the bolts.</dd></div>'
          '<div><dt>Experiments</dt><dd>Finish the circuit boards.</dd></div></dl>'
          f'<p style="margin-top:28px"><a href="{b.GITHUB}">{b.GITHUB.split("//")[1]}</a></p>' + pic(b.BOARDS[0][0], "board"))
    return "".join(out)


out, ref = sys.argv[1], (sys.argv[2:] or ["HEAD"])[0]
with open(os.path.join(ROOT, "site", "style.css")) as f:
    css = f.read() + CSS
with open(out, "w") as f:
    f.write(f'<!doctype html><html lang="en"><meta charset="utf-8"><title>Fusion lab</title><style>{css}</style><body>{slides(b.Repo(ROOT, ref))}</body></html>')
