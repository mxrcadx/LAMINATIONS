"""Start a dwelling folder from templates/dwelling/.

    python site/new_dwelling.py 01 flood "Elevated house" --lead "Boone Mercado"

Makes dwellings/01-flood-elevated-house/ and fills in name, hazard and lead.
"""
import argparse
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HAZARDS = ["heat", "cold", "flood", "wildfire", "wind", "drought", "hurricane", "tornado", "permafrost", "surge", "hail", "storm"]

ap = argparse.ArgumentParser()
ap.add_argument("number", help="two-digit slot, e.g. 01")
ap.add_argument("hazard", choices=HAZARDS)
ap.add_argument("name", help="dwelling name as published")
ap.add_argument("--lead", default="")
a = ap.parse_args()

num = f"{int(a.number):02d}"
slug = re.sub(r"[^a-z0-9]+", "-", a.name.lower()).strip("-")
folder = ROOT / "dwellings" / f"{num}-{a.hazard}-{slug}"
taken = [p.name for p in (ROOT / "dwellings").iterdir() if p.name.startswith(num + "-")]
if taken:
    sys.exit(f"Number {num} is already used by {taken[0]}. Numbers are never reused.")
shutil.copytree(ROOT / "templates" / "dwelling", folder)
y = folder / "dwelling.yaml"
t = y.read_text(encoding="utf-8")
t = t.replace('name: ""', f'name: "{a.name}"', 1)
t = t.replace('hazard: ""', f"hazard: {a.hazard}", 1)
t = t.replace('lead: ""', f'lead: "{a.lead}"', 1)
y.write_text(t, encoding="utf-8")
print(f"Made {folder.relative_to(ROOT).as_posix()}/")
