# Chicago's settings and map build

How to run the project is in the [main README](../../README.md).

| File | What it is for |
|---|---|
| `city.json` | Centre, map area (`bounds`), saved views and labels |
| `bake.json` | The map extract, landmark materials, and `open`: rivers and harbors drawn at lake level |
| `bake.sh` | The build steps, run by `npm run bake` |
| `bake/prepare.py` | Heights counted from the lake (176 m), Lake Michigan, tower setbacks, a 600 m height limit |

- After changing `bounds`, run `npm run bake` again. The old cut is cleared for you, and the large map download is kept.
- `BAKE_WORKERS` sets how many processes build the map. The default is 2, for a Mac with 16 GB of memory.
- `datumM` in `city.json` is the lake's height above sea level (176 m, IGLD 1985). Feeds keep true heights above sea level, and the map
  subtracts it when it draws aircraft. A lake gauge should be reported as metres above 176.0 m.
- `airport` is O'Hare, used for runway names. Midway's flights are shown too, without runway names.
