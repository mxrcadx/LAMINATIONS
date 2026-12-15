# Instructions for coding agents

This repository is the working environment and published library of **Laminations, Between Housing and a Changing Climate**, a Cornell AAP independent study (Spring 2027; advisor David Costanza; participants Boone Mercado and Katie Marr). Read `README.md` and `CONTRIBUTING.md` first, then the `NOTES.md` of the dwelling you are working on.

## What the study is

Six dwellings in regions of extreme heat, cold, flood, wildfire, high wind or drought. Each is drawn as built and redrawn for a projected future condition: three rendered isometrics and three annotated details (ground, floor, roof), a construction drawing sheet legible to a general contractor, still renderings, a 5–10 second assembly animation, and a web page reached from a QR code on the printed drawings. The drawings are the argument; the site exists so a contractor on site can go from a printed sheet to the assembly sequence on a phone.

## Rules

- **Construction facts come from sources, never from you.** Every layer, dimension and material traces to an entry in the dwelling's `sources.md`. If a source does not settle something, say so in `NOTES.md` under Questions; do not fill the gap with a plausible guess.
- **AI is for representation and automation only**, and every use is disclosed. When you help with a dwelling (a script, a texture, text), add a row to its `ai-log.md`: date, tool and model, what for, input, what was kept, what it was checked against.
- **One dwelling per task.** Work inside `dwellings/NN-hazard-name/`. Edit `site/`, `templates/`, `scripts/`, `.github/` or root files only when a participant asks, in their own pull request.
- **Start a dwelling with** `python site/new_dwelling.py NN hazard "Name" --lead "Name"`. Never rename a dwelling folder once its QR code may be printed: the folder name is the permanent address. Never reuse a number.
- **`assembly.yaml` is the single list of layers** in order of construction. Keynotes, the Blender animation and the page's layer list all read it; change it there, not in three places.
- **Only the participants' own work is committed.** Precedent drawings and photographs are cited and linked in `sources.md`, not copied in.
- **Files:** no file over 10 MB; images about 3 MB, animations about 10 MB, so pages load on a phone. `.3dm`, `.blend`, Affinity and Photoshop working files never go in git; `dwelling.yaml` (`working_files`) can link to where they are kept. Licensed fonts (ABC Diatype) never go in git.
- **Before committing:** `python site/check_sizes.py` and `python site/build.py --check`. Commit messages start with the dwelling number (`03: roof detail, as built`); shared changes start with `repo:`.
- **Publishing:** work goes in through a pull request (a pin-up), reviewed by the other participant. Merging to `main` rebuilds the site and QR codes. Don't push to `main`, force-push, change repository visibility or deploy anywhere else unless a participant asks.
- **Notes:** read `NOTES.md` before working; when you finish, move what you did to Done with the date and leave open questions under Questions.

## Writing

Plain, short sentences. Architectural terms used correctly (sill plate, flashing, soffit, finish floor) and glossed once for a general reader on the web page. Sentence case except sheet titles and drawing names, which are all caps on drawings.
