import { fold, search, words, yearName } from './daylogic.mjs'

export function pick(people, { nation, q } = {}) {
  const of = people.filter((p) => !nation || p.nations.includes(nation)), typed = fold(q || '')
  if (!typed) return of
  const found = new Set(search(of, q)); return of.filter((p) => found.has(p) || p.nations.some((n) => fold(n).startsWith(typed)))
}
export function byNation(people, chosen) {
  const groups = new Map()
  for (const p of people) { const n = chosen || p.nations[0]; groups.set(n, [...(groups.get(n) || []), p]) }
  return [...groups].map(([nation, list]) => ({ nation, people: list }))
}

const swap = (x) => ({ ...x, a: x.b, b: x.a, people: x.people.map((p) => ({ ...p, a: p.b, b: p.a, na: p.nb, nb: p.na })), days: x.days.map((d) => ({ ...d, a: d.b, b: d.a, ta: d.tb, tb: d.ta })) })
export const linkOf = (links, a, b) => { const x = links.find((l) => l.a === a && l.b === b), y = !x && links.find((l) => l.a === b && l.b === a); return x || (y ? swap(y) : null) }
export function linksOf(links, id) {
  const all = links.filter((l) => l.a === id || l.b === id).map((l) => { const other = l.a === id ? l.b : l.a, x = linkOf(links, id, other); return { other, ...x, together: x.days.filter((d) => d.kind === 'both').length, named: x.days.filter((d) => d.kind === 'named').length } })
  return all.sort((x, y) => y.together + y.named - x.together - x.named || y.people.length - x.people.length || (x.kin?.near ?? 999) - (y.kin?.near ?? 999) || !!y.both_alive - !!x.both_alive)
}
export const chain = (kin) => kin.steps.map((s) => (s.word ? s.word + ' ' : '') + s.name).join(', ')

export function greatHere(people, links, lead, ids) {
  const out = { own: {}, beside: [], away: [] }
  for (const p of people) {
    if (p.id === lead) continue
    const here = p.same?.[lead]
    if (here && ids.has(here)) out.own[here] = p.id
    else out[linkOf(links, lead, p.id)?.both_alive ? 'beside' : 'away'].push(p.id)
  }
  return out
}
export function borrowed(T) {
  const seen = T.stops.map((s) => { const [q = '', k, where = '', tr = ''] = s.quotes?.[0] || [], start = s.label + ': '
    return { lo: s.lo, hi: s.hi, when: s.when, c: s.c || null, place: s.label, rough: '', what: s.title.startsWith(start) ? s.title.slice(start.length) : s.title, quote: q, src: k ? `${T.id}/${k}` : '', where, quote_tr: tr, how: s.how_text, trust: `${s.grade}: ${T.grades[s.grade][0]}`, own: s.id, ...(s.grade === 'D' ? { office: true } : {}) } })
  return { seen: seen.sort((a, b) => a.lo < b.lo ? -1 : a.lo > b.lo ? 1 : 0), sources: Object.fromEntries(Object.entries(T.sources).map(([k, v]) => [`${T.id}/${k}`, v])) }
}
export const joined = (own, index) => [...own, ...index.filter((x) => !own.some((o) => o.lo <= x.hi && x.lo <= o.hi))].sort((a, b) => a.lo < b.lo ? -1 : a.lo > b.lo ? 1 : 0)

export const when = ({ lo, hi }) => lo === hi ? words(lo) : lo.slice(5) === '01-01' && hi.slice(5) === '12-31' ? lo.slice(0, 4) === hi.slice(0, 4) ? yearName(lo.slice(0, 4)) : `${yearName(lo.slice(0, 4))} to ${yearName(hi.slice(0, 4))}` : lo.slice(0, 7) === hi.slice(0, 7) ? `${Number(lo.slice(8))} to ${words(hi)}` : `${words(lo)} to ${words(hi)}`

export function together(link, there = link.b) {
  if (!link.both_alive) return null
  const day = (link.days.find((d) => d.kind === 'both') || link.days[0])?.lo
  return `day.html#trail=${link.a}&day=${day || String(link.both_alive[0]).padStart(4, '0') + '-01-01'}&who=${link.a},${there}&zoom=${day ? 'months' : 'year'}`
}
export const atYear = (y) => y > 0 ? String(y) : `${1 - y} BC`
