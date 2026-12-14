"""Build the Laminations site from the dwelling folders.

    python site/build.py            build into _site/
    python site/build.py --check    only run the checks

Pages
  /                         home
  /library/                 every dwelling, plus an "add" tile for future ones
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
    out = {"photo": [], "concept": [], "plan": [], "sections": [], "sheet": [], "sheet_pdf": [], "animation": []}
    if folder is None:
        return out
    for key, label in SETS:
        sub = folder / key
        if not sub.exists():
            continue
        files = sorted(f for f in sub.iterdir() if f.is_file() and not f.name.startswith("."))
        cut = []
        for f in files:
            stem, ext = f.stem.lower(), f.suffix.lower()
            if stem.startswith("animation") and ext in VID | {".gif"}:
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
            ds.append({**e, "slug": slug, "url": f"library/{o['id']}/{slug}/", "option": o["label"]})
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
        for key, label, href in [("library", "Library", f"{up}library/"),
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
<p>Cornell University AAP, Department of Architecture · Independent study, Spring 2027 · Advisor David Costanza · Boone Mercado, Katie Marr</p>
<p>Drawings, renderings and animations by the participants, CC BY 4.0. Precedent material is cited and belongs to its authors.</p>
</footer>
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

    anim = one("animation")
    animation = slot("animation", "Animation",
                     show(anim, folder, "Assembly animation") if anim else '<span class="play" aria-hidden="true"></span>',
                     "Layers in order of construction, 5–10 seconds")
    if not anim:
        animation = animation.replace('class="slot animation"', 'class="slot animation empty"')

    up = "../" * depth
    files = f"{REPO_URL}/tree/main/dwellings/{p['slug']}" if folder else f"{REPO_URL}/tree/main/templates/dwelling"
    links = (f'<nav class="links"><a href="#sources">Research / sources</a><a href="{up}methodology/">Methodology</a>'
             f'<a href="{files}">Files</a><a href="{REPO_URL}">GitHub</a></nav>')

    return f"""<article class="project">
{name}{photo}{abstract}{plan}{sections}{construction}{animation}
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
<p>This is an example page for a precedent under consideration ({esc(e['option'])}). Its sources, drawings, animation and AI log are added once the dwelling is selected with the advisor and its folder is made in the repository. Every grey slot above shows where a drawing will go.</p></div>
</section>"""
    body = project_page(e, media(None), None, 3, extra)
    return page(f"{e['name']} · Example · Laminations", body, 3, f"{e['num']} {e['name']}",
                f"Example page · {e['option']}", e.get("abstract", ""), "library")


# ---------------------------------------------------------------- library, home, methodology

def tile(href: str, num: str, name: str, place: str, img: str = "") -> str:
    sq = f'<img src="{img}" alt="" loading="lazy">' if img else ""
    return (f'<a class="tile" href="{href}"><div class="sq{"" if img else " empty"}">{sq}</div>'
            f'<p>{esc(num)} {esc(name)}</p><p class="g">{esc(place)}</p></a>')


ADD_TILE = f"""<details class="tile add">
<summary><div class="sq empty"><span class="plus" aria-hidden="true">+</span></div><p>Add a dwelling</p><p class="g">Future additions</p></summary>
<div class="addbody">
<p>The library is built to grow. Any student can add a dwelling in four steps:</p>
<ol>
<li>Open an issue with the Dwelling phase form: the dwelling, its hazard and the phase.</li>
<li>Make its folder: <code>python site/new_dwelling.py NN hazard "Name"</code>. The folder name becomes the page's permanent address and QR code.</li>
<li>Draw it with the shared Rhino, Blender and ComfyUI templates. Export the photo, concept drawing, plan, sections, construction sheet and animation into the folder, with its sources and AI log.</li>
<li>Pin it up as a pull request. Once it is reviewed and merged, its page appears here.</li>
</ol>
<p><a href="{REPO_URL}/blob/main/CONTRIBUTING.md">How to add a dwelling</a> · <a href="{REPO_URL}/issues/new/choose">Open an issue</a></p>
</div>
</details>"""


def library_page(real: list[dict], options: list[dict]) -> str:
    if real:
        tiles = []
        for d in real:
            m = media(d["folder"])
            first = (m["photo"] or m["sections"] or [(None, "")])[0][0]
            img = f'../d/{esc(d["slug"])}/{asset(first, d["folder"])}' if first else ""
            tiles.append(tile(f'../d/{esc(d["slug"])}/', d["slug"][:2], d.get("name", ""),
                              (d.get("location") or {}).get("place", ""), img))
        body = f'<section class="library"><div class="tiles">{"".join(tiles)}{ADD_TILE}</div></section>'
        return page("Library · Laminations", body, 1, "Library", f"{len(real)} dwellings", here="library")

    tabs = "".join(f'<a href="#{o["id"]}" data-opt="{o["id"]}">{esc(o["label"])}</a>' for o in options)
    groups = "".join(
        f'<div class="tiles" id="{o["id"]}">'
        + "".join(tile(f'{o["id"]}/{e["slug"]}/', e["num"], e["name"], e["place"]) for e in o["dwellings"])
        + ADD_TILE + "</div>" for o in options)
    body = f"""<section class="library">
<p class="lede">Six dwellings, each drawn as built and redrawn for a changing climate. The six are chosen with the advisor in week 1; until then each option shows example pages with grey placeholders.</p>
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
    return page("Library · Laminations", body, 1, "Library", "Phase 01—Precedent selection",
                "Six dwellings drawn as built and redrawn for a changing climate.", "library")


def home_page() -> str:
    body = """<section class="home">
<p class="q">How does exposure to extreme weather shape the assembly of a dwelling, and how might that assembly be reconceived as climatic conditions intensify?</p>
<p class="intro">Six dwellings built where heat, cold, flood, wildfire, wind and drought shape construction, each drawn twice: as built, and redrawn for the conditions its site is projected to face. Every printed drawing carries a QR code that opens its page here, with the assembly animation, plan, sections and a downloadable construction sheet.</p>
<p class="go"><a href="library/">Library</a><a href="methodology/">Methodology</a></p>
<div class="qr"><img src="qr/_site.svg" alt="QR code for this site"><p>Scan to open the site on a phone.</p></div>
</section>"""
    return page("Laminations", body, 0, "Independent study", "Cornell AAP, Spring 2027",
                "Six dwellings drawn as built and redrawn for a changing climate.")


def methodology_page() -> str:
    rows = [
        ("Phase 01", "As built", "Each dwelling is researched and modeled in Rhino layer by layer, from the sources. Details at ground, floor and roof are cut directly from the model, with a construction sheet drawn to the standard a general contractor reads on site. A pilot dwelling each comes first, to set the templates."),
        ("Phase 02", "Resilient futures", "A future scenario is set for each site: a higher flood line, longer heat, a longer fire season. The assembly is redrawn for it and shown beside the original, so the change can be read directly."),
        ("Phase 03", "Render + animate", "Models move into Blender for still renderings of material, light and weather, and a 5–10 second animation in which the layers appear in the order they are built. AI tools are tested for texture and atmosphere only, and every use is disclosed."),
        ("Phase 04", "Dissemination", "This site, with a page and QR code for each dwelling; an exhibition in Milstein Hall; and the templates, released so other students can add dwellings to the library."),
    ]
    items = "".join(f'<div class="row"><p>{esc(a)}</p><p class="g">{esc(b)}</p><p class="t">{esc(c)}</p></div>' for a, b, c in rows)
    body = f"""<section class="method">
{items}
<div class="row"><p>Working method</p><p class="g">Repository</p><p class="t">One shared repository holds the templates, scripts and exported work. Issues are assignments; pull requests are pin-ups, reviewed before work enters the library; the history keeps every stage of every drawing. One list of layers in order of construction drives the drawing keynotes, the animation and the layer list on each page. <a href="{REPO_URL}">See the repository</a>.</p></div>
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
            write(OUT / e["url"] / "index.html", example_page(e))
    print(f"built   {sum(len(o['dwellings']) for o in options)} example pages")

    listed = [d for d in ds if d["status"] in ("in-progress", "published")]
    write(OUT / "library" / "index.html", library_page(listed, options))
    write(OUT / "methodology" / "index.html", methodology_page())
    write(OUT / "index.html", home_page())
    qr(base, OUT / "qr" / "_site")
    print(f"built   home, library ({len(listed)} dwellings listed), methodology  ->  {base}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
