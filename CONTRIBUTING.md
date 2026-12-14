# Adding a dwelling

The library grows one dwelling at a time. The same steps apply to the participants during the semester and to any student who extends it later.

## 1. Open an issue

Use the **Dwelling phase** issue form. Name the dwelling, its hazard and the phase (as built, redrawn, render and animate). Assign it to the person doing the work.

## 2. Make the folder

Run `python site/new_dwelling.py NN hazard "Name" --lead "Your Name"`. It copies `templates/dwelling/` to `dwellings/NN-hazard-name/`:

- `NN` is the two-digit slot number (01 to 06 for the study; later additions continue from 07).
- `hazard` is the main hazard, one of `heat`, `cold`, `flood`, `wildfire`, `wind`, `drought`, `hurricane`, `tornado`, `permafrost`, `surge`, `hail`, `storm`.
- `name` is the dwelling's short name in lowercase, words joined with hyphens.

Example: `dwellings/01-flood-elevated-house/`. The folder name becomes the permanent web address, so do not rename it once a QR code is printed.

## 3. Fill it in

| File | What goes in it |
|---|---|
| `dwelling.yaml` | Name, architect, year, location, hazard, future scenario, materials, status, link to the Box folder |
| `assembly.yaml` | Every layer in order of construction, with its keynote number and material |
| `as-built/`, `redrawn/` | Exported files, named as below |
| `sources.md` | Every drawing, photograph and text each drawing is based on, with credits |
| `ai-log.md` | Each AI tool used, what for, and what was found |
| `NOTES.md` | Next steps, decisions and open questions, with dates, for whoever works on it next |

File names in `as-built/` and `redrawn/` tell the site which slot of the project page each file fills:

| Name starts with | Slot on the page | Formats |
|---|---|---|
| `photo` | Photo (our own photograph or render) | `.jpg`, `.png`, `.webp` |
| `concept` | Abstract / stakes, concept drawing | `.svg`, `.png`, `.jpg` |
| `plan` | Plan | `.svg`, `.png`, `.jpg` |
| `section`, `iso-ground/floor/roof`, `detail-ground/floor/roof` | Sections (a strip you swipe through, as built first) | `.svg`, `.png`, `.jpg`, `.webp` |
| `sheet` | Construction drawing: an image shown on the page, and a `.pdf` to download | `.png`, `.jpg`, `.pdf` |
| `animation` | Animation, shown first on a phone | `.mp4`, `.webm`, `.gif` |

A slot with no file stays grey, so a page can go up before every drawing is done.

Keep images under about 3 MB and animations under about 10 MB (no file may pass 10 MB), so pages load on site over a phone connection.

## 4. Pin it up

Work on a branch (`NN-name/phase`). Commit messages start with the number (`01: ground detail, as built`). Push it and open a pull request. The pull request form has the review checklist. The other participant and the advisor review it; when it is approved it is merged and the site rebuilds by itself.

## 5. Set it live

A dwelling appears on the site when `status` in `dwelling.yaml` is `in-progress` or `published`. Drafts (`status: draft`) are built but not listed. A `published` dwelling must have a complete `sources.md` and `ai-log.md`, or the build stops and says what is missing.
