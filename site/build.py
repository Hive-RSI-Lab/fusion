#!/usr/bin/env python3
"""Build the lab's public results site from a git ref of this repo.

    python3 site/build.py [--ref origin/main] [--out site/out]

Everything on the page is read from the ref with git, so only committed,
public content can appear. Numbers are parsed from the result files; when a
file changes shape the build stops instead of showing a stale number.
Needs Python 3.9+ and Pillow.
"""
import argparse, csv, datetime, hashlib, html, io, json, os, re, shutil, subprocess, sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
GITHUB = "https://github.com/Hive-RSI-Lab/fusion"
MAX_IMG = 400 * 1024          # site check: no image over 400 KB
MAX_VIDEO = 24 * 1024 * 1024  # Cloudflare Pages: 25 MiB per file
PROGRESS_ROWS = 4
FLOWS = ("No flow", "Slower flow", "Faster flow")
PASS = 3  # electricity made for each unit used, from the gate in reactor/scan.md
NUMBERS = {1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six"}

# The front picture
HERO = ("media/reactor/tokamak_hall.jpg", "Drawing of our tokamak design standing in a hall, with a slice cut out to show the inside", 0)
FILM = ("media/fusor/fusor_assembly.mp4", "media/fusor/fusor_machine.jpg", "How the fusor goes together.")

# Every picture on the page is listed here with its own caption and alt text.
# A picture that isn't listed stays off the page, and the build prints its name.
FUSOR_PICTURES = [
    ("media/fusor/fusor_cutaway.jpg", "The chamber cut open, with the wire grid in the middle.",
     "Steel chamber cut in half to show a small round wire grid inside"),
    ("media/fusor/fusor_cage.jpg", "The whole machine inside its safety cage.",
     "The fusor and its high-voltage tank inside a tall mesh cage"),
]
BOARDS = [
    ("media/boards/controller_3d.jpg", "The control board.", "Green circuit board with a processor module and rows of connectors"),
]

# Experiments: name, what it is, alt text, and words before the price.
EXPERIMENTS = {
    "hts-coil": ("Superconducting coils",
                 "We’ll wind two coils from superconducting tape and cool them in liquid nitrogen. We’re leaving the insulation out of one so the current can get "
                 "around a bad spot. The other one is insulated and has to be shut off before it burns.",
                 "The coil in its foam box, with the electronics beside it", "About C${} in parts."),
    "glow-paschen": ("Glow discharge",
                     "This measures the voltage it takes to make air, argon and helium glow. The gas is between two metal discs in a glass tube, and a pump and valves set the pressure.",
                     "The glass tube under its cover, with the circuit boards in front", "About C${} in parts."),
    "mirror-probe": ("Magnetic mirror",
                     "We put a strong magnet at each end of the glow discharge tube, and a probe slides along it to measure how hot and dense the glow is.",
                     "The tube with a magnet at each end and the probe’s slide beside it", "About C${} on top of the glow discharge parts."),
}

# Loads in reactor/plant.md -> words on the graph.
LOADS = {
    "heating and current drive": "Heating the plasma",
    "cooling water, air, BOP": "Cooling water and air",
    "buildings, site, control": "Buildings and controls",
    "coolant pumps": "Coolant pumps",
    "tritium, fuelling, vacuum": "Fuel and vacuum",
    "cryoplant": "Cooling the magnets",
    "magnet supplies": "Magnet power supplies",
}

# The page must never carry these (LAB.md: grep for personal details).
PRIVATE = re.compile(r"ihsan|salari|gmail|vancouver|toronto|iiks|/home/|hive2|\b(?=[a-z0-9]{5}\b)[a-z](?=[a-f]*\d)[0-9a-f]{4}\b", re.I)


class Repo:
    def __init__(self, root, ref):
        self.root, self.ref = root, ref
        self.files = self.git("ls-tree", "-r", "--name-only", ref).decode().split("\n")
        self.files = [f for f in self.files if f]

    def git(self, *a):
        return subprocess.run(["git", "-C", self.root, *a], check=True, capture_output=True).stdout

    def has(self, path):
        return path in self.files

    def read(self, path):
        return self.git("show", f"{self.ref}:{path}")

    def text(self, path):
        return self.read(path).decode("utf-8")


def need(value, what):
    if value is None or value == [] or value == {}:
        sys.exit(f"build.py: could not read {what}; the source file changed shape")
    return value


def esc(s):
    return html.escape(str(s), quote=True)


def num(s):
    return float(re.sub(r"[^\d.\-+]", "", s.replace("−", "-")))


def md_table(md, first_cell):
    """Rows (lists of cells) of the first markdown table whose header starts with first_cell."""
    lines = md.split("\n")
    for i, l in enumerate(lines):
        if l.startswith("|") and l.strip("| ").startswith(first_cell):
            rows = []
            for r in lines[i:]:
                if not r.startswith("|"):
                    break
                if re.match(r"^\|[-| :]+\|$", r.strip()):
                    continue
                rows.append([c.strip() for c in r.strip().strip("|").split("|")])
            return rows
    return None


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def bom_total(repo, path):
    """(opened, incl. estimates) totals in CAD from a BOM.csv.

    Uses its TOTAL rows when it has them. A BOM without TOTAL rows is summed
    from its part rows: qty x `unit CAD` (opened prices), plus qty x
    `est unit CAD` where a row has no opened price."""
    opened = incl = None
    rows = list(csv.reader(io.StringIO(repo.text(path))))
    for row in rows:
        if row and row[0].startswith("TOTAL"):
            v = float(row[4])
            if "incl" in row[0]:  # first, since that row's label can also say "opened"
                incl = v
            elif "opened" in row[0]:
                opened = v
    if opened is None and incl is None and rows:
        head = [h.strip() for h in rows[0]]
        iq, iu = head.index("qty"), head.index("unit CAD")
        ie = head.index("est unit CAD") if "est unit CAD" in head else None
        o = e = 0.0
        for row in rows[1:]:
            if len(row) <= iu or not row[0].strip():
                continue
            q = _num(row[iq]) or 0
            u = _num(row[iu])
            if u is not None:
                o += q * u
            elif ie is not None and len(row) > ie and _num(row[ie]) is not None:
                e += q * _num(row[ie])
        opened, incl = o, (o + e if e else None)
    return opened, incl


# ---------------------------------------------------------------- data

def plant(repo):
    md = repo.text("reactor/plant.md")
    t = need(md_table(md, "Quantity | ARC 2015"), "plant.md power-flow table")
    cases = t[0][1:]
    rows = {r[0].strip("* "): r[1:] for r in t[1:]}
    q = need([num(v) for v in rows.get("Q_eng, cycle average", [])], "Q_eng row")
    loads = []
    started = False
    for line in md.split("\n"):
        m = re.match(r"^\|\s{2,}(.+?) \(MWe\) \| ([^|]+)\|", line)
        if line.startswith("| Gross electric, cycle average") and not started:
            started = True
            gross = num(line.split("|")[2])
            continue
        if started:
            if m:
                loads.append((m.group(1).strip(), num(m.group(2))))
            else:
                break
    need(loads, "ARC 2015 load rows")
    recirc = num(rows["Recirculating, cycle average (MWe)"][0])
    net = num(rows["Net electric, cycle average (MWe)"][0])
    heating = dict(loads)["heating and current drive"]
    need(heating > recirc / 2 or None, "heating as more than half of ARC 2015's own use")  # the page says so
    for name, _ in loads:
        need(LOADS.get(name) or name == "CS/PF recharge" or None, f"words in LOADS for the load {name!r}")
    # What each design's own paper says, from the comparison table.
    paper = {}
    for name in ("ARC 2015", "ARC 2026"):
        m = need(re.search(rf"^\| {name}[^|]*\| Q_eng \| ([\d.]+) \|", md, re.M), f"the paper's Q_eng for {name}")
        paper[name] = float(m.group(1))
    heaters = float(need(re.search(r"^\| `eta_wp` \| \{'ICRF': ([\d.]+)", md, re.M), "the ICRF heater efficiency in plant.md").group(1))
    return dict(cases=cases, q=q, loads=loads, gross=gross, recirc=recirc, net=net, paper=paper,
                heating=heating, heaters=heaters)


def benchmark(repo):
    """How far the plasma model is over on fusion power, in %, for each published design.

    A design marked code-to-code is left out. Its published numbers came from the same code, so a match says little."""
    t = need(md_table(repo.text("reactor/benchmark.md"), "Machine | P_fus pinned / pub"), "benchmark section 6")
    over = {r[0].split()[0]: num(r[4]) for r in t[1:] if "code-to-code" not in r[0]}
    need(set(over) == {"SPARC", "ITER"} and min(over.values()) > 0 or None, "SPARC and ITER, both too high, in benchmark section 6")  # the page says so
    return over


def scan(repo):
    """The design closest to the pass mark. Stops the build once a design passes, because the page says none does."""
    md = repo.text("reactor/scan.md")
    need(re.search(r"\*\*No design passes", md), "'No design passes' in reactor/scan.md")
    m = need(re.search(r"\*\*The closest design is \w+, R0 ([\d.]+) m.*?Q_eng ([\d.]+) \(IPB98\) and ([\d.]+) \(2026 fit\) nominal, and ([\d.]+) \(", md),
             "the closest design in reactor/scan.md")
    now = need(re.search(r"heating wall-plug efficiency ([\d.]+)", md), "the heater efficiency in reactor/scan.md")
    better = need(re.search(r"^\| heating wall-plug ([\d.]+) \|.*\| \*\*pass\*\* \|$", md, re.M), "the heater efficiency that passes in reactor/scan.md")
    return dict(radius=float(m.group(1)), q=float(m.group(2)), worse=float(m.group(4)), heaters=float(now.group(1)), heaters_pass=float(better.group(1)))


def pinch(repo):
    """Ripple of the pinch column in each fine-grid run, in % of its radius, by flow speed."""
    t = need(md_table(repo.text("sim/runs/sfs_m0/README.md"), "Vs | coarse | fine"), "the fine-grid table in sim/runs/sfs_m0/README.md")
    return [(float(r[0]), [100 * float(v) for v in r[2].split("/")]) for r in t[1:]]


def fusor_volts(repo):
    """The grid voltage the fusor is designed to run at."""
    m = need(re.search(r"Target operating point: [-−]([\d.]+) kV", repo.text("fusor/INTERFACES.md")), "the operating point in fusor/INTERFACES.md")
    return 1000 * float(m.group(1))


def fusor_cost(repo):
    t = need(md_table(repo.text("fusor/BUILD.md"), "Parts | Delivered"), "the cost table in fusor/BUILD.md")
    return num(need([r[2] for r in t if r[0] == "New parts"], "the 'New parts' row in fusor/BUILD.md")[0])


def experiments(repo):
    md = repo.text("demos/README.md")
    table = need(md_table(md, "# | Demo"), "demos candidate table")
    picks = []
    for slug in re.findall(r"^### Pick \d+: ([\w-]+)", md, re.M):
        if slug not in EXPERIMENTS or not repo.has(f"demos/{slug}/BOM.csv"):
            print(f"left off the page: demos/{slug} (no words in EXPERIMENTS or no BOM.csv)")
            continue
        opened, incl = bom_total(repo, f"demos/{slug}/BOM.csv")
        picks.append(dict(slug=slug, cost=need(incl or opened, f"the total in demos/{slug}/BOM.csv"),
                          img=next((f for f in (f"media/demos/{slug}.jpg", f"demos/{slug}/cad/out/renders/iso.png") if repo.has(f)), None)))
    return dict(picks=picks, compared=len(table) - 1)


def linked(text):
    """Escape a line of progress.md and turn its [words](address) into links."""
    return re.sub(r"\[([^\]]+)\]\((#[\w-]+|https://[^)\s]+)\)", r'<a href="\2">\1</a>', esc(text))


def progress(repo):
    """The newest entries in site/progress.md, newest first: the date, the picture under it and the words."""
    parts = re.split(r"^## (\d{4}-\d\d-\d\d)\s*$", repo.text("site/progress.md"), flags=re.M)[1:]
    out = []
    for day, body in zip(parts[::2], parts[1::2]):
        alt, path = need(re.search(r"^!\[(.+)\]\((\S+)\)\s*$", body, re.M), f"a picture under {day} in site/progress.md").groups()
        words = re.sub(r"^!\[.*$", "", body, flags=re.M).split("\n\n")
        out.append(dict(day=datetime.date.fromisoformat(day), alt=alt, path=path, words=[" ".join(x.split()) for x in words if x.strip()]))
    return sorted(need(out, "dated headings in site/progress.md"), key=lambda x: x["day"], reverse=True)[:PROGRESS_ROWS]


def ripples(repo, path):
    """How the longest ripple of the pinch grew in each run, as (flow speed, [(time in ns, size in % of the radius)]).
    Every run is cut where the shortest one stopped."""
    runs = json.loads(repo.text(path))
    stop = min(r["t"][-1] for r in runs)
    return [(r["Vs"], [(1e9 * r["tA"] * t, 100 * a) for t, a in zip(r["t"], r["A_m"]["1"]) if t <= stop]) for r in runs]


# ---------------------------------------------------------------- images

def save_image(repo, path, out, max_w, crop_bottom=0.0):
    """Write path from the ref as webp under out/img, at most max_w wide and under 400 KB."""
    im = Image.open(io.BytesIO(repo.read(path)))
    im = im.convert("RGB")
    if crop_bottom:
        im = im.crop((0, 0, im.width, round(im.height * (1 - crop_bottom))))
    im = trim_title(im)
    if im.width > max_w:
        im = im.resize((max_w, round(im.height * max_w / im.width)), Image.LANCZOS)
    for q in (82, 74, 66, 58, 50):
        buf = io.BytesIO()
        im.save(buf, "WEBP", quality=q, method=6)
        if buf.tell() <= MAX_IMG:
            break
    else:
        sys.exit(f"build.py: {path} stays over 400 KB")
    name = re.sub(r"[^a-z0-9_-]", "-", os.path.splitext(path)[0].lower()).strip("-")
    src = f"img/{stamped(name, '.webp', buf.getvalue())}"
    with open(os.path.join(out, src), "wb") as f:
        f.write(buf.getvalue())
    return src, im.width, im.height


def stamped(name, ext, data):
    """name-1a2b3c4d.ext, from the file's own bytes: Cloudflare keeps a picture for a week under one name."""
    return f"{name}-{hashlib.sha256(data).hexdigest()[:8]}{ext}"


def trim_title(im):
    """Drop a plot title burned into the top of a light CAD render (the page captions it)."""
    g = im.convert("L")
    ink = [y for y in range(im.height // 4) if g.crop((0, y, im.width, y + 1)).getextrema()[0] < 200]
    top = g.crop((0, 0, im.width, 8)).tobytes()
    if not ink or sum(top) / len(top) < 240:
        return im
    end = next((ink[i - 1] for i in range(1, len(ink)) if ink[i] - ink[i - 1] > im.height // 30), None)
    if end is None or end > im.height // 12:
        return im
    return im.crop((0, end + 6, im.width, im.height))


# ---------------------------------------------------------------- graphs

def graph(caption, rows, top, ticks, line=None, note="", others=()):
    """A bar graph in plain HTML. rows are (name, value, text at the end). Names in others get a grey bar."""
    out = [f'<figure class="graph"><figcaption>{esc(caption)}</figcaption>']
    marks = "".join(f'<span class="grid" style="left:{100 * t / top:.2f}%"></span>' for t in ticks)
    target = "" if line is None else f'<span class="mark" style="left:{100 * line / top:.2f}%"></span>'
    for name, value, text in rows:
        out.append(f'<div class="row"><span class="name">{esc(name)}</span><span class="track">{marks}'
                   f'<span class="{"bar other" if name in others else "bar"}" style="width:{100 * value / top:.2f}%"></span>{target}</span><span class="val">{esc(text)}</span></div>')
    return "".join(out) + scale(ticks, top) + (f'<p class="note">{esc(note)}</p>' if note else "") + "</figure>"


def dots(caption, rows, top, ticks, note):
    """One point per run. rows are (name, values)."""
    out = [f'<figure class="graph"><figcaption>{esc(caption)}</figcaption>']
    marks = "".join(f'<span class="grid" style="left:{100 * t / top:.2f}%"></span>' for t in ticks)
    for name, values in rows:
        said = join([f"{v:.1f}%" for v in values])
        points = "".join(f'<span class="point" style="left:{100 * v / top:.2f}%;top:{h}%"></span>' for v, h in zip(values, (26, 50, 74)))
        out.append(f'<div class="row"><span class="name">{esc(name)}</span>'
                   f'<span class="track" role="img" aria-label="{said}">{marks}{points}</span><span class="val"></span></div>')
    return "".join(out) + scale(ticks, top) + f'<p class="note">{esc(note)}</p></figure>'


def lines(title, below, alt, runs, names, top, ticks, end, marks):
    """One line per run. runs are (key, points), names are (key, name at the end of its lines)."""
    keys = [k for k, _ in names]
    out = [f'<div class="lines" role="img" aria-label="{esc(alt)}"><p class="title">{esc(title)}</p><div class="area">']
    out += [f'<span class="level" style="bottom:{100 * t / top:.2f}%"><i>{t}</i></span>' for t in ticks]
    out += [f'<span class="time" style="left:{100 * t / end:.2f}%">{t}</span>' for t in marks]
    out.append('<svg viewBox="0 0 1000 1000" preserveAspectRatio="none">')
    for key, points in sorted(runs, key=lambda r: keys.index(r[0])):
        path = " ".join(f"{1000 * x / end:.0f},{1000 - 1000 * y / top:.0f}" for x, y in points)
        out.append(f'<polyline class="l{keys.index(key)}" points="{path}"/>')
    out.append("</svg>")
    for key, name in names:
        last = [points[-1][1] for k, points in runs if k == key]
        out.append(f'<span class="end" style="bottom:{100 * (min(last) + max(last)) / 2 / top:.2f}%">{esc(name)}</span>')
    return "".join(out) + f'</div><p class="below">{esc(below)}</p></div>'


def growth(runs, peaks, alt):
    """The graph of ripples(), once its peaks agree with the table in the run's README."""
    drawn = sorted((v, max(y for _, y in points)) for v, points in runs)
    said = sorted((v, y) for v, values in peaks for y in values)
    need(len(drawn) == len(said) and all(v == u and abs(y - z) < 0.06 for (v, y), (u, z) in zip(drawn, said)) or None,
         "the same peaks in the pinch results and their README")
    return lines("How the longest ripple grew, in % of the column’s radius", "Time in billionths of a second. Each line is one run.",
                 alt, runs, list(zip([v for v, _ in peaks], FLOWS)), 7, range(0, 7, 2), max(points[-1][0] for _, points in runs), range(0, 31, 10))


def scale(ticks, top):
    spans = "".join(f'<span style="left:{100 * t / top:.2f}%">{t}</span>' for t in ticks)
    return f'<div class="row scale" aria-hidden="true"><span class="name"></span><span class="track">{spans}</span><span class="val"></span></div>'


# ---------------------------------------------------------------- page

FAVICON = ("<link rel=\"icon\" href=\"data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 16 16%27%3E"
           "%3Ccircle cx=%278%27 cy=%278%27 r=%275.5%27 fill=%27none%27 stroke=%27%230a58b0%27 stroke-width=%273%27/%3E%3C/svg%3E\">\n")
ABOUT = "We’re designing a fusion power plant and a small fusor."


def head(title):
    css = open(os.path.join(HERE, "style.css")).read()
    return ('<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f'<title>{esc(title)}</title>\n<meta name="description" content="{ABOUT}">\n'
            f'<meta property="og:title" content="Fusion lab">\n<meta property="og:description" content="{ABOUT}">\n'
            + FAVICON + f'<style>\n{css}</style>\n</head>\n')


def header(home=""):
    links = [("progress", "Progress"), ("plant", "Power plant"), ("fusor", "Fusor"), ("experiments", "Experiments")]
    return (f'<header><nav class="wrap"><a href="{home}#top">Fusion lab</a>'
            + "".join(f'<a href="{home}#{i}">{t}</a>' for i, t in links)
            + f'<a href="{GITHUB}">GitHub</a></nav></header>\n')


def picture(im, caption="", kind="pic"):
    cap = f"<figcaption>{esc(caption)}</figcaption>" if caption else ""
    return (f'<figure class="{kind}"><img src="{im["src"]}" width="{im["w"]}" height="{im["h"]}" '
            f'alt="{esc(im["alt"])}" loading="lazy">{cap}</figure>')


def about(v, step):
    return f"{round(v / step) * step:,.0f}"


def join(names):
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def page(ctx):
    p, best, d = ctx["plant"], ctx["scan"], ctx["experiments"]
    q = dict(zip(p["cases"], p["q"]))
    said = p["paper"]
    out = []
    w = out.append

    hero = ctx["hero"]
    w(head("Fusion lab") + '<body id="top">\n' + header())
    w(f'<main>\n<div class="wrap top"><h1>Fusion lab</h1><p>{ABOUT}</p></div>\n'
      f'<img class="front" src="{hero["src"]}" width="{hero["w"]}" height="{hero["h"]}" fetchpriority="high" alt="{esc(hero["alt"])}">\n')

    w('<section class="wrap" id="progress"><h2>Progress</h2>')
    for i, x in enumerate(ctx["progress"]):
        day = f'<time datetime="{x["day"].isoformat()}">{x["day"].strftime("%B")} {x["day"].day}</time>'
        words = "".join(f"<p>{linked(t)}</p>" for t in x["words"])
        w(f'{"<div class=strip>" if i == 1 else ""}<figure class="{"day" if i else "day pair"}" style="--shape:{x["shape"]:.3f}">'
          f'{x["html"]}<figcaption>{day}{words}</figcaption></figure>')
    w(("</div>" if len(ctx["progress"]) > 1 else "") + '</section>\n')

    over = {name: about(e, 10) for name, e in ctx["bench"].items()}
    need(best["heaters"] < best["heaters_pass"] <= p["heaters"] or None, "a closest design that passes with ARC 2026's heaters")  # the page says so
    w('<section class="wrap" id="plant"><h2>Power plant</h2>\n<div class="pair"><div class="text">'
      f'<p>We’re working towards a power plant design that makes at least {PASS} times the electricity it uses. '
      f'The best one we’ve checked is a tokamak that gets to {best["q"]:.1f}. It’s {best["radius"]:g} m from the centre of the machine to the middle of the plasma. '
      f'If the plasma, heaters and magnet cooling all do worse than we assumed, the best we can get it back to is {best["worse"]:.1f}.</p></div>\n')
    w(graph("Electricity made for each unit used",
            [("ARC 2015", q["ARC 2015"], f'{q["ARC 2015"]:.1f}'), ("ARC 2026", q["ARC 2026"], f'{q["ARC 2026"]:.1f}'),
             ("Our closest design", best["q"], f'{best["q"]:.1f}')],
            4, range(5), line=PASS, note=f"The black line is our target of {PASS}.", others=("ARC 2015", "ARC 2026")))
    w('</div>\n')

    loads = sorted(((LOADS[name], v) for name, v in p["loads"] if v > 0), key=lambda x: -x[1])
    w('<div class="pair"><div class="text">'
      '<p>We ran our model on two published versions of ARC, a power plant design from MIT and Commonwealth Fusion Systems. '
      'We get less electricity out of both than the papers do. The 2015 paper leaves out things like pumps and cooling water, and the 2026 one doesn’t list what its electricity goes to.</p>'
      f'<p>Over half of what ARC 2015 uses goes into heating the plasma. Our own design would reach {PASS} with heaters as good as the ones in ARC 2026.</p>'
      f'<p>We also ran it on SPARC and ITER, two tokamaks that are being built now. It gave about {over["SPARC"]}% too much fusion power for SPARC and about {over["ITER"]}% too much for ITER.</p></div>\n')
    w(graph("Our estimate of what ARC 2015 uses its own electricity for, in MW", [(n, v, f"{v:.0f}") for n, v in loads], 100, range(0, 101, 25)))
    w('</div>\n')

    w('<div class="pair" id="pinch"><div class="text">'
      '<p>We’re simulating a pinch too. It’s a column of plasma that gets squeezed by its own current, and it tends to ripple. '
      'In our first runs, at a much lower current than a power plant would need, the ripples stay a lot smaller when the plasma flows along the column and the edge moves faster than the middle.</p>'
      f'<p>The other reactor ideas we tried are on <a href="{GITHUB}/tree/main/research/novel">GitHub</a>.</p></div>\n')
    still, slow, fast = [v for v, _ in ctx["pinch"]]
    need(still == 0 and slow < fast or None, "runs at no flow, a slower and a faster one")
    w(dots("How big the longest ripple gets, in % of the column’s radius",
           list(zip(FLOWS, [runs for _, runs in ctx["pinch"]])), 8, range(0, 9, 2),
           "Each dot is one run."))
    w('</div></section>\n')

    cost = ctx["fusor_cost"]
    w('<section class="wrap" id="fusor"><h2>Fusor</h2>\n<div class="text">'
      f'<p>The fusor is a steel vacuum chamber with a small wire grid in the middle. The grid is at −{ctx["fusor_volts"]:,.0f} volts and pulls in deuterium ions, and a few of them fuse.</p>'
      f'<p>The firmware and parts list are done. We still have to finish the circuit boards and redraw two parts that get in the way of the bolts. We expect the parts to cost at least C${about(cost, 1000)} delivered.</p>'
      f'<p>{ctx["fusor_volts"]:,.0f} volts can kill you, even after it’s switched off. The fusor gives off X‑rays and neutrons, uses flammable gas and may need a licence, so read the <a href="{GITHUB}/blob/main/fusor/safety.md">safety plan</a> before buying parts.</p></div>\n')
    film = ctx["film"]
    w(f'<figure class="pic film"><video controls muted playsinline preload="none" width="1920" height="1080" poster="{film["poster"]}" src="{film["src"]}"></video>'
      f'<figcaption>{esc(film["cap"])}</figcaption></figure>\n')
    first, *rest = ctx["fusor_pictures"]
    w(picture(first, first["cap"], "pic wide") + '\n')
    w('<div class="two">' + "".join(picture(x, x["cap"]) for x in rest + ctx["boards"]) + '</div></section>\n')

    w('<section class="wrap" id="experiments"><h2>Experiments</h2>\n'
      f'<div class="text"><p>We also have {NUMBERS[len(d["picks"])].lower()} smaller experiments that fit on a workbench. We picked them from <a href="{GITHUB}/blob/main/demos/README.md">a list of {d["compared"]}</a>, '
      'and the designs and parts lists are done. We’re working on the circuit boards.</p>'
      '<p>The high voltage and the gases can kill, and the magnets can crush fingers and upset pacemakers, so read each safety plan first. The prices are before shipping and tax.</p></div>\n<div class="tests">')
    for x in d["picks"]:
        name, text, _, price = EXPERIMENTS[x["slug"]]
        w(f'<div class="test">{picture(x["im"]) if x["im"] else "<div></div>"}<div><h3><a href="{GITHUB}/tree/main/demos/{x["slug"]}">{esc(name)}</a></h3>'
          f'<p>{esc(text)} {esc(price.format(about(x["cost"], 100)))}</p><p><a class="go" href="{GITHUB}/blob/main/demos/{x["slug"]}/safety.md">Safety plan</a></p></div></div>')
    w('</div></section>\n</main>\n')
    w(f'<footer><div class="wrap"><a href="{GITHUB}">GitHub</a>'
      + f'<a href="{GITHUB}/blob/main/LICENSE">MIT licence</a><a href="https://hivelab.ca">Designed with the Hive</a></div></footer>\n</body>\n</html>\n')
    return "".join(out)


def page_404():
    return (head("Page not found") + '<body class="missing">\n' + header("/") +
            '<main class="wrap"><h1>Page not found</h1><p><a class="go" href="/">Front page</a></p></main>\n</body>\n</html>\n')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--ref", default="origin/main")
    ap.add_argument("--out", default=os.path.join(HERE, "out"))
    a = ap.parse_args()
    root = subprocess.run(["git", "-C", HERE, "rev-parse", "--show-toplevel"], check=True, capture_output=True, text=True).stdout.strip()
    repo = Repo(root, a.ref)
    out = os.path.abspath(a.out)
    if os.path.exists(out):
        shutil.rmtree(out)
    os.makedirs(os.path.join(out, "img"))

    def image(path, alt, max_w, crop=0.0, **more):
        need(repo.has(path) or None, path)
        src, wide, high = save_image(repo, path, out, max_w, crop)
        return dict(src=src, w=wide, h=high, alt=alt, **more)

    ctx = dict(plant=plant(repo), bench=benchmark(repo), scan=scan(repo), pinch=pinch(repo),
               fusor_volts=fusor_volts(repo), fusor_cost=fusor_cost(repo), experiments=experiments(repo), progress=progress(repo))
    path, alt, crop = HERO
    ctx["hero"] = image(path, alt, 2400, crop)
    ctx["fusor_pictures"] = [image(f, alt, 1920, cap=cap) for f, cap, alt in FUSOR_PICTURES]
    ctx["boards"] = [image(f, alt, 1300, cap=cap) for f, cap, alt in BOARDS]
    for x in ctx["experiments"]["picks"]:
        x["im"] = image(x["img"], EXPERIMENTS[x["slug"]][2], 1500) if x["img"] else None

    for x in ctx["progress"]:
        if x["path"].endswith(".json"):
            x.update(html=growth(ripples(repo, x["path"]), ctx["pinch"], x["alt"]), shape=1.5)
        else:
            im = image(x["path"], x["alt"], 1500)
            x.update(html=f'<img src="{im["src"]}" width="{im["w"]}" height="{im["h"]}" alt="{esc(im["alt"])}" loading="lazy">', shape=im["w"] / im["h"])

    video, poster, cap = FILM
    data = repo.read(video)
    if len(data) > MAX_VIDEO:
        sys.exit(f"build.py: {video} is over 24 MB")
    film = stamped(*os.path.splitext(os.path.basename(video)), data)
    with open(os.path.join(out, film), "wb") as f:
        f.write(data)
    ctx["film"] = dict(src=film, poster=image(poster, "", 1920)["src"], cap=cap)

    used = {HERO[0], poster} | {x[0] for x in FUSOR_PICTURES + BOARDS} | {x["path"] for x in ctx["progress"]}
    for f in repo.files:
        if (f.startswith(("media/", "reactor/")) and re.search(r"\.(jpe?g|png|webp|mp4|webm)$", f, re.I)
                and f not in used and f != video and not f.endswith(("_top.jpg", "_top.png"))):
            print(f"left off the page: {f} (not in the lists at the top of build.py)")

    index, nf = page(ctx), page_404()
    for name, text in (("index.html", index), ("404.html", nf)):
        visible = re.sub(r"<style>.*?</style>", "", text, flags=re.S)
        hit = PRIVATE.search(visible)
        if hit:
            sys.exit(f"build.py: {name} would carry {hit.group(0)!r}; refusing to write")
        with open(os.path.join(out, name), "w") as f:
            f.write(text)
    with open(os.path.join(out, "_headers"), "w") as f:
        f.write("/img/*\n  Cache-Control: public, max-age=604800\n")
    print(f"built {out} from {a.ref}")


if __name__ == "__main__":
    main()
