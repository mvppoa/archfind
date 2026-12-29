const COLOR = { old: ['#6d28d9', '#c4aef0'], own: ['#c2410c', '#f0b795'] }

export function look({ kind, state }) {
  const [full, pale] = COLOR[kind]
  return state === 'lost' ? { fill: '#d5d9de', line: '#7b818a' } : { fill: state === 'open' ? full : state === 'near' ? pale : '#ffffff', line: full }
}

export function knownTo(d, stops) {
  const at = stops.filter((s) => s.lo === d)
  if (!at.length || at.some((s) => s.hi === d)) return 'day'
  return d.endsWith('-01-01') && at.every((s) => s.hi.endsWith('-12-31')) ? 'year' : d.endsWith('-01') && at.every((s) => s.hi.slice(0, 7) === d.slice(0, 7) && Number(s.hi.slice(8)) > 27) ? 'month' : 'day'
}

export function findsOf(F, lang) {
  const why = (ids) => ids.map((id) => ({ id, t: F.reasons[id].t[lang], n: F.reasons[id].n }))
  const places = F.places.map((p) => ({ ...p, name: p.n[lang], why: p.why[lang], now: p.now[lang], reg: p.reg ? { n: p.reg.n, list: p.reg.list.map((x) => ({ ...x, t: x.t[lang] })) } : null, kindName: F.kinds[p.kind][lang], stateName: F.states[p.state].t[lang], plus: why(p.plus), minus: why(p.minus), look: look(p),
    pages: p.pages.map((x) => ({ url: x.url, title: x.title[lang], opened: x.opened })),
    quotes: p.quotes.map((q) => ({ q: q.q, page: q.page, lang: q.lang || 'pt', tr: q.tr[lang] || '', url: F.sources[q.src].url, short: F.sources[q.src].short[lang] })) }))
  return { law: F.law[lang], intro: F.intro[lang], count: F.count[lang], limits: F.limits[lang], register: F.register?.t[lang] || '', kinds: Object.entries(F.kinds).filter(([id]) => places.some((p) => p.kind === id)).map(([id, t]) => ({ id, t: t[lang], color: COLOR[id][0] })), places,
    groups: Object.entries(F.states).map(([state, s]) => ({ state, title: s.t[lang], says: s.p[lang], places: places.filter((p) => p.state === state) })).filter((g) => g.places.length),
    get: (id) => places.find((p) => p.id === id) || null, on: (iso) => places.filter((p) => p.d === iso) }
}
