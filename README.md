# Car game

An open-world police chase game that runs in the browser, built with Three.js. Drive across nine realms
stitched together from dead worlds, finish a 19-mission story, and outrun nine police forces that guard
their own realms, remember you and learn your habits.

## Play

**Online:** https://car-game-ten-gamma.vercel.app

**Offline:** download `car-game-offline.html` and open it in Chrome or Edge. It needs no internet and no server.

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
| `Shift` | Boost |
| `E` | EMP pulse |
| `C` | Look back |
| `Tab` | World map |
| `T` | Retry a failed mission |
| `R` | Reset car |
| `P` / `M` | Pause / mute |
| `V` | Next weather: clear, rain, storm, changing |
| `N` | Skip to the next part of the day |

## Rules

- **Borders:** police never leave their realm. Your first crossing in a chase gives you 5 quiet seconds and one
  heat level less. Crossing again in the same chase gives you nothing.
- **Police powers:** three realms have their own vehicle, each with one power. A red banner warns you first, only one
  car uses its power at a time, and your EMP stops any of them during the warning.

  | Realm | Vehicle | Power | How to beat it |
  |---|---|---|---|
  | Harbor City | Patrol cruiser | Calls two more cars | Break its line of sight before the call ends |
  | The Scrapyard | Armoured truck | Rams at full speed | Turn hard, and let it hit a wall |
  | Old Metro | Interceptor | Drops spike strips in front of you | Swerve or jump |

- **Boost:** it recharges by itself, and faster when you brake, drift, pass close to police or sit in a slipstream.
  Drive over a blue boost pad for a free push. Every realm has three.
- **Slipstream:** follow 6 to 28 metres behind a fast car going your way to gain speed and charge.
- **Tyres:** hard sliding wears them, and worn tyres grip up to 25% less.
- **Pit stops:** stop at a `P` on the map, one per realm, when no police are chasing you and you are not on a mission.
  You get a repaired car, new tyres, a full boost and the garage. Locked realms do not serve you.
- **Levels:** 10 points of score are 1 XP, kept even when you are busted. A new level pays money and opens better
  upgrades, up to level 30.
- **Garage:** six upgrades with five steps each (engine, boost battery, tyres, brakes, wings, armour), plus paint.
- **Difficulty:** Easy, Medium or Experienced, on the start, pause and result screens. It changes how many police come,
  how fast they are, how hard they hit, boss health and mission time. It never changes how clever they are, or the 30
  seconds you get in a locked region. A whole run on Experienced pays 25% more money and XP. Tune it in `DIFFS`.
- **Bosses:** the last mission of every region is a chase with its boss: Captain Brine, Mother Rust, The Conductor,
  Sheriff Mirage, Cinder Jack, Lady Rime, Static, Thornback and The Warden. Ram them, stun them with the EMP, or let
  walls, lava and tankers do the work. Only their helpers can arrest you. They go from level 1 to level 9, and each one
  is a step stronger: more health, harder hits, faster, quicker powers and a shorter EMP stun.
- **Behind the Wall:** after The Warden falls, a gate opens in the north of Emberfall. No police follow you there, but
  lightning strikes where the red circles appear and the storm damages a car that stands still. Find five echoes.
- **Story:** the car is called Patch. The Warden hid its nine parts, one in each realm. Beating a boss brings
  one part home, with a small permanent bonus, a new paint colour and a memory of the old world.
- **Patrols:** police without flashing lights are only on patrol. They join the chase if they see you and there is room.
  At most ten cars chase you at once.
- **Unlocking:** finishing a realm's missions opens the next realm. All locked realms share 30 seconds of free
  visiting time, and hitting something there ends it.
- **Memory:** wrecking three or more police cars in one chase raises that realm's grudge. Calm chases lower it.
- **Police skill:** police get one skill better in every new region. The skills add up, and red squares on the world
  map show each region's level.

  | Level | Region | New skill |
  |---|---|---|
  | 1 | Harbor City | They only follow you, and react slowly |
  | 2 | The Scrapyard | Aim for where you are going |
  | 3 | Old Metro | One drives up beside you |
  | 4 | Dune Sea | Some cut you off ahead |
  | 5 | Emberfall | Learn one of your habits after three uses |
  | 6 | Frosthold | Search where you were heading after losing you |
  | 7 | Neon Ward | Remember two habits |
  | 8 | Greenmaw | Set up roadblocks sooner |
  | 9 | The Citadel | React almost at once, and learn after two uses |

  They forget a habit after three chases in which you do not use it.

## Day, night and climate
A full day takes about 11 minutes: sunrise, day, sunset, then a night with a moon and stars. The clock carries on in your next chase.

The weather changes every one to two minutes, and each region has its own climate:

| Region | Weather besides clear and cloudy |
| --- | --- |
| Frosthold | Snow, blizzard |
| Emberfall | Ash storm |
| Dune Sea | Sandstorm |
| Neon Ward | Rain, storm, fog |
| The Citadel | Storm, fog |
| Old Metro, Harbor City | Rain, fog |
| Greenmaw | Rain, storm, fog |
| The Scrapyard | Rain, sandstorm |

Rain, snow, ice, sand and ash cut the grip of every car. In fog, storms and at night the police see less far, so it is easier to lose them. A road stays wet for a while after the rain.

## Graphics, rain and tuning
The pause screen has **Graphics** (Auto, High, Medium, Low), **Weather** (Changing, Clear, Rain, Storm) and **Time** (Moving, Day, Sunset, Night). Auto starts lower on weak graphics chips and steps down if the game runs slowly. Only High draws real reflections in puddles and the sea.

Rain makes the road slippery for you **and** the police: less grip, and about 60% longer to stop.

All the numbers sit in `CONFIG`, at the top of the script in `index.html`:

| To change | Edit | Try |
| --- | --- | --- |
| Your Blender files | `CONFIG.models` | the path of each `.glb` |
| Shadow distance | `graphics.shadowDistance` (now 80) | 50 is sharper and faster, 120 reaches further but is softer |
| Glow | `graphics.bloom.threshold` (now 1.5) | 2.5 for less glow, 1.3 for more. Keep it above 1.2 or the sky glows |
| Fog | `graphics.fog` (now 0.0019), `fogWall`; `fog` of each entry in `WEATHER` | 0.001 is clear, 0.004 is thick |
| Length of a day | `day.minutes` (now 12), `day.night` | 24 is twice as slow |
| How often the weather changes | `climate.min`, `climate.max` | seconds |
| Climate of a region | `odds` in `CLIMATE` | a bigger number comes more often |
| Drift grip | `player.driftGrip` (now 1.7) | 1.2 slides more, 2.5 slides less |
| Rain grip and braking | `rain.grip`, `rain.brake`, `rain.drift` | 1 is the same as a dry road |
| Body lean | `body.dive`, `body.squat`, `body.roll` | 0 switches one off |
| Camera spring | `chase.lag` (now 0.026) | 0 is a stiff camera |
| Edge blur and speed lines | `graphics.motionBlur`, `graphics.speedLines` | 0 switches one off |

## What is in here

| Path | Contents |
|---|---|
| `index.html` | The whole game: world, physics, police, missions, audio and HUD in numbered sections |
| `models/` | Draco-compressed `.glb` models |
| `blender/` | Python scripts that generate every model in Blender |
| `tools/` | Model compression and the offline build |
| `tests/` | Scripted drivers that check the rules, the borders and every mission |
| `car-game-offline.html` | Generated file with the models embedded. Do not edit it by hand |

If a model fails to load, the game falls back to simple built-in shapes.

## Changing the game

Most settings sit at the top of the script in `index.html`: `CONFIG` (car handling, boost, slipstream, tyres, EMP), `HEAT`
(police levels), `FORCES` (police vehicles), `POWERS` and `REALMS`. To give a realm its own police, add an entry to
`FORCES`, a model to `MODELS`, and `force` to the realm. Upgrades, prices, car parts and paint are
`UPGRADES`, `UP_COST`, `UP_LEVEL` and `PARTS` in section 8a. Bosses are `BOSSES` in section 13 and the zone
behind the Wall is `OUT` in section 8c. Missions are entries in the `MISSIONS` list in section 13.

After editing `index.html` or a model, rebuild the offline file:

```
npm install
npm run offline
```

To run the tests, set `CHROME` to your Chrome program first:

```
npm test
node tests/missions.mjs honest 10
```

The second command plays each mission ten times with a careless driver, to measure how hard it is.

To regenerate the models, run the scripts in Blender, or without it:

```
pip install bpy
python blender/build_assets.py
python blender/build_police.py
python blender/build_realms.py
npm run compress
```

`npm run compress` is only needed when Blender reports that it has no Draco library.
