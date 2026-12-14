# Scripts

Rhino and Blender automation: Python that takes repetitive steps out of documenting a dwelling. Each script says at the top what it does, which program and version it runs in (Rhino 9 / CPython 3.13, Blender 5.x), and whether it was written with AI help (also noted in the dwelling's `ai-log.md` when used there).

Planned:
- `rhino/` section cuts at ground, floor and roof; layer list from `assembly.yaml` to keynotes.
- `blender/` build the assembly animation from `assembly.yaml` (one layer appears per step, in order of construction); batch render stills.

Repository tools (site build, checks, new dwelling) are in `site/`.
