# Living Chicago

**A 3D digital twin of Chicago in the browser, built from open data.**

The whole city, from O'Hare to the far South Side, with terrain, water, streets, parks and buildings at their mapped heights. The light follows the real time of day in Chicago. Run it yourself to see live aircraft over the city. Trains and buses are planned next.

**[Explore the 3D city online](https://stylish-snow-fish-23.hostingersite.com)**. This public copy does not include the live aircraft yet.

![Downtown Chicago in afternoon light, with the river, the Loop, Grant Park, Navy Pier and Soldier Field](docs/media/chicago-cover.jpg)

![Chicago's lakefront from Lincoln Park to Douglas, with the river and its South Branch](docs/media/chicago-overview.jpg)

![The Loop at night, looking toward the river and Streeterville](docs/media/chicago-loop.jpg)

By [Reza Ghaeli](https://github.com/RezaGhaeli). Built on [Living Boston](https://github.com/RealMithrandir/living-boston) by [Philip Anderson](https://pja.fyi), part of [Living World](https://world.pja.fyi).

From Chicago’s iconic skyline and moving trains to its traffic, building permits, street activity, and lakefront conditions, Living Chicago brings the city’s data together into a single, immersive digital environment — a place to explore, observe, and discover the rhythms of urban life. It is an independent experiment in urban visualization, built through AI-assisted development.

## Status

An early version. The 3D city is [online](https://stylish-snow-fish-23.hostingersite.com). Live feeds need a server that is always running, so for now they work only when you run the project on your own computer.

| Part | State |
|---|---|
| Buildings, terrain, streets, parks, river and lake | Working |
| Day and night lighting, building lights, water reflections | Working |
| Street traffic and lit windows | Simulated, not measured |
| Aircraft | Live, from volunteer receivers through [adsb.fi](https://adsb.fi), with adsb.lol as a fallback |
| CTA trains and buses, Metra | Planned, needs API keys |
| Divvy stations, weather alerts, lake level | Planned |
| Building heights from Cook County LiDAR | Planned |

This is a visual model of the city. It does not forecast or simulate how the city behaves.

## What Chicago needed

The engine comes from Living Boston, which was made for a city at sea level. Chicago needed a few changes:

- **The lake as zero.** The engine draws open water at 0 m, but Lake Michigan's reference level is 176 m. Heights here are counted from the lake, and the river and harbors sit at its level.
- **Taller buildings.** The standard map build limits buildings to 120 m. This one allows 600 m.
- **Tower setbacks.** Where OpenStreetMap maps a tower's parts, the tower is built from them. Willis Tower steps in as it rises instead of being one block.
- **Aircraft at the right height.** Feeds report height above sea level, so the map subtracts the lake's 176 m.
- **Two rendering fixes.** Black patches in water reflections, seen on an Apple M2 Pro, and towers above 255 m that glowed solid red at night.

The map changes are in [`cities/chicago/`](cities/chicago). The rendering fixes are in [`web/src/engine/buildings.ts`](web/src/engine/buildings.ts).

## Run it

You need macOS or Linux (on Windows, use WSL), Node 22.12 or newer, git and [uv](https://docs.astral.sh/uv/).

```sh
git clone https://github.com/RezaGhaeli/living-chicago.git
cd living-chicago
npm install
printf '%s\n' 'CITY=chicago' 'DISABLE_ADAPTERS=^(?!aircraft$)' >> .env
npm run bake     # downloads the map data and builds the 3D city
npm run dev      # then open http://localhost:5173
```

- `npm run bake` is needed once, and again when the map settings change. It downloads about 350 MB for the Illinois street map, plus buildings and terrain.
- `DISABLE_ADAPTERS=^(?!aircraft$)` turns on aircraft only. The other shared feeds are not set up for Chicago yet. `DISABLE_ADAPTERS=.` turns every feed off.
- If port 5173 is busy, the terminal shows the address in use.

**Short on memory or time?** Build downtown only by using these bounds in `cities/chicago/city.json`:

```json
"bounds": { "south": 41.8279, "west": -87.7002, "north": 41.9359, "east": -87.5554 }
```

The build uses two worker processes by default, chosen for a Mac with 16 GB of memory. `BAKE_WORKERS=4 npm run bake` uses more.

## Using it

Drag to pan, right-drag to turn and tilt, scroll to zoom.

`/` search · `L` layers · `P` places · `T` time of day · `M` ambient mode · `H` hide the interface · `?` about

## How it works

```
OpenStreetMap · Overture · elevation tiles ──► bake ──► 3D tiles ──► browser
live feeds ──► adapters ──► one shared stream ────────────► browser
```

The browser side is Three.js with hand-written shaders, and the server is a single Node process. The map build is Python. More in [ARCHITECTURE.md](ARCHITECTURE.md), [writing an adapter](docs/ADAPTERS.md) and [starting a new city](docs/NEW_CITY.md).

| Folder | What it holds |
|---|---|
| `cities/chicago/` | Chicago's settings and map build |
| `web/` | The 3D view |
| `server/` | Live feeds and history |
| `tools/bake/` | The shared map build |
| `cities/boston/`, `cities/seattle/` | The original project's cities, kept as examples |

## Data and credits

- **Streets, water, parks and building parts:** © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), Open Database License
- **Buildings and the lake outline:** [Overture Maps Foundation](https://overturemaps.org/), Open Database License
- **Aircraft:** [adsb.fi](https://adsb.fi), for personal, non-commercial use, and [adsb.lol](https://adsb.lol), Open Database License
- **Terrain:** [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) on AWS Open Data

Data keeps its own licenses. [DATA_LICENSES.md](DATA_LICENSES.md) covers the original project's sources, including the shared feeds that Chicago may use later.

## License

The code is under the [MIT license](LICENSE), © 2026 Living Boston contributors.

Living Chicago is an independent project. It is not affiliated with or endorsed by the City of Chicago, the CTA, Metra or any data provider. Not for navigation or safety decisions.
