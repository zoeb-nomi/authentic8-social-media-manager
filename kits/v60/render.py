#!/usr/bin/env python3
"""V60 Brewers Cup social kit — render posts from the HTML templates to PNG.

Usage
  python render.py posts.json                 # render every job in a jobs file
  python render.py posts.json --only winner   # only jobs whose "out" contains "winner"

A jobs file is a JSON list. Each job:
  {
    "template": "v60-winner",            # file name in templates/ (without .html)
    "size": "portrait",                  # square 1080x1080 | portrait 1080x1350 | story 1080x1920 | og 1200x630
    "out": "out/calicut-winner.png",     # where to write it (relative to this folder); .png, or .jpg for smaller files
    "data": { ... }                      # fields for that template; anything left out uses the template's sample
  }
Image paths inside "data" are relative to this folder (e.g. "sample-photos/event-brewing.jpg"),
or absolute paths / https URLs.

Needs: pip install playwright && playwright install chromium
"""
import argparse, json, pathlib, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent
SIZES = {"square": (1080, 1080), "portrait": (1080, 1350), "story": (1080, 1920), "og": (1200, 630)}


def absolutise(value):
    """Turn kit-relative image paths into file:// URLs so they load from any template."""
    if isinstance(value, dict):
        return {k: absolutise(v) for k, v in value.items()}
    if isinstance(value, list):
        return [absolutise(v) for v in value]
    if isinstance(value, str) and value.lower().endswith((".jpg", ".jpeg", ".png", ".webp", ".svg")) and "://" not in value:
        p = pathlib.Path(value)
        p = p if p.is_absolute() else ROOT / p
        return p.as_uri()
    return value


def render(jobs, scale=1):
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for job in jobs:
            w, h = SIZES[job.get("size", "portrait")]
            page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=scale)
            page.add_init_script(f"window.POST = {json.dumps(absolutise(job.get('data', {})))};")
            tpl = ROOT / "templates" / f"{job['template']}.html"
            page.goto(f"{tpl.as_uri()}?size={job.get('size', 'portrait')}")
            page.wait_for_selector("html[data-ready='1']", timeout=15000)
            out = ROOT / job["out"]
            out.parent.mkdir(parents=True, exist_ok=True)
            opts = {"quality": 90, "type": "jpeg"} if out.suffix.lower() in (".jpg", ".jpeg") else {}
            page.screenshot(path=str(out), clip={"x": 0, "y": 0, "width": w, "height": h}, **opts)
            page.close()
            print("✓", job["out"])
        browser.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("jobs")
    ap.add_argument("--only", default="")
    ap.add_argument("--scale", type=float, default=1, help="2 = double-resolution PNGs")
    a = ap.parse_args()
    jobs = [j for j in json.loads(pathlib.Path(a.jobs).read_text()) if a.only in j["out"]]
    if not jobs:
        sys.exit("No jobs matched.")
    render(jobs, a.scale)
