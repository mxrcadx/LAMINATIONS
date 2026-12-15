# Contributing

This page explains how to get into the repository, connect your computer to it, and add to it. It is written for the two participants during the semester and for any student who extends the library later. You don't need to know git: each step says what to click or type.

The repository is public. Anyone can read everything in it, including its history. Large working files (Rhino, Blender, Affinity, Photoshop) stay out of it. What you add is shared under the repository's licences: CC BY 4.0 for drawings, renderings, animations and text, MIT for code (see [LICENSE](LICENSE)).

## 1. Get access

You need a free GitHub account: https://github.com/signup. Students can add the free [GitHub Education](https://education.github.com/pack) benefits.

- **Participants and the advisor** are added as collaborators. Send Boone your GitHub username. You'll get an email invitation; accept it at https://github.com/mxrcadx/LAMINATIONS/invitations. After that you can make branches here and review pin-ups.
- **Future students** don't need an invitation. Fork the repository (the **Fork** button at the top right of the repository page), which makes your own copy, and send your dwelling back with a pull request from your fork (step 7).

## 2. Connect your computer

Pick one of the three ways. They all end in the same place: a branch with your work, and a pull request.

### A. In the browser only (no installs)

Good for adding exported drawings and editing text.

1. Open the repository, press `.` (full stop) on your keyboard. That opens the web editor, or use the **Add file → Upload files** button in a folder.
2. When you commit, choose **Create a new branch for this commit** and give it a name like `01-wickersham/as-built`.
3. GitHub then offers **Create pull request**. That's your pin-up (step 7).

The browser can't run the checks or build the site on your machine, but GitHub runs them on every pull request anyway.

### B. GitHub Desktop (recommended)

1. Install GitHub Desktop (https://desktop.github.com) and sign in.
2. **File → Clone repository → URL**, paste `https://github.com/mxrcadx/LAMINATIONS`, and choose a folder, for example `C:\BASE\SCHOOL\2027_SEM 4_SPRING\LAMINATIONS\laminations`. A future student clones their fork instead.
3. Before you work: **Fetch origin**, then **Current branch → New branch** (`01-wickersham/as-built`).
4. Work in the folder as you normally would. Desktop shows every changed file.
5. Write a short summary that starts with the dwelling number (`01: ground detail, as built`), **Commit**, then **Publish branch** / **Push origin**.
6. **Create Pull Request** opens the pin-up form on GitHub.

### C. Command line

Install Git, Python 3.12 or newer and the GitHub CLI, then:

```
gh auth login
gh repo clone mxrcadx/LAMINATIONS            # future students: gh repo fork mxrcadx/LAMINATIONS --clone
cd LAMINATIONS
python -m pip install -r site/requirements.txt

git switch main && git pull                  # before you start
git switch -c 01-wickersham/as-built         # one branch per pin-up
# ... work ...
python site/check_sizes.py                   # no file over 10 MB
python site/build.py --check                 # dwelling complete enough to publish
git add dwellings/01-flood-wickersham-house
git commit -m "01: ground detail, as built"
git push -u origin 01-wickersham/as-built
gh pr create --fill                          # opens the pin-up
```

To see the site before you push: `python site/build.py`, then `python -m http.server 8000 -d _site` and open http://localhost:8000/.

### With Claude

Claude Code reads `AGENTS.md` and follows the same rules. Ask it to "start a dwelling" or "pin this up": the steps are in `.claude/skills/`. It works on a branch, runs the checks, and opens the pull request for you to review. Record what it did in the dwelling's `ai-log.md`.

## 3. Where a file goes

| The file is… | Put it | Notes |
|---|---|---|
| exported drawings, renders, animations, construction sheets | in git, in the dwelling's `as-built/` or `redrawn/` | each file under 10 MB; images about 3 MB |
| layer list, metadata, sources, AI log, notes | in git, in the dwelling's folder | |
| shared Rhino, Blender and ComfyUI templates, scripts | in git, `templates/` and `scripts/` | through their own pull request |
| Rhino `.3dm`, Blender `.blend`, Affinity, Photoshop working files | not in git; keep them on your own drive, and link a shared folder from `dwelling.yaml` (`working_files`) if there is one | `.gitignore` blocks these types |
| precedent drawings and photographs by others | not copied; cited and linked in `sources.md` | |
| licensed fonts (ABC Diatype) | nowhere shared | pages fall back to system fonts |
| passwords, keys | nowhere shared | |

## 4. Open an issue

Each piece of work starts as an issue: **Issues → New issue → Dwelling phase**. Name the dwelling, its hazard and the phase (as built, redrawn, render and animate). Assign it to the person doing the work. The pull request that finishes it says `Closes #12`, which closes the issue when it is merged.

## 5. Make the dwelling's folder

Run `python site/new_dwelling.py NN hazard "Name" --lead "Your Name"`. It copies `templates/dwelling/` to `dwellings/NN-hazard-name/`. In the browser, copy the files from `templates/dwelling/` by hand into a folder with the same kind of name.

- `NN` is the two-digit slot number (01 to 06 for the study; later additions continue from 07). Never reuse a number.
- `hazard` is the main hazard, one of `heat`, `cold`, `flood`, `wildfire`, `wind`, `drought`, `hurricane`, `tornado`, `permafrost`, `surge`, `hail`, `storm`.
- `name` is the dwelling's short name in lowercase, words joined with hyphens.

Example: `dwellings/01-permafrost-wickersham-house/`. The folder name becomes the permanent web address, so do not rename it once a QR code is printed.

## 6. Fill it in

| File | What goes in it |
|---|---|
| `dwelling.yaml` | Name, architect, year, location, hazard, future scenario, materials, status, optional link to the working files |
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
| `animation` (3D) | 3D viewer with orbit and zoom, played on a timeline | `.glb`, with beats in `animation-beats.json` |
| `animation-nodes` | Node graph image under the timeline | `.png`, `.jpg` |

A slot with no file stays grey, so a page can go up before every drawing is done. Keep images under about 3 MB and animations under about 10 MB (no file may pass 10 MB), so pages load on site over a phone connection.

## 7. Pin it up

A pull request is a pin-up.

1. Open it from your branch (or your fork) into `main` of `mxrcadx/LAMINATIONS`. The title starts with the dwelling number: `01 · Wickersham House · as built, ground`.
2. Fill in the checklist in the form, and say what to look at first.
3. Ask the other participant to review (**Reviewers**, right side). Ask the advisor for drawings that change the argument.
4. GitHub runs the checks and builds the site. A red cross means something to fix: open **Details** to see which file and why.
5. Answer comments by pushing more commits to the same branch. The pull request updates by itself.
6. When it is approved, the author merges it (**Squash and merge**) and deletes the branch. The site rebuilds about a minute later.

**Reviewing someone else's pin-up:** open **Files changed**, comment on a line or file, and finish with **Review changes → Approve** or **Request changes**. Look at technical accuracy, legibility to a contractor, and whether every fact traces to `sources.md`.

## 8. Notes between sessions

Read the dwelling's `NOTES.md` before you work on it, and leave notes there when you stop: what's next, what you decided, what is still open. When a step is done, move it to Done with the date.

## 9. Set it live

A dwelling appears in the site's library when `status` in `dwelling.yaml` is `in-progress` or `published`. Drafts (`status: draft`) are built but not listed. A `published` dwelling must have a complete `sources.md` and `ai-log.md`, or the build stops and says what is missing.

## 10. Writing and look

- Plain, short sentences. Architectural terms used correctly and glossed once for a general reader.
- The site follows the Phase 01 deck: uppercase labels, one weight, black `#141414`, grey `#acacac`, light grey `#d9d9d9`, grey `#f2f2f2` for slots still to fill. Change the shared look in `site/assets/style.css` through its own pull request.
