"""Build the Laminations site from the dwelling folders.

    python site/build.py            build into _site/
    python site/build.py --check    only run the checks

Pages
  /  and /library/          the library: every dwelling, plus an "add" tile
  /methodology/             how the work is made
  /d/<folder>/              one page per folder in dwellings/, with a QR code
                            at /qr/<folder>.svg and .png (the permanent address)
  /library/<option>/<NN-name>/
                            example pages for the precedent options in
                            site/examples.yaml, all slots as grey placeholders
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
EXAMPLES = Path(__file__).resolve().parent / "examples.yaml"
EXAMPLE_FILES = Path(__file__).resolve().parent / "examples"   # <option>/<NN-name>/ files for example pages
OUT = ROOT / "_site"

HAZARDS = {"heat", "cold", "flood", "wildfire", "wind", "drought", "hurricane",
           "tornado", "permafrost", "surge", "hail", "storm"}
STATUSES = {"draft", "in-progress", "published"}
REQUIRED = ["name", "architect", "year", "hazard", "hazard_note",
            "future_scenario", "lead", "summary"]
CONDITIONS = ["ground", "floor", "roof"]
SETS = [("as-built", "As built"), ("redrawn", "Redrawn")]

IMG = {".jpg", ".jpeg", ".png", ".webp", ".svg", ".gif"}
VID = {".mp4", ".webm"}
MODEL = {".glb"}
MEDIA = IMG | VID | MODEL | {".pdf", ".json"}

REPO = os.environ.get("GITHUB_REPOSITORY", "mxrcadx/LAMINATIONS")
REPO_URL = f"https://github.com/{REPO}"


def base_url() -> str:
    """Public address of the site, from the environment or the repo name."""
    if os.environ.get("SITE_URL"):
        return os.environ["SITE_URL"].rstrip("/") + "/"
    owner, name = REPO.split("/")
    return f"https://{owner.lower()}.github.io/{name}/"


def esc(s) -> str:
    return html.escape("" if s is None else str(s))


def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower().replace("'", "")).strip("-")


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
    """Sort a dwelling's exported files by name prefix, as-built first."""
    out = {"photo": [], "concept": [], "plan": [], "sections": [], "sheet": [], "sheet_pdf": [], "animation": [],
           "model": [], "beats": [], "nodes": []}
    if folder is None or not folder.exists():
        return out
    for key, label in [(".", "As built")] + SETS:
        sub = folder / key
        if not sub.exists():
            continue
        files = sorted(f for f in sub.iterdir() if f.is_file() and not f.name.startswith("."))
        cut = []
        for f in files:
            stem, ext = f.stem.lower(), f.suffix.lower()
            if stem.startswith("animation") and ext in MODEL:
                out["model"].append((f, label))
            elif stem.startswith("animation") and ext == ".json":
                out["beats"].append((f, label))
            elif stem.startswith(("animation-nodes", "nodes")) and ext in IMG:
                out["nodes"].append((f, label))
            elif stem.startswith("animation") and ext in VID | {".gif"}:
                out["animation"].append((f, label))
            elif stem.startswith(("photo", "render")) and ext in IMG:
                out["photo"].append((f, label))
            elif stem.startswith("concept") and ext in IMG:
                out["concept"].append((f, label))
            elif stem.startswith("plan") and ext in IMG:
                out["plan"].append((f, label))
            elif stem.startswith("sheet") and ext == ".pdf":
                out["sheet_pdf"].append((f, label))
            elif stem.startswith("sheet") and ext in IMG:
                out["sheet"].append((f, label))
            elif stem.startswith(("section", "iso-", "detail-")) and ext in IMG:
                cond = next((c for c in CONDITIONS if c in stem), "")
                kind = "Isometric" if stem.startswith("iso-") else "Detail" if stem.startswith("detail-") else "Section"
                order = CONDITIONS.index(cond) if cond else -1
                cut.append((order, kind, f, f"{label} · {kind} {cond}".strip()))
        out["sections"] += [(f, cap) for _, _, f, cap in sorted(cut, key=lambda t: (t[0], t[1]))]
    return out


def load_examples() -> list[dict]:
    if not EXAMPLES.exists():
        return []
    data = yaml.safe_load(EXAMPLES.read_text(encoding="utf-8")) or {}
    opts = []
    for o in data.get("options", []):
        ds = []
        for e in o.get("dwellings", []):
            slug = f"{e['num']}-{slugify(e['name'])}"
            ds.append({**e, "slug": slug, "url": f"library/{o['id']}/{slug}/", "option": o["label"],
                       "folder": EXAMPLE_FILES / o["id"] / slug})
        opts.append({**o, "dwellings": ds})
    return opts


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


# ---------------------------------------------------------------- page shell

def page(title: str, body: str, depth: int, section: str, sub: str = "", desc: str = "", here: str = "") -> str:
    up = "../" * depth or "./"
    nav = "".join(
        f'<a href="{href}"{" class=on" if here == key else ""}>{label}</a>'
        for key, label, href in [("library", "Library", up),
                                 ("methodology", "Methodology", f"{up}methodology/"),
                                 ("github", "GitHub", REPO_URL)])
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
<header class="site">
<a class="title" href="{up}">Laminations,<br>Between Housing and<br>a Changing Climate</a>
<div class="sec"><span>{esc(section)}</span><span class="g">{esc(sub)}</span></div>
<nav>{nav}</nav>
</header>
<main>
{body}
</main>
<footer class="site">
<details class="about">
<summary>About the study</summary>
<div class="aboutbody">
<p class="q">How does exposure to extreme weather shape the assembly of a dwelling, and how might that assembly be reconceived as climatic conditions intensify?</p>
<p>Six dwellings, each drawn as built and redrawn for a changing climate. A QR code on every printed drawing opens its page here.</p>
<div class="qr"><img src="{up}qr/_site.svg" alt="QR code for this site"><p>Scan to open on a phone</p></div>
<p class="g">Cornell AAP, independent study, Spring 2027 · Advisor David Costanza · Boone Mercado, Katie Marr<br>Drawings by the participants, CC BY 4.0. Precedent material belongs to its authors.</p>
</div>
</details>
</footer>
<script type="module" src="{up}assets/viewer.js"></script>
<script>
document.querySelectorAll('[data-scroll]').forEach(b => b.addEventListener('click', () => {{
  const s = b.parentElement.querySelector('.strip'); s.scrollBy({{left: s.clientWidth * (+b.dataset.scroll), behavior: 'smooth'}});
}}));
</script>
</body>
</html>
"""


# ---------------------------------------------------------------- project page

def asset(f: Path, folder: Path) -> str:
    return esc(f.relative_to(folder).as_posix())


def show(f: Path, folder: Path, alt: str) -> str:
    src = asset(f, folder)
    if f.suffix.lower() in VID:
        return f'<video src="{src}" autoplay muted loop playsinline controls preload="metadata"></video>'
    return f'<a href="{src}"><img src="{src}" alt="{esc(alt)}" loading="lazy"></a>'


def slot(cls: str, label: str, inner: str = "", note: str = "") -> str:
    empty = "" if inner else " empty"
    note = f'<span class="note">{esc(note)}</span>' if note else ""
    return f'<div class="slot {cls}{empty}"><span class="label">{esc(label)}</span>{note}{inner}</div>'


def project_page(p: dict, m: dict, folder: Path | None, depth: int, extra: str) -> str:
    """The project page layout (wireframe, 14 Dec 2026). Missing files stay as grey slots."""
    one = lambda key: m[key][0][0] if m[key] else None  # noqa: E731

    name = (f'<div class="slot pname"><span class="label">{esc(p["num"])} {esc(p["name"])}</span>'
            f'<span class="g">{esc(p["place"])}</span><span class="g">{esc(p.get("zone", ""))}</span>'
            f'<span class="g">{esc(p.get("hazard", ""))}</span></div>')
    photo = slot("photo", "Photo", show(one("photo"), folder, "Photograph") if one("photo") else "")
    concept = show(one("concept"), folder, "Concept drawing") if one("concept") else ""
    abstract = slot("abstract", "Abstract / stakes (concept drawing)",
                    f'<p class="abs">{esc(p.get("abstract", ""))}</p>{concept}' if (p.get("abstract") or concept) else "")
    plan = slot("plan", "Plan", show(one("plan"), folder, "Plan") if one("plan") else "")

    if m["sections"]:
        cells = "".join(f'<figure>{show(f, folder, cap)}<figcaption>{esc(cap)}</figcaption></figure>' for f, cap in m["sections"])
        sec_inner = (f'<div class="strip">{cells}</div>'
                     '<button type="button" class="arrow prev" data-scroll="-1" aria-label="Previous section">‹</button>'
                     '<button type="button" class="arrow next" data-scroll="1" aria-label="Next section">›</button>')
    else:
        sec_inner = '<span class="arrow ghost" aria-hidden="true">›</span>'
    sections = (f'<div class="slot sections{"" if m["sections"] else " empty"}"><span class="label">Sections</span>'
                f'{sec_inner}</div>')

    sheet_img, sheet_pdf = one("sheet"), one("sheet_pdf")
    cons_inner = (show(sheet_img, folder, "Construction drawing") if sheet_img else "")
    if sheet_pdf:
        cons_inner += f'<a class="dl" href="{asset(sheet_pdf, folder)}" download>Download sheet (PDF)</a>'
    construction = slot("construction", "Construction drawing", cons_inner)

    # Animation: a 3D model (animation.glb) is shown in an orbit viewer; otherwise a video;
    # otherwise a grey slot. The timeline under it drives whichever is there.
    model, beats, anim, nodes = one("model"), one("beats"), one("animation"), one("nodes")
    beats_attr = f' data-beats="{asset(beats, folder)}"' if beats else ""
    if model:
        anim_inner = (f'<div class="stage" data-glb="{asset(model, folder)}"{beats_attr}>'
                      '<span class="hint">Drag to turn · pinch or scroll to zoom</span></div>')
    elif anim and anim.suffix.lower() in VID:
        anim_inner = (f'<video class="stage-video" src="{asset(anim, folder)}"{beats_attr} muted loop playsinline '
                      'preload="metadata"></video>')
    elif anim:
        anim_inner = show(anim, folder, "Assembly animation")
    else:
        anim_inner = ""
    animation = slot("animation", "Animation", anim_inner or '<span class="play" aria-hidden="true"></span>')
    if not anim_inner:
        animation = animation.replace('class="slot animation"', 'class="slot animation empty"')
    live = bool(model or (anim and anim.suffix.lower() in VID))
    timeline = (f'<div class="timeline{"" if live else " off"}"{beats_attr if not live else ""}>'
                f'<button type="button" class="tl-play"{"" if live else " disabled"} aria-label="Play">Play</button>'
                '<div class="tl-track"><input type="range" min="0" max="1000" value="0" step="1" aria-label="Animation time"'
                f'{"" if live else " disabled"}><div class="tl-marks"></div></div>'
                '<span class="tl-time">0.0 s</span></div>')
    node_graph = slot("nodes", "Node graph", show(nodes, folder, "Blender node graph") if nodes else "")

    up = "../" * depth
    files = (f"{REPO_URL}/tree/main/{folder.relative_to(ROOT).as_posix()}" if folder and folder.exists()
             else f"{REPO_URL}/tree/main/templates/dwelling")
    links = (f'<nav class="links"><a href="#sources">Research / sources</a><a href="{up}methodology/">Methodology</a>'
             f'<a href="{files}">Files</a><a href="{REPO_URL}">GitHub</a></nav>')

    return f"""<article class="project">
{name}{photo}{abstract}{plan}{sections}{construction}{animation}{timeline}{node_graph}
{links}
</article>
{extra}"""


def layers_table(layers: list, redrawn: bool) -> str:
    if not layers:
        return ""
    head = "<tr><th>No.</th><th>Layer</th><th>Material</th><th>Thickness</th><th>Condition</th>"
    head += "<th>Change</th></tr>" if redrawn else "</tr>"
    rows = []
    for L in layers:
        r = (f"<tr><td>{esc(L.get('keynote'))}</td><td>{esc(L.get('name'))}</td>"
             f"<td>{esc(L.get('material'))}</td><td>{esc(L.get('thickness'))}</td>"
             f"<td>{esc(L.get('condition'))}</td>")
        r += f"<td>{esc(L.get('change'))}</td></tr>" if redrawn else "</tr>"
        rows.append(r)
    return f"<div class='scroll'><table>{head}{''.join(rows)}</table></div>"


def md_file(p: Path) -> str:
    if not p.exists():
        return ""
    text = re.sub(r"^# .*\n", "", p.read_text(encoding="utf-8"), count=1)
    return markdown.markdown(text, extensions=["tables"])


def dwelling_page(d: dict, url: str) -> str:
    loc = (d.get("location") or {}).get("place", "")
    p = {"num": d["slug"][:2], "name": d.get("name") or d["slug"], "place": loc,
         "zone": d.get("climate_zone", ""), "hazard": d.get("hazard", ""),
         "abstract": d.get("summary", ""), "slug": d["slug"]}
    meta = [("Architect", d.get("architect")), ("Year", d.get("year")), ("Location", loc),
            ("Climate", d.get("climate_zone")), ("Hazard", d.get("hazard_note")),
            ("Future scenario", d.get("future_scenario")),
            ("Materials", ", ".join(d.get("materials") or [])),
            ("Drawn by", d.get("lead")), ("Reviewed by", d.get("reviewer"))]
    dl = "".join(f"<dt>{esc(k)}</dt><dd>{esc(v)}</dd>" for k, v in meta if v not in (None, ""))
    a = d["assembly"]
    extra = f"""<section class="more">
<div><h2>Dwelling</h2><dl>{dl}</dl></div>
<div><h2>Layers, as built</h2>{layers_table(a.get('as_built') or [], False)}</div>
<div><h2>Layers, redrawn</h2>{layers_table(a.get('redrawn') or [], True)}</div>
<div id="sources" class="text"><h2>Research / sources</h2>{md_file(d['folder'] / 'sources.md')}</div>
<div class="text"><h2>AI log</h2>{md_file(d['folder'] / 'ai-log.md')}</div>
<div class="qr"><img src="../../qr/{esc(d['slug'])}.svg" alt="QR code for this page"><p>{esc(url)}</p></div>
</section>"""
    body = project_page(p, media(d["folder"]), d["folder"], 2, extra)
    sub = loc if d["status"] == "published" else f"{loc} · {d['status']}"
    return page(f"{p['name']} · Laminations", body, 2, f"{p['num']} {p['name']}", sub, d.get("summary", ""), "library")


def example_page(e: dict) -> str:
    extra = f"""<section class="more">
<div id="sources" class="text"><h2>Research / sources</h2>
<p>Example page. Sources and drawings are added once this dwelling is selected.</p></div>
</section>"""
    body = project_page(e, media(e["folder"]), e["folder"], 3, extra)
    return page(f"{e['name']} · Example · Laminations", body, 3, f"{e['num']} {e['name']}",
                f"Example page · {e['option']}", e.get("abstract", ""), "library")


# ---------------------------------------------------------------- library, home, methodology

def tile(href: str, num: str, name: str, place: str, img: str = "") -> str:
    sq = f'<img src="{img}" alt="" loading="lazy">' if img else ""
    return (f'<a class="tile" href="{href}"><div class="sq{"" if img else " empty"}">{sq}'
            f'<span class="cap"><span>{esc(num)} {esc(name)}</span><span class="g">{esc(place)}</span></span></div></a>')


ADD_TILE = f"""<details class="tile add">
<summary><div class="sq empty"><span class="cap"><span>Add a dwelling</span></span><span class="plus" aria-hidden="true">+</span></div></summary>
<div class="addbody">
<ol>
<li>Open an issue.</li>
<li>Make the folder: <code>python site/new_dwelling.py NN hazard "Name"</code></li>
<li>Export the drawings into it, with sources and AI log.</li>
<li>Pin it up as a pull request.</li>
</ol>
<p><a href="{REPO_URL}/blob/main/CONTRIBUTING.md">Full guide</a></p>
</div>
</details>"""


def library_page(real: list[dict], options: list[dict], depth: int = 1, pre: str = "") -> str:
    if real:
        tiles = []
        for d in real:
            m = media(d["folder"])
            first = (m["photo"] or m["sections"] or [(None, "")])[0][0]
            up = "../" * depth
            img = f'{up}d/{esc(d["slug"])}/{asset(first, d["folder"])}' if first else ""
            tiles.append(tile(f'{up}d/{esc(d["slug"])}/', d["slug"][:2], d.get("name", ""),
                              (d.get("location") or {}).get("place", ""), img))
        body = f'<section class="library"><div class="tiles">{"".join(tiles)}{ADD_TILE}</div></section>'
        return page("Laminations", body, depth, "Library", f"{len(real)} dwellings", here="library")

    tabs = "".join(f'<a href="#{o["id"]}" data-opt="{o["id"]}">{esc(o["label"])}</a>' for o in options)
    groups = "".join(
        f'<div class="tiles" id="{o["id"]}">'
        + "".join(tile(f'{pre}{o["id"]}/{e["slug"]}/', e["num"], e["name"], e["place"]) for e in o["dwellings"])
        + ADD_TILE + "</div>" for o in options)
    body = f"""<section class="library">
<nav class="tabs">{tabs}</nav>
{groups}
</section>
<script>
(function () {{
  const ids = [{", ".join(repr(o["id"]) for o in options)}];
  function pick() {{
    const id = ids.includes(location.hash.slice(1)) ? location.hash.slice(1) : ids[0];
    ids.forEach(i => document.getElementById(i).hidden = i !== id);
    document.querySelectorAll('.tabs a').forEach(a => a.classList.toggle('on', a.dataset.opt === id));
  }}
  addEventListener('hashchange', pick); pick();
}})();
</script>"""
    return page("Laminations", body, depth, "Library", "Phase 01—Precedent selection",
                "Six dwellings drawn as built and redrawn for a changing climate.", "library")


def methodology_page() -> str:
    rows = [
        ("Phase 01", "As built", "Model each dwelling in Rhino from its sources; cut details at ground, floor and roof; draw a construction sheet."),
        ("Phase 02", "Resilient futures", "Set a future scenario for each site and redraw the assembly for it."),
        ("Phase 03", "Render + animate", "Render in Blender; animate the layers in the order they are built."),
        ("Phase 04", "Dissemination", "This site, a QR code per dwelling, an exhibition in Milstein Hall, and the templates."),
    ]
    items = "".join(f'<div class="row"><p>{esc(a)}</p><p class="g">{esc(b)}</p><p class="t">{esc(c)}</p></div>' for a, b, c in rows)
    body = f"""<section class="method">
{items}
<div class="row"><p>Working method</p><p class="g">Repository</p><p class="t">Issues are assignments, pull requests are pin-ups. <a href="{REPO_URL}">See the repository</a>.</p></div>
</section>"""
    return page("Methodology · Laminations", body, 1, "Methodology", "Four phases", here="methodology")


# ---------------------------------------------------------------- build

def qr(url: str, dest: Path) -> None:
    q = segno.make(url, error="m")
    q.save(dest.with_suffix(".svg"), scale=4, border=2, dark="#141414", light="#fff")
    q.save(dest.with_suffix(".png"), scale=12, border=2, dark="#141414")


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="run checks only")
    args = ap.parse_args()

    folders = sorted(p for p in DWELLINGS.iterdir() if p.is_dir() and (p / "dwelling.yaml").exists()) \
        if DWELLINGS.exists() else []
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
        dest.mkdir(parents=True, exist_ok=True)
        for f in d["folder"].iterdir():
            if f.is_file() and f.suffix.lower() in MEDIA:
                shutil.copy2(f, dest / f.name)
        for sub, _ in SETS:
            if (d["folder"] / sub).exists():
                shutil.copytree(d["folder"] / sub, dest / sub, ignore=shutil.ignore_patterns(".gitkeep", "*.md"))
        url = f"{base}d/{d['slug']}/"
        qr(url, OUT / "qr" / d["slug"])
        write(dest / "index.html", dwelling_page(d, url))
        print(f"built   {d['slug']}  ->  {url}")

    options = load_examples()
    for o in options:
        for e in o["dwellings"]:
            if e["folder"].exists():
                for f in e["folder"].iterdir():
                    if f.is_file() and f.suffix.lower() in MEDIA:
                        (OUT / e["url"]).mkdir(parents=True, exist_ok=True)
                        shutil.copy2(f, OUT / e["url"] / f.name)
            write(OUT / e["url"] / "index.html", example_page(e))
    print(f"built   {sum(len(o['dwellings']) for o in options)} example pages")

    listed = [d for d in ds if d["status"] in ("in-progress", "published")]
    write(OUT / "library" / "index.html", library_page(listed, options, 1, ""))
    write(OUT / "index.html", library_page(listed, options, 0, "library/"))
    write(OUT / "methodology" / "index.html", methodology_page())
    qr(base, OUT / "qr" / "_site")
    print(f"built   home, library ({len(listed)} dwellings listed), methodology  ->  {base}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
