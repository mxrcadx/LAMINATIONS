"""Stop any tracked file over 10 MB, and warn when a dwelling passes 80 MB.

Pages are opened on site from a QR code over a phone connection, so keep
images under about 3 MB and animations under about 10 MB.
"""
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIMIT, DWELLING_LIMIT = 10 * 2**20, 80 * 2**20

files = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT,
                       capture_output=True, text=True, check=True).stdout.splitlines()
bad, per = [], defaultdict(int)
for f in files:
    p = ROOT / f
    if not p.is_file():
        continue
    s = p.stat().st_size
    if s > LIMIT:
        bad.append((f, s))
    parts = Path(f).parts
    if parts[0] == "dwellings" and len(parts) > 2:
        per[parts[1]] += s
for f, s in bad:
    print(f"TOO LARGE  {f}  {s / 2**20:.1f} MB (limit 10 MB). Compress it, or keep it out of git and link it.")
for d, s in per.items():
    if s > DWELLING_LIMIT:
        print(f"note       dwellings/{d} is {s / 2**20:.0f} MB in total")
print("Sizes OK." if not bad else "")
sys.exit(1 if bad else 0)
