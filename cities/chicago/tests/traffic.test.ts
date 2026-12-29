import { describe, expect, it } from 'vitest';
import { CITY } from '../../../shared/city.ts';
import { tile } from './_tile.ts';

describe.skipIf(CITY.id !== 'chicago')('Chicago traffic', async () => {
  const { default: feeds, spend, tilesFor, FLOW_MONTH } = await import('../adapters/roads/traffic.ts');
  const make = (over: object = {}) => { const kv: Record<string, any> = {}, got: any = { calls: [] }; return { got, kv, ctx: { secret: () => 'k', cacheGet: (k: string) => kv[k], cacheSet: (k: string, v: any) => { kv[k] = v; }, setEntities: (e: any) => { got.entities = e; }, setEvents: (e: any) => { got.events = e; }, log() {}, ...over } as any }; };
  it('reads speeds and closures, and counts what it asks for', async () => {
    const m = make(); m.ctx.buffer = async (u: string) => { m.got.calls.push(u); return u.includes('/11/525/761.pbf') ? tile([{ pts: [[500, 500], [900, 900]], type: 'Motorway', level: 0.3 }, { pts: [[1500, 500], [1900, 700]], type: 'Major road', level: 1, closed: true }]) : tile([]); };
    await feeds[0].poll!(m.ctx); const [a, b] = m.got.entities.sort((p: any, q: any) => q.props.ratio - p.props.ratio);
    expect(a.props.ratio).toBe(0.3); expect(a.props.status).toBe('30% of free-flow speed'); expect(b.props.status).toBe('Closed');
    expect(a.lat).toBeGreaterThan(CITY.bounds.south); expect(a.lat).toBeLessThan(CITY.bounds.north);
    expect(m.got.calls.length).toBe(tilesFor(11).length); expect(m.kv.used.n).toBe(tilesFor(11).length);
  });
  it('fits the free allowance all month, and stops before passing it', () => {
    expect(tilesFor(11).length * (31 * 24 * 60 / 8)).toBeLessThan(FLOW_MONTH);
    const m = make(), jan = new Date('2027-01-31T12:00:00Z'); spend(m.ctx, 90, 100, jan); expect(() => spend(m.ctx, 20, 100, jan)).toThrow(/free allowance/); spend(m.ctx, 20, 100, new Date('2027-02-01T12:00:00Z')); expect(m.kv.used.n).toBe(20);
  });
  it('turns incidents into closures and crashes', async () => {
    const m = make({ json: async () => ({ incidents: [{ type: 'Feature', geometry: { type: 'LineString', coordinates: [[-87.63, 41.88], [-87.631, 41.881], [-87.632, 41.882]] }, properties: { id: 'x', iconCategory: 1, delay: 720, roadNumbers: ['I-90'], from: 'Ohio St', to: 'Lake St', events: [{ description: 'Crash' }] } }] }) });
    await feeds[1].poll!(m.ctx); expect(m.got.events[0]).toMatchObject({ kind: 'crash', title: 'Crash on I-90, about 12 min delay' });
  });
});
