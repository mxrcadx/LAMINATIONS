"""Build the Laminations site from the dwelling folders.

    python site/build.py            build into _site/
    python site/build.py --check    only run the checks

Each folder in dwellings/ becomes a page at /d/<folder>/, with a QR code
at /qr/<folder>.svg and .png pointing to that page's permanent address.
"""
from __future__ import annotations

import argparse
import html
import os
import re
import shutil
import sys
from pathlib import Path

import markdown
import segno
import yaml

ROOT = Path(__file__).resolve().parent.parent
DWELLINGS = ROOT / "dwellings"
ASSETS = Path(__file__).resolve().parent / "assets"
OUT = ROOT / "_site"

HAZARDS = {"heat", "cold", "flood", "wildfire", "wind", "drought"}
STATUSES = {"draft", "in-progress", "published"}
REQUIRED = ["name", "architect", "year", "hazard", "hazard_note",
            "future_scenario", "lead", "summary"]
CONDITIONS = ["ground", "floor", "roof"]

IMG = {".jpg", ".jpeg", ".png", ".webp", ".svg", ".gif"}
VID = {".mp4", ".webm"}


def base_url() -> str:
    """Public address of the site, from the environment or the repo name."""
    if os.environ.get("SITE_URL"):
        return os.environ["SITE_URL"].rstrip("/") + "/"
    repo = os.environ.get("GITHUB_REPOSITORY", "mxrcadx/LAMINATIONS")
    owner, name = repo.split("/")
    return f"https://{owner.lower()}.github.io/{name}/"


def esc(s) -> str:
    return html.escape("" if s is None else str(s))


# ---------------------------------------------------------------- loading

def load(folder: Path) -> dict:
    d = yaml.safe_load((folder / "dwelling.yaml").read_text(encoding="utf-8")) or {}
    a_path = folder / "assembly.yaml"
    d["assembly"] = (yaml.safe_load(a_path.read_text(encoding="utf-8")) or {}) if a_path.exists() else {}
    d["slug"] = folder.name
    d["folder"] = folder
    d["status"] = d.get("status") or "draft"
    return d


def media(folder: Path) -> dict:
    """Sort a set folder's files by name prefix."""
    out = {"animation": [], "render": [], "iso": {}, "detail": {}, "sheet": []}
    if not folder.exists():
        return out
    for f in sorted(folder.iterdir()):
        if not f.is_file() or f.name.startswith("."):
            continue
        stem, ext = f.stem.lower(), f.suffix.lower()
        if stem.startswith("animation") and ext in VID | {".gif"}:
            out["animation"].append(f)
        elif stem.startswith("render") and ext in IMG:
            out["render"].append(f)
        elif stem.startswith("sheet") and ext == ".pdf":
            out["sheet"].append(f)
        else:
            for kind in ("iso", "detail"):
                for c in CONDITIONS:
                    if stem.startswith(f"{kind}-{c}"):
                        out[kind].setdefault(c, []).append(f)
    return out


# ---------------------------------------------------------------- checks

def has_todo(p: Path) -> bool:
    return not p.exists() or "TODO" in p.read_text(encoding="utf-8")


def check(d: dict) -> tuple[list[str], list[str]]:
    """Return (errors, warnings). Errors only stop the build for published dwellings."""
    problems: list[str] = []
    if not re.fullmatch(r"\d{2}-[a-z]+-[a-z0-9-]+", d["slug"]):
        problems.append("folder name should be NN-hazard-name in lowercase")
    if d["status"] not in STATUSES:
        problems.append(f"status '{d['status']}' is not one of {sorted(STATUSES)}")
    if d.get("hazard") and d["hazard"] not in HAZARDS:
        problems.append(f"hazard '{d['hazard']}' is not one of {sorted(HAZARDS)}")
    for k in REQUIRED:
        if d.get(k) in (None, "", []):
            problems.append(f"dwelling.yaml: '{k}' is empty")
    if not (d.get("location") or {}).get("place"):
        problems.append("dwelling.yaml: 'location.place' is empty")
    if has_todo(d["folder"] / "sources.md"):
        problems.append("sources.md is missing or still has TODO lines")
    if has_todo(d["folder"] / "ai-log.md"):
        problems.append("ai-log.md is missing or still has TODO lines (AI disclosure)")
    if not d["assembly"].get("as_built"):
        problems.append("assembly.yaml has no as_built layers")
    if d["status"] == "published":
        return problems, []
    return [], problems


# ---------------------------------------------------------------- html

def page(title: str, body: str, depth: int, desc: str = "") -> str:
    up = "../" * depth or "./"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="stylesheet" href="{up}assets/style.css">
</head>
<body>
<header class="top"><a href="{up}">LAMINATIONS</a><span>Between Housing and a Changing Climate</span></header>
<main>
{body}
</main>
<footer>
<p>Laminations, Between Housing and a Changing Climate. Cornell University AAP, Department of Architecture, independent study, Spring 2027. Advisor David Costanza. Participants Boone Mercado, Katie Marr.</p>
<p>Drawings, renderings and animations by the participants, CC BY 4.0. Precedent material is cited on each page and belongs to its authors.</p>
</footer>
</body>
</html>
"""


def rel(f: Path, d: dict) -> str:
    return f.relative_to(d["folder"]).as_posix()


def fig(f: Path, d: dict, caption: str) -> str:
    src = esc(rel(f, d))
    ext = f.suffix.lower()
    if ext in VID:
        inner = f'<video src="{src}" autoplay muted loop playsinline controls preload="metadata"></video>'
    elif ext == ".pdf":
        inner = f'<a class="file" href="{src}">{esc(f.name)} (PDF)</a>'
    else:
        inner = f'<a href="{src}"><img src="{src}" alt="{esc(caption)}" loading="lazy"></a>'
    return f"<figure>{inner}<figcaption>{esc(caption)}</figcaption></figure>"


def layers_table(layers: list, redrawn: bool) -> str:
    if not layers:
        return ""
    head = "<tr><th>No.</th><th>Layer</th><th>Material</th><th>Thickness</th><th>Condition</th>"
    head += "<th>Change</th></tr>" if redrawn else "</tr>"
    rows = []
    for L in layers:
        r = (f"<tr><td class='n'>{esc(L.get('keynote'))}</td><td>{esc(L.get('name'))}</td>"
             f"<td>{esc(L.get('material'))}</td><td>{esc(L.get('thickness'))}</td>"
             f"<td>{esc(L.get('condition'))}</td>")
        r += f"<td>{esc(L.get('change'))}</td></tr>" if redrawn else "</tr>"
        rows.append(r)
    return ("<h3>Layers in order of construction</h3>"
            f"<div class='scroll'><table class='layers'>{head}{''.join(rows)}</table></div>")


def set_section(d: dict, key: str, label: str, lede: str) -> str:
    m = media(d["folder"] / key)
    parts = [f'<section class="set" id="{key}"><h2>{esc(label)}</h2>']
    if lede:
        parts.append(f"<p class='lede'>{esc(lede)}</p>")
    # Order for site use: animation, rendering, details, sheet.
    for f in m["animation"]:
        parts.append(fig(f, d, "Assembly animation, layers in order of construction"))
    for f in m["render"]:
        parts.append(fig(f, d, "Rendering"))
    for c in CONDITIONS:
        for f in m["iso"].get(c, []):
            parts.append(fig(f, d, f"Rendered isometric, {c}"))
        for f in m["detail"].get(c, []):
            parts.append(fig(f, d, f"Detail, {c}"))
    for f in m["sheet"]:
        parts.append(f'<p class="download"><a href="{esc(rel(f, d))}" download>Download construction sheet ({esc(f.name)})</a></p>')
    if not any([m["animation"], m["render"], m["iso"], m["detail"], m["sheet"]]):
        parts.append("<p class='empty'>Drawings for this set are in progress.</p>")
    layers = d["assembly"].get("as_built" if key == "as-built" else "redrawn") or []
    parts.append(layers_table(layers, key == "redrawn"))
    parts.append("</section>")
    return "\n".join(parts)


def md_file(p: Path) -> str:
    if not p.exists():
        return ""
    text = p.read_text(encoding="utf-8")
    text = re.sub(r"^# .*\n", "", text, count=1)  # page supplies its own heading
    return markdown.markdown(text, extensions=["tables"])


def dwelling_page(d: dict, url: str) -> str:
    loc = (d.get("location") or {}).get("place", "")
    meta = [
        ("Architect", d.get("architect")), ("Year", d.get("year")), ("Location", loc),
        ("Climate", d.get("climate_zone")), ("Hazard", d.get("hazard")),
        ("Future scenario", d.get("future_scenario")),
        ("Materials", ", ".join(d.get("materials") or [])),
        ("Drawn by", d.get("lead")), ("Reviewed by", d.get("reviewer")),
    ]
    dl = "".join(f"<dt>{esc(k)}</dt><dd>{esc(v)}</dd>" for k, v in meta if v not in (None, ""))
    status = "" if d["status"] == "published" else f"<p class='status'>{esc(d['status'])}</p>"
    body = f"""
<article class="dwelling">
<p class="num">{esc(d['slug'][:2])} · {esc(d.get('hazard', ''))}</p>
<h1>{esc(d.get('name') or d['slug'])}</h1>
{status}
<p class="summary">{esc(d.get('summary'))}</p>
<nav class="jump"><a href="#as-built">As built</a><a href="#redrawn">Redrawn</a><a href="#sources">Sources</a><a href="#ai-log">AI log</a></nav>
<div class="sets">
{set_section(d, 'as-built', 'As built', d.get('hazard_note', ''))}
{set_section(d, 'redrawn', 'Redrawn', d.get('future_scenario', ''))}
</div>
<section class="about"><h2>Dwelling</h2><dl>{dl}</dl></section>
<section id="sources" class="text"><h2>Sources</h2>{md_file(d['folder'] / 'sources.md')}</section>
<section id="ai-log" class="text"><h2>AI log</h2>{md_file(d['folder'] / 'ai-log.md')}</section>
<section class="qr"><img src="../../qr/{esc(d['slug'])}.svg" alt="QR code for this page"><p>{esc(url)}</p></section>
</article>"""
    return page(f"{d.get('name') or d['slug']} · Laminations", body, 2, d.get("summary", ""))


def index_page(ds: list[dict]) -> str:
    cards = []
    for d in ds:
        m = media(d["folder"] / "as-built")
        thumb = (m["render"] or [f for c in CONDITIONS for f in m["iso"].get(c, [])] or [None])[0]
        img = (f'<img src="d/{esc(d["slug"])}/{esc(rel(thumb, d))}" alt="" loading="lazy">'
               if thumb else '<div class="ph"></div>')
        place = (d.get("location") or {}).get("place", "")
        cards.append(f"""<a class="card" href="d/{esc(d['slug'])}/">{img}
<p class="num">{esc(d['slug'][:2])} · {esc(d.get('hazard', ''))}</p>
<h2>{esc(d.get('name') or d['slug'])}</h2>
<p>{esc(d.get('architect'))}{', ' if d.get('architect') and place else ''}{esc(place)}</p></a>""")
    grid = "\n".join(cards) or "<p class='empty'>The first dwellings are in progress.</p>"
    body = f"""
<section class="intro">
<h1>Laminations, Between Housing and a Changing Climate</h1>
<p>Eight dwellings built where heat, cold, flood, wildfire, wind and drought shape construction, each drawn twice: as built, and redrawn for the conditions its site is projected to face. Every printed drawing carries a QR code that opens its page here, with the assembly animation, renderings, details and a downloadable construction sheet.</p>
<p class="q">How does exposure to extreme weather shape the assembly of a dwelling, and how might that assembly be reconceived as climatic conditions intensify?</p>
</section>
<section class="grid">
{grid}
</section>"""
    return page("Laminations", body, 0, "Eight dwellings drawn as built and redrawn for a changing climate.")


# ---------------------------------------------------------------- build

def qr(url: str, dest: Path) -> None:
    q = segno.make(url, error="m")
    q.save(dest.with_suffix(".svg"), scale=4, border=2, dark="#000", light=None)
    q.save(dest.with_suffix(".png"), scale=12, border=2)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="run checks only")
    args = ap.parse_args()

    folders = sorted(p for p in DWELLINGS.iterdir() if p.is_dir() and (p / "dwelling.yaml").exists())
    ds = [load(f) for f in folders]

    failed = False
    for d in ds:
        errors, warnings = check(d)
        for e in errors:
            print(f"ERROR   {d['slug']}: {e}")
            failed = True
        for w in warnings:
            print(f"note    {d['slug']} ({d['status']}): {w}")
    if failed:
        print("\nA published dwelling is incomplete. Fix the errors above, or set its status back to in-progress.")
        return 1
    if args.check:
        print(f"Checks passed for {len(ds)} dwelling(s).")
        return 0

    base = base_url()
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "qr").mkdir(parents=True)
    shutil.copytree(ASSETS, OUT / "assets")
    (OUT / ".nojekyll").write_text("")

    for d in ds:
        dest = OUT / "d" / d["slug"]
        for sub in ("as-built", "redrawn"):
            if (d["folder"] / sub).exists():
                shutil.copytree(d["folder"] / sub, dest / sub,
                                ignore=shutil.ignore_patterns(".gitkeep", "*.md"))
        dest.mkdir(parents=True, exist_ok=True)
        url = f"{base}d/{d['slug']}/"
        qr(url, OUT / "qr" / d["slug"])
        (dest / "index.html").write_text(dwelling_page(d, url), encoding="utf-8")
        print(f"built   {d['slug']}  ->  {url}")

    listed = [d for d in ds if d["status"] in ("in-progress", "published")]
    (OUT / "index.html").write_text(index_page(listed), encoding="utf-8")
    qr(base, OUT / "qr" / "_site")
    print(f"built   index ({len(listed)} listed)  ->  {base}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
