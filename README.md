# Tea Train

A relaxing 3D browser game about driving a small toy train through the Sri Lankan hill country.
Pick up tea and passengers, deliver them along the line, and try to stop smoothly.
No enemies, no crashes, no game over.

![The red and cream train crossing the stone bridge, with the waterfall behind it](docs/screenshots/bridge.jpg)

> **In development.** The full first level is playable. Mist, engine smoke, moving water, sound,
> a tutorial and saved progress are still to come. See [PLAN.md](PLAN.md).

## Screenshots

| | |
|---|---|
| ![The train beside Main Town station and its clock tower](docs/screenshots/main-town.jpg) Main Town | ![Toy passengers waiting on the platform as the train stands beside them](docs/screenshots/passengers.jpg) Passengers waiting |
| ![The train in front of the tea factory and terraced tea hills](docs/screenshots/tea-estate.jpg) Tea Estate | ![The train at the Waterfall Stop, with the falls behind](docs/screenshots/waterfall-stop.jpg) Waterfall Stop |
| ![The train entering a stone tunnel](docs/screenshots/tunnel.jpg) The tunnel | ![The whole railway seen from above, like a model on a table](docs/screenshots/whole-board.jpg) The whole line |

![The game while playing, with the current delivery at the top and the keys at the bottom](docs/screenshots/playing.jpg)

## The first level

- One looping line with four stations: Main Town, Tea Estate, Waterfall Stop and Hill Village
- Six deliveries, three of tea and three of passengers, in about five minutes
- Stop beside the platform to load or unload. Gentle braking earns up to three stars.
- Missing a stop costs nothing: reverse slowly, or go round again

## Controls

The game is made for a computer with a keyboard and mouse.

| Input | Action |
|---|---|
| ↑ | Faster |
| ↓ | Brake. Hold when stopped to reverse |
| Mouse | Drag to look around, scroll to zoom |
| C | Change camera: follow, side or wide |
| F | Fullscreen |
| P | Show frames per second |

## Run it yourself

You need [Node.js](https://nodejs.org) 22.12 or newer. Blender is not needed to play.

```bash
git clone https://github.com/Malisha4065/teatrain.git
cd teatrain
npm install
npm run dev
```

Then open http://localhost:5173.

`npm test` runs the tests, and `npm run build` makes a finished version in `dist/`.

## How it is made

- [Three.js](https://threejs.org) and [Vite](https://vite.dev) for the game
- Every 3D model is built by a Python script in [Blender](https://www.blender.org), with its
  textures and soft shading baked in
- The track is defined once, in `shared/track.json`. The train, the rails and the landscape all
  follow it, so they always line up.

| Folder | What is in it |
|---|---|
| `src` | Game code |
| `blender` | Scripts that build the models |
| `public/models` | The finished models |
| `shared` | The track |
| `tests` | Tests for the track, driving, deliveries and mouse look |

To rebuild a model, run for example `blender/run.sh train`. It expects Blender installed from Flatpak.
