# Chicago, Phase 1: static downtown

Put this folder at `cities/chicago` in your fork of living-boston. No engine file is changed.

    printf 'CITY=chicago\nDISABLE_ADAPTERS=.\n' >> .env
    npm install
    npm run bake
    npm run dev        # http://localhost:5173

- `city.json`: centre, area (12 x 12 km), saved views. Change `bounds` and bake again to grow the city; old cuts are cleared for you.
- `bake.json`: the map extract, landmark materials, and `open`: rivers and harbors drawn at lake level.
- `bake.sh`, `bake/prepare.py`: heights counted from the lake (176 m), Lake Michigan, tower setbacks, a 600 m height limit.
- `BAKE_WORKERS=3 npm run bake` uses more processes; 2 is the default, for a 16 GB Mac.

Later, live feeds must subtract the same 176 m: set the airport's `groundM` and `geoidM` with that in mind, and report the
lake gauge as metres above 176.0 m (IGLD 1985).

Before publishing the site, keep the OpenStreetMap and Overture attribution visible (see DATA_LICENSES.md).
