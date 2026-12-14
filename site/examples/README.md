# Example page files

Files for the placeholder pages in `examples.yaml`, one folder per page: `01-ranch-tract-house/` (Shafter, CA) and so on.
The page picks up whatever is here when the site builds.

| File | Shows as |
|---|---|
| `animation.glb` | 3D viewer in the Animation slot: drag to turn, pinch or scroll to zoom. The glTF animation plays on the timeline. |
| `animation-beats.json` | Beat markers on the timeline. `{"fps": 24, "markers": [{"frame": 48, "name": "Explode"}]}`, or a list of `{"time": 2.0, "label": "Explode"}` in seconds. |
| `animation-nodes.png` | Node graph image under the timeline. |
| `animation.mp4` | Video in the Animation slot, if there is no `.glb`. |

The same names work in a real dwelling folder under `dwellings/`. Keep a `.glb` under 10 MB (compress textures to JPEG, about 2K).
