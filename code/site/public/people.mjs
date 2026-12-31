// The great people of the site: finding one by nation or name, what links two of them, and following one on the trail of another.
// people.json and links.json are made by tools/montar_gente.py. No page and no map here. Tests: tests/js/people.test.mjs
import { fold, words, yearName } from './daylogic.mjs'

// What people may type for a country, beside its name: how its people are called, and the names in Portuguese and French.
const ALSO = { England: 'english inglaterra ingles angleterre anglais britain british uk', Scotland: 'scottish scots escocia ecosse', Ireland: 'irish irlanda irlande', France: 'french franca frances francais', Spain: 'spanish espanha espana espanhol espagne castile aragon leon', Portugal: 'portuguese portugues portugais', Brazil: 'brazilian brasil brasileiro bresil', Germany: 'german alemanha alemao allemagne', Italy: 'italian italia italie', Austria: 'austrian autriche', Belgium: 'belgian belgica belgique', Netherlands: 'dutch holland holanda paises baixos hollande pays bas', Denmark: 'danish danes dinamarca danemark', Norway: 'norwegian noruega norvege', Greece: 'greek grecia grego grece macedon', Egypt: 'egyptian egito egypte', Ethiopia: 'ethiopian etiopia ethiopie', Mali: 'malian', India: 'indian indiano inde', Pakistan: 'pakistani paquistao', Bangladesh: 'bangladeshi bengal', Nepal: 'nepali nepalese', Afghanistan: 'afghan afeganistao', China: 'chinese chines chine', Mongolia: 'mongol mongolian mongolie', Japan: 'japanese japao japones japon', Korea: 'korean coreia coree', Peru: 'peruvian perou', 'United States': 'usa us america american estados unidos etats unis' }
const SMALL = new Set(['the', 'of', 'and', 'de', 'da', 'do', 'from', 'in'].map(fold)), parts = (s) => fold(s).split(' ').filter(Boolean), kept = (l) => { const x = l.filter((w) => !SMALL.has(w)); return x.length ? x : l }
const called = new Map(), callings = (n) => { if (!called.has(n)) called.set(n, [...parts(n), ...parts(ALSO[n] || '')]); return called.get(n) }
const isCountry = (n, w) => callings(n).some((c) => c === w || (w.length >= 3 && c.startsWith(w)))
// The countries that were typed, those spelled out in full first.
export function countries(people, q) {
  const w = kept(parts(q || '')); if (!w.length) return []
  const full = (n) => w.every((x) => callings(n).includes(x))
  return [...new Set(people.flatMap((p) => p.nations))].filter((n) => w.every((x) => isCountry(n, x))).sort((a, b) => full(b) - full(a))
}
const far = (a, b) => { let row = [...b].map((_, i) => i + 1); row.unshift(0); for (let i = 1; i <= a.length; i++) { const next = [i]; for (let j = 1; j <= b.length; j++) next[j] = Math.min(row[j] + 1, next[j - 1] + 1, row[j - 1] + (a[i - 1] !== b[j - 1])); row = next } return row[b.length] }
// Those of a nation (any, when none is given) who fit what was typed, the best first: a country gives everybody of it, a name those called so,
// and both together only those who fit both. When nobody fits, those whose name is a letter or two away.
export function pick(people, { nation, q } = {}) {
  const of = people.filter((p) => !nation || p.nations.includes(nation)), w = kept(parts(q || ''))
  if (!w.length) return String(q || '').trim() ? [] : of
  const land = new Set(countries(people, q)), spelled = [...land].filter((n) => w.every((x) => callings(n).includes(x))), typed = w.join(' ')
  const rank = (p) => {
    const names = [p.name, ...(p.also || [])].map((n) => kept(parts(n))), inName = (x) => names.some((n) => n.some((y) => y.startsWith(x))), role = fold(p.role || '')
    if (spelled.some((n) => p.nations.includes(n))) return 0
    if (names[0].join(' ').startsWith(typed)) return names[0].includes(w.at(-1)) ? 1 : 2
    if (names.some((n) => n.join(' ').startsWith(typed))) return 3
    if (w.every(inName)) return 4
    if (p.nations.some((n) => land.has(n))) return 5
    if (w.every((x) => inName(x) || p.nations.some((n) => isCountry(n, x)))) return 6
    if (names.some((n) => n.join(' ').includes(typed))) return 7
    return w.every((x) => inName(x) || p.nations.some((n) => isCountry(n, x)) || role.includes(x)) ? 8 : 9 }
  const best = (score, limit) => of.map((p, i) => [score(p), i, p]).filter((x) => x[0] < limit).sort((a, b) => a[0] - b[0] || a[1] - b[1]).map((x) => x[2])
  const found = best(rank, spelled.length ? 8 : 9); if (found.length || typed.length < 4) return found
  return best((p) => Math.max(...w.map((x) => Math.min(...[p.name, ...(p.also || [])].flatMap(parts).map((y) => far(x, y))))), typed.length > 6 ? 3 : 2)
}
// In groups: under the nation chosen, or each person once, under the first nation of theirs.
export function byNation(people, chosen) {
  const groups = new Map()
  for (const p of people) { const n = chosen || p.nations[0]; groups.set(n, [...(groups.get(n) || []), p]) }
  return [...groups].map(([nation, list]) => ({ nation, people: list }))
}

const swap = (x) => ({ ...x, a: x.b, b: x.a, people: x.people.map((p) => ({ ...p, a: p.b, b: p.a, na: p.nb, nb: p.na })), days: x.days.map((d) => ({ ...d, a: d.b, b: d.a, ta: d.tb, tb: d.ta })) })
// What links two people, told from the side of the first.
export const linkOf = (links, a, b) => { const x = links.find((l) => l.a === a && l.b === b), y = !x && links.find((l) => l.a === b && l.b === a); return x || (y ? swap(y) : null) }
// Everything that links one person with the others, the strongest first.
export function linksOf(links, id) {
  const all = links.filter((l) => l.a === id || l.b === id).map((l) => { const other = l.a === id ? l.b : l.a, x = l.a === id ? l : swap(l); return { other, ...x, together: x.days.filter((d) => d.kind === 'both').length, named: x.days.filter((d) => d.kind === 'named').length } })
  return all.sort((x, y) => y.together + y.named - x.together - x.named || y.people.length - x.people.length || (x.kin?.near ?? 999) - (y.kin?.near ?? 999) || !!y.both_alive - !!x.both_alive)
}
// "Edward III, father of Edmund of Langley, father of ..."
export const chain = (kin) => kin.steps.map((s) => (s.word ? s.word + ' ' : '') + s.name).join(', ')

// The other great people, seen from the trail of one: own holds those who stand in its index (person there -> great person), beside those who
// lived in the same years and are not in it, away those whose trail can only be opened by itself.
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
// The stops of a person's own trail, in the shape the index of another trail keeps its records in; the sources go under the name of that trail.
export function borrowed(T) {
  const seen = T.stops.map((s) => { const [q = '', k, where = '', tr = ''] = s.quotes?.[0] || [], start = s.label + ': '
    return { lo: s.lo, hi: s.hi, when: s.when, c: s.c || null, place: s.label, rough: '', what: s.title.startsWith(start) ? s.title.slice(start.length) : s.title, quote: q, src: k ? `${T.id}/${k}` : '', where, quote_tr: tr, how: s.how_text, trust: `${s.grade}: ${T.grades[s.grade][0]}`, own: s.id, ...(s.grade === 'D' ? { office: true } : {}) } })          // office: a letter that shows where his seal was, not where he was
  return { seen: seen.sort((a, b) => a.lo < b.lo ? -1 : a.lo > b.lo ? 1 : 0), sources: Object.fromEntries(Object.entries(T.sources).map(([k, v]) => [`${T.id}/${k}`, v])) }
}
// With what the index of the trail on screen says of days which the other's own trail does not reach.
export const joined = (own, index) => [...own, ...index.filter((x) => !own.some((o) => o.lo <= x.hi && x.lo <= o.hi))].sort((a, b) => a.lo < b.lo ? -1 : a.lo > b.lo ? 1 : 0)

// A day, or the days between two, in words: a whole year is told as the year.
export const when = ({ lo, hi }) => lo === hi ? words(lo) : lo.slice(5) === '01-01' && hi.slice(5) === '12-31' ? lo.slice(0, 4) === hi.slice(0, 4) ? yearName(lo.slice(0, 4)) : `${yearName(lo.slice(0, 4))} to ${yearName(hi.slice(0, 4))}` : lo.slice(0, 7) === hi.slice(0, 7) ? `${Number(lo.slice(8))} to ${words(hi)}` : `${words(lo)} to ${words(hi)}`

// The address of the day view with both followed, on the first day both are on record together; null when they never lived in the same years.
// there: the name the second has in the index of the first, where he stands in it under another.
export function together(link, there = link.b) {
  if (!link.both_alive) return null
  const day = (link.days.find((d) => d.kind === 'both') || link.days[0])?.lo
  return `day.html#trail=${link.a}&day=${day || String(link.both_alive[0]).padStart(4, '0') + '-01-01'}&who=${link.a},${there}&zoom=${day ? 'months' : 'year'}`
}
export const atYear = (y) => y > 0 ? String(y) : `${1 - y} BC`
