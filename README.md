# Laminations, Between Housing and a Changing Climate

Cornell University AAP, Department of Architecture. Independent study, Spring 2027.
Advisor: David Costanza. Participants: Boone Mercado, Katie Marr.

**See it online:** https://mxrcadx.github.io/LAMINATIONS/

Six dwellings built where heat, cold, flood, wildfire, high wind or drought shape construction are each drawn twice: as built, and redrawn for the conditions their sites are projected to face. This repository is both the study's working environment and its published library. Each dwelling has its own folder, and each folder becomes its own web page. A QR code printed on every drawing opens that page in any phone browser, with no app or account.

## Start here

1. **Get access.** Participants and the advisor: send Boone your GitHub username and accept the invitation. Future students: fork the repository. See [CONTRIBUTING.md §1](CONTRIBUTING.md#1-get-access).
2. **Connect.** Work in the browser, in GitHub Desktop, or from the command line, all explained step by step in [CONTRIBUTING.md §2](CONTRIBUTING.md#2-connect-your-computer).
3. **Find your assignment** in **Issues**. Each issue is one dwelling and one phase.
4. **Read the dwelling's `NOTES.md`** before you work on it, and leave notes there when you stop.
5. **Pin it up.** Submit work as a pull request; the other participant reviews it, and the advisor reviews drawings that change the argument. Merging puts it online ([CONTRIBUTING.md §7](CONTRIBUTING.md#7-pin-it-up)).

Using Claude? It reads [AGENTS.md](AGENTS.md); ask it to "start a dwelling" or "pin this up".

## Layout

```
LAMINATIONS/
├── README.md            purpose and use of the library
├── CONTRIBUTING.md      get access, connect, add a dwelling, pin it up
├── AGENTS.md            rules for Claude and other coding agents
├── .claude/skills/      start-dwelling and pin-up, for Claude
├── LICENSE              CC BY 4.0 drawings · MIT code
├── dwellings/
│   └── 01-flood-[name]/
│       ├── dwelling.yaml    location, hazard, materials, status, working-files link
│       ├── assembly.yaml    layers in order of construction
│       ├── as-built/        details, render, sheet, animation
│       ├── redrawn/         the same set, future scenario
│       ├── sources.md       references and credits
│       ├── ai-log.md        AI tools used and findings
│       └── NOTES.md         next steps, decisions, questions
├── templates/           dwelling · rhino · blender · comfyui
├── scripts/             Rhino and Blender automation
├── site/                builds pages and QR codes from the folders
└── .github/             site build, issue forms, pin-up checklist
```

Until the six dwellings are chosen, the site's **Library** shows six placeholder pages from the developer-built set in the Phase 01 deck (`site/examples.yaml`), with grey slots where each drawing will go. The **Contribute** tile opens a page on how to add a dwelling, which links to [CONTRIBUTING.md](CONTRIBUTING.md). Each project page follows one layout: name, photo, abstract and concept drawing, plan, sections, construction drawing, animation, then links to research and sources, methodology, files and GitHub.

## Where things live

| What | Where |
|---|---|
| Exported drawings, renders, animations, sheets (each file under 10 MB) | here, in the dwelling's `as-built/` or `redrawn/` |
| Layer lists, metadata, sources, AI log, notes | here, in the dwelling's folder |
| Rhino `.3dm`, Blender `.blend`, Affinity and Photoshop working files | not in git; optionally linked from `dwelling.yaml` (`working_files`) |
| Precedent drawings and photographs by others | not copied; cited and linked in `sources.md` |
| Licensed fonts (ABC Diatype) | installed locally only; pages fall back to system fonts |
| Shared templates and scripts | `templates/`, `scripts/` |

## How the work moves

- **Issues** record each dwelling and phase as an assignment, given to one participant and closed when the pin-up is merged.
- **Pull requests are pin-ups.** Work on a branch, open a pull request, fill in the checklist, and ask for review.
- **The version history** keeps every stage of every drawing: the record of the learning process.
- **`assembly.yaml`** lists each layer in order of construction. The same list drives the drawing keynotes, the Blender animation and the layer list on the web page.

## Publication

Every pull request is checked, and every merge to `main` republishes the site. GitHub Actions (`.github/workflows/site.yml`):

1. stops any file over 10 MB;
2. checks each dwelling: required fields, and for a published dwelling a complete `sources.md` and `ai-log.md`;
3. builds a page per dwelling at `/d/<folder>/` and a QR code for that permanent address (`/qr/<folder>.svg` for print, `.png` for screens);
4. publishes to GitHub Pages.

On a phone, a dwelling page shows the assembly animation first, then the rendering, the details and a downloadable construction sheet: the order most useful on site. The QR code points at the page address, which does not change when drawings are revised, so a printed sheet stays valid.

## On your own computer

Install Git, Python 3.12 or newer and the GitHub CLI, then:

```
gh repo clone mxrcadx/LAMINATIONS
cd LAMINATIONS
python -m pip install -r site/requirements.txt
python site/new_dwelling.py 01 flood "Elevated house" --lead "Your Name"   # start a dwelling
python site/check_sizes.py                                                # no file over 10 MB
python site/build.py --check                                              # dwellings complete
python site/build.py                                                      # build into _site/
python -m http.server 8000 -d _site                                       # preview at http://localhost:8000/
```

## Rights

Only the participants' own drawings, renderings, animations and templates are published here, under Creative Commons Attribution 4.0; code is under MIT (see [LICENSE](LICENSE)). Precedent material is cited and linked in each dwelling's `sources.md`; architects and photographers are credited on each page, and permission is sought wherever a source requires it. Each use of AI is recorded in `ai-log.md` and shown on the page, following Cornell guidance on generative AI.
