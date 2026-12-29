/** Writes a small vector tile of road lines in TomTom's layout, for tests. */
const vi = (n: number): number[] => { const o = []; while (n > 127) { o.push((n & 127) | 128); n = Math.floor(n / 128); } o.push(n); return o; };
const len = (f: number, b: number[]) => [...vi((f << 3) | 2), ...vi(b.length), ...b], str = (s: string) => [...Buffer.from(s)], zz = (n: number) => (n < 0 ? -2 * n - 1 : 2 * n);
export type Road = { pts: [number, number][]; type: string; level: number; closed?: boolean };
export function tile(roads: Road[]): Buffer {
  const keys = ['road_type', 'traffic_level', 'road_closure'], vals: number[][] = [], feats: number[] = [];
  for (const r of roads) {
    const d = Buffer.alloc(8); d.writeDoubleLE(r.level); const tags = [0, vals.push(len(1, str(r.type))) - 1, 1, vals.push([(3 << 3) | 1, ...d]) - 1]; if (r.closed) tags.push(2, vals.push([(7 << 3) | 0, 1]) - 1);
    const [a, ...rest] = r.pts; let [x, y] = a; const g = [(1 << 3) | 1, zz(x), zz(y), (rest.length << 3) | 2]; for (const [p, q] of rest) { g.push(zz(p - x), zz(q - y)); x = p; y = q; }
    feats.push(...len(2, [...len(2, tags.flatMap(vi)), (3 << 3) | 0, 2, ...len(4, g.flatMap(vi))]));
  }
  return Buffer.from(len(3, [...len(1, str('Traffic flow')), ...feats, ...keys.flatMap((k) => len(3, str(k))), ...vals.flatMap((v) => len(4, v)), (5 << 3) | 0, ...vi(4096), (15 << 3) | 0, 2]));
}
