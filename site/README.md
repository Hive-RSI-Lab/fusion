# Site

The lab's public page. `build.py` reads one git ref of this repo and writes a static site, with no JavaScript and no tracking.

```
git fetch origin
python3 site/build.py --ref origin/main --out site/out    # deletes site/out first
python3 -m http.server -d site/out --bind 127.0.0.1 8000
```

It needs Python 3.9 or later and Pillow.

## What goes on it

Only files committed on the ref are read, so nothing local or uncommitted can end up on the page.

- Progress comes from `progress.md`, which is written by hand. When something finishes, add a dated heading at the top, then a picture and a line or two about it. The page shows the four newest, and the build stops if one has no picture. The pinch results file is drawn as a graph.
- The numbers and graphs are read from `reactor/plant.md`, `reactor/benchmark.md`, `reactor/scan.md`, `sim/runs/sfs_m0/README.md`, `fusor/BUILD.md`, `fusor/INTERFACES.md`, `demos/README.md` and each experiment's `BOM.csv`. If one of them changes shape, the build stops and names it.
- The pictures, their captions and the experiments are listed at the top of `build.py`. A new picture stays off the page until it's added there, and the build prints the name of each one it leaves off.
- The rest of the text is in `page()` in `build.py`, and the look is in `style.css`.
- Pictures are saved as WebP under 400 KB, and a video has to be under 24 MB.
- The build stops if the page matches a personal-detail pattern (`PRIVATE` in `build.py`).

Write for someone who doesn't know any physics. Say what was done and what came of it, explain a term the first time it comes up, and leave file names, run names and long decimals in the repo.

## Updating it

Each build is the whole site. A user timer on the build machine runs every 2 h: it fetches `origin/main`, builds into a scratch folder, and stops if the output matches what is live. Otherwise it runs the privacy grep and a page check (no errors, no overflow at four widths, alt text, image sizes); if either fails it reports the failure and uploads nothing. Only then does it upload the build.

The upload step depends on how the site is hosted; it holds no secrets in this repo.
