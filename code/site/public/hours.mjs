// The hours of a day, for a trail whose source writes them down (T.hours, built by tools/montar_pedro.py): where he is at each minute, on the way
// between two hours or at a place, and whether that is written or worked out. No page and no map here. Tests: tests/js/hours.test.mjs
// H.runs: ways he went without a night ashore between, { id, mode: sea | road | rail | horse, leg, coords }.
// H.marks: { id, iso, u, leave, run, km, c, level, clock, near }, u and leave in minutes of the day by one clock (at sea, clock: ship, by the ship's own), km along the run.
// level: written (the hour is in the source) | day (only the day is; u is then noon) | worked. near: half of the places worked out this way fell within so many km.
// H.own is false where the hours and days are not the person's own words.
import { dayNo } from './daylogic.mjs'

const RAD = Math.PI / 180
const dist = (a, b) => 2 * 6371 * Math.asin(Math.min(1, Math.sqrt(Math.sin((b[1] - a[1]) * RAD / 2) ** 2 + Math.cos(a[1] * RAD) * Math.cos(b[1] * RAD) * Math.sin((b[0] - a[0]) * RAD / 2) ** 2)))
export const clock = (u) => { const t = Math.round(u); return `${String(Math.floor(t / 60)).padStart(2, '0')}:${String(t % 60).padStart(2, '0')}` }
export const readHour = (s) => { const m = /^(\d{1,2}):(\d{2})$/.exec(String(s ?? '').trim()), u = m ? m[1] * 60 + +m[2] : NaN; return m && +m[2] < 60 && u <= 1440 ? u : null }

export function hoursOf(H) {
  const abs = (iso, u) => dayNo(iso) * 1440 + u
  const marks = H.marks.map((m) => ({ ...m, t: abs(m.iso, m.u), out: abs(m.iso, m.leave ?? m.u) })).sort((a, b) => a.t - b.t)
  const runs = H.runs.map((r) => {
    const cum = [0]; for (let i = 1; i < r.coords.length; i++) cum.push(cum[i - 1] + dist(r.coords[i - 1], r.coords[i]))
    const own = marks.filter((m) => m.run === r.id)
    return { ...r, cum, marks: own, from: own[0].t, to: own.at(-1).t }
  })
  const point = (r, km) => { let i = r.cum.findIndex((k) => k >= km); if (i < 0) return r.coords.at(-1); if (i === 0) return r.coords[0]
    const f = (km - r.cum[i - 1]) / (r.cum[i] - r.cum[i - 1] || 1), a = r.coords[i - 1], b = r.coords[i]
    return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f] }
  const cut = (r, a, b) => [point(r, a), ...r.coords.filter((_, i) => r.cum[i] > a && r.cum[i] < b), point(r, b)]
  // the state on a run at a moment inside it: at a mark (until he leaves it), or on the way between two
  const on = (r, t) => {
    const i = r.marks.findLastIndex((m) => m.t <= t), a = r.marks[i], b = r.marks[i + 1]
    if (t <= a.out || !b) return { kind: 'at', mark: a, level: a.level, run: r, km: a.km, c: a.c }
    const km = a.km + (b.km - a.km) * (t - a.out) / (b.t - a.out)
    return { kind: 'way', a, b, level: 'worked', run: r, km, c: point(r, km) }
  }
  const at = (iso, u) => {
    const t = abs(iso, u), r = runs.find((x) => x.from <= t && t <= x.to)
    if (r) return on(r, t)
    const last = marks.filter((m) => m.iso === iso && m.t <= t).at(-1)
    return !last ? { kind: 'none' } : t <= last.out ? { kind: 'at', mark: last, level: last.level, c: last.c } : { kind: 'after', mark: last, level: 'worked', c: last.c }
  }
  const within = (iso) => { const a = abs(iso, 0); return runs.filter((r) => r.from < a + 1440 && r.to > a) }
  return {
    runs, at, within,
    marks: (iso) => marks.filter((m) => m.iso === iso),
    clockOf: (iso) => (marks.some((m) => m.iso === iso && m.clock === 'ship') || within(iso).some((r) => r.marks[0].clock === 'ship') ? 'ship' : ''),
    has: (iso) => marks.some((m) => m.iso === iso) || within(iso).length > 0,
    first: (iso) => { const a = abs(iso, 0), r = H.own !== false && runs.find((x) => x.from <= a && a < x.to); return r ? 0 : (marks.find((m) => m.iso === iso)?.t ?? a) - a },
    passage: (iso) => { const a = abs(iso, 0); return runs.find((r) => r.from <= a && r.to >= a + 1440) || null },          // the way he is on from midnight to midnight
    near: (at) => at.mark ? at.mark.near ?? null : at.a ? at.a.near ?? at.b.near ?? null : null,
    // the ways of a day, cut at an hour: [behind him, before him]
    lines: (iso, u) => {
      const a = abs(iso, 0), t = a + u, past = [], ahead = []
      for (const r of within(iso)) {
        const lo = on(r, Math.max(a, r.from)).km, hi = on(r, Math.min(a + 1440, r.to)).km, k = t <= r.from ? lo : t >= r.to ? hi : Math.min(hi, Math.max(lo, on(r, t).km))
        if (k > lo) past.push({ mode: r.mode, run: r.id, coords: cut(r, lo, k) })
        if (k < hi) ahead.push({ mode: r.mode, run: r.id, coords: cut(r, k, hi) })
      }
      return [past, ahead]
    }
  }
}
