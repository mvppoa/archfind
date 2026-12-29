
import { MONTHS as MONTHS_IN, WEEKDAYS as WEEKDAYS_IN, language, tr } from './lang.mjs'

export const fold = (s) => String(s).toLowerCase().replace(/æ/g, 'ae').replace(/[ðþ]/g, 'th').normalize('NFKD').replace(/[\u0300-\u036f]/g, '')
  .replace(/ae/g, 'e').replace(/k/g, 'c').replace(/y/g, 'i').replace(/[^a-z\u3400-\u9fff]+/g, ' ').replace(/\b(e?a)thel/g, 'ethel').replace(/\balf/g, 'elf')
  .replace(/(.)\1+/g, '$1').trim()

export function search(people, typed, limit = Infinity) {
  const q = fold(typed)
  if (!q) return people.slice(0, limit)
  const rank = (p) => { const names = [p.name, ...(p.also || [])].map(fold)
    if (names.some((n) => n.split(' ').some((w) => w.startsWith(q)) || n.startsWith(q))) return 0
    if (names.some((n) => n.includes(q))) return 1
    return fold(p.role || '').includes(q) ? 2 : 9 }
  return people.map((p, i) => [rank(p), i, p]).filter((x) => x[0] < 9).sort((a, b) => a[0] - b[0] || a[1] - b[1]).slice(0, limit).map((x) => x[2])
}

const div = (a, b) => Math.floor(a / b)
let today = false
export const setCalendar = (name) => { today = name === 'gregorian' }
let shift = 0
export const setYearShift = (n) => { shift = n || 0 }
export const yearName = (y) => { const v = Number(y) - shift; return !shift ? String(v) : v > 0 ? tr('AD {n}', { n: v }) : tr('{n} BC', { n: 1 - v }) }
export const realDay = (iso) => { if (!shift) return iso; const y = Number(iso.slice(0, 4)) - shift; return (y < 0 ? '-' : '') + String(Math.abs(y)).padStart(4, '0') + iso.slice(4) }
export function dayNo(iso) {
  const [y, m, d] = iso.split('-').map(Number), a = div(14 - m, 12), yy = y + 4800 - a, mm = m + 12 * a - 3
  return d + div(153 * mm + 2, 5) + 365 * yy + div(yy, 4) + (today ? div(yy, 400) - div(yy, 100) - 32045 : -32083)
}
export function isoOf(n) {
  const h = today ? div(4 * (n + 32044) + 3, 146097) : 0, c = today ? n + 32044 - div(146097 * h, 4) : n + 32082, d = div(4 * c + 3, 1461), e = c - div(1461 * d, 4), m = div(5 * e + 2, 153)
  const pad = (v, k) => String(v).padStart(k, '0')
  return `${pad(100 * h + d - 4800 + div(m, 10), 4)}-${pad(m + 3 - 12 * div(m, 10), 2)}-${pad(e - div(153 * m + 2, 5) + 1, 2)}`
}
export const addDays = (iso, n) => isoOf(dayNo(iso) + n)
export const weekday = (iso) => WEEKDAYS_IN[language()][dayNo(iso) % 7]
export const days = (n) => n === 1 ? tr('{n} day', { n }) : tr('{n} days', { n })
export const records = (n) => n === 1 ? tr('{n} record', { n }) : tr('{n} records', { n })
export const sunday = (iso) => dayNo(iso) % 7 === 6
export const monthName = (m) => MONTHS_IN[language()][m - 1]
export const dayMonth = (iso) => { const [, m, d] = iso.split('-').map(Number), l = language(); return l === 'zh' ? `${m}月${d}日` : `${d}${d === 1 ? { pt: 'º', fr: 'er' }[l] || '' : ''}${l === 'pt' ? ' de' : ''} ${monthName(m)}` }
export const monthYear = (iso) => language() === 'zh' ? `${yearName(iso.slice(0, 4))}${Number(iso.slice(5, 7))}月` : `${monthName(Number(iso.slice(5, 7)))}${language() === 'pt' ? ' de' : ''} ${yearName(iso.slice(0, 4))}`
export const words = (iso) => language() === 'zh' ? `${yearName(iso.slice(0, 4))}${dayMonth(iso)}` : `${dayMonth(iso)}${language() === 'pt' ? ' de' : ''} ${yearName(iso.slice(0, 4))}`

export function share(n, total) {
  if (n >= total) return 'all'
  const gcd = (a, b) => b ? gcd(b, a % b) : a, g = gcd(n, total)
  if (total / g <= 20) return `${n / g} in ${total / g}`
  const p = Math.round(100 * n / total)
  return p < 1 ? 'under 1 in 100' : `about ${p} in 100`
}

export function dayInfo(days, iso) {
  const chain = days.chains.find((c) => c.first <= iso && iso <= c.last) || null
  const states = chain ? (chain.days[iso] || []).map(([kind, a, b, n]) => ({ kind, a, b, n, total: chain.total })) : []
  return { chain, states, seg: days.segments.find((s) => s.a <= iso && iso <= s.b) || null }
}

export function tightest(recs, iso) {
  const held = recs.filter((r) => r.lo <= iso && iso <= r.hi)
  return held.length ? held.reduce((a, b) => dayNo(b.hi) - dayNo(b.lo) < dayNo(a.hi) - dayNo(a.lo) ? b : a) : null
}

export const toCsv = (rows) => rows.map((r) => r.map((c) => { const s = c == null ? '' : String(c); return /[",\r\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s }).join(',') + '\r\n').join('')

export function easter(y) {
  if (today) {
    const a = y % 19, b = div(y, 100), c = y % 100, h = (19 * a + b - div(b, 4) - div(b - div(b + 8, 25) + 1, 3) + 15) % 30, l = (32 + 2 * (b % 4) + 2 * div(c, 4) - h - c % 4) % 7, n = h + l - 7 * div(a + 11 * h + 22 * l, 451) + 114
    return `${String(y).padStart(4, '0')}-${String(div(n, 31)).padStart(2, '0')}-${String(n % 31 + 1).padStart(2, '0')}`
  }
  const d = (19 * (y % 19) + 15) % 30, e = (2 * (y % 4) + 4 * (y % 7) - d + 34) % 7, n = d + e + 114
  return `${String(y).padStart(4, '0')}-${String(div(n, 31)).padStart(2, '0')}-${String(n % 31 + 1).padStart(2, '0')}`
}
const NTH = ['', 'second', 'third', 'fourth', 'fifth', 'sixth', 'seventh', 'eighth']
export function churchDay(iso) {
  const n = dayNo(iso) - dayNo(easter(Number(iso.slice(0, 4))))
  const k = div(n, 7), nth = { en: NTH[k], pt: `${k + 1}ª`, fr: `${k + 1}e` }[language()]
  return n === 0 ? tr('Easter Day') : n > 0 && n < 7 ? tr('Easter week') : n >= 7 && n < 56 ? tr('{n} week after Easter', { n: nth }) : ''
}

export function parseDay(typed) {
  if (shift) {
    const t = String(typed).trim(), z = t.match(/^(?:公元)?前\s*(\d{1,4})年?(?:\s*(\d{1,2})月(?:\s*(\d{1,2})日)?)?$/), e = t.match(/^(.*?)(\d{1,4})\s*b\.?\s*c\.?e?\.?$/i), real = (n) => String(1 - n + shift).padStart(4, '0'), two = (v) => String(v ?? 1).padStart(2, '0'), n = Number((z || e)?.[z ? 1 : 2])
    if ((z || e) && (n < 1 || n > shift)) return null
    if (z) typed = `${real(z[1])}-${two(z[2])}-${two(z[3])}`; else if (e) typed = e[1] + real(e[2]); else if (!/^\d{4}-\d{1,2}-\d{1,2}$/.test(t)) return null
  }
  const plain = (x) => x.normalize('NFKD').replace(/[\u0300-\u036f]/g, '')
  const s = plain(String(typed).toLowerCase().replace(/^\s*1(º|er)(?=\s)/, '1')).replace(/\bde\b/g, ' ').replace(/\s+/g, ' ').trim()
  let m = s.match(/^(\d{1,4})-(\d{1,2})-(\d{1,2})$/), y, mo, d
  if (m) [y, mo, d] = [m[1], m[2], m[3]].map(Number)
  else if ((m = s.match(/^(?:(\d{1,2})\s+)?(?:([a-z]{3,})\.?\s+)?(\d{3,4})$/))) {
    if (m[1] && !m[2]) return null
    y = Number(m[3]); d = Number(m[1] || 1); mo = !m[2] ? 1 : [language(), 'en'].map((l) => MONTHS_IN[l].findIndex((x) => plain(x.toLowerCase()).startsWith(m[2])) + 1).find((x) => x) || 0
  } else return null
  if (!y || mo < 1 || mo > 12 || d < 1) return null
  const iso = `${String(y).padStart(4, '0')}-${String(mo).padStart(2, '0')}-${String(d).padStart(2, '0')}`
  return isoOf(dayNo(iso)) === iso ? iso : null
}

export const guessKind = (rule, daysOff) => rule === 'that year' ? 'a record of the same year' : rule === 'court' ? 'a charter of that year, court assumed'
  : daysOff <= 31 ? 'the nearest record, within a month' : daysOff <= 366 ? 'the nearest record, within a year' : 'the nearest record, more than a year away'

export const errorFor = (by, kind, iso) => by.find((b) => b.rule === kind && (!b.from || iso >= b.from) && (!b.to || iso <= b.to))

const NOT_ON_RECORD = { guess: 'Day estimated', later: 'Day from later books', open: 'Day not in the words' }
export const dayTag = (rows) => { const k = rows.map((r) => NOT_ON_RECORD[r.set || r.how]); return k.length && k.every(Boolean) ? k[0] : null }
export const spanDays = (r) => dayNo(r.hi) - dayNo(r.lo) + 1

export function sameDay(states, records) {
  const out = states.map((s) => ({ ...s }))
  records.forEach((r, i) => {
    if (!i || r.least !== 0 || r.most !== 0) return
    const a = out.find((s) => s.kind === 'at' && s.a === records[i - 1].id), b = out.find((s) => s.kind === 'at' && s.a === r.id)
    if (a && b) { b.n -= a.n; a.then = r.id }
  })
  return out.filter((s) => s.n > 0)
}

export function present(s, people, lead) {
  const by = (x) => x.stop ? x.stop === s.id : !!(x.c && s.c && x.lo <= s.hi && s.lo <= x.hi && spanDays(x) <= 62 && Math.hypot((x.c[0] - s.c[0]) * Math.cos(s.c[1] * Math.PI / 180), x.c[1] - s.c[1]) < 0.05)
  return people.filter((p) => p.id !== lead).flatMap((p) => { const x = p.seen.find(by); return x ? [{ id: p.id, name: p.name, what: x.what || '' }] : [] })
}


const asks = (hash, key) => new URLSearchParams(String(hash).replace(/^#/, '')).get(key) || null
export const askedTrail = (hash) => asks(hash, 'trail')
export const askedLanguage = (hash) => asks(hash, 'lang')
export const pickTrail = (trails, asked) => { const t = trails.find((x) => x.id === asked); return trails.find((x) => x.id === t?.part_of) || t || trails.find((x) => x.id === 'alfred') }
export const otherTrail = (hash, shown) => { const t = askedTrail(hash); return !!t && t !== shown }
export function trailNote(trails, asked, shown, name) {
  if (!asked || asked === shown) return ''
  const t = trails.find((x) => x.id === asked)
  if (t?.part_of === shown) return ''
  return t ? `The trail of ${t.person} has no day view. This is the day view of ${name}.`
    : `The address asks for a trail named “${asked.slice(0, 40)}”. No trail of that name is here, so this is the day view of ${name}.`
}

export const dayRange = (D) => [D.first || D.born, D.last || D.died]
export const nearest = ({ hours, spots, points }) => hours || spots > 1 ? 13.4 : points > 1 ? 10.2 : 8.6
export const clampDay = (iso, [first, last]) => iso < first ? first : iso > last ? last : iso
export function opening(D, lead, known) {
  const who = (D.start?.who || [lead, 'danish-army']).filter(known)
  return { day: clampDay(D.start?.day || '0878-05-06', dayRange(D)), who: who.length ? who : [lead] }
}

export function readDayHash(hash, range, known) {
  const h = new URLSearchParams(String(hash).replace(/^#/, '')), out = {}, d = h.get('day') && parseDay(h.get('day'))
  if (d) out.day = clampDay(d, range)
  const who = [...new Set((h.get('who') || '').split(',').filter(known))].slice(0, 4)
  if (who.length) out.who = who
  if (/^\d{1,2}:\d{2}$/.test(h.get('h') || '')) out.h = h.get('h')
  if (['life', 'year', 'months', 'days', 'hours'].includes(h.get('zoom'))) out.zoom = h.get('zoom')
  if (['map', 'table', 'story', 'finds'].includes(h.get('view'))) out.view = h.get('view')
  if (out.view === 'finds' && /^[a-z0-9-]+$/.test(h.get('find') || '')) out.find = h.get('find')
  return out
}
export const dayHash = ({ trail, lang, day, h, who, zoom, view, find }) => '#' + [['trail', trail], ['lang', lang], ['day', day], ['h', h], ['who', (who || []).join(',')], ['zoom', zoom], ['view', view], ['find', view === 'finds' && find]]
  .filter(([, v]) => v).map(([k, v]) => `${k}=${v}`).join('&')

export function dayExamples(iso) { const [y, m, d] = iso.split('-').map(Number), two = (v) => String(v).padStart(2, '0'); return shift ? `${words(iso)}, ${monthYear(iso)}, ${yearName(y)}` : `${words(iso)}, ${monthYear(iso)}, ${y}${language() === 'en' ? ' or' : ','} ${y}-${two(m)}-${two(d)}` }


const DISC = 13
export function placeLabels(marks) {
  const over = (a, b) => Math.max(0, Math.min(a[0] + a[2], b[0] + b[2]) - Math.max(a[0], b[0])) * Math.max(0, Math.min(a[1] + a[3], b[1] + b[3]) - Math.max(a[1], b[1]))
  const square = (m, r) => [m.x - r, m.y - r, 2 * r, 2 * r], sum = (list, f) => list.reduce((n, b) => n + f(b), 0), numbered = marks.filter((m) => !m.mid && !m.fixed)
  const placed = marks.filter((m) => m.fixed).map((m) => [m.x - m.fixed[0] / 2, m.y - m.fixed[1] / 2, ...m.fixed]), out = marks.map(() => null)
  const order = marks.map((m, i) => i).filter((i) => marks[i].w).sort((a, b) => !!marks[b].own - !!marks[a].own || (marks[a].rank || 0) - (marks[b].rank || 0))
  for (const i of order) {
    const a = marks[i], g = a.r + 5, others = numbered.filter((b) => b !== a)
    const sides = Object.entries({ ...(a.mid ? { c: [a.x - a.w / 2, a.y - a.h / 2] } : {}), e: [a.x + g, a.y - 9], s: [a.x - a.w / 2, a.y + g - 2], w: [a.x - g - a.w, a.y - 9], n: [a.x - a.w / 2, a.y - g - a.h + 2] }).map(([side, [x, y]], k) => { const box = [x, y, a.w, a.h]
      return { side, box, free: !sum(placed, (b) => over(box, b)) && !sum(others, (b) => over(box, square(b, Math.min(b.r, DISC)))),
        cost: 40 * k + 3 * sum(others, (b) => over(box, square(b, b.r))) + 2 * sum(placed, (b) => over(box, b)) } })
    const free = sides.filter((s) => s.free), best = (free.length ? free : a.own ? sides : []).reduce((p, s) => !p || s.cost < p.cost ? s : p, null)
    if (best) { out[i] = best.side; placed.push(best.box) }
  }
  return out
}


export const seaMiles = (nm) => Number(nm).toFixed(1)
