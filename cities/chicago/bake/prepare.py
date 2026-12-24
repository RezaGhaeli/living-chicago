"""What Chicago needs between the downloads and the bake:  prepare.py <downloads> <work> <tools/bake/bake.py>

1. Heights are counted from the lake. The engine draws open water at 0 m; Lake Michigan's chart datum is 176.0 m.
2. Lake Michigan becomes the open water ('ocean') of the bake, taken from Overture. So do the river and harbors named in
   bake.json "open", which lie within about a metre of the lake; the bake would otherwise set them near street level.
3. Towers with setbacks are built from their OpenStreetMap parts, not as one block of the full height.
4. A copy of the engine's bake is used with a 600 m limit on heights (it has 120) and BAKE_WORKERS processes.
The downloads are only read, so this can run any number of times."""
import json, os, pickle, re, sys
import duckdb, numpy as np, shapely
from shapely import STRtree
from shapely.geometry import box
from geo import CITY_DIR, S, W, N, E, inv, to_local

LAKE_M = 176.0
G, K, BAKE = sys.argv[1:4]
con = duckdb.connect()
frame = box(W - 0.02, S - 0.02, E + 0.02, N + 0.02)
def table(name): r = con.execute(f"select * from read_parquet('{G}/overture/{name}.parquet')"); return [d[0] for d in r.description], r.fetchall()
def num(s): m = re.search(r'\d+(\.\d+)?', str(s or '')); return float(m.group(0)) if m else None
def metres(s):
    v = num(s); return v * 0.3048 if v and re.search(r"ft|feet|'", str(s)) else v

# 1. terrain
d = np.load(f'{G}/ras/dtm10f.npy') - LAKE_M
np.save(f'{K}/ras/dtm10f.npy', d.astype('f4'))
print(f'terrain: {d.min():.1f} to {d.max():.1f} m from the lake', flush=True)

# 2. the lake
cols, rows = table('water'); iw, isub, iname = cols.index('wkb'), cols.index('subtype'), cols.index('name')
out, lake = [], []
for r in rows:
    r = list(r); g = shapely.from_wkb(bytes(r[iw])); g = g if g.is_valid else g.buffer(0)
    if 'lake michigan' in (r[iname] or '').lower() or (r[isub] == 'lake' and g.area > 0.1):
        g = g.intersection(frame)
        if g.is_empty: continue
        r[isub] = 'ocean'; r[iw] = shapely.to_wkb(g); lake.append(g)
    out.append(r)
if not lake: sys.exit('Lake Michigan was not found in the Overture water data: the city would have no lake. Stopping.')
L = pickle.load(open(f'{G}/osm/layers.pkl', 'rb')); before = len(L['water'])
def outward(c): lo, la = inv(c[:, 0], c[:, 1]); return np.column_stack([lo, la])
OPEN = re.compile('|'.join(json.load(open(os.path.join(CITY_DIR, 'bake.json'), encoding='utf8')).get('open') or ['(?!)']), re.I)
opened = [w for w in L['water'] if OPEN.search(w[2])]
for k, w in enumerate(opened):
    r = [None] * len(cols); r[cols.index('id')] = f'open-{k}'; r[isub] = 'ocean'; r[iname] = w[2]; r[iw] = shapely.to_wkb(shapely.transform(w[0], outward)); out.append(r)
con.execute(f"create table w as select * from read_parquet('{G}/overture/water.parquet') limit 0")
con.executemany(f"insert into w values ({','.join('?' * len(cols))})", out)
con.execute(f"copy w to '{K}/overture/water.parquet' (format parquet)")
lake = to_local(shapely.union_all(lake)); shapely.prepare(lake)
L['water'] = [w for w in L['water'] if not OPEN.search(w[2]) and 'Lake Michigan' not in w[2] and not (w[0].area > 5e6 and w[0].intersection(lake).area > w[0].area / 2)]
pickle.dump(L, open(f'{K}/osm/layers.pkl', 'wb'), protocol=5)
print(f'lake: {lake.area / 1e6:.0f} km2 of Lake Michigan; {before - len(L["water"]) - len(opened)} duplicate outlines dropped. At lake level too: {", ".join(sorted({w[2] for w in opened})) or "nothing"}', flush=True)

# 3. building parts
parts = []
for g, t in L['part']:
    if t.get('building:part') == 'no': continue
    lv = num(t.get('building:levels')); h = metres(t.get('height')) or (lv * 3.2 + 1.2 if lv else None)
    if h and g.area >= 12: parts.append((g, h))
cols, rows = table('building'); ix = {c: i for i, c in enumerate(cols)}
tree = STRtree([p[0] for p in parts]) if parts else None
out, made, split = [], 0, 0
for r in rows:
    g = to_local(shapely.from_wkb(bytes(r[ix['wkb']]))); mine = []
    if tree is not None and g.area >= 100:
        g = g if g.is_valid else g.buffer(0)
        mine = [parts[k] for k in tree.query(g, predicate='intersects') if parts[k][0].intersection(g).area > 0.6 * parts[k][0].area]
    # only when the parts describe the building fully: they cover its outline and reach its height
    if not mine or shapely.union_all([p for p, _ in mine]).intersection(g).area < 0.75 * g.area or max(h for _, h in mine) < 0.8 * (r[ix['height']] or 0):
        out.append(r); continue
    split += 1
    for n, (p, h) in enumerate(mine):
        q = list(r); q[ix['height']] = h; q[ix['wkb']] = shapely.to_wkb(shapely.transform(p, outward)); q[ix['id']] = f"{r[ix['id']]}-{n}"; out.append(q); made += 1
con.execute(f"create table b as select * from read_parquet('{G}/overture/building.parquet') limit 0")
con.execute('begin')
for k in range(0, len(out), 1000):
    c = out[k:k + 1000]; con.execute('insert into b values ' + ','.join(['(' + ','.join('?' * len(cols)) + ')'] * len(c)), [v for r in c for v in r])
con.execute('commit')
con.execute(f"copy b to '{K}/overture/building.parquet' (format parquet)")
tall = sorted(((r[ix['height']], r[ix['name']]) for r in out if r[ix['height']]), key=lambda x: -x[0])[:200]
seen = []
for h, n in tall:
    if n and n not in [s[1] for s in seen]: seen.append((h, n))
print(f'buildings: {len(rows)}, of which {split} made from {made} parts. Tallest: ' + ', '.join(f'{n} {h:.0f} m' for h, n in seen[:6]), flush=True)

# 4. the engine's bake, with Chicago's two numbers
s = open(BAKE, encoding='utf8').read()
for old, new in (('np.clip(h, 2.6, 120)', 'np.clip(h, 2.6, 600)'), ('ncpu = min(16, max(4, (os.cpu_count() or 8) - 1))', "ncpu = int(os.environ.get('BAKE_WORKERS') or 2)")):
    if s.count(old) != 1: sys.exit(f'tools/bake/bake.py has changed: "{old}" is not there once. Update cities/chicago/bake/prepare.py.')
    s = s.replace(old, new)
open(f'{K}/bake_chicago.py', 'w', encoding='utf8').write(s)
