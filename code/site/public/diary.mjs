// The days of a whole table of records (trail-pedro-ii-days.json, built by tools/montar_dias_pedro.py): what is written of a day and where, his stays, how many days at each place.
// No page and no map here, only the reckoning. Tests: tests/js/diary.test.mjs.
import { dayNo } from './daylogic.mjs'
import { clock } from './hours.mjs'
const BRIDGE = 7          // days without a word that do not end a stay, when the next word is from the same place

export function diaryOf(file, lang) {
  const by = new Map(), key = (p) => p.n.en + '|' + p.c.join()
  const read = (r) => { const p = file.places[r.p], s = file.sources[r.s], t = file.types[r.t]
    return { row: r.row, day: r.d || r.a, end: r.d || r.b, minutes: r.u ?? null, hour: r.u == null ? '' : clock(r.u), until: r.w == null ? '' : clock(r.w), place: p.n[lang], how: p.how, c: p.c, key: p.c && key(p), assumed: !!(r.d ? r.a : r.as),          // a and b are the span of a record without a day
     
      kind: t[lang], k: t.k, source: s.short[lang], url: s.url, page: r.g ?? null, late: !!s.late, lang: s.l || 'pt', other: r.o || s.other || 0, q: r.q, say: r.say, did: r.did?.[lang] || (lang === 'en' && typeof r.did === 'string' ? r.did : ''), doubt: r.doubt?.[lang] || '', note: [r.note, r.more].filter((k) => k != null).map((k) => file.notes[k][lang]).join(' '), soft: !!r.soft, taken: !!r.e, from: r.from || '' } }          // taken: the entry names no place; from: the day of the entry it is carried over from
  for (const r of file.rows) { if (!by.has(r.d)) by.set(r.d, []); by.get(r.d).push(read(r)) }
  const spans = (file.loose || []).map(read), loose = (d) => spans.filter((r) => r.day <= d && d <= r.end)          // a month or some years, and no day
  const list = [...by.keys()].sort(), on = (d) => by.get(d) || []
  const places = (d) => { const m = new Map(); for (const r of on(d)) if (r.c) { if (!m.has(r.key)) m.set(r.key, { key: r.key, name: r.place, c: r.c, how: r.how, rows: [] }); m.get(r.key).rows.push(r) } return [...m.values()].map((p) => ({ ...p, sure: p.rows.some((r) => !r.soft) })) }
  const known = (d) => { const w = on(d).filter((r) => r.c), sure = w.filter((r) => !r.soft); return !w.length ? null : !sure.length ? 'unsure' : sure.every((r) => r.taken) ? 'assumed' : 'recorded' }          // unsure: planned, or his presence not said, which is no day known
  // his way on a day: not where he is only thought to have been, and not the middle of a town when spots in that town are told
  const spotIn = (r, x) => r.how === 'town' && x.how === 'near' && x.say.startsWith(r.say.split(/[:([]/)[0].trim())
  const path = (d) => on(d).filter((r) => r.c).filter((r, _, w) => (!r.soft || w.every((x) => x.soft)) && !w.some((x) => !x.soft && spotIn(r, x))).filter((r, i, w) => !i || w[i - 1].key !== r.key).map((r) => r.c)
  const base = (d) => { const w = on(d).filter((r) => r.c && !r.soft), land = w.filter((r) => r.how !== 'sea'); return w.find((r) => r.k === 'stay') || land[land.length - 1] || w[w.length - 1] || null }
  const stays = [], towns = new Map()
  for (const d of list) {
    const b = base(d), s = stays[stays.length - 1]
    if (b && s && s.key === b.key && dayNo(d) - dayNo(s.b) <= BRIDGE + 1) { s.silent += dayNo(d) - dayNo(s.b) - 1; s.b = d; s.days++ }
    else if (b) stays.push({ a: d, b: d, key: b.key, name: b.place, c: b.c, how: b.how, days: 1, silent: 0 })
    for (const p of places(d)) if (p.how !== 'sea' && p.rows.some((r) => !r.soft)) { const t = towns.get(p.key), k = +p.rows.every((r) => r.soft || r.taken); if (t) { t.days++; t.taken += k; t.last = d } else towns.set(p.key, { key: p.key, name: p.name, c: p.c, days: 1, taken: k, first: d, last: d }) }
  }
  const visits = (key) => { const out = []          // the days recorded at a place, gathered into runs
    for (const d of list) if (places(d).some((p) => p.key === key && p.rows.some((r) => !r.soft))) { const v = out[out.length - 1]; if (v && dayNo(d) - dayNo(v.b) <= BRIDGE + 1) { v.b = d; v.days++ } else out.push({ a: d, b: d, days: 1 }) }
    return out }
  const stayOf = (d) => stays.find((s) => s.a <= d && d <= s.b) || null
  // the stays that begin in a span, gathered by month, but for those the caller tells in another way
  const months = (a, b, skip = () => false) => { const out = []
    for (const s of stays) if (s.a >= a && s.a <= b && !skip(s)) { const year = +s.a.slice(0, 4), month = +s.a.slice(5, 7), m = out[out.length - 1]
      if (m && m.year === year && m.month === month) m.stays.push(s); else out.push({ year, month, stays: [s] }) }
    return out }
  return { spans, loose, stayOf, visits, months, has: (d) => by.has(d), on, places, known, path, base, before: (d) => list.findLast((x) => x < d) ?? null, after: (d) => list.find((x) => x > d) ?? null, first: list[0], last: list[list.length - 1],
    stays, between: (a, b) => stays.filter((s) => s.a <= b && s.b >= a), towns: [...towns.values()].sort((a, b) => b.days - a.days || (a.first < b.first ? -1 : 1)), count: list.length, taken: list.filter((d) => known(d) === 'assumed').length, rows: file.rows.length, all: () => [...list.flatMap(on), ...spans] }
}
