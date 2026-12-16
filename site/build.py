#!/usr/bin/env python3
"""Build the lab's public results site from a git ref of this repo.

    python3 site/build.py [--ref origin/main] [--out site/out]

Everything on the page is read from the ref with git, so only committed,
public content can appear. Numbers are parsed from the result files; when a
file changes shape the build stops instead of showing a stale number.
Needs Python 3.9+ and Pillow.
"""
import argparse, csv, datetime, html, io, json, os, re, shutil, subprocess, sys
from collections import Counter

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
GITHUB = "https://github.com/Hive-RSI-Lab/fusion"
MAX_IMG = 400 * 1024          # site check: no image over 400 KB
MAX_VIDEO = 24 * 1024 * 1024  # Cloudflare Pages: 25 MiB per file
TIMELINE_ROWS = 12

# Hero: the first of these that exists on the ref.
# (path, caption, alt, fraction cropped off the bottom to drop a burned-in caption)
HERO = [
    ("media/reactor/tokamak_cutaway.jpg", "ARC-class tokamak · section at the benchmark point",
     "Section render of a tokamak: copper field coils around a teal blanket and the violet plasma", 0.08),
    ("media/fusor/fusor_cutaway.jpg", "F1 fusor · section view",
     "Section render of the fusor chamber showing the spherical cathode grid at its centre", 0.0),
]
DECK = "media/deck/fusion-lab.pdf"

# Renders in page order: (path, caption, alt, wide). Any other image that
# lands under media/ or reactor/ is added after these with a caption made
# from its file name.
RENDERS = [
    ("media/fusor/fusor_machine.jpg", "F1 fusor on its stand", "Render of the F1 fusor: steel six-way cross chamber on a frame, oil tank below", True),
    ("media/fusor/fusor_cage.jpg", "Interlocked cage, HV tank inside", "Render of the F1 fusor inside its interlocked mesh cage", True),
    ("media/fusor/fusor_chamber.jpg", "Chamber, pumps and gauges", "Close render of the fusor chamber with its ports, gauge and HV feedthrough", False),
    ("media/fusor/fusor_cutaway.jpg", "Section through the chamber", "Section render of the fusor chamber showing the spherical cathode grid at its centre", False),
    ("media/boards/hv-metering_3d.jpg", "60 kV metering divider", "3D view of the HV metering board, a long divider of series resistors", False),
    ("media/boards/hv-ballast_3d.jpg", "HV ballast boards", "3D view of the two HV ballast resistor boards", False),
    ("media/boards/cw-bleeder_3d.jpg", "Bleeder board", "3D view of the bleeder resistor board, a grid of resistors", False),
]
SKIP_IMAGES = re.compile(r"(_top\.(jpg|png)$)|(^fusor/cad/)|(^demos/[^/]+/cad/)")

# Timeline: commit subjects rewritten for the page, keyed by short hash.
# None hides a commit. New commits fall back to their own subject.
TIMELINE = {
    "cd39f30": ("Lab deck, revised", "Every slide now cites a public file; new slide on concepts beyond the tokamak."),
    "169ca85": ("Fusor safety logic", "Over-voltage trip now accounts for load; HV monitor factor set to 1020."),
    "8bde036": ("Lab deck", "Short slide deck on where the lab stands."),
    "b9dc945": ("Reactor render", "Concept cutaway of the ARC-class benchmark tokamak."),
    "73234d6": ("Fusor HV rules", "Trip bounds and oil-tank rules folded into the safety case and build guide."),
    "16ae46e": None,
    "25601fc": ("Invention kit", "Shared physics and a whole-plant ledger, so every new concept is scored the same way."),
    "26e54a9": ("Garage demos", "15 home experiments scored; full HTS coil package."),
    "e451560": ("Renders", "Fusor and board renders, with the scripts that rebuild them."),
    "dfef8f5": ("Plant ledger", "Every plant load counted: ARC 2015 goes from the paper's 3.0 to 1.97 electric out per electric in."),
    "202ed1c": ("Fusor controller", "Firmware, plant simulator and host logger, with tests."),
    "0aedf96": ("Fusor oil tank", "Tank resized; 28 mA hardware trip."),
    "003f3c7": ("HV probe calibration", "Probe calibrated up to 36 kV."),
    "8f5940d": ("Fusor build guide", "Priced BOM with a cost-down route; build and commissioning steps."),
    "800db47": ("Benchmark fit", "ARC V3A and ITER within bounds; the SPARC gap documented."),
    "2c942b2": ("New concepts, round 1", "Twelve angles on fusion, each critiqued, then ranked."),
    "99566e3": ("Garage fusor design", "Safety case, parametric CAD, costed BOM."),
    "3805f4e": ("Research watch", "Papers wanted and a shared-problems map."),
    "eb12fae": ("Concept survey", "Cited survey of confinement concepts."),
    "9204767": ("Lab manual", "How the lab runs: rounds, gates, independent review."),
    "ac040e0": ("Toolchain", "Pinned simulation codes; first benchmark against published designs."),
    "15b3409": None,
    "4350bfc": ("Lab opens", "Plan, feasibility numbers, fusor interfaces."),
}
AREAS = [("reactor", "reactor"), ("fusor", "fusor"), ("demos", "demos"),
         ("research", "research"), ("problems", "research"), ("feasibility", "research"),
         ("media/reactor", "reactor"), ("media/fusor", "fusor"), ("media/boards", "fusor")]

# Demo folders -> names and alt text on the page.
DEMO_NAMES = {"hts-coil": "HTS coil", "glow-paschen": "Paschen glow", "mirror-probe": "Mirror probe"}
DEMO_ALT = {"hts-coil": "CAD of the HTS coil rig: cryostat with the coil inside, power and control boxes beside it"}

# Machine names in the result JSON -> names in benchmark.md.
MACHINES = {"SPARC_PRD": "SPARC V2", "ARC_V3A": "ARC V3A", "ITER_Q10": "ITER 500 MW", "ARC": "ARC V0"}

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
            if "opened" in row[0]:
                opened = v
            elif "incl" in row[0]:
                incl = v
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
    paper = re.search(r"paper's Q_eng of ([\d.]+)", md)
    return dict(cases=cases, q=q, loads=loads, gross=gross, recirc=recirc, net=net,
                paper_q=need(paper, "paper's Q_eng").group(1))


def benchmark(repo):
    md = repo.text("reactor/benchmark.md")
    t2 = need(md_table(md, "Machine (source)"), "benchmark section 2")
    pinned = []
    for r in t2[1:]:
        ours, pub = [num(x) for x in r[2].split("/")]
        pinned.append((re.sub(r"\s*\[.*?\]|\s*\(.*?\)", "", r[0]).strip(), ours, pub))
    t6 = need(md_table(md, "Machine | P_fus pinned / pub"), "benchmark section 6")
    fit = [(r[0], num(r[4]), "not met" not in r[5]) for r in t6[1:]]
    t4 = need(md_table(md, "Machine | pub P_fus"), "benchmark section 4")
    pub = {r[0]: num(r[1]) for r in t4[1:]}
    scan = json.loads(repo.text("reactor/results/peaking_scan.json"))
    peaking = []
    for key, pts in scan.items():
        name = MACHINES.get(key, key)
        p = need(pub.get(name), f"published P_fus for {name}")
        xs = sorted(pts, key=float)
        peaking.append((name, [(float(x), 100 * (pts[x]["P_fusion"] / p - 1)) for x in xs]))
    return dict(pinned=pinned, fit=fit, peaking=peaking)


def concepts(repo):
    rounds = sorted({m.group(1) for f in repo.files if (m := re.match(r"research/novel/(r\d+)/SUMMARY\.md$", f))},
                    key=lambda r: int(r[1:]))
    r = need(rounds, "research/novel rounds")[-1]
    lenses = [f for f in repo.files if re.match(rf"research/novel/{r}/[^/]+\.md$", f)
              and not f.endswith((".critique.md", "SUMMARY.md"))]
    md = repo.text(f"research/novel/{r}/SUMMARY.md")
    bottom = re.search(r"\*\*Bottom line\.\*\*\s*(.+)", md)
    t = md_table(md, "# | Name")
    return dict(round=r, lenses=len(lenses), survivors=len(t) - 1 if t else 0,
                bottom=need(bottom, "SUMMARY bottom line").group(1))


def demos(repo):
    md = repo.text("demos/README.md")
    table = need(md_table(md, "# | Demo"), "demos candidate table")
    info = {}
    for r in table[1:]:
        m = re.match(r"\*\*(.+?)\*\*:\s*(.+)", r[1])
        if m:
            first = re.split(r"(?<=[a-z0-9)])\. ", m.group(2))[0].rstrip(".")
            info[m.group(1)] = (first, r[2])
    picks = re.findall(r"^### Pick \d+: ([\w-]+)", md, re.M)
    built, nxt = [], []
    for name in picks:
        if repo.has(f"demos/{name}/BOM.csv"):
            opened, incl = bom_total(repo, f"demos/{name}/BOM.csv")
            img = next((f for f in (f"media/demos/{name}.jpg", f"demos/{name}/cad/out/renders/iso.png") if repo.has(f)), None)
            built.append(dict(name=name, line=info.get(name, ("", ""))[0], opened=opened, incl=incl, img=img))
        else:
            nxt.append(dict(name=name, line=info.get(name, ("", ""))[0]))
    return dict(built=built, next=nxt, candidates=len(table) - 1)


def timeline(repo):
    raw = repo.git("log", repo.ref, "--no-merges", "--format=%x1e%H%x1f%cI%x1f%s", "--name-only").decode()
    out = []
    for block in raw.split("\x1e")[1:]:
        head, _, files = block.partition("\n")
        sha, when, subject = head.split("\x1f")
        key = sha[:7]
        if key in TIMELINE and TIMELINE[key] is None:
            continue
        paths = [f for f in files.split("\n") if f]
        if paths and all(f.startswith("site/") for f in paths):
            continue  # changes to this page are not lab progress
        if key in TIMELINE:
            title, line = TIMELINE[key]
        else:
            title, _, line = subject.partition(": ")
            if not line:
                title, line = subject, ""
            line = re.split(r";\s", line)[0]
            title, line = title[:1].upper() + title[1:], line[:1].upper() + line[1:]
            if line and not line.endswith("."):
                line += "."
        tops = Counter()
        for f in files.split("\n"):
            top = "/".join(f.split("/")[:2]) if f.startswith("media/") else f.split("/")[0]
            area = dict(AREAS).get(top)
            if area:
                tops[area] += 1
        area = tops.most_common(1)[0][0] if tops else "lab"
        if not tops and any(f.startswith("media/") for f in files.split("\n")):
            area = "media"
        out.append(dict(when=datetime.datetime.fromisoformat(when), title=title, line=line, area=area))
    return out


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
    name = re.sub(r"[^a-z0-9_-]", "-", os.path.splitext(path)[0].lower()).strip("-") + ".webp"
    dest = os.path.join(out, "img", name)
    for q in (82, 74, 66, 58, 50):
        buf = io.BytesIO()
        im.save(buf, "WEBP", quality=q, method=6)
        if buf.tell() <= MAX_IMG:
            break
    else:
        sys.exit(f"build.py: {path} stays over 400 KB")
    with open(dest, "wb") as f:
        f.write(buf.getvalue())
    return f"img/{name}", im.width, im.height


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


def is_light(repo, path):
    im = Image.open(io.BytesIO(repo.read(path))).convert("L").resize((32, 32))
    px = list(im.tobytes())
    return sum(px) / len(px) > 170


def demo_name(slug):
    return DEMO_NAMES.get(slug, slug.replace("-", " ").capitalize())


def caption_from_name(path):
    base = os.path.splitext(os.path.basename(path))[0]
    return re.sub(r"[_-]+", " ", base).strip().capitalize()


# ---------------------------------------------------------------- charts

def svg(w, h, label, body):
    return (f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}">' + "".join(body) + "</svg>")


def f1(v):
    return f"{v:.2f}" if abs(v) < 10 else f"{v:.1f}"


def chart_qeng(p):
    W, H, L, B, T = 440, 248, 40, 204, 14
    top = max(4, int(max(p["q"])) + 1)
    y = lambda v: B - (B - T) * v / top
    n = len(p["q"])
    slot = (W - L) / n
    bw = min(50, slot * 0.62)
    body = [f'<line class="ax" x1="{L}" y1="{B}" x2="{W}" y2="{B}"/>']
    for k in range(top + 1):
        body.append(f'<text class="tk" x="{L-10}" y="{y(k)+4:.1f}" text-anchor="end">{k}</text>')
    for g, name in ((1, "&gt;1"), (3, "≥3")):
        body.append(f'<line class="gate" x1="{L}" y1="{y(g):.1f}" x2="{W}" y2="{y(g):.1f}"/>')
    for i, (case, v) in enumerate(zip(p["cases"], p["q"])):
        cx = L + slot * (i + .5)
        hot = " hot" if i == 0 else ""
        word, _, rest = case.partition(" ")
        if word == "Astra":
            word = "Concept"
        if case == "ARC 2026":
            rest += "*"
        body.append(f'<g><title>{esc(case)}: Q_eng {v:.2f}</title>'
                    f'<rect class="br{hot}" x="{cx-bw/2:.1f}" y="{y(max(v,0)):.1f}" width="{bw:.1f}" height="{max(B-y(max(v,0)),1):.1f}" rx="2"/></g>'
                    f'<text class="vl" x="{cx:.1f}" y="{y(max(v,0))-8:.1f}" text-anchor="middle">{v:.2f}</text>'
                    f'<text class="lb" x="{cx:.1f}" y="{B+20}" text-anchor="middle">{esc(word)}</text>'
                    f'<text class="tk" x="{cx:.1f}" y="{B+36}" text-anchor="middle">{esc(rest)}</text>')
    label = "Q_eng by plant case: " + ", ".join(f"{c} {v:.2f}" for c, v in zip(p["cases"], p["q"])) + ". Gate lines at 1 and 3."
    return svg(W, H, label, body)


def chart_loads(p):
    loads = sorted(p["loads"], key=lambda x: -x[1])
    loads = [l for l in loads if l[1] > 0]
    W, X1 = 440, 440
    mx = loads[0][1]
    split = W * p["recirc"] / p["gross"]
    body = [f'<g><title>Recirculated {p["recirc"]:.1f} MWe</title><rect class="br" x="0" y="0" width="{split-2:.1f}" height="14" rx="2"/></g>',
            f'<g><title>Net {p["net"]:.1f} MWe</title><rect class="br hot" x="{split:.1f}" y="0" width="{W-split:.1f}" height="14" rx="2"/></g>',
            f'<text class="tk" x="0" y="32">recirculated {p["recirc"]:.1f}</text>',
            f'<text class="tk hot" x="{W}" y="32" text-anchor="end">net {p["net"]:.1f} MWe</text>',
            f'<line class="gl" x1="0" y1="48" x2="{W}" y2="48"/>']
    for i, (name, v) in enumerate(loads):
        y0 = 76 + 40 * i
        nice = name[:1].upper() + name[1:]
        body.append(f'<text class="lb" x="0" y="{y0}">{esc(nice)}</text>'
                    f'<g><title>{esc(nice)}: {v:.1f} MWe</title><rect class="br" x="0" y="{y0+8}" width="{max(X1*v/mx,1.5):.1f}" height="10" rx="2"/></g>'
                    f'<text class="vl" x="{W}" y="{y0}" text-anchor="end">{v:.1f}</text>')
    H = 76 + 40 * len(loads) - 14
    label = f"ARC 2015 recirculating loads in MWe: " + ", ".join(f"{n} {v:.1f}" for n, v in loads)
    return svg(W, H, label, body)


def chart_fit(b):
    W, L, R = 440, 112, 336
    lo, hi = -20, max(50, max(e for _, e, _ in b["fit"]) + 5)
    x = lambda v: L + (R - L) * (v - lo) / (hi - lo)
    rows = b["fit"]
    H = 40 + 40 * len(rows) + 26
    body = [f'<rect x="{x(-15):.1f}" y="28" width="{x(15)-x(-15):.1f}" height="{40*len(rows)+4}" fill="#ffffff08"/>',
            f'<text class="tk" x="{x(0):.1f}" y="18" text-anchor="middle">±15% band</text>']
    for v in (-15, 0, 15, 30, 45):
        if lo <= v <= hi:
            body.append(f'<line class="{"ax" if v == 0 else "gl"}" x1="{x(v):.1f}" y1="28" x2="{x(v):.1f}" y2="{32+40*len(rows)}"/>'
                        f'<text class="tk" x="{x(v):.1f}" y="{H-6}" text-anchor="middle">{v:+d}%</text>'.replace("+0%", "0"))
    for i, (name, err, ok) in enumerate(rows):
        y0 = 40 + 40 * i
        a, z = sorted((x(0), x(err)))
        body.append(f'<text class="lb" x="0" y="{y0+12}">{esc(name)}</text>'
                    f'<g><title>{esc(name)}: P_fus {err:+.1f}% vs published, {"met" if ok else "not met"}</title>'
                    f'<rect class="br{" ok" if ok else ""}" x="{a:.1f}" y="{y0}" width="{max(z-a,1.5):.1f}" height="16" rx="2"/></g>'
                    f'<text class="vl" x="{z+8:.1f}" y="{y0+12}">{err:+.0f}%</text>'
                    f'<text class="tk" x="{W}" y="{y0+12}" text-anchor="end">{"met" if ok else "not met"}</text>')
    label = "Fusion power at the operating point against the published value, after the per-case fit: " + \
        ", ".join(f"{n} {e:+.1f}% ({'met' if ok else 'not met'})" for n, e, ok in rows)
    return svg(W, H, label, body)


def chart_peaking(b):
    W, H, L, R, T, B = 440, 262, 44, 336, 14, 222
    xs = sorted({x for _, pts in b["peaking"] for x, _ in pts})
    ys = [v for _, pts in b["peaking"] for _, v in pts]
    lo, hi = min(-50, 10 * (min(ys) // 10)), max(50, 10 * (max(ys) // 10 + 1))
    step = 25 if hi - lo > 100 else 10
    lo, hi = step * (lo // step), -step * (-hi // step)
    X = lambda v: L + (R - L) * (v - xs[0]) / (xs[-1] - xs[0])
    Y = lambda v: B - (B - T) * (v - lo) / (hi - lo)
    body = []
    v = int(lo)
    while v <= hi:
        if v >= lo:
            body.append(f'<line class="{"ax" if v == 0 else "gl"}" x1="{L}" y1="{Y(v):.1f}" x2="{R}" y2="{Y(v):.1f}"/>'
                        f'<text class="tk" x="{L-8}" y="{Y(v)+4:.1f}" text-anchor="end">{v:+d}%</text>'.replace("+0%", "0"))
        v += step
    for x in xs:
        body.append(f'<text class="tk" x="{X(x):.1f}" y="{B+20}" text-anchor="middle">{x:g}</text>')
    body.append(f'<text class="tk" x="{(L+R)/2:.0f}" y="{B+38}" text-anchor="middle">temperature peaking factor</text>')
    body.append(f'<text class="tk" x="{R}" y="{Y(0)-6:.1f}" text-anchor="end">published</text>')
    ends = []
    for i, (name, pts) in enumerate(b["peaking"]):
        hot = " dash" if name == "ARC V0" else ""
        d = " ".join(f"{X(x):.1f},{Y(v):.1f}" for x, v in pts)
        body.append(f'<polyline class="ln{hot}" points="{d}"/>')
        for x, v in pts:
            body.append(f'<g><title>{esc(name)}, peaking {x:g}: {v:+.0f}% vs published</title>'
                        f'<circle class="pt" cx="{X(x):.1f}" cy="{Y(v):.1f}" r="4"/></g>')
        ends.append([Y(pts[-1][1]), name, hot])
    ends.sort()
    for k in range(1, len(ends)):
        ends[k][0] = max(ends[k][0], ends[k-1][0] + 19)
    for y, name, hot in ends:
        body.append(f'<text class="lb" x="{R+10}" y="{y+4:.1f}">{esc(name)}</text>')
    label = "Fusion power from our model against the published value, by temperature peaking: " + \
        "; ".join(f"{n} {pts[0][1]:+.0f}% to {pts[-1][1]:+.0f}%" for n, pts in b["peaking"])
    return svg(W, H, label, body)


# ---------------------------------------------------------------- page

FAVICON = ("<link rel=\"icon\" href=\"data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 16 16%27%3E"
           "%3Ccircle cx=%278%27 cy=%278%27 r=%275%27 fill=%27%23ff6a2b%27/%3E%3C/svg%3E\">\n")


def header(home=""):
    return ('<header class="bar"><div class="wrap">'
            f'<a class="brand" href="{home}#top"><span class="dot"></span>Fusion lab</a>'
            f'<nav><a class="sec" href="{home}#progress">Progress</a><a class="sec" href="{home}#renders">Renders</a>'
            f'<a class="sec" href="{home}#graphs">Graphs</a><a class="sec" href="{home}#demos">Demos</a>'
            f'<a href="{GITHUB}">GitHub ↗</a></nav></div></header>\n')


def page(ctx):
    p, b, c, d = ctx["plant"], ctx["bench"], ctx["concepts"], ctx["demos"]
    css = open(os.path.join(HERE, "style.css")).read()
    met = sum(1 for _, _, ok in b["fit"] if ok)
    hero_src, hw, hh = ctx["hero"]
    stats = [
        (f'{p["q"][0]:.2f}<small>Q_eng</small>', f'ARC 2015 plant re-checked with every load counted; the paper says {p["paper_q"]}. Q_eng is electric out over electric in. Simulated.'),
        (f'{len(b["pinned"])}', f'Published machines benchmarked. {met} of the {len(b["fit"])} fitted land within ±15%.'),
        (f'{c["survivors"]}<small>concepts</small>', 'New reactor ideas that survived critique in round 1. None with a defensible Q_eng above 3.'),
        ('Fusor', 'Garage-scale deuterium fusor: CAD, safety case, firmware, costed BOM. Not yet built.'),
    ]
    out = []
    w = out.append
    w('<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
      '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
      '<title>Fusion lab</title>\n'
      '<meta name="description" content="An open lab working toward energy-positive fusion. Designs, simulations and reviews, all public.">\n'
      '<meta property="og:title" content="Fusion lab">\n'
      '<meta property="og:description" content="An open lab working toward energy-positive fusion. Designs, simulations and reviews, all public.">\n'
      '<meta name="theme-color" content="#07090c">\n'
      + FAVICON +
            f'<style>\n{css}</style>\n</head>\n<body>\n')
    w(header())
    w(f'<section class="hero" id="top"><img src="{hero_src}" width="{hw}" height="{hh}" fetchpriority="high" alt="{esc(ctx["hero_alt"])}">'
      f'<div class="caption"><span class="full">{esc(ctx["hero_caption"])}<br></span>concept render, not a photo</div>'
      '<div class="wrap"><h1>Fusion lab</h1>'
      '<p>An open lab working toward energy-positive fusion. Every design, simulation and review is public.</p>'
      f'<div class="ctas"><a class="cta" href="{GITHUB}">github.com/Hive-RSI-Lab/fusion <span aria-hidden="true">→</span></a>'
      + (f'<a class="cta ghost" href="{GITHUB}/blob/main/{DECK}">Slides · PDF</a>' if ctx["deck"] else "")
      + '</div></div></section>\n')
    w('<section class="wrap" id="status"><h2 class="h2">Where it stands</h2><div class="stats">')
    for n, t in stats:
        w(f'<div class="stat"><div class="n">{n}</div><p>{esc(t)}</p></div>')
    w('</div></section>\n')

    if ctx["videos"]:
        w('<section class="wrap" id="film"><h2 class="h2">Film</h2><div class="films">')
        for src, poster, cap in ctx["videos"]:
            pa = f' poster="{poster}"' if poster else ""
            w(f'<figure class="film"><video controls muted playsinline preload="none"{pa} src="{src}"></video>'
              f'<figcaption>{esc(cap)}</figcaption></figure>')
        w('</div></section>\n')

    w('<section class="wrap" id="progress"><h2 class="h2">Progress</h2><ol class="tl">')
    last = None
    for e in ctx["timeline"][:TIMELINE_ROWS]:
        hot = " hot" if e["area"] == "reactor" else ""
        day = e["when"].astimezone(datetime.timezone.utc).date()
        tm = (f'<time datetime="{day.isoformat()}">{day.strftime("%d %b %Y")}</time>' if day != last
              else '<span class="same"></span>')
        last = day
        w(f'<li>{tm}<span class="node"></span>'
          f'<div class="txt"><h3>{esc(e["title"])}</h3>' + (f'<p>{esc(e["line"])}</p>' if e["line"] else "") +
          f'</div><span class="tag{hot}">{e["area"]}</span></li>')
    w(f'</ol><p class="more"><a href="{GITHUB}/commits/main">Full history ↗</a></p></section>\n')

    w('<section class="wrap" id="renders"><h2 class="h2">Renders</h2><div class="grid">')
    for r in ctx["renders"]:
        cls = "fig wide" if r["wide"] else "fig"
        w(f'<figure class="{cls}"><div class="ph"><img{" class=light" if r["light"] else ""} src="{r["src"]}" width="{r["w"]}" height="{r["h"]}" alt="{esc(r["alt"])}" loading="lazy"></div>'
          f'<figcaption>{esc(r["cap"])}</figcaption></figure>')
    w('</div></section>\n')

    w('<section class="wrap" id="graphs"><h2 class="h2">Graphs</h2><div class="charts">')
    cards = [
        ("Q_eng by plant case", "Electric out over electric in, every load counted. Dashed: the lab's pass lines. Concept: Astra, from the lab's round 1 ideas.",
         chart_qeng(p), "reactor/plant.md",
         "* ARC 2026: our site and cooling loads exceed the paper's, which says 5." if "ARC 2026" in p["cases"] else ""),
        ("Where ARC 2015's power goes", f'{p["gross"]:.1f} MWe gross: {p["recirc"]:.1f} runs the plant, {p["net"]:.1f} is sold.',
         chart_loads(p), "reactor/plant.md", ""),
        ("Benchmark: our model vs published designs", "Fusion power at each paper's operating point, with each paper's own plasma settings.",
         chart_fit(b), "reactor/benchmark.md", ""),
        ("Fusion power vs profile peaking", "With one shared set of settings: how far our simple model lands from each paper as the temperature profile sharpens.",
         chart_peaking(b), "reactor/results/peaking_scan.json", ""),
    ]
    for title, sub, s, src, note in cards:
        w(f'<div class="card"><h3>{esc(title)}</h3><p class="sub">{esc(sub)}</p>{s}'
          + (f'<p class="note">{esc(note)}</p>' if note else "") +
          f'<p class="foot"><a href="{GITHUB}/blob/main/{src}">{esc(src)}</a> · simulated</p></div>')
    for r in ctx["figures"]:
        w(f'<figure class="card"><img src="{r["src"]}" width="{r["w"]}" height="{r["h"]}" alt="{esc(r["alt"])}" loading="lazy">'
          f'<figcaption class="foot">{esc(r["cap"])} · simulated</figcaption></figure>')
    w('</div></section>\n')

    w('<section class="wrap" id="demos"><h2 class="h2">Garage demos</h2><div class="demos">')
    for m in d["built"]:
        img = ""
        if m["img_src"]:
            img = f'<div class="ph"><img src="{m["img_src"]}" width="{m["w"]}" height="{m["h"]}" alt="{esc(m["alt"])}" loading="lazy"></div>'
        cost = (f'≈ C${round(m["incl"], -2):,.0f} <small>incl. estimates</small>' if m["incl"]
                else f'C${m["opened"]:,.0f}' if m["opened"] is not None else 'cost pending')
        w(f'<article class="demo">{img}<div class="body"><div class="row"><h3><a href="{GITHUB}/tree/main/demos/{m["name"]}">{esc(demo_name(m["name"]))}</a></h3>'
          f'<span class="cost">{cost}</span></div><p>{esc(m["line"])}. Full build package, costed, not yet built.</p></div></article>')
    w('</div>')
    if d["next"]:
        nx = " · ".join(f'<b>{esc(demo_name(n["name"]))}</b>' for n in d["next"])
        w(f'<p class="next"><span class="tag">next</span> {nx}</p>')
    w(f'<p class="more"><a href="{GITHUB}/blob/main/demos/README.md">All {d["candidates"]} garage experiments, scored ↗</a></p></section>\n')

    w('<footer><div class="wrap">'
      f'<a href="{GITHUB}">github.com/Hive-RSI-Lab/fusion</a><span>MIT licence</span>'
      f'<span>Built from <a href="{GITHUB}/commit/{ctx["sha"]}">{ctx["sha"]}</a></span></div></footer>\n</body>\n</html>\n')
    return "".join(out)


def page_404():
    css = open(os.path.join(HERE, "style.css")).read()
    return ('<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>Not found · Fusion lab</title>\n'
            + FAVICON + f'<style>\n{css}</style>\n</head>\n<body class="nf">\n' + header("/") +
            '<main class="wrap"><p class="h2">404</p><h1>Nothing here.</h1>'
            '<p><a href="/">Back to the lab →</a></p></main>\n</body>\n</html>\n')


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

    ctx = dict(plant=plant(repo), bench=benchmark(repo), concepts=concepts(repo), demos=demos(repo),
               timeline=timeline(repo), sha=repo.git("rev-parse", "--short=7", a.ref).decode().strip())

    hero, ctx["hero_caption"], ctx["hero_alt"], crop = next(h for h in HERO if repo.has(h[0]))
    ctx["hero"] = save_image(repo, hero, out, 2000, crop)
    ctx["deck"] = repo.has(DECK)

    known = {r[0] for r in RENDERS} | {h[0] for h in HERO}
    renders = [dict(path=p_, cap=c_, alt=a_, wide=w_) for p_, c_, a_, w_ in RENDERS if repo.has(p_) and p_ != hero]
    figures = []
    for f in repo.files:
        if f in known or f in HERO or SKIP_IMAGES.search(f) or not re.search(r"\.(jpe?g|png|webp)$", f, re.I):
            continue
        if f.startswith("media/"):
            renders.append(dict(path=f, cap=caption_from_name(f), alt=caption_from_name(f), wide=False))
        elif f.startswith("reactor/") and "/figures/" in f or f.startswith("reactor/") and "popcon" in f.lower():
            figures.append(dict(path=f, cap=caption_from_name(f), alt=f"Plot: {caption_from_name(f)}"))
    for r in renders + figures:
        r["src"], r["w"], r["h"] = save_image(repo, r["path"], out, 1600 if r.get("wide") else 1200)
        r["light"] = is_light(repo, r["path"])
    ctx["renders"], ctx["figures"] = renders, figures

    for m in ctx["demos"]["built"]:
        m["img_src"] = None
        if m["img"]:
            m["img_src"], m["w"], m["h"] = save_image(repo, m["img"], out, 1200)
            m["alt"] = DEMO_ALT.get(m["name"], f"CAD of the {demo_name(m['name'])} demo")

    videos = []
    for f in repo.files:
        if f.startswith("media/") and f.lower().endswith((".mp4", ".webm")):
            data = repo.read(f)
            if len(data) > MAX_VIDEO:
                print(f"skip {f}: over 24 MB", file=sys.stderr)
                continue
            name = os.path.basename(f)
            with open(os.path.join(out, name), "wb") as fh:
                fh.write(data)
            poster = next((g for g in repo.files if g.startswith(os.path.splitext(f)[0] + "_poster.")), None)
            psrc = save_image(repo, poster, out, 1600)[0] if poster else None
            videos.append((name, psrc, caption_from_name(f)))
    ctx["videos"] = videos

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
    print(f"built {out} from {a.ref} ({ctx['sha']}): {len(renders)} renders, {len(figures)} figures, "
          f"{len(videos)} videos, {len(ctx['timeline'])} timeline entries")


if __name__ == "__main__":
    main()
