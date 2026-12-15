# Site

The lab's public results page. `build.py` reads one git ref of this repo and writes a static site: no server code, no JavaScript, no tracking.

```
git fetch origin
python3 site/build.py            # reads origin/main, writes site/out/
python3 -m http.server -d site/out --bind 127.0.0.1 8000
```

Needs Python 3.9+ and Pillow.

## What goes on it

- Only files committed on the ref, read with `git show`, so nothing local or uncommitted can leak.
- Numbers are parsed from `reactor/plant.md`, `reactor/benchmark.md`, `reactor/results/peaking_scan.json`, the newest `research/novel/rN/` and `demos/README.md`. If one of them changes shape, the build stops with the name of the file rather than show a stale number.
- Renders: the `RENDERS` list in `build.py` first, then any other image under `media/`. Plots under `reactor/**/figures/` or named `popcon*` go under Graphs. `media/*.mp4` and `media/*.webm` under 24 MB get a Film section.
- Progress: `git log` of the ref. The `TIMELINE` table in `build.py` gives a commit a plain title and line, or hides it; a commit not in the table shows its own subject.
- Images are re-encoded as WebP under 400 KB. A light CAD render with a plot title burned in has the title cropped off; the page captions it.
- Before writing, the build refuses any page that matches a personal-detail pattern (`PRIVATE` in `build.py`). Commit authors are never read.

## Updating it

Each build is the whole site. A user timer on the build machine runs every 2 h: it fetches `origin/main`, builds into a scratch folder, and stops if the output matches what is live. Otherwise it runs the privacy grep and a page check (no errors, no overflow at four widths, alt text, image sizes); if either fails it reports the failure and uploads nothing. Only then does it upload the build. Commits that touch only `site/` stay out of the timeline but still rebuild the page.

The upload step depends on how the site is hosted; it holds no secrets in this repo.
