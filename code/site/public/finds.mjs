// The places where finds may lie along a life, for the day view: one language picked out of the file made by tools/montar_achados.py, the places grouped by what is known of them today,
// and the look of their marks. The reasons for and against stay two lists: nothing here joins them or makes a chance of them.
const COLOR = { old: ['#6d28d9', '#c4aef0'], own: ['#c2410c', '#f0b795'] }          // the full colour and its pale one, by kind: old remains he saw, traces of his own stay

export function look({ kind, state }) {
  const [full, pale] = COLOR[kind]
  return state === 'lost' ? { fill: '#d5d9de', line: '#7b818a' } : { fill: state === 'open' ? full : state === 'near' ? pale : '#ffffff', line: full }
}

// How far a page named beside a place was checked: the words shown next to its link, none for a page that was simply read.
export const UNCHECKED = 'No source that was checked speaks of this statement yet.'
const FAR = { says: 'read, and it says this', place: 'read; it tells of the place, not of this statement', part: 'only the summary of a web search was read; it bears out a part of this', around: 'only the summary of a web search was read; it tells of the place' }
export const checked = (x) => FAR[x.how] || (x.opened ? '' : 'only the summary of a web search was read')

// How closely the day of a place is known: its record may give no more than the month or the year, and is kept from the first day of it.
export function knownTo(d, stops) {
  const at = stops.filter((s) => s.lo === d)
  if (!at.length || at.some((s) => s.hi === d)) return 'day'
  return d.endsWith('-01-01') && at.every((s) => s.hi.endsWith('-12-31')) ? 'year' : d.endsWith('-01') && at.every((s) => s.hi.slice(0, 7) === d.slice(0, 7) && Number(s.hi.slice(8)) > 27) ? 'month' : 'day'
}

export function findsOf(F, lang) {
  const why = (ids) => ids.map((id) => ({ id, t: F.reasons[id].t[lang], n: F.reasons[id].n }))
  const places = F.places.map((p) => ({ ...p, name: p.n[lang], why: p.why[lang], now: p.now[lang], reg: p.reg ? { n: p.reg.n, list: p.reg.list.map((x) => ({ ...x, t: x.t[lang] })) } : null, kindName: F.kinds[p.kind][lang], stateName: F.states[p.state].t[lang], plus: why(p.plus), minus: why(p.minus), look: look(p),
    pages: p.pages.map((x) => ({ url: x.url, title: x.title[lang], opened: x.opened, how: x.how })),
    quotes: p.quotes.map((q) => ({ q: q.q, page: q.page, lang: q.lang || 'pt', tr: q.tr[lang] || '', url: F.sources[q.src].url, short: F.sources[q.src].short[lang] })) }))
  return { law: F.law[lang], intro: F.intro[lang], count: F.count[lang], limits: F.limits[lang], register: F.register?.t[lang] || '', kinds: Object.entries(F.kinds).filter(([id]) => places.some((p) => p.kind === id)).map(([id, t]) => ({ id, t: t[lang], color: COLOR[id][0] })), places,
    groups: Object.entries(F.states).map(([state, s]) => ({ state, title: s.t[lang], says: s.p[lang], places: places.filter((p) => p.state === state) })).filter((g) => g.places.length),
    get: (id) => places.find((p) => p.id === id) || null, on: (iso) => places.filter((p) => p.d === iso) }
}
