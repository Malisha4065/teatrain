# TEA TRAIN: plan

A relaxing 3D browser game for PC. The player drives a small toy train through misty
Sri Lankan hill country, picking up tea and passengers and delivering them along the line.
The train stays on rails: the player controls only speed, braking and the whistle.
No enemies, no crashes, no game over.

## Status

| Stage | What | State |
|---|---|---|
| 1 | Block train on a looping track, smooth speed, braking, reverse, follow camera | Done |
| 2 | Full level in plain shapes: 4 stations, loading, deliveries, stars, ending | Done |
| 3 | One finished sample area in Blender: train, tea estate station, nearby hills (style approval) | Done, style approved |
| 4 | Remaining models: other stations, bridge, tunnel, waterfall, houses, passengers. Also mouse look | Built and tested, waiting for feedback |
| 5 | Baked lighting, mist, waterfall movement, engine smoke, morning colors | Not started |
| 6 | Sound: wheels, whistle, birds, water, calm music, mute button | Not started |
| 7 | Start screen, short tutorial, ending screen, saved progress | Not started |
| 8 | PC performance, then a build ready for itch.io | Not started |

Work stops after each stage: explain how to test it, then wait for feedback.

## Platform

- PC first. Keyboard and mouse only, no touch controls.
- Designed for a normal computer screen, with a fullscreen option.
- 60 fps on an ordinary laptop without a gaming graphics card. This matters more than detail.
- Graphics setting: Low, Medium and High.

## Level 1 (about 5 minutes)

- One looping single track with gentle hills and curves
- 4 stations: tea estate, hill village, waterfall stop, main town
- A stone arch bridge, a short tunnel and a waterfall
- 6 deliveries: 3 of tea, 3 of passengers
- Load or unload by stopping inside the marked platform area
- Smooth stops earn up to 3 stars. A missed stop costs nothing: reverse slowly or go around again.
- The level ends when all 6 deliveries are done

## Look

- A handmade miniature, like a model railway on a table
- Early morning: soft golden light, cool blue shadows, layers of mist
- Terraced tea bushes, tall thin trees, small tin-roofed houses
- Red and cream train, an engine and 2 carriages, original design, no real railway logos
- Passengers are simple rounded toy figures
- If a `references/` folder is added, match the mood of its images without copying them
  (none exists yet)

## Controls

| Key | Action |
|---|---|
| Up | Faster |
| Down | Brake. Hold when stopped = reverse |
| Space | Whistle (sound arrives in stage 6) |
| Mouse | Hold a button and drag to look around, scroll to zoom. The view drifts back once the train is driving |
| C | Change camera: follow, side, wide |
| F | Fullscreen |
| P | Fps and triangle counter |

## Triangle budget

Visible triangles, as guides. 60 fps on an ordinary laptop matters more.

| High | Medium | Low |
|---|---|---|
| 300,000 | 200,000 | 100,000 |

Spend detail where the player looks: the train, stations and plants near the track.
Use simpler versions of distant objects.

## Technical rules

- Three.js and Vite for the game. Blender Python scripts in background mode for all 3D models.
- Blender scripts in `/blender`, models in `/public/models`, game code in `/src`.
- The track is defined once, as a single curve, in `shared/track.json`. Rails, terrain, stations
  and train movement all read it, in the game and in Blender, so they always line up.
- Each carriage moves along the curve separately, so the train bends naturally.
- Instancing for tea bushes, trees and railway sleepers.
- High-quality baked lighting and textures, up to 4K for important areas on High.
- Soft shadows, gentle glow and color grading on Medium and High.
- Mist is for mood and depth, not only to hide scenery.
- After each Blender script: render a preview, look at it, fix problems before showing it.
- Export models as `.glb`.
- Test the game and fix errors before calling a stage done.
- Only sounds free for commercial use, with sources listed in `CREDITS.md`.
- Ask before installing anything.
- Save every working version in Git.

## Tools checked (2026-12-25)

- Blender 5.3.0 from Flatpak: background mode, Cycles render and `.glb` export all work.
  Run scripts with:
  `blender/run.sh SCRIPT` (add `--fast` for a quick low-detail pass), for example `blender/run.sh train`
- Blender finds no usable GPU here, so renders and bakes run on the processor. With 8 GB of
  memory, 4K bakes are done one area at a time.
- Node 22.14, npm 10.9, Git 2.34.

## Decisions

- 2026-12-25: 300,000 visible triangles is the maximum. This replaces the earlier 1 million figure.
- 2026-12-25: Deliveries are given one at a time, with a single clear goal.
- 2026-12-25: Three.js and Vite approved and installed inside this folder only.
- Driving: the train keeps its speed when no key is pressed, so there is no need to hold Up.
  Reverse only lasts while Down is held, and starts after a short pause at a standstill so that
  braking for a platform never turns into reversing by accident.
- 2026-12-25: The stage 3 style is approved. All later models match it.
- 2026-12-25: The player can look around and zoom with the mouse (`src/look.js`).

## Stage 1 results (2026-12-25)

- Loop is 635 units long: 53 seconds a lap at top speed. Steepest hill 6.5%, tightest bend radius 20.5.
- 60 fps at 1920x1080 in Chrome on Intel Iris Xe graphics, about 66,000 triangles with shadows.
- Trees and ground are plain stand-ins until stage 3.
- Run the game with `npm run dev`, the tests with `npm test`.

## Stage 2 results (2026-12-25)

- The loop is now 703 units long (59 seconds a lap at top speed), so that all four platforms are
  straight and level. Order: Main Town, Tea Estate, tunnel, bridge, Waterfall Stop, Hill Village.
- Station, tunnel, bridge and stream positions are in `shared/track.json` with the track curve.
- The six deliveries are in `src/deliveries.js`. A careful run takes about 4.5 to 5 minutes, three laps.
- Loading starts when both carriages stop beside the platform (6.5 units either way).
- Stars come from the strongest braking on the stop that makes the delivery: gentle 3, firm 2, hard 1.
  Missing a stop, reversing or going round again never costs a star.
- Brakes start gently and get stronger the longer Down is held, so short presses give smoother stops.
- 60 fps at 1920x1080 on Intel Iris Xe graphics. At most about 117,000 triangles, shadows included.
- The wide camera makes about 640 draw calls. Merge the station pieces when the real models arrive.
- All shapes, colors and light are stand-ins until stage 3.

## Stage 3 results (2026-12-25)

- Finished in Blender: the train, the Tea Estate (platform, shelter, factory, props, one small
  tin-roofed house), the terraced hills around it, three kinds of tree, tea bushes, grass, rocks,
  sleepers and track stones. Trees, grass, rocks and track are used around the whole loop.
- Still stand-ins: the other three stations, bridge, tunnel, waterfall, passengers and the ground
  outside the estate. Those are stage 4.
- Scripts: `train`, `plants`, `trackbed`, `estate`, `ground`, sharing `blender/kit.py`. Each one
  models, bakes its textures, renders previews to `.preview/` and exports to `public/models/`.
- Order matters only for the ground: run `npm run layout` first (it writes the game's own track
  and ground heights for Blender), then `estate` and `plants`, then `ground`.
- Each model has 2K textures (1K for plants) for color, surface detail and contact shading.
  4K versions and the graphics setting come with stages 5 and 8.
- Nearby plants use detailed models and distant ones simple models (`src/scatter.js`).
- If frames run late, the game lowers its drawing resolution a little by itself (`src/sharpness.js`).
- Light is a first version. Mist layers, glow and color grading are stage 5.
- All models and textures are our own work. The lettering uses Blender's built-in font.

Checked in Chrome at 1920x1080 on the development laptop (Intel Iris Xe, no gaming card):

- Full level played through: 6 of 6 deliveries, ending and Play again work, no errors.
- 57 to 60 fps. Near the Tea Estate the game reaches this by drawing at 90% resolution.
- About 265,000 triangles in the busiest measured train view, inside the 300,000 maximum. The fps
  panel shows a higher number (up to about 410,000) because it also counts the shadow drawing.
- 20 tests pass, and rails clear the ground everywhere.

## Stage 4 results (2026-12-25)

- Finished in Blender: Main Town with its clock tower, Hill Village, Waterfall Stop, five kinds of
  house, bridge, tunnel, waterfall and stream, five toy passengers, and the ground of the whole board
  with its wooden frame. No plain-shape stand-ins are left except the yellow station marker.
- Scripts and outputs: `stations` (town, halts, houses), `landmarks`, `falls`, `people`, `ground`,
  `far`. Shared building pieces are in `blender/pieces.py`.
- Order: `npm run layout`, then any of `stations`, `estate`, `landmarks`, `falls`, `plants`, then
  `ground`, which reads the others for contact shading. Run `far` again after changing a building,
  the bridge, the tunnel or the falls.
- Buildings and landmarks switch to simple shapes in the distance (`far.glb`). The rails and the
  frame are built in pieces so that parts out of view are not drawn.
- Mouse look works with all three cameras. The camera stays in front of tall buildings, above the
  ground, and behind the train inside the tunnel.
- All textures go to the graphics card while the loading screen shows, about 3 seconds locally.
- The water already has its flow direction for stage 5, but does not move yet.

Checked in Chrome at 1920x1080 on the development laptop (Intel Iris Xe, no gaming card):

- Full level played through: 6 of 6 deliveries, ending and Play again work, no errors. 24 tests pass.
- Most triangles in view: 283,923 follow, 220,560 side, 286,260 wide. The fps panel shows more
  because it also counts the shadow drawing.
- Nothing pokes into the train's path, and rails clear the ground everywhere.
- Speed, measured with the processor at about 100 degrees after hours of baking: 57 to 60 fps when
  parked, at 70 to 80% resolution, and 53 fps on average over the first delivery. In turns with
  stage 3 on the same hot laptop, stage 4 took about 10% longer to draw on average, and about
  27% longer by the waterfall. Measure again on a cool laptop. Tuning is stage 8.

