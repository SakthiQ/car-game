# Last Exit

An open-world police chase game that runs in the browser, built with Three.js. Drive across nine realms
stitched together from dead worlds, finish a ten-mission story, and outrun a police force that escalates
through five heat levels.

## Play

**Quickest:** download `last-exit-standalone.html` and open it in Chrome or Edge.

**From this repo:** run a local server in this folder, then open http://localhost:8000

```
python -m http.server 8000
```

Both need an internet connection, because Three.js loads from a CDN. You need a keyboard to drive.

## Controls

| Key | Action |
|---|---|
| `W` `S` or up / down | Gas, brake |
| `A` `D` or left / right | Steer |
| `Space` | Handbrake drift |
| `Shift` | Nitro |
| `E` | EMP pulse |
| `C` | Look back |
| `Tab` | World map |
| `T` | Retry a failed mission |
| `R` | Reset car |
| `P` / `M` | Pause / mute |

## What is in here

| Path | Contents |
|---|---|
| `index.html` | The whole game: world, physics, police, missions, audio and HUD in numbered sections |
| `models/` | Draco-compressed `.glb` models |
| `blender/` | Python scripts that generate every model in Blender |
| `tools/` | Model compression and the standalone build |
| `last-exit-standalone.html` | Generated file with the models embedded. Do not edit it by hand |

If a model fails to load, the game falls back to simple built-in shapes.

## Changing the game

Most settings sit at the top of the script in `index.html`: `CONFIG` (car handling, nitro, EMP), `HEAT`
(police levels) and `REALMS`. Missions are entries in the `MISSIONS` list in section 13.

After editing `index.html` or a model, rebuild the standalone file:

```
npm install
npm run standalone
```

To regenerate the models, run the scripts in Blender, or without it:

```
pip install bpy
python blender/build_assets.py
python blender/build_realms.py
npm run compress
```

`npm run compress` is only needed when Blender reports that it has no Draco library.
