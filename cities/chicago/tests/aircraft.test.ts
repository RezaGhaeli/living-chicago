import { describe, expect, it } from 'vitest';
import { CITY } from '../../../shared/city.ts';

// Aircraft feeds give heights above sea level; Chicago's map counts from the lake, and O'Hare stands about 200 m up.
describe.skipIf(CITY.id !== 'chicago')('Chicago aircraft', () => {
  const FT = 0.3048, plane = (o: object) => ({ hex: 'a00001', flight: 'UAL123', category: 'A3', t: 'B738', gs: 140, seen_pos: 1, ...o });
  const poll = async (list: object[]) => {
    const { default: aircraft } = await import('../../../server/src/adapters/air/aircraft.ts'); let out: any[] = [];
    const ctx: any = { secret: () => undefined, json: async () => ({ now: Date.now(), aircraft: list }), text: async () => '', cacheGet: () => undefined, cacheSet() {}, env() {}, log() {}, setEntities: (e: any[]) => { out = e; } };
    await aircraft.poll(ctx); return out;
  };
  it('keeps true altitudes, corrected for the geoid, and recognises an arrival at O\'Hare', async () => {
    // 3 km east of runway 28C's threshold, on a 3 degree path: about 157 m above the field
    const lon = -87.8918 + 3000 / 82700, gps = (204 + 157 - 34) / FT;
    const [e] = await poll([plane({ lat: 41.9657, lon, alt_geom: gps, track: 270, geom_rate: -700 })]);
    expect(e.alt).toBeGreaterThan(355); expect(e.alt).toBeLessThan(367);
    expect(e.props.runway).toBe('28C');
  });
  it('puts aircraft on the ground at O\'Hare at field height', async () => {
    const [e] = await poll([plane({ lat: 41.978, lon: -87.905, alt_baro: 'ground', gs: 5 })]);
    expect(e.alt).toBe(204); expect(e.props.onGround).toBe(true);
  });
});
