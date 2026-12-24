#!/bin/sh
# Chicago's recipe: the worldwide one plus what Chicago needs (see bake/prepare.py). Run with: npm run bake
# Downloads stay in .geo/chicago; what is derived from them goes to .geo/chicago/work and is made afresh each time.
# BAKE_WORKERS sets how many processes build tiles (2 suits a 16 GB Mac, since each holds its own copy of the data).
set -e
: "${ROOT:?run this with: npm run bake}"; cd "$ROOT"; B=tools/bake; C=cities/$CITY; K=$G/work
export BAKE_WORKERS="${BAKE_WORKERS:-2}"
mkdir -p "$G/osm" "$G/overture" "$G/ras" "$G/misc" "$OUT" "$K/osm" "$K/overture" "$K/ras" "$ROOT/data"
V=$ROOT/.geo/venv-world; PY=$V/bin/python
[ -f "$V/.ready" ] || { uv venv -q --clear --python 3.12 "$V"; uv pip install -q --python "$PY" -r $B/requirements.txt; touch "$V/.ready"; }

# Python from python.org comes to a Mac without certificates, and every https download then fails: use certifi's.
[ -n "$SSL_CERT_FILE" ] || { SSL_CERT_FILE=$("$PY" -m certifi); export SSL_CERT_FILE; }

# When the bounds in city.json change, drop everything that was cut to the old ones (not the big OpenStreetMap file).
NOW=$("$PY" -c "import json; c=json.load(open('$C/city.json')); print(json.dumps([c['center'], c['bounds']], sort_keys=True))")
if [ -f "$G/bounds.txt" ] && [ "$(cat "$G/bounds.txt")" != "$NOW" ]; then
  echo "bounds changed: clearing the old cut"
  rm -f "$G"/overture/*.parquet "$G/osm/layers.pkl" "$G/ras/dtm10f.npy"
  for d in g f b m l t; do rm -rf "${OUT:?}/$d"; done
fi
printf '%s\n' "$NOW" > "$G/bounds.txt"

get() { [ -s "$2" ] || { echo "downloading $1"; curl -fSL --retry 3 -o "$2.part" "$1" && mv "$2.part" "$2"; }; }
cfg() { "$PY" -c "import json; v=json.load(open('$C/bake.json')).get('$1') or []; print('\n'.join([v] if isinstance(v, str) else v))"; }
get "$(cfg osm)" "$G/osm/region.osm.pbf"
i=0; cfg gtfs | while read -r u; do [ -n "$u" ] || continue; get "$u" "$G/misc/gtfs_$i.zip" || echo "could not fetch $u; its lines will be missing"; i=$((i + 1)); done
# buildings are written first and water last, so check both
[ -s "$G/overture/water.parquet" ] && [ -s "$G/overture/building.parquet" ] || "$PY" $B/fetch_overture.py "$G/overture"
[ -s "$G/osm/layers.pkl" ] || "$PY" $B/osm_extract.py "$G/osm/region.osm.pbf" "$G/osm/layers.pkl"
[ -s "$G/ras/dtm10f.npy" ] || "$PY" $B/fill_dtm.py "$G/ras"

rm -rf "$K/misc"; ln -s "$G/misc" "$K/misc"
"$PY" "$C/bake/prepare.py" "$G" "$K" "$ROOT/$B/bake.py"
"$PY" "$K/bake_chicago.py" "$K" "$OUT"
"$PY" $B/shore.py "$K" "$OUT"
"$PY" $B/shapes.py "$K" "$OUT"
"$PY" $B/codec.py "$OUT"
echo "$CITY baked into $OUT"
