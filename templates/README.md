# Templates

Shared starting files, so every dwelling is drawn, rendered and animated the same way. Released at the end of the study with a short guide (outline, phase 04).

| Folder | What goes in it | Status |
|---|---|---|
| `dwelling/` | The folder every new dwelling is copied from | ready |
| `rhino/` | Rhino detail and construction-sheet template, layer standard, line weights. Large `.3dm` files stay out of git; this folder holds the small template and its guide | to make during the pilot |
| `blender/` | Material library, lighting and the assembly-animation setup that reads `assembly.yaml` | to make during the pilot |
| `comfyui/` | Node graphs (`.json`) for texture and atmosphere passes conditioned on depth, normal and line renders | to make in phase 03 |

`.3dm` and `.blend` files are blocked by `.gitignore`. To commit a small template on purpose, use `git add -f` and say why in the commit message.
