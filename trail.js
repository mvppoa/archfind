const GRADE_COL = { A: '#1f6b5c', B: '#2a6f97', C: '#a86a12', D: '#7b5ea7', E: '#7b818a', M: '#3a3e44' }
const ROUTE_COL = ['#c2410c', '#1d4ed8', '#7e22ce', '#0f766e', '#be185d', '#854d0e']
const FRAC = { 0: '', 25: '¼', 5: '½', 75: '¾' }
const miles = (m) => { const q = Math.round(m * 4) / 4, w = Math.floor(q); return (w || !(q - w) ? w : '') + FRAC[String(q - w).slice(2) || 0] }
const CLASS = { 1: 'The record gives the road.', 2: 'Both ends are known; the road between is estimated.', 3: 'The order of the stops is not known, so no line is drawn.' }
const fc = (f) => ({ type: 'FeatureCollection', features: f })
import { search, present, dayHash, seaMiles, records, words, setCalendar, setYearShift } from './daylogic.mjs'
import { diaryOf } from './diary.mjs'
import { setLanguage, setWoman, say, pickLanguage, translatePage, tr, kept, amount, NAMES } from './lang.mjs'

export async function initTrail({ map, maplibregl, getLayer, $, esc, openOriginal }) {
  const [people, great] = await Promise.all(['trails.json', 'people.json'].map(async (f) => (await fetch(f)).json()))
  const nationOf = (id) => great.people.find((g) => g.id === id || g.old.some((o) => o.id === id))?.nations[0] || ''
  const files = {}, dicts = {}, imgs = []
  const menu = people.filter((p) => !p.part_of), lifeOf = (id) => people.find((p) => p.id === id)?.part_of || id
  let T = null, stop = {}, TR = null, pics = [], DI = null
  const st = { on: false, who: null, leg: null, under: '', E: false, hunt: true, roads: true, band: true, cand: true, roman: true, ways: true, model: true, guess: true, heat: true, terrain: true, straight: false, thanes: true, court: true, danes: true, places: true, far: false, year: null, man: null, person: null, view: null, ground: null, focus: null }
  const src = (k, where) => { const s = T.sources[k]; return `<a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.short)}</a>${where ? ', ' + esc(where) : ''}` }
  const refs = (list) => list?.length ? ` <span class="soft">(${list.map(([k, w]) => src(k, w)).join('; ')})</span>` : ''
  const chip = (g) => `<span class="grade" style="background:${GRADE_COL[g]}">${g}</span>`
  const text = (s) => esc(s).replace(/_([^_]+)_/g, '<i>$1</i>')
  const nm = (s) => s.label || s.name || s.place
  const cap = (s) => s[0].toUpperCase() + s.slice(1)
  const bare = (s) => s.replace(', haven not named', '')
  const mid = (s) => s.replace(/^The /, 'the ')
  const mono = () => T.lines === 'straight'
  const HAN = () => !!T.roman?.own
  const lead = () => T.lead || { id: 'alfred', name: 'Alfred' }
  const years = () => T.year_range ? [T.year_range[0] - 1, T.year_range[1]] : T.danes ? [848, 899] : null
  const SEA = '#0369a1', WAY = { sea: SEA, road: '#9a5b1f', rail: '#2b2f36' }
  const to = (a, b) => tr('{a} to {b}', { a, b: mid(b) })
  const km = (x) => tr('{n} km', { n: amount(x.km) })
  const daysOf = (n) => n === 1 ? tr('1 day') : tr('{n} days', { n })
  const span = (a, b) => tr('from {a} to {b}', { a: words(a), b: words(b) })
  const theirs = (t) => t ? `<p class="plain">“${esc(t)}” <span class="soft">${esc(T.quote_note)}</span></p>` : ''

  const upTo = (y) => st.year == null || y <= st.year
  const inYear = (a, b = a) => st.year == null || (a <= st.year && st.year <= b)
  const dated = (s) => st.year == null || (upTo(s.year) && s.group !== 'Time not known')
  const fewDates = (g) => { const d = [...new Set(g.map((x) => x.label_date || x.date_shown))]; return d.length > 6 ? `${d.slice(0, 4).join(', ')} … +${d.length - 4}` : d.join(', ') }
  const stopsData = () => {
    const at = new Map()
    for (const s of T.stops) if (s.c && dated(s) && (st.E || s.grade !== 'E')) { const k = s.c.join(); at.set(k, [...(at.get(k) || []), s]) }
    return fc([...at.values()].map((g) => { const s = g[0], q = s.place_uncertain ? '?' : ''
      return { type: 'Feature', geometry: { type: 'Point', coordinates: s.c }, properties: g.length > 1
        ? { ids: g.map((x) => x.id).join(), g: 'M', t: g.some((x) => x.n) ? `${Math.min(...g.filter((x) => x.n).map((x) => x.n))}+` : String(g.length), n: HAN() ? nm(s) : `${nm(s)}\n${fewDates(g)}` }
        : { ids: s.id, g: s.grade, t: (s.n ?? (T.days ? '·' : s.grade)) + q, n: HAN() ? nm(s) : `${nm(s)}${q}\n${s.label_date || s.date_shown}` } } }))
  }
  const candData = () => fc(T.stops.flatMap((s) => (s.candidates || []).map((k) => ({ type: 'Feature', geometry: { type: 'Point', coordinates: k.c },
    properties: { id: s.id, s: s.name, k: k.name, n: `${s.name}?\n${k.name}`, hot: st.focus === s.id ? 1 : 0 } }))))
  const wayData = (l, r, i) => { const w = r.by_road, c = w?.coords
    if (!c || !st.ways || !(st.leg || (w.steady && !r.travel))) return []
    const props = { leg: l.id, thin: r.travel ? 1 : 0, c: st.leg ? ROUTE_COL[i % ROUTE_COL.length] : ROUTE_COL[0], o: 0, mi: w.miles, on: w.on_road, s: w.steady ? 1 : 0, n: `${r.label ? r.label + ': ' : ''}${r.places[0]} to ${mid(r.places[1])}` }
    const part = (k, pts) => ({ type: 'Feature', geometry: { type: 'LineString', coordinates: pts }, properties: { ...props, k } })
    return [part('across', c.slice(0, 2)), part('roman', c.slice(1, -1)), part('across', c.slice(-2))] }
  const thread = (l, r) => [{ type: 'Feature', geometry: { type: 'LineString', coordinates: r.coords }, properties: { leg: l.id, k: 'gap', c: '#8b93a1', o: 0, gap: l.gap_text, n: to(r.places[0], r.places[1]) } }]
  const modelData = (l, r, i) => T.hours && !r.travel ? thread(l, r) : !r.travel || !st.model || (!st.leg && i > 0) ? [] : l.close === false && !st.far && !st.leg ? thread(l, r) : (r.travel.parts || [{ kind: 'land', coords: r.travel.coords }]).map((part) => ({ type: 'Feature', geometry: { type: 'LineString', coordinates: part.coords },
    properties: { leg: l.id, k: T.hours ? part.kind : part.kind === 'sea' ? (l.assumed ? 'seaguess' : 'sea') : l.assumed ? 'guess' : 'model', c: T.hours ? WAY[part.kind] : part.kind === 'sea' ? SEA : l.assumed ? '#5b6472' : st.leg ? ROUTE_COL[i % ROUTE_COL.length] : ROUTE_COL[0], o: 0, mi: r.travel.miles, d: r.travel.days_text, ...(T.hours ? { km: r.travel.km } : {}),
      gap: l.gap_text || (l.gap_years ? `${l.gap_years} year${l.gap_years > 1 ? 's' : ''} apart` : 'same year'), nm: part.nm, h: part.hours, ct: l.cls_text || '', n: `${r.label ? r.label + ': ' : ''}${to(r.places[0], r.places[1])}` } }))
  const straightShown = (l, r) => !l.assumed && (!r.travel || !st.model || st.straight || !!st.leg)
  const routesData = () => fc(T.legs.filter((l) => st.leg ? l.id === st.leg : (!l.assumed || st.guess) && dated(stop[l.b])).flatMap((l) => l.routes.flatMap((r, i) => [...modelData(l, r, i), ...r.kinds.filter(() => straightShown(l, r)).map((k, j) => ({ type: 'Feature',
    geometry: { type: 'LineString', coordinates: [r.coords[j], r.coords[j + 1]] },
    properties: { leg: l.id, c: mono() && !st.leg ? (k === 'order' ? '#4b5057' : ROUTE_COL[0]) : ROUTE_COL[i % ROUTE_COL.length], o: mono() ? 0 : [0, 6, -6][i], k, mi: r.miles,
      n: `${r.label ? r.label + ': ' : ''}${r.places[j]} to ${r.places[j + 1]}` } })), ...wayData(l, r, i)])))
  const DATA = {
    't-usual': () => fc((T.hours?.runs || []).filter((r) => r.band).map((r) => ({ type: 'Feature', geometry: { type: 'Polygon', coordinates: [r.band] }, properties: {} }))),
    't-band': () => T.geo ? T.geo.corridors : fc([]),
    't-roads': () => T.geo ? T.geo.roads : fc([]),
    't-roman': () => T.roman ? T.roman.file : fc([]),
    't-routes': routesData,
    't-terrain': () => fc((T.ground ? T.ground.areas : []).map((a) => ({ type: 'Feature', geometry: { type: 'Polygon', coordinates: [[...a.ring, a.ring[0]]] }, properties: { kind: a.kind, n: a.name, why: a.why } }))),
    't-thanes': () => fc((T.thanes ? T.thanes.spots : []).map((x, i) => ({ type: 'Feature', geometry: { type: 'Point', coordinates: x.c }, properties: { i, n: x.drawn_at, mark: x.mark, cnt: x.sightings.length } }))
      .filter((f) => st.year == null || T.thanes.spots[f.properties.i].sightings.some((y) => y.y1 && y.y2 - y.y1 <= 3 && inYear(y.y1, y.y2)))),
    't-court': () => fc((T.court ? T.court.estates : []).map((x, i) => [x, i]).filter(([x]) => x.acts.some((a) => inYear(a.y1))).map(([x, i]) => ({ type: 'Feature', geometry: { type: 'Point', coordinates: x.c }, properties: { i, n: `${x.name}\ncourt assumed, ${x.acts.length} act${x.acts.length > 1 ? 's' : ''}` } }))),
    't-danes': () => fc((T.danes ? T.danes.camps : []).map((k, i) => [k, i]).filter(([k]) => inYear(k.year)).map(([k, i]) => ({ type: 'Feature', geometry: { type: 'Point', coordinates: k.c }, properties: { i, n: `Danes\n${k.year}`, p: k.place, w: k.what, y: k.year } }))),
    't-danes-line': () => { const pts = T.danes ? T.danes.line.filter((c, i) => upTo(T.danes.line_years[i])) : []
      return fc(pts.length > 1 ? [{ type: 'Feature', geometry: { type: 'LineString', coordinates: pts }, properties: {} }] : []) },
    't-person': () => fc(((T.people || []).find((p) => p.id === st.person)?.seen || []).filter((x) => x.c).map((x) => ({ type: 'Feature', geometry: { type: 'Point', coordinates: x.c }, properties: { n: `${x.place}\n${x.when.replace('some day in ', '')}`, w: x.what } }))),
    't-man': () => fc(((T.thanes && st.man && T.thanes.trails[st.man]) || []).map((l) => ({ type: 'Feature', geometry: { type: 'LineString', coordinates: l.coords }, properties: { n: `${st.man}: ${l.a} (${l.ya}) to ${l.b} (${l.yb})`, mi: l.miles, d: l.days } }))),
    't-heat': () => fc((T.heat || []).filter((h) => inYear(h.year)).map((h) => ({ type: 'Feature', geometry: { type: 'Point', coordinates: h.c }, properties: { w: h.w, kind: h.kind } }))),
    't-places': () => fc((DI ? DI.towns : []).map((x, i) => ({ type: 'Feature', geometry: { type: 'Point', coordinates: x.c }, properties: { i, days: x.days, n: x.name, lab: `${x.name}\n${daysOf(x.days)}` } }))),
    't-hunt': () => fc((T.hunt ? T.hunt.places : []).map((h, i) => ({ type: 'Feature', geometry: { type: 'Point', coordinates: h.c }, properties: { i, n: h.place } }))),
    't-cand': candData,
    't-stops': stopsData,
    't-ground': () => fc((TR ? TR.trials : []).map((x) => ({ type: 'Feature', geometry: { type: 'LineString', coordinates: x.coords }, properties: { id: x.id, n: x.title } })))
  }
  for (const id in DATA) map.addSource(id, { type: 'geojson', data: fc([]) })
  const round = { 'line-cap': 'round', 'line-join': 'round' }
  const line = (id, k, layout, paint) => ({ id, type: 'line', source: 't-routes', filter: ['==', ['get', 'k'], k], layout, paint: { 'line-color': ['get', 'c'], 'line-opacity': 0.85, ...paint } })
  const GROUND_COL = ['match', ['get', 'kind'], 'forest', '#2f6b3a', 'marsh', '#2c7a8c', '#8a7a5c']
  const L = [
    { id: 't-terrain', type: 'fill', source: 't-terrain', paint: { 'fill-color': GROUND_COL, 'fill-opacity': 0.2 } },
    { id: 't-terrain-edge', type: 'line', source: 't-terrain', paint: { 'line-color': GROUND_COL, 'line-width': 1.2, 'line-dasharray': [2, 2], 'line-opacity': 0.8 } },
    { id: 't-terrain-lab', type: 'symbol', source: 't-terrain', layout: { 'text-field': ['get', 'n'], 'text-font': ['Noto Sans Italic'], 'text-size': 12 }, paint: { 'text-color': GROUND_COL, 'text-halo-color': '#fff', 'text-halo-width': 1.5 } },
    { id: 't-heat', type: 'heatmap', source: 't-heat', paint: { 'heatmap-weight': ['get', 'w'], 'heatmap-intensity': 1.1, 'heatmap-opacity': 0.6,
      'heatmap-radius': ['interpolate', ['exponential', 2], ['zoom'], 5, 7, 7, 24, 9, 70, 11, 220],
      'heatmap-color': ['interpolate', ['linear'], ['heatmap-density'], 0, 'rgba(0,0,0,0)', 0.15, '#fde68a', 0.4, '#f59e0b', 0.7, '#dc2626', 1, '#7f1d1d'] } },
    { id: 't-usual', type: 'fill', source: 't-usual', paint: { 'fill-color': SEA, 'fill-opacity': 0.09 } },
    { id: 't-band', type: 'fill', source: 't-band', paint: { 'fill-color': '#8a6d3b', 'fill-opacity': 0.16 } },
    { id: 't-roads', type: 'line', source: 't-roads', filter: ['==', ['get', 'kind'], 'road'], layout: round, paint: { 'line-color': '#5c4423', 'line-width': 2 } },
    { id: 't-links', type: 'line', source: 't-roads', filter: ['==', ['get', 'kind'], 'link'], paint: { 'line-color': '#5c4423', 'line-width': 2, 'line-dasharray': [1.5, 2] } },
    { id: 't-roman', type: 'line', source: 't-roman', filter: ['!=', ['get', 'certainty'], 'Hypothetical'], layout: round, paint: { 'line-color': '#6d3f1a', 'line-opacity': 0.6, 'line-width': ['match', ['get', 'rank'], 'Main Road', 2.2, 1.2] } },
    { id: 't-roman-guess', type: 'line', source: 't-roman', filter: ['==', ['get', 'certainty'], 'Hypothetical'], paint: { 'line-color': '#6d3f1a', 'line-opacity': 0.6, 'line-width': 1.6, 'line-dasharray': [1.2, 1.4] } },
    { id: 't-roman-hit', type: 'line', source: 't-roman', paint: { 'line-color': '#6d3f1a', 'line-opacity': 0.01, 'line-width': 12 } },
    line('t-routes', 'surveyed', round, { 'line-width': 5, 'line-offset': ['get', 'o'] }),
    line('t-routes-link', 'computed', {}, { 'line-width': 5, 'line-offset': ['get', 'o'], 'line-dasharray': [1, 1] }),
    line('t-routes-straight', 'straight', {}, { 'line-width': 3.5, 'line-dasharray': [2.5, 1.5] }),
    line('t-routes-order', 'order', round, { 'line-width': 2.5, 'line-dasharray': [0.1, 2.4] }),
    line('t-routes-across', 'across', round, { 'line-width': 3, 'line-dasharray': [0.1, 1.7] }),
    line('t-routes-roman', 'roman', round, { 'line-width': ['case', ['==', ['get', 'thin'], 1], 2.5, 4.5], 'line-opacity': ['case', ['==', ['get', 's'], 1], 0.9, 0.5] }),
    line('t-routes-guess', 'guess', round, { 'line-width': 3, 'line-dasharray': [2.2, 1.6], 'line-opacity': 0.8 }),
    line('t-routes-model', 'model', round, { 'line-width': 5, 'line-opacity': 0.9 }),
    line('t-routes-gap', 'gap', round, { 'line-width': 1.6, 'line-dasharray': [0.4, 3], 'line-opacity': 0.75 }),
    line('t-routes-sea', 'sea', round, { 'line-width': 4.5, 'line-opacity': 0.9 }),
    line('t-routes-seaguess', 'seaguess', round, { 'line-width': 3, 'line-dasharray': [2.2, 1.6], 'line-opacity': 0.85 }),
    line('t-routes-road', 'road', round, { 'line-width': 5, 'line-opacity': 0.9 }),
    line('t-routes-rail', 'rail', round, { 'line-width': 4.5, 'line-opacity': 0.9 }),
    { id: 't-routes-arrow', type: 'symbol', source: 't-routes', filter: ['in', ['get', 'k'], ['literal', ['model', 'guess', 'gap', 'surveyed', 'computed', 'sea', 'seaguess', 'road', 'rail']]],
      layout: { 'symbol-placement': 'line', 'symbol-spacing': 90, 'text-field': '›', 'text-font': ['Noto Sans Bold'], 'text-size': ['case', ['==', ['get', 'k'], 'gap'], 15, 22], 'text-keep-upright': false, 'text-allow-overlap': true, 'text-ignore-placement': true },
      paint: { 'text-color': ['get', 'c'], 'text-halo-color': '#fff', 'text-halo-width': 1.6 } },
    { id: 't-ground-case', type: 'line', source: 't-ground', layout: round, paint: { 'line-color': '#fff', 'line-width': 7 } },
    { id: 't-ground', type: 'line', source: 't-ground', layout: round, paint: { 'line-color': '#0f766e', 'line-width': 3.5 } },
    { id: 't-places', type: 'circle', source: 't-places', layout: { 'circle-sort-key': ['get', 'i'] }, paint: { 'circle-radius': ['interpolate', ['linear'], ['sqrt', ['get', 'days']], 1, 3.5, 5, 8, 23, 26], 'circle-color': '#1f6b5c', 'circle-opacity': 0.28, 'circle-stroke-color': '#1f6b5c', 'circle-stroke-width': 1.2, 'circle-stroke-opacity': 0.75 } },
    { id: 't-places-lab', type: 'symbol', source: 't-places', layout: { 'symbol-sort-key': ['get', 'i'], 'text-field': ['get', 'lab'], 'text-font': ['Noto Sans Regular'], 'text-size': 11.5, 'text-anchor': 'top', 'text-offset': [0, 0.8], 'text-optional': true }, paint: { 'text-color': '#174f44', 'text-halo-color': '#fff', 'text-halo-width': 1.6 } },
    { id: 't-hunt', type: 'circle', source: 't-hunt', paint: { 'circle-radius': 5, 'circle-color': '#fff', 'circle-stroke-color': '#4b5057', 'circle-stroke-width': 2 } },
    { id: 't-hunt-lab', type: 'symbol', source: 't-hunt', minzoom: 9.5, layout: { 'text-field': ['get', 'n'], 'text-font': ['Noto Sans Regular'], 'text-size': 12, 'text-anchor': 'top', 'text-offset': [0, 0.6] }, paint: { 'text-color': '#3a3e44', 'text-halo-color': '#fff', 'text-halo-width': 1.6 } },
    { id: 't-danes-line', type: 'line', source: 't-danes-line', layout: round, paint: { 'line-color': '#111827', 'line-width': 1.6, 'line-opacity': 0.55, 'line-dasharray': [0.2, 2.2] } },
    { id: 't-danes', type: 'circle', source: 't-danes', paint: { 'circle-radius': 6.5, 'circle-color': '#111827', 'circle-stroke-color': '#dc2626', 'circle-stroke-width': 2.5 } },
    { id: 't-danes-lab', type: 'symbol', source: 't-danes', minzoom: 6.2, layout: { 'text-field': ['get', 'n'], 'text-font': ['Noto Sans Bold'], 'text-size': 11, 'text-anchor': 'bottom', 'text-offset': [0, -0.8] }, paint: { 'text-color': '#7f1d1d', 'text-halo-color': '#fff', 'text-halo-width': 1.6 } },
    { id: 't-man-case', type: 'line', source: 't-man', layout: round, paint: { 'line-color': '#fff', 'line-width': 7, 'line-opacity': 0.8 } },
    { id: 't-man', type: 'line', source: 't-man', layout: round, paint: { 'line-color': '#6d28d9', 'line-width': 4, 'line-dasharray': [2, 1.4] } },
    { id: 't-person', type: 'circle', source: 't-person', paint: { 'circle-radius': 9, 'circle-color': '#0e7490', 'circle-stroke-color': '#fff', 'circle-stroke-width': 3 } },
    { id: 't-person-lab', type: 'symbol', source: 't-person', layout: { 'text-field': ['get', 'n'], 'text-font': ['Noto Sans Bold'], 'text-size': 12, 'text-anchor': 'bottom', 'text-offset': [0, -1], 'text-allow-overlap': true }, paint: { 'text-color': '#155e75', 'text-halo-color': '#fff', 'text-halo-width': 1.8 } },
    { id: 't-court', type: 'circle', source: 't-court', paint: { 'circle-radius': 17, 'circle-color': 'rgba(91,100,114,0.12)', 'circle-stroke-color': '#5b6472', 'circle-stroke-width': 2 } },
    { id: 't-court-lab', type: 'symbol', source: 't-court', minzoom: 7.5, layout: { 'text-field': ['get', 'n'], 'text-font': ['Noto Sans Italic'], 'text-size': 11.5, 'text-anchor': 'bottom', 'text-offset': [0, -1.6] }, paint: { 'text-color': '#3f4652', 'text-halo-color': '#fff', 'text-halo-width': 1.6 } },
    { id: 't-thanes', type: 'circle', source: 't-thanes', paint: { 'circle-radius': 6.5, 'circle-color': ['match', ['get', 'mark'], 'fought', '#b91c1c', 'died', '#1f2937', 'held', '#a16207', '#6d28d9'], 'circle-stroke-color': '#fff', 'circle-stroke-width': 2 } },
    { id: 't-thanes-lab', type: 'symbol', source: 't-thanes', minzoom: 8.5, layout: { 'text-field': ['get', 'n'], 'text-font': ['Noto Sans Regular'], 'text-size': 11.5, 'text-anchor': 'top', 'text-offset': [0, 0.7] }, paint: { 'text-color': '#4c1d95', 'text-halo-color': '#fff', 'text-halo-width': 1.6 } },
    { id: 't-cand', type: 'circle', source: 't-cand', paint: { 'circle-radius': 8, 'circle-color': '#fff', 'circle-stroke-color': ['case', ['==', ['get', 'hot'], 1], '#d2351e', '#3a3e44'], 'circle-stroke-width': ['case', ['==', ['get', 'hot'], 1], 3.5, 2] } },
    { id: 't-cand-q', type: 'symbol', source: 't-cand', layout: { 'text-field': '?', 'text-font': ['Noto Sans Bold'], 'text-size': 12, 'text-allow-overlap': true, 'text-ignore-placement': true }, paint: { 'text-color': '#3a3e44' } },
    { id: 't-cand-lab', type: 'symbol', source: 't-cand', minzoom: 8.5, layout: { 'text-field': ['get', 'n'], 'text-font': ['Noto Sans Regular'], 'text-size': 12, 'text-anchor': 'top', 'text-offset': [0, 0.9] }, paint: { 'text-color': '#3a3e44', 'text-halo-color': '#fff', 'text-halo-width': 1.6 } },
    { id: 't-stops', type: 'circle', source: 't-stops', paint: { 'circle-radius': 12, 'circle-color': ['match', ['get', 'g'], 'A', GRADE_COL.A, 'B', GRADE_COL.B, 'C', GRADE_COL.C, 'D', GRADE_COL.D, 'M', GRADE_COL.M, GRADE_COL.E], 'circle-stroke-color': '#fff', 'circle-stroke-width': 2.5 } },
    { id: 't-stops-g', type: 'symbol', source: 't-stops', layout: { 'text-field': ['get', 't'], 'text-font': ['Noto Sans Bold'], 'text-size': 13, 'text-allow-overlap': true, 'text-ignore-placement': true }, paint: { 'text-color': '#fff' } },
    { id: 't-stops-lab', type: 'symbol', source: 't-stops', layout: { 'text-field': ['get', 'n'], 'text-font': ['Noto Sans Bold'], 'text-size': 13, 'text-anchor': 'top', 'text-offset': [0, 1.1], 'text-allow-overlap': false }, paint: { 'text-color': '#16191d', 'text-halo-color': '#fff', 'text-halo-width': 2 } }
  ]
  for (const l of L) map.addLayer({ ...l, layout: { ...l.layout, visibility: 'none' } })
  const vis = () => {
    const on = { 't-band': st.band, 't-roads': st.roads, 't-links': st.roads, 't-roman': st.roman, 't-roman-guess': st.roman, 't-roman-hit': st.roman, 't-hunt': st.hunt, 't-hunt-lab': st.hunt, 't-cand': st.cand, 't-cand-q': st.cand, 't-cand-lab': st.cand, 't-ground': !!st.ground, 't-ground-case': !!st.ground,
      't-thanes': st.thanes, 't-thanes-lab': st.thanes, 't-court': st.court, 't-court-lab': st.court, 't-danes': st.danes, 't-danes-lab': st.danes, 't-danes-line': st.danes, 't-terrain': st.terrain, 't-terrain-edge': st.terrain, 't-terrain-lab': st.terrain, 't-heat': st.heat, 't-places': st.places, 't-places-lab': st.places }
    for (const id of imgs) on['t-img-' + id] = st.ground === id
    for (const id of ['t-ground', 't-ground-case']) map.setFilter(id, ['==', ['get', 'id'], (st.ground || '').replace('-detail', '')])
    for (const l of L) map.setLayoutProperty(l.id, 'visibility', st.on && (on[l.id] ?? true) ? 'visible' : 'none')
  }
  const under = () => { const ly = getLayer(); ly.clear(); const o = T.overlays.find((x) => x.id === st.under)
    if (o && !o.image) ly.addGeoreferenceAnnotation(o.annotation)
    if (o?.image && !map.getSource('t-old')) { map.addSource('t-old', { type: 'image', url: o.image, coordinates: o.corners }); map.addLayer({ id: 't-old', type: 'raster', source: 't-old', paint: { 'raster-opacity': $('#op').value / 100, 'raster-fade-duration': 0 } }, 't-terrain') }
    else if (o?.image) map.getSource('t-old').updateImage({ url: o.image, coordinates: o.corners })
    if (map.getLayer('t-old')) map.setLayoutProperty('t-old', 'visibility', st.on && o?.image ? 'visible' : 'none') }
  const fit = (coords, max = 12) => { const b = new maplibregl.LngLatBounds(); coords.forEach((c) => b.extend(c)); map.fitBounds(b, { padding: 70, maxZoom: max, duration: 400 }) }
  const focus = (id) => { if (st.focus !== id) { st.focus = id; map.getSource('t-cand').setData(candData()) } }

  const pop = new maplibregl.Popup({ closeButton: false, offset: 12 })
  const hover = (id, html) => {
    map.on('mousemove', id, (e) => { map.getCanvas().style.cursor = 'pointer'; pop.setLngLat(e.lngLat).setHTML(html(e.features[0].properties)).addTo(map) })
    map.on('mouseleave', id, () => { map.getCanvas().style.cursor = ''; pop.remove() })
  }
  const over = (e, layers) => map.queryRenderedFeatures(e.point, { layers }).length > 0
  const ABOVE = ['t-stops', 't-cand', 't-thanes', 't-routes-straight', 't-routes-order', 't-routes-roman', 't-routes-across', 't-routes-model', 't-routes-guess', 't-routes-sea', 't-routes-seaguess', 't-routes-road', 't-routes-rail']
  const ROAD_SURE = (p) => ({ known: tr('Road proved by a text or remains'), likely: tr('Road likely, not proved'), assumed: tr('Road assumed') })[p.sure]
  map.on('mousemove', 't-roman-hit', (e) => { if (over(e, ABOVE)) return
    const p = e.features[0].properties; map.getCanvas().style.cursor = 'pointer'
    pop.setLngLat(e.lngLat).setHTML(HAN() ? `<b>${esc(p[T.lang])}</b><br>${esc(p['why_' + T.lang])}<br>${ROAD_SURE(p)}` : `${esc(p.name || 'Road with no name in the file')}<br>${p.era ? `Road of the ${esc(p.era)}, assumed` : `Roman road, ${esc(p.certainty.toLowerCase())}`}`).addTo(map) })
  map.on('mouseleave', 't-roman-hit', () => { map.getCanvas().style.cursor = ''; pop.remove() })
  map.on('click', 't-roman-hit', (e) => { if (!over(e, ABOVE)) showRomanRoad(e.features[0].properties) })
  hover('t-stops', (p) => { const g = p.ids.split(',').map((i) => stop[i])
    return g.length > 1 ? `${tr('{records} at {place}', { records: records(g.length), place: esc(g[0].place) })}<br>${g.map((s) => esc(s.label_date || s.date_shown)).join(', ')}` : `${esc(g[0].title)}: ${esc(g[0].date_shown)}<br>${esc(T.grades[g[0].grade][0])}` })
  hover('t-cand', (p) => `${esc(p.k)}<br>One proposed site of ${esc(p.s)}`)
  hover('t-thanes', (p) => `${esc(p.n)}<br>${p.cnt} record${p.cnt > 1 ? 's' : ''} of his men here`)
  map.on('click', 't-thanes', (e) => { if (!over(e, ['t-stops', 't-cand'])) showSpot(e.features[0].properties.i) })
  hover('t-court', (p) => `${esc(p.n.replace('\n', ': '))}<br>An assumption: the records do not say where he was`)
  map.on('click', 't-court', (e) => { if (!over(e, ['t-stops', 't-cand', 't-thanes'])) showCourt(e.features[0].properties.i) })
  hover('t-danes', (p) => `The Danish army, ${p.y}: ${esc(p.w)}<br>${esc(p.p)}`)
  map.on('click', 't-danes', (e) => { if (!over(e, ['t-stops', 't-cand'])) showDane(e.features[0].properties.i) })
  hover('t-man', (p) => `${esc(p.n)}<br>Assumed: ${p.mi} miles, ${esc(p.d)} by the travel model`)
  hover('t-hunt', (p) => `${esc(p.n)}: a village of the Essex hunt`)
  hover('t-routes', (p) => esc(p.n)); hover('t-routes-link', (p) => esc(p.n) + '<br>No surveyed road: a straight link')
  hover('t-routes-straight', (p) => `${esc(p.n)}<br>${p.mi} miles in a straight line, not a road`)
  hover('t-routes-order', (p) => `${esc(p.n)}<br>Shows the order only, not a road`)
  hover('t-routes-roman', (p) => `${esc(p.n)}<br>${p.mi} miles by Roman roads, ${p.on} of them on the roads${p.s ? '' : '<br>Not steady: one possibility'}`)
  hover('t-routes-across', (p) => `${esc(p.n)}<br>Across country to or from the Roman road: a straight line`)
  hover('t-routes-model', (p) => HAN() ? `${esc(p.n)}<br>${tr('{n} km', { n: amount(p.mi * 1.609344) })}, ${esc(p.d)}` : `${esc(p.n)}<br>${p.mi} miles, ${esc(p.d)} by the travel model<br>The journey is recorded; the way is modelled`)
  hover('t-routes-gap', (p) => `${esc(p.n)}<br>${tr('No way is drawn: {why}.', { why: esc(p.gap) })}<br>${tr('The thread shows the order only.')}`)
  for (const id of ['t-routes-road', 't-routes-rail']) hover(id, (p) => `${esc(p.n)}<br>${km(p)}, ${esc(p.d)}<br>${esc(p.ct)}`)
  hover('t-places', (p) => { const x = DI.towns[p.i]; return `${esc(x.name)}<br>${daysOf(x.days)}, ${x.first === x.last ? words(x.first) : span(x.first, x.last)}` })
  map.on('click', 't-places', (e) => { if (!over(e, [...ABOVE, 't-routes-gap'])) showTown(e.features[0].properties.i) })
  hover('t-person', (p) => `${esc(p.n.replace('\n', ', '))}<br>${esc(p.w)}`)
  hover('t-routes-guess', (p) => HAN() ? `${esc(p.n)}<br>${tr('Assumed link.')} ${tr('{n} km', { n: amount(p.mi * 1.609344) })}, ${esc(p.d)}` : `${esc(p.n)}<br>Assumed link, ${esc(p.gap)}: ${p.mi} miles, ${esc(p.d)}`)
  hover('t-routes-sea', (p) => T.hours ? `${esc(p.n)}<br>${tr('{n} sea miles', { n: amount(p.nm) })}, ${esc(p.d)}<br>${esc(p.ct)}` : `${esc(p.n)}<br>By sea: ${seaMiles(p.nm)} sea miles, about ${Math.round(p.h)} hours at the pace taken here<br>${esc(p.ct || 'The text records the passage. The way over the water is modelled, not recorded.')}`)
  hover('t-routes-seaguess', (p) => `${esc(p.n)}<br>Assumed crossing, ${esc(p.gap)}: ${seaMiles(p.nm)} sea miles, about ${Math.round(p.h)} hours<br>No text names both havens: this pair takes the least time by the model`)
  map.on('mousemove', 't-terrain', (e) => { if (over(e, [...ABOVE, 't-roman-hit'])) return
    const p = e.features[0].properties; pop.setLngLat(e.lngLat).setHTML(`${esc(p.n)}: ${esc(p.kind)}, outline rough and assumed<br>${esc(p.why)}`).addTo(map) })
  map.on('mouseleave', 't-terrain', () => pop.remove())
  hover('t-ground', (p) => `Path laid by the ground, a trial<br>${esc(p.n)}`)
  $('#op').addEventListener('input', (e) => { for (const id of imgs) map.setPaintProperty('t-img-' + id, 'raster-opacity', e.target.value / 100); if (map.getLayer('t-old')) map.setPaintProperty('t-old', 'raster-opacity', e.target.value / 100) })
  hover('t-band', (p) => `Plate ${p.plate}: ${esc(p.a)} to ${esc(p.b)}<br>${miles(p.printed_miles)} miles on the strip, ${p.straight_miles} in a straight line`)
  map.on('click', 't-stops', (e) => { const ids = e.features[0].properties.ids.split(','); if (ids.length > 1) showMany(ids); else showStop(ids[0], false) })
  map.on('click', 't-cand', (e) => { if (!over(e, ['t-stops'])) showStop(e.features[0].properties.id, false) })
  map.on('click', 't-hunt', (e) => { if (!over(e, ['t-stops'])) showHunt(e.features[0].properties.i) })
  for (const id of ['t-routes-straight', 't-routes-order', 't-routes-roman', 't-routes-across', 't-routes-model', 't-routes-guess', 't-routes-gap', 't-routes-sea', 't-routes-seaguess', 't-routes-road', 't-routes-rail']) map.on('click', id, (e) => { if (!over(e, ['t-stops', 't-cand'])) showLeg(e.features[0].properties.leg) })

  const when = (s) => s.date_exact ? esc(s.date_shown) : `<i>${esc(s.date_shown)}</i>`
  const ends = (l) => esc(to(stop[l.a].name || stop[l.a].place, stop[l.b].name || stop[l.b].place))
  const routeLine = (r) => `${miles(r.surveyed_miles)} surveyed miles${r.straight_link_miles ? ` and at least ${Math.round(r.straight_link_miles)} more on straight links` : ''}`
  const legRow = (l) => { const r = l.routes[0]
    const small = l.summary ? esc(l.summary) : l.routes.length === 1 ? `${miles(r.miles)} miles by the road surveyed in 1675, ${r.days} days' riding` : `${l.routes.length} possible roads, ${l.routes.map((x) => Math.round(x.miles)).join(', ')} miles`
    return `<button class="row leg${l.cls >= 4 ? ' order' : ''}" data-leg="${l.id}"><span class="road"></span><b>${ends(l)}</b><small>${small}</small></button>` }
  const siteTag = (s) => s.site ? (s.site === 'known' ? '' : ` <span class="soft">${esc(T.sites[s.site][0].toLowerCase())}</span>`) : s.place_uncertain ? ' <span class="soft">place not stated</span>' : ''
  const num = (s) => s.n ? `<span class="num">${s.n}</span> ` : ''
  const stopRow = (s) => `<button class="row" data-stop="${s.id}">${num(s)}${chip(s.grade)} <b>${esc(s.title)}</b>${siteTag(s)}<small>${when(s)}. ${esc(T.grades[s.grade][0])}.${s.c ? '' : ' ' + tr('No marker on the map.')}</small></button>`
  const geo = (ids) => ids.map((g) => `<a href="https://www.geonames.org/${g}" target="_blank" rel="noopener">GeoNames ${g}</a>`).join(', ')

  function home() {
    st.view = null; focus(null)
    const from = Object.fromEntries(T.legs.map((l) => [l.a, l]))
    const rows = (list) => list.map((s) => stopRow(s) + (from[s.id] ? legRow(from[s.id]) : '')).join('')
    const life = T.groups
      ? T.groups.map((g) => `<h2>${esc(g.title)}</h2>${g.note ? `<p class="soft">${esc(g.note)}</p>` : ''}${rows(g.stops.map((i) => stop[i]))}`).join('')
      : `<h2>In order of time</h2>${rows(T.stops.filter((s) => s.in_line))}
      <h2>Not joined by a line</h2><p class="soft">Reported or undated, so they cannot be put in order.</p>${T.stops.filter((s) => !s.in_line && (st.E || s.grade !== 'E')).map(stopRow).join('')}`
    const has = { roads: !!T.roads, band: !!T.geo, roman: !!T.roman, ways: T.legs.some((l) => l.routes.some((r) => r.by_road?.coords)), model: !!T.travel, guess: !!T.travel, straight: !!T.travel, heat: !!T.heat, terrain: !!T.ground?.areas.length, thanes: !!T.thanes, court: !!T.court, danes: !!T.danes, hunt: !!T.hunt, cand: T.stops.some((s) => s.candidates?.length), places: !!DI, E: T.stops.some((s) => s.grade === 'E') }
    const opt = (k, label) => has[k] ? `<label class="opt"><input type="checkbox" data-opt="${k}" ${st[k] ? 'checked' : ''}> ${label}</label>` : ''
    const method = T.roads ? `<p><b>Stops.</b> Each stop quotes the words that place him there, with the page. A trial date proves the trial, not that he attended. Dates are kept as printed; the English year began on 25 March, so a date before it is shown with both years.</p>
      <p><b>Roads.</b> John Ogilby's survey of 1675 measured the roads with a wheel and drew them as strips. Strips cannot be laid on a map, so each was read as an ordered list of places and miles. On the map the places are joined by straight lines: the real road winds between them. The survey was made thirty years after 1645; it is the nearest measured record of these roads, not a record of his journeys.</p>
      <p><b>Band.</b> If two places are a known number of road miles apart, the road between them must lie inside an ellipse drawn around the two. The band is made of those ellipses. Before drawing, ${T.allowance.place} mile is allowed for each place and ${T.allowance.read} mile more for each mile mark read off the strip.</p>
      <p><b>Check.</b> The ${T.checks.stretches} stretches add up to ${miles(T.checks.printed_miles)} miles on the strips and ${T.checks.straight_miles} miles joined straight. ${T.checks.shorter_than_straight} short stretches are printed shorter than the straight line between today's places, by under a mile; all fit once the allowance is added.</p>
      <p><b>Days.</b> ${esc(T.speed.note)} His words: “${esc(T.speed.quote)}” (${src(T.speed.source, T.speed.page)}).</p>
      <p><b>Not done.</b> No person has checked these readings. Roads away from the four strips are missing. The ground has been tried on one stretch only, and the trial did not find the road.</p>`
      : T.method.map(([h, p]) => `<p><b>${esc(h)}</b> ${esc(p)}</p>`).join('')
    $('#body').innerHTML = `<label class="who"><span>${tr('Whose trail')}</span><select data-who>${[...new Set(menu.map((p) => nationOf(p.id)))].map((n) => `<optgroup label="${esc(n)}">${menu.filter((p) => nationOf(p.id) === n).map((p) => `<option value="${esc(p.id)}"${p.id === lifeOf(st.who) ? ' selected' : ''}>${esc(p.person)}, ${esc(p.years)}</option>`).join('')}</optgroup>`).join('')}</select></label><a class="act" href="people.html#a=${esc(great.people.find((g) => g.old.some((o) => o.id === st.who))?.id || st.who)}">${tr('All the great people, by nation')}</a>${T.lang && people.find((p) => p.id === st.who).languages ? `<div class="langs" role="group" aria-label="${tr('Language')}">${Object.keys(people.find((p) => p.id === st.who).languages).map((l) => `<button type="button" data-lang="${l}" lang="${l}" aria-pressed="${l === T.lang}">${NAMES[l]}</button>`).join('')}</div>` : ''}
      ${T.people ? `<label class="who"><span>${tr('Find a person around him')}</span><input type="search" data-find placeholder="${esc(T.find_hint || 'Type a name: ethel, guthrum, burgred')}" autocomplete="off"></label><div data-found></div>
      <a class="daylink" href="day.html${esc(dayHash({ trail: T.id, lang: T.lang }))}">${tr('Open the day view')}<small>${tr('Pick a day and see where he was, who was with him, and how sure that is.')}</small></a>` : ''}
      ${lifeOf(st.who) !== st.who ? `<button class="act" data-trail="${esc(lifeOf(st.who))}">Back to his whole life</button><a class="daylink" href="day.html${esc(dayHash({ trail: lifeOf(st.who) }))}">${tr('Open the day view')}<small>${tr('Pick a day and see where he was, who was with him, and how sure that is.')}</small></a>` : great.people.find((g) => g.id === st.who)?.old.map((o) => `<button class="act" data-trail="${esc(o.id)}">${esc(o.what)}</button>`).join('') || ''}
      <h1>${esc(T.title)}</h1><p class="soft">${esc(T.scope)}</p><p class="find">${esc(T.finding)}</p>${DI ? `<h2>${tr('Where he is recorded most')}</h2><p class="soft">${tr('{n} places, by the number of days with a record there. A day can count for more than one place.', { n: DI.towns.length })}</p>
      ${DI.towns.slice(0, TOP).map(townRow).join('')}<button class="act" data-towns>${tr('All {n} places', { n: DI.towns.length })}</button>` : ''}
      ${life}
      ${T.hunt ? `<button class="row" data-huntall><span class="dot"></span> <b>Villages of the Essex hunt</b><small>${T.hunt.places.length} places from ${T.hunt.places.reduce((n, h) => n + h.entries.length, 0)} dated headings. Hopkins is named only at Manningtree.</small></button>` : ''}
      <h2>${tr('How sure it is that he was there')}</h2><dl class="grades">${Object.entries(T.grades).map(([g, v]) => `<dt>${chip(g)}</dt><dd><b>${esc(v[0])}.</b> ${esc(v[1])}</dd>`).join('')}</dl>
      ${T.sites ? `<h2>${tr('How sure the site is')}</h2><dl class="grades">${Object.values(T.sites).map((v) => `<dt></dt><dd><b>${esc(v[0])}.</b> ${esc(v[1])}</dd>`).join('')}</dl>
      <p class="soft">${T.marks_note ? esc(T.marks_note) : `A question mark after the letter means the marker stands on a site that is not certain. A dashed line is straight, not a road. A dotted grey line shows the order only.${T.roman ? ' A solid line is a way by Roman roads.' : ''}`}</p>` : ''}
      ${T.travel ? `<h2>${tr('How he is taken to have travelled')}</h2><p class="find">${esc(T.travel.finding)}</p>
      <dl class="grades">${Object.values(T.travel.parties).map((v) => `<dt></dt><dd><b>${esc(v.name)}.</b> ${esc(v.who)} ${HAN() ? tr('{n} km a day on a road.', { n: amount(v.per_day * 1.609344) }) : `${v.per_day} miles a day on a road.`} <span class="soft">${esc(v.why)}</span></dd>`).join('')}</dl>
      <p class="soft">${esc(T.travel.note)} ${T.travel.sources.map(([t, u, n]) => `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(t)}</a>: ${esc(n)}`).join(' ')}</p>
      ${HAN() ? '' : `<p class="soft">A coloured line is a journey the texts record, drawn by the way the model finds. Where a site is disputed the first view draws the first site proposed; open the journey to see a line for each. A grey dashed line is an assumed link between two records.${T.sea ? ' A blue line is a passage by sea: solid where the texts record the crossing, dashed where it is assumed.' : ''} ${esc(T.ground.note)}</p>`}` : ''}
      ${T.crossings && T.sea ? `<h2>Crossings of the sea</h2><p class="find">${esc(T.crossings.finding)}</p>
      ${T.crossings.list.map((c) => `<button class="row" ${c.leg ? `data-leg="${esc(c.leg)}"` : 'disabled'}><span class="sw" style="background:${SEA}"></span> <b>${c.year}: ${esc(cap(bare(c.a)))} to ${esc(bare(c.b))}</b><small>${esc(cap(c.when))}. Havens: ${esc(c.havens)}. ${c.nm ? `Drawn from ${esc(mid(c.drawn[0]))} to ${esc(mid(c.drawn[1]))}, ${seaMiles(c.nm)} sea miles, about ${Math.round(c.hours)} hours.` : esc(c.undrawn)}${c.wind ? ` Wind: ${esc(c.wind)}.` : ''}</small></button>`).join('')}
      <p class="soft">${esc(T.sea.knots_why)} ${esc(T.sea.note)}</p>
      ${HAN() ? '' : '<a class="act" href="sea.html#era=norman">Set these beside the crossings of the Romans and of the seventh to tenth centuries</a>'}` : ''}
      ${T.danes ? `<h2>The Danish armies</h2><p class="find">${esc(T.danes.finding)}</p>
      ${T.danes.camps.map((k, i) => `<button class="row" data-dane="${i}"><span class="sw" style="background:#111827"></span> <b>${k.year}: ${esc(k.place)}</b><small>${esc(cap(k.army))} ${esc(k.what)}</small></button>`).join('')}` : ''}
      ${T.court ? `<h2>His smaller acts</h2><p class="find">${esc(T.court.finding)}</p><p class="soft">${esc(T.court.why)}</p>
      ${T.court.estates.map((e, i) => `<button class="row" data-court="${i}"><span class="sw" style="background:#5b6472"></span> <b>Court assumed at ${esc(e.name)}</b><small>${e.acts.length} dated act${e.acts.length > 1 ? 's' : ''}: ${e.acts.map((a) => esc(a.date.split(' ')[0])).join(', ')}</small></button>`).join('')}` : ''}
      ${T.thanes ? `<h2>His ealdormen and thanes</h2><p class="find">${esc(T.thanes.finding)}</p>
      <button class="row" data-men><span class="sw" style="background:#6d28d9"></span> <b>The men around him</b><small>${T.thanes.men.length} men. Purple: he was there. Red: he fought there. Dark: he died or was buried there. Ochre: he held land there.</small></button>` : ''}
      ${HAN() ? `<h2>${esc(T.roman.heading) || tr('Roads of Qin and Han')}</h2><p class="find">${esc(T.lines_note)}</p>` : T.roman ? `<h2>Roman roads</h2><p class="find">${esc(T.roman.finding)}</p>
      <button class="row" data-roman><span class="sw" style="background:#6d3f1a"></span> <b>The Roman roads drawn here</b><small>${T.roman.lines.toLocaleString('en')} lines, ${T.roman.miles.toLocaleString('en')} miles, from ${esc(T.roman.source.name)}.${T.roman.by_certainty.Certain ? '' : ' None is marked certain.'} Select a road on the map to see what the file says of it.</small></button>` : ''}
      ${Object.values(has).some(Boolean) ? `<h2>${tr('On the map')}</h2>` : ''}
      ${opt('places', tr('Every place of his records, larger where he has more days'))}${opt('model', tr('Routes by the travel model'))}${opt('guess', HAN() ? tr('Assumed links between records (grey)') : T.days ? 'Assumed links between records close in time (grey, dashed)' : 'Assumed links between records (grey)')}${T.days && T.travel && !HAN() ? `<label class="opt"><input type="checkbox" data-opt="far" ${st.far ? 'checked' : ''}> Assumed ways across gaps of months or years<small>Off, a thin dotted thread shows the order only. On, the travel model draws a way, though no text says ${say('he')} went from one to the other.</small></label>` : ''}${''}${opt('straight', tr('Straight lines, the least possible distance'))}${T.danes ? `<label class="opt">Year <input type="range" data-year min="848" max="899" value="${st.year ?? 848}" style="vertical-align:middle;width:55%"> <b data-yearlab>${st.year ?? 'All years'}</b><small>Move it to run through time: ${say('his trail')} up to that year; the fighting, his men, the court and the Danish army in that year. Far left shows everything.</small></label>`
      : years() ? `<label class="opt">Year <input type="range" data-year min="${years()[0]}" max="${years()[1]}" value="${st.year ?? years()[0]}" style="vertical-align:middle;width:55%"> <b data-yearlab>${st.year ?? 'All years'}</b><small>Move it to run through time: ${say('his trail')} up to that year, and the fighting of that year. Far left shows everything.</small></label>` : ''}${opt('danes', 'The Danish armies')}${opt('thanes', 'His ealdormen and thanes')}${opt('court', 'Where the court is assumed for acts with no place')}${opt('heat', tr('Heat of the fighting'))}${opt('terrain', 'Forest, marsh and moor (rough, assumed)')}${opt('roman', HAN() ? esc(T.roman.heading) || tr('Roads of Qin and Han') : 'Roman roads')}${T.travel ? '' : opt('ways', 'Ways by Roman roads that hold steady')}${opt('roads', 'Roads of the 1675 survey')}${opt('band', 'Band each road could have run in')}${opt('hunt', 'Villages of the Essex hunt')}${opt('cand', 'Proposed sites of disputed places')}${opt('E', esc(T.grade_e_label || 'Traditions (grade E)'))}
      ${T.overlays.length || !(T.hours || HAN()) ? `<h2>${tr('Old map underneath')}</h2>
      <label class="opt"><input type="radio" name="under" value="" ${st.under ? '' : 'checked'}> ${tr('None, modern map only')}</label>
      ${T.overlays.map((o) => `<label class="opt"><input type="radio" name="under" value="${o.id}" ${st.under === o.id ? 'checked' : ''}> ${esc(o.title)}, ${o.year}<small>${o.image ? `${esc(o.note)} <a href="${esc(o.page)}" target="_blank" rel="noopener">${esc(o.owner)}</a>` : `Typical error ${o.error_km.toFixed(1)} km from ${o.points} public control points. <a href="${esc(o.page)}" target="_blank" rel="noopener">David Rumsey ${esc(o.list_no)}</a>`}</small></label>`).join('')}` : ''}
      ${T.roads ? `<h2>The roads</h2><p class="soft">${esc(T.reading)}</p>
      ${T.roads.map((r) => `<button class="row" data-road="${r.id}"><b>Plate ${r.plate}</b> ${esc(r.title)}<small>${miles(r.printed_miles)} miles used here, ${r.points.length} places read</small></button>`).join('')}
      <button class="row" data-diagram><b>${T.diagram.year}</b> ${esc(T.diagram.title)}<small>A diagram of the same survey, used to check the figures</small></button>` : ''}
      ${TR ? `<h2>The ground itself</h2><button class="row" data-ground><b>Laser survey of the ground: a trial</b><small>Tried on the crossing of the Stour, with a control. The picture helps the eye; the computed path does not find the road yet.</small></button>` : ''}
      
      ${T.exports.map(([href, label]) => `<a class="act" href="${esc(href)}" download>${esc(label)}</a>`).join('')}
      <details><summary>${tr('How this was made, and its limits')}</summary>${method}</details>`
  }

  function quotes(s) { return s.quotes.map(([q, k, pg, plain]) => `<blockquote>“<bdi>${text(q)}</bdi>”${T.quote_note ? theirs(plain) : plain ? `<p class="plain">In plain words: ${esc(plain)}. <span class="soft">Put into English for this page; not a published translation.</span></p>` : ''}<footer>${src(k, pg)}. <span class="soft">${esc(cap(T.sources[k].kind))}.</span></footer></blockquote>`).join('') }

  function showStop(id, move = true) {
    const s = stop[id]; st.view = ['stop', id]; focus(s.candidates?.length ? id : null)
    const place = s.site
      ? `<dt>${tr('Site')}</dt><dd><b>${esc(T.sites[s.site][0])}.</b> ${esc(s.site_text)}${refs(s.site_src)}${s.printed_place ? `<br><span class="soft">${tr('As printed: “{t}”', { t: esc(s.printed_place) })}.</span>` : ''}${s.c && s.gids.length ? `<br><span class="soft">Marker from ${geo(s.gids)}</span>` : ''}</dd>`
      : `<dt>Place</dt><dd>${s.place_uncertain ? `Not stated. The marker is at ${esc(s.place)}, his parish, printed “${esc(s.printed_place)}”.` : `${esc(s.place)}. As printed: “${esc(s.printed_place)}”.`} ${geo([s.gid])}</dd>`
    const cands = s.candidates?.length ? `<h2>Sites proposed</h2>${s.candidates.map((k) => `<div class="mention"><span class="dot q">?</span> <b>${esc(k.name)}</b>${k.tradition ? ' <span class="soft">a tradition</span>' : ''}<br>${esc(k.who)} <span class="soft">(${src(k.src)})</span>
        <br><span class="soft">${k.marker_at ? `Drawn at ${esc(k.marker_at)}. ` : ''}${geo(k.gids)}</span></div>`).join('')}
      ${s.spread_miles ? `<p class="soft">The places named here lie up to ${s.spread_miles} miles apart.</p>` : ''}` : ''
    const near = T.legs.filter((l) => l.a === id || l.b === id)
    const P = T.people && !s.why?.some((w) => w.k === 'with' && !w.silent) ? present(s, T.people, lead().id) : [], here = P.length ? `<h2>${tr('Who was there')}</h2><p>${P.map((p) => `<button class="act" data-person="${esc(p.id)}">${esc(p.name)}</button>${p.what ? ' ' + esc(p.what) : ''}`).join('<br>')}</p>` : ''
    const why = s.why?.length ? `<h2>${tr('Why he was there, and with whom')}</h2><dl class="why">${s.why.map((w) => `<dt>${esc(w.label)}</dt><dd${w.silent ? ' class="soft"' : ''}>${esc(w.text)}${w.quotes.map(([q, k, pg, plain]) => `<q dir="auto">${text(q)}</q>${T.quote_note ? theirs(plain) : ''}<cite>${src(k, pg)}</cite>`).join('')}</dd>`).join('')}</dl>` : ''
    $('#body').innerHTML = `<button class="act" data-back>${tr('Back')}</button><h1>${num(s)}${esc(s.title)}</h1>
      <p>${chip(s.grade)} <b>${esc(T.grades[s.grade][0])}.</b> <span class="soft">${esc(T.grades[s.grade][1])}</span></p>
      <dl><dt>${tr('Date')}</dt><dd>${when(s)}${s.date_printed ? `<br><span class="soft">${tr('As printed: “{t}”', { t: esc(s.date_printed) })}</span>` : ''}${s.date_note ? `<br><span class="soft">${esc(s.date_note)}</span>${refs(s.date_src)}` : ''}</dd>
      ${s.lo ? `<dt>${tr('Days')}</dt><dd>${s.days === 1 ? tr('On {day}.', { day: esc(s.when) }) : tr('Earliest {a}, latest {b}.', { a: esc(words(s.lo)), b: esc(words(s.hi)) })} <span class="soft">${esc(s.how_text)}${s.days_why && s.days_why !== s.how_text ? ' ' + esc(s.days_why) : ''}</span>${refs(s.days_src)}${s.stay ? `<br><span class="soft">He stayed ${s.stay} nights.</span>` : ''}
        <br><a class="act" href="day.html${esc(dayHash({ trail: T.id, lang: T.lang, day: s.lo }))}">${tr('See this day in the day view')}</a></dd>` : ''}
      ${place}</dl>
      <p>${esc(s.what)}</p>${why}${here}${s.why && s.quotes.length ? `<h2>${tr('The words')}</h2>` : ''}${quotes(s)}${s.refs?.length ? `<h2>${tr('What other works say, in short')}</h2><div class="refs">${s.refs.map(([k, t]) => `<p>${esc(t)} <span class="soft">(${src(k)})</span></p>`).join('')}</div>` : ''}${cands}
      <dl><dt>${tr('Shows')}</dt><dd>${esc(s.proves)}</dd><dt>${tr('Does not show')}</dt><dd>${esc(s.limits)}${refs(s.limits_src)}</dd></dl>
      ${s.with?.length ? `<h2>Recorded with him here that year</h2><p>${s.with.map((w) => `<button class="act" data-man="${esc(w.person)}">${esc(w.person)}</button>`).join(' ')}</p><p class="soft">From the records of his men: each was at this place in the year of this stop.</p>` : ''}
      ${near.length ? `<h2>${tr('Lines to and from here')}</h2>${near.map(legRow).join('')}` : ''}`
    $('#body').scrollTop = 0
    if (!move) return
    const pts = [...(s.c ? [s.c] : []), ...(s.candidates || []).map((k) => k.c)]
    if (pts.length > 1) fit(pts, 11)
    else if (pts.length) map.easeTo({ center: pts[0], zoom: s.abroad ? 5 : Math.max(map.getZoom(), 10) })
  }

  function showMany(ids) {
    st.view = ['many', ids]; focus(null)
    $('#body').innerHTML = `<button class="act" data-back>${tr('Back')}</button><h1>${esc(stop[ids[0]].place)}</h1><p class="soft">${tr('{n} records put him at this marker.', { n: ids.length })}</p>${ids.map((i) => stopRow(stop[i])).join('')}`
    $('#body').scrollTop = 0
  }

  function showLeg(id) {
    const l = T.legs.find((x) => x.id === id), a = stop[l.a], b = stop[l.b]; st.view = ['leg', id]; st.leg = id; focus(null)
    map.getSource('t-routes').setData(routesData()); fit(l.routes.flatMap((r) => r.travel ? r.travel.coords : r.coords))
    const sw = (i) => `<span class="sw" style="background:${T.hours ? WAY[l.routes[i].travel?.parts[0].kind] || '#8b93a1' : ROUTE_COL[i % ROUTE_COL.length]}"></span>`
    const one = T.roads
      ? (r, i) => `<div class="mention">${sw(i)} <b>${esc(r.label)}</b><br>
        ${routeLine(r)}. ${r.days} days' riding at ${T.speed.miles_per_day} miles a day.
        ${r.why ? `<p>${esc(r.why)}</p>` : ''}<p class="soft">By ${r.places.slice(1, -1).map(esc).join(', ') || 'no named place between'}.</p>
        ${r.plates.map((p) => `<button class="act" data-road="${T.roads.find((x) => x.plate === p).id}">See strip ${p}</button>`).join('')}</div>`
      : T.hours || HAN() ? (r, i) => `<div class="mention">${sw(i)} <b>${esc(l.summary)}</b>${r.travel ? `<p>${esc(r.travel.text)}</p>${HAN() ? `<ol class="dir">${r.travel.directions.map((d) => `<li><span class="g ${d.ground}"></span>${esc(d.text)}</li>`).join('')}</ol><p class="soft"><b>${tr('Why this way.')}</b> ${esc(r.travel.why_way)}</p>` : ''}` : ''}<p class="soft">${tr('{n} km in a straight line.', { n: amount(r.km) })}</p></div>`
      : (r, i) => `<div class="mention">${sw(i)} <b>${esc(r.label || (l.cls === 4 ? 'The order of the two stops' : `${r.places[0]} to ${mid(r.places[1])}`))}</b><br>${r.miles} miles in a straight line from ${esc(mid(r.places[0]))} to ${esc(mid(r.places[1]))}.
        ${r.travel ? `<p><b>${r.travel.parts?.length && r.travel.parts.every((x) => x.kind === 'sea') ? 'By sea, as modelled.' : r.travel.parts?.some((x) => x.kind === 'sea') ? 'By the model of land and sea.' : 'By the travel model.'}</b> ${esc(r.travel.text)}</p>${r.travel.check ? `<p class="${r.travel.fits ? 'soft' : 'find'}">${esc(r.travel.check)}</p>` : ''}
          ${r.travel.directions ? `<p><b>The way, stretch by stretch.</b></p><ol class="dir">${r.travel.directions.map((d) => `<li><span class="g ${d.ground}"></span>${esc(d.text)}</li>`).join('')}</ol><p class="soft"><b>Why this way.</b> ${esc(r.travel.why_way)} Places passed are today's names from the gazetteer, given so the way can be followed; the texts do not name them.</p>` : ''}` : ''}
        ${r.by_road ? `<p>${esc(r.by_road.text)}</p>${r.by_road.check ? `<p class="soft">${esc(r.by_road.check)}</p>` : ''}` : ''}</div>`
    const foot = T.roads
      ? (l.only_one ? 'Only one road between these towns was surveyed in 1675. Lanes that were never surveyed are not on this map.' : 'Dashed parts are straight links where no surveyed road is known. A real track would be longer.')
      : T.hours && l.cls === 4 ? tr('The thread shows the order only.') : l.cls === 4 && !T.travel ? 'The line shows the order only, so no way by road is sought for it.' : T.lines_note || 'Straight lines give the least possible miles. A road would be longer, and no road of his time is drawn yet.'
    $('#body').innerHTML = `<button class="act" data-back>${tr('Back')}</button><h1>${ends(l)}</h1>
      <p class="soft">${T.roads ? `${when(a)} to ${when(b)}` : tr('{a}, then {b}', { a: when(a), b: when(b) })}. ${esc(l.cls_text || CLASS[l.cls])}</p><p>${esc(l.note)}</p>
      ${l.time ? `<blockquote>“${text(l.time.says)}”<footer>${src(l.time.src, l.time.where)}. <span class="soft">${esc(l.time.label || 'The time the text allows.')}</span></footer></blockquote>` : ''}
      ${l.routes.map(one).join('')}<p class="soft">${foot}</p>
      ${T.roads ? '' : `<h2>${tr('The two stops')}</h2>${stopRow(a)}${stopRow(b)}`}`
    $('#body').scrollTop = 0
  }

  const romanSource = () => { const S = T.roman.source
    return `<p class="soft">${esc(S.title)}, version ${esc(S.version)}, published ${esc(S.published)}. ${esc(S.by)}. ${esc(S.licence)}. <a href="${esc(S.url)}" target="_blank" rel="noopener">The dataset</a>.
      Described in: ${esc(S.paper)}. <a href="${esc(S.paper_url)}" target="_blank" rel="noopener">The paper</a>. File ${esc(S.file)}, fetched ${esc(S.fetched)}.</p>` }

  function showRoman() {
    st.view = ['roman']; const R = T.roman, S = R.source
    $('#body').innerHTML = `<button class="act" data-back>Back</button><h1>The Roman roads drawn here</h1>
      <p class="find">${esc(R.finding)}</p>
      <p>${esc(S.period)}</p><p>${esc(S.britain)}</p>
      <h2>How sure the line of a road is</h2>
      <dl class="grades">${Object.entries(S.certainty).map(([k, v]) => `<dt></dt><dd><b>${esc(k)}.</b> ${esc(v)}${R.by_certainty[k] ? ` <span class="soft">${R.by_certainty[k].lines.toLocaleString('en')} lines, ${R.by_certainty[k].miles.toLocaleString('en')} miles here.</span>` : ''}</dd>`).join('')}</dl>
      <p class="soft">These are the dataset's own three marks, in its authors' meaning. On the map a hypothetical road is dashed, and a main road is drawn thicker than a secondary one.</p>
      <h2>How a way by road is worked out</h2>
      ${T.method.filter(([h]) => /^Ways/.test(h)).map(([, p]) => `<p>${esc(p)}</p>`).join('')}
      <p class="soft">${esc(T.roman.use_note || 'Many Roman roads were still used in the ninth century, but the file does not say which, and it holds no ridgeway or Saxon army path. A road here is a road he could have used, no more.')}</p>
      <h2>Source</h2>${romanSource()}`
    $('#body').scrollTop = 0
  }

  function showRomanRoad(p) {
    if (HAN()) { st.view = ['romanroad', p]; $('#body').innerHTML = `<button class="act" data-back>${tr('Back')}</button><h1>${esc(p[T.lang])}</h1><p>${esc(p['why_' + T.lang])}</p><p class="find">${ROAD_SURE(p)}</p><p class="soft">${esc(T.lines_note)}</p><h2>${tr('Source')}</h2>${JSON.parse(p.src).map((k) => `<p>${src(k)}</p>`).join('')}`; $('#body').scrollTop = 0; return }
    st.view = ['romanroad', p]; const S = T.roman.source
    const row = (k, v) => v ? `<dt>${k}</dt><dd>${esc(v)}</dd>` : ''
    $('#body').innerHTML = `<button class="act" data-back>Back</button><h1>${esc(p.name || 'Road with no name in the file')}</h1>
      <p class="soft">${p.era ? `A main road of the ${esc(p.era)}. ${esc(p.why)}` : 'A Roman road, as the dataset has it. The name is the file\'s own.'}</p>
      <dl>${row('Certainty', p.certainty)}${row('Rank', p.rank)}${row('Length', p.miles + ' miles for this line')}${row('Itinerary', p.itinerary)}${row('Cites', p.cites)}${row('Drawn by', p.drawn_by)}${row('Note', p.note)}${row('Line', p.id)}</dl>
      ${p.era ? '' : `<p>${esc(S.certainty[p.certainty] || '')}</p>`}
      ${p.era ? '' : `<p class="soft">${esc(S.period)}</p>`}
      <button class="act" data-roman>About these roads</button>
      <h2>Source</h2>${romanSource()}`
    $('#body').scrollTop = 0
  }

  const sighting = (x, withMan) => `<blockquote>${withMan ? `<button class="act" data-man="${esc(x.person)}">${esc(x.person)}</button> <span class="soft">${esc(x.role)}</span><br>` : ''}<b>${esc(cap(x.kind))}</b>, ${esc(x.date)}${x.place ? ` <span class="soft">at ${esc(x.place)}</span>` : ''}
      ${x.quote ? `<br>“${esc(x.quote)}”` : ''}<footer>${esc(x.source)}. <span class="soft">${esc(x.trust)}${x.archive ? `. Kept by ${esc(x.archive)}` : ''}${x.copy ? `. Surviving copy: ${esc(x.copy)}` : ''}${x.drafted ? `. Drawn up by ${esc(x.drafted)}` : ''}</span>
      ${x.witnesses ? `<br><span class="soft">Witnesses: ${esc(x.witnesses)}</span>` : ''}</footer></blockquote>`
  const byYear = (a, b) => (a.y2 || 0) - (b.y2 || 0)

  function showSpot(i) {
    const x = T.thanes.spots[i]; st.view = ['spot', i]
    $('#body').innerHTML = `<button class="act" data-back>Back</button><h1>${esc(x.drawn_at)}</h1>
      <p class="soft">As the records give it: ${esc(x.place)}.${x.note ? ` ${esc(cap(x.note))}.` : ''} ${x.gid ? geo([x.gid]) : ''}</p>
      ${x.ties.map((t) => `<p class="find">In the year of his own stop here: ${t.who.map(esc).join(', ')}.</p>${stopRow(stop[t.stop])}`).join('')}
      ${[...x.sightings].sort(byYear).map((y) => sighting(y, true)).join('')}<p class="soft">${esc(T.thanes.note)}</p>`
    $('#body').scrollTop = 0
  }

  function showCourt(i) {
    const e = T.court.estates[i]; st.view = ['court', i]
    $('#body').innerHTML = `<button class="act" data-back>Back</button><h1>Court assumed at ${esc(e.name)}</h1>
      <p class="find">Assumption. ${esc(T.court.why)}</p><p class="soft">${e.near_land ? `${esc(e.name)} is not a known royal estate.` : `Why ${esc(e.name)} counts as a royal estate:`} ${esc(e.why)}</p>
      ${e.acts.map((a) => `<blockquote><b>${esc(a.date)}</b>: he ${esc(a.kind)}${a.land ? ` <span class="soft">Land: ${esc(a.land)}${a.far ? `, about ${a.far} miles from here` : ''}.</span>` : ''}
        ${a.quote ? `<br>“${esc(a.quote)}”` : ''}<footer>${esc(a.source)}. <span class="soft">${esc(a.trust)}${a.archive ? `. Kept by ${esc(a.archive)}` : ''}${a.copy ? `. Surviving copy: ${esc(a.copy)}` : ''}</span>
        ${a.witnesses ? `<br><span class="soft">Witnesses: ${esc(a.witnesses)}</span>` : ''}
        <br><span class="soft">His last known stop before it: ${esc(stop[a.last].title)}, ${a.last_year}, ${a.miles} miles from ${esc(e.name)}.</span></footer></blockquote>`).join('')}`
    $('#body').scrollTop = 0; map.easeTo({ center: e.c, zoom: Math.max(map.getZoom(), 9) })
  }

  function showDane(i) {
    const k = T.danes.camps[i]; st.view = ['dane', i]
    const his = T.stops.filter((s) => s.c && Math.abs(s.year - k.year) <= 1 && Math.hypot((s.c[0] - k.c[0]) * 43, (s.c[1] - k.c[1]) * 69) <= 5)
    $('#body').innerHTML = `<button class="act" data-back>Back</button><h1>The Danish army at ${esc(k.place)}, ${k.year}</h1>
      <p class="soft">${esc(cap(k.army))}: ${esc(k.what)}.${k.printed !== k.year ? ` The annal is headed ${k.printed}; this translation's years run a year late here.` : ''}</p>
      <blockquote>“${text(k.quote)}”<footer>${src('asc', 'annal ' + k.printed)}</footer></blockquote>
      <p class="soft">Drawn at ${esc(k.drawn_at)}${k.gid ? `, ${geo([k.gid])}` : ''}.${k.rough ? ` ${esc(k.rough)}.` : ''}</p>
      ${his.length ? `<h2>${esc(lead().name)} at the same place</h2>${his.map(stopRow).join('')}` : ''}<p class="soft">${esc(T.danes.note)}</p>`
    $('#body').scrollTop = 0; map.easeTo({ center: k.c, zoom: Math.max(map.getZoom(), 8) })
  }

  function showPerson(id) {
    const p = T.people.find((x) => x.id === id); st.view = ['person', id]; st.person = id; map.getSource('t-person').setData(DATA['t-person']())
    const pts = p.seen.filter((x) => x.c).map((x) => x.c)
    $('#body').innerHTML = `<button class="act" data-back>${tr('Back')}</button><h1>${esc(p.name)}</h1><p class="soft">${esc(cap(p.role))}.${p.also.length ? ' ' + tr('Also written {names}.', { names: p.also.map(esc).join(', ') }) : ''} ${tr('{records} in the texts used here, {n} on the map.', { records: records(p.seen.length), n: pts.length })}</p>
      <a class="act" href="day.html${esc(dayHash({ trail: T.id, lang: T.lang, ...(T.hours ? { day: p.seen[0].lo } : {}), who: [lead().id, p.id] }))}">${tr('Set beside {name} in the day view', { name: esc(lead().name) })}</a>
      ${p.seen.map((x) => `<blockquote><b>${esc(cap(x.when))}</b>${x.place ? ` <span class="soft">${T.hours || HAN() ? esc(x.place) : `at ${esc(x.place)}${x.rough ? ` (${esc(x.rough)})` : ''}`}${T.hours && x.rough ? ` (${esc(x.rough)})` : ''}</span>` : ` <span class="soft">${tr('no place given')}</span>`}: ${esc(x.what)}.<br>“<bdi>${text(x.quote)}</bdi>”${T.quote_note ? theirs(x.quote_tr) : ''}<footer>${src(x.src, x.where)}${T.hours && x.trust ? `. <span class="soft">${esc(x.trust)}</span>` : ''}</footer></blockquote>
        ${x.stop ? `<button class="act" data-stop="${x.stop}">${T.hours || HAN() ? tr('{name}: the stop here', { name: esc(lead().name) }) : `${esc(lead().name)}'s stop here`}</button>` : ''}`).join('')}`
    $('#body').scrollTop = 0
    if (pts.length > 1) fit(pts, 9); else if (pts.length) map.easeTo({ center: pts[0], zoom: Math.max(map.getZoom(), 8) })
  }

  function showMen() {
    st.view = ['men']
    $('#body').innerHTML = `<button class="act" data-back>Back</button><h1>The men around him</h1><p class="find">${esc(T.thanes.finding)}</p><p class="soft">${esc(T.thanes.note)}</p>
      ${T.thanes.men.map((m) => `<button class="row" data-man="${esc(m.name)}"><b>${esc(m.name)}</b> <span class="soft">${esc(m.role)}</span><small>${m.trail ? `Trail through ${m.trail} places. ` : ''}${m.n} record${m.n > 1 ? 's' : ''}, ${m.placed} on the map</small></button>`).join('')}`
    $('#body').scrollTop = 0
  }

  function showMan(name) {
    st.view = ['man', name]; st.man = name; map.getSource('t-man').setData(DATA['t-man']())
    const tr = T.thanes.trails[name]
    const all = [...T.thanes.spots.flatMap((x, i) => x.sightings.filter((y) => y.person === name).map((y) => ({ ...y, i, c: x.c }))), ...T.thanes.unplaced.filter((y) => y.person === name)].sort(byYear)
    const pts = all.filter((y) => y.c).map((y) => y.c)
    $('#body').innerHTML = `<button class="act" data-back>Back</button><button class="act" data-men>All the men</button><h1>${esc(name)}</h1><p class="soft">${esc(all[0]?.role || '')}. ${all.length} record${all.length > 1 ? 's' : ''} in order of time, ${pts.length} on the map.</p>
      ${tr ? `<h2>His trail</h2><p class="find">Assumption. His dated places are joined in order of time by the travel model, as a purple dashed line. No text records these journeys, and he will have been at many places between that no record names.</p>
      ${tr.map((l) => `<div class="mention"><b>${esc(l.a)} (${l.ya}) to ${esc(l.b)} (${l.yb})</b><br>${l.miles} miles, ${esc(l.days)} for ${esc(l.party.toLowerCase())}.</div>`).join('')}<h2>The records</h2>` : '<p class="soft">No trail: fewer than two of his records give both a place and a date.</p>'}
      ${all.map((y) => sighting(y, false) + (y.i != null ? `<button class="act" data-spot="${y.i}">Show ${esc(T.thanes.spots[y.i].drawn_at)}</button>` : `<p class="soft">${y.place ? 'This place cannot be drawn.' : 'At court; the record does not say where the court was.'}</p>`)).join('')}`
    $('#body').scrollTop = 0
    if (pts.length > 1) fit(pts, 10); else if (pts.length) map.easeTo({ center: pts[0], zoom: Math.max(map.getZoom(), 9) })
  }

  const TOP = 8
  const townRow = (x) => `<button class="row" data-town="${DI.towns.indexOf(x)}"><span class="dot" style="background:#1f6b5c"></span> <b>${esc(x.name)}</b><small>${daysOf(x.days)}${x.taken ? ` (${tr('{n} of them assumed', { n: x.taken })})` : ''}, ${x.first === x.last ? words(x.first) : span(x.first, x.last)}</small></button>`
  function showTown(i) {
    const x = DI.towns[i], v = DI.visits(x.key); st.view = ['town', i]
    $('#body').innerHTML = `<button class="act" data-back>${tr('Back')}</button><h1>${esc(x.name)}</h1><p>${tr('{days} with a record here.', { days: daysOf(x.days) })}${x.taken ? ` ${tr('On {n} of them the entry names no place, and he is taken to be still here.', { n: x.taken })}` : ''}</p>
      <p class="soft">${tr('Each line is a time he is recorded here. It opens on its first day, with the words of the source.')}</p>
      ${v.map((r) => `<a class="row" href="day.html${esc(dayHash({ trail: T.id, lang: T.lang, day: r.a, zoom: 'days' }))}"><b>${r.a === r.b ? words(r.a) : cap(span(r.a, r.b))}</b><small>${daysOf(r.days)}</small></a>`).join('')}`
    $('#body').scrollTop = 0; map.easeTo({ center: x.c, zoom: Math.max(map.getZoom(), 7) })
  }
  function showTowns() {
    st.view = ['towns']; fit(DI.towns.map((x) => x.c))
    $('#body').innerHTML = `<button class="act" data-back>${tr('Back')}</button><h1>${tr('All {n} places', { n: DI.towns.length })}</h1><p class="soft">${tr('{n} places, by the number of days with a record there. A day can count for more than one place.', { n: DI.towns.length })}</p>${DI.towns.map(townRow).join('')}`
    $('#body').scrollTop = 0
  }

  function showHunt(i) {
    const h = T.hunt.places[i]; st.view = ['hunt', i]
    $('#body').innerHTML = `<button class="act" data-back>Back</button><h1>${esc(h.place)}</h1>
      <p class="soft">A village of the Essex hunt. As printed: ${h.printed.map((p) => `“${esc(p)}”`).join(', ')}. ${geo([h.gid])}</p>
      ${h.note ? `<p class="soft">${esc(h.note)}</p>` : ''}<p>${esc(T.hunt.what)}</p>
      ${h.entries.map((e) => `<blockquote>${esc(e.heading)}<footer>${esc(e.date_shown)}. ${src(T.hunt.source, e.page)}${e.note ? `<br>${esc(e.note)}` : ''}</footer></blockquote>`).join('')}`
    map.easeTo({ center: h.c, zoom: Math.max(map.getZoom(), 10) })
  }

  function showHuntAll() {
    st.view = ['huntall']; fit(T.hunt.places.map((h) => h.c))
    $('#body').innerHTML = `<button class="act" data-back>Back</button><h1>Villages of the Essex hunt</h1><p>${esc(T.hunt.what)}</p>
      <p class="soft">${T.hunt.unplaced} more dated headings name no place.</p>
      ${T.hunt.places.map((h, i) => `<button class="row" data-hunt="${i}"><b>${esc(h.place)}</b><small>${[...new Set(h.entries.map((e) => e.date_shown))].join(', ')}</small></button>`).join('')}`
  }

  function showRoad(id) {
    const r = T.roads.find((x) => x.id === id); st.view = ['road', id]
    fit(r.points.filter((p) => p.c && p.side === 'on').map((p) => p.c))
    $('#body').innerHTML = `<button class="act" data-back>Back</button><h1>Plate ${r.plate}: ${esc(r.title)}</h1>
      <p class="soft">Surveyed for John Ogilby, 1675. Read from John Senex's pocket edition, reprinted ${r.edition}. <a href="${esc(r.page)}" target="_blank" rel="noopener">David Rumsey ${esc(r.list_no)}</a></p>
      <button class="act" data-strip="${r.id}">See the strip</button>
      <p class="soft">A linked name opens the strip at that name. The red boxes are placed by a text reader, so one can sit on a neighbouring word.</p>
      <p class="soft">Miles are counted from ${esc(r.zero)}. ${esc(T.miles_note)}</p>
      <table class="pts"><tr><th>As printed</th><th>Mile</th><th>Today</th></tr>${r.points.map((p, i) => `<tr class="${p.side}"><td>${p.x != null ? `<button class="act" data-strip="${r.id}" data-pt="${i}">${esc(p.printed)}</button>` : esc(p.printed)}</td>
        <td>${esc(p.mile)}${p.read === 'table' ? '' : '<span class="soft"> ~</span>'}</td><td>${p.modern ? esc(p.modern) : '<span class="soft">not placed</span>'}${p.side === 'beside' ? '<span class="soft"> (beside the road)</span>' : ''}${p.modern && !p.c ? '<span class="soft"> (not in the gazetteer)</span>' : ''}</td></tr>`).join('')}</table>
      <p class="soft">~ read off the mile marks. Without it, the figure is from the strip's printed table.</p>
      ${r.notes.map((n) => `<p class="soft">${esc(n)}</p>`).join('')}`
  }

  function showGround() {
    st.view = ['ground']
    const s = TR.trials.find((x) => x.id === 'stour'), c = TR.trials.find((x) => x.id === 'control'), m = TR.method, o = s.other_settings, S = TR.source
    const more = (c.printed_miles - c.straight_miles).toFixed(1), got = (c.path_miles - c.straight_miles).toFixed(1)
    $('#body').innerHTML = `<button class="act" data-back>Back</button><h1>The ground by laser survey: a trial</h1>
      <p class="soft">${esc(S.name)}, ${esc(S.by)}. Fetched ${esc(s.fetched)}. ${esc(S.licence)}. ${esc(S.credit)} <a href="${esc(S.page)}" target="_blank" rel="noopener">The dataset</a></p>
      <p>The height of the ground has been measured from the air with a laser, with buildings and trees taken off. The trial asks one thing: if a path is laid by the ground alone, does it find the road?</p>
      <p class="find">Not yet. The picture of the ground is useful to the eye. The computed path is not evidence: it moves when a setting changes, and in gentle country it comes out at ${c.path_miles} miles where the survey of 1675 printed ${miles(c.printed_miles)}.</p>
      <h2>1. ${esc(s.title)}</h2><p>${esc(s.why)}</p>
      <dl><dt>Straight</dt><dd>${s.straight_miles} miles</dd><dt>By the ground</dt><dd>${s.path_miles} miles, ${s.wet_metres} m of it over wet ground</dd>
      <dt>Crossing</dt><dd>At ${esc(s.check.place)}: the path passes ${s.check.path_passes_m} m from it. The straight line passes ${o['wet ground ignored'].path_passes_m} m from it too, so this does not test the method.</dd>
      <dt>Other settings</dt><dd>Wet ground 5 times slower: ${o['wet 5 times slower'].miles} miles. Wet below 2 m: ${o['wet level 2 m'].miles}. Wet below 4 m: ${o['wet level 4 m'].miles}. Wet ground 30 times slower: ${o['wet 30 times slower'].miles} miles, and the path leaves ${esc(s.check.place)} for a crossing far upstream, near the edge of the area fetched.</dd></dl>
      <button class="act" data-gshow="stour">Show this stretch</button><button class="act" data-gshow="stour-detail">Closer view of the crossing</button>
      <p class="soft">The closer view shows why the path cannot be trusted here: the dry ways across the valley are the banks of today's railway and road. The survey shows today's ground, not the ground of 1645.</p>
      <h2>2. ${esc(c.title)}</h2><p>${esc(c.why)}</p>
      <dl><dt>Printed 1675</dt><dd>${miles(c.printed_miles)} miles</dd><dt>Straight</dt><dd>${c.straight_miles} miles, place to place</dd><dt>By the ground</dt><dd>${c.path_miles} miles</dd></dl>
      <p>The road of 1675 is ${more} miles longer than the straight lines. The ground accounts for ${got} of that, and the grid can measure a line up to 3% long by itself. Here the land is gentle and the bends of the road have other causes.</p>
      <button class="act" data-gshow="control">Show this stretch</button>
      <h2>How the path is laid</h2>
      <p class="soft">The 1 m survey is taken at cells of about ${Math.round((m.cell_m[0] + m.cell_m[1]) / 2)} m. The path is the quickest way on foot from place to place, with walking speed on slopes by ${esc(m.speed)}. Ground lower than ${m.wet_below_m} m above sea level, or with no reading (open water), counts as wet and is ${m.wet_slow} times slower: it slows a traveller, it does not stop one. Steps go ${m.moves} ways, so a straight line is measured at most 3% long.</p>
      <p class="soft">On the trail the link from Manningtree to Capel St Mary stays a straight line. Wet ground is tinted blue. The slider above the map fades the picture.</p>`
  }
  const gshow = (id) => { st.ground = id; vis(); fit(pics.find((p) => p.id === id).corners, 15) }

  const strip = (id, pt) => { const r = T.roads.find((x) => x.id === id), p = pt == null ? null : r.points[+pt]
    openOriginal({ year: r.edition, title: `Plate ${r.plate}. ${r.title}`, iiif: r.iiif }, p && [p.x, p.y, p.w], { rects: p ? null : r.points.filter((q) => q.x != null).map((q) => [q.x, q.y, q.w, { n: q.printed }]) }) }

  $('#body').addEventListener('click', (e) => {
    if (!st.on || !T) return
    const b = e.target.closest('button'); if (!b) return
    const d = b.dataset
    if (d.trail) { use(d.trail); return }
    if (d.lang) { kept(d.lang); use(st.who, d.lang); return }
    if (st.man && !d.man && !d.spot) { st.man = null; map.getSource('t-man').setData(DATA['t-man']()) }
    if (st.person && !d.person) { st.person = null; map.getSource('t-person').setData(DATA['t-person']()) }
    if (st.leg && !d.road && !d.strip) { st.leg = null; map.getSource('t-routes').setData(routesData()) }
    if ('back' in d) { if (st.ground) { st.ground = null; vis() } home() }
    else if ('roman' in d) showRoman()
    else if ('men' in d) showMen()
    else if (d.dane) showDane(+d.dane)
    else if (d.court) showCourt(+d.court)
    else if (d.person) { const p = T.people.find((x) => x.id === d.person); if (p.man) showMan(p.man); else if (p.id === lead().id) home(); else showPerson(p.id) }
    else if (d.man) showMan(d.man)
    else if (d.spot) { showSpot(+d.spot); map.easeTo({ center: T.thanes.spots[+d.spot].c, zoom: Math.max(map.getZoom(), 10) }) }
    else if ('ground' in d) showGround()
    else if (d.gshow) gshow(d.gshow)
    else if (d.stop) showStop(d.stop)
    else if (d.leg) showLeg(d.leg)
    else if (d.town) showTown(+d.town)
    else if ('towns' in d) showTowns()
    else if (d.hunt) showHunt(+d.hunt)
    else if ('huntall' in d) showHuntAll()
    else if (d.strip) strip(d.strip, d.pt)
    else if (d.road) showRoad(d.road)
    else if ('diagram' in d) openOriginal({ year: T.diagram.year, title: T.diagram.title, iiif: T.diagram.iiif }, null, { view: T.diagram.region })
  })
  $('#body').addEventListener('input', (e) => {
    if (st.on && T && 'find' in e.target.dataset) {
      const found = e.target.value.trim() ? search(T.people, e.target.value, 8) : []
      $('#body').querySelector('[data-found]').innerHTML = found.map((p) => `<button class="row" data-person="${esc(p.id)}"><b>${esc(p.name)}</b> <span class="soft">${esc(p.role)}</span><small>${tr('{records}, {n} on the map', { records: records(p.seen.length), n: p.seen.filter((x) => x.c).length })}${p.also.length ? '. ' + tr('Also written {names}.', { names: p.also.map(esc).join(', ') }).slice(0, -1) : ''}</small></button>`).join('')
        || (e.target.value.trim() ? `<p class="soft">${tr('Nobody of that name in the records used here.')}</p>` : '')
      return }
    if (!st.on || !T || !('year' in e.target.dataset)) return
    st.year = +e.target.value === years()[0] ? null : +e.target.value
    $('#body').querySelector('[data-yearlab]').textContent = st.year ?? 'All years'
    for (const k of ['t-stops', 't-routes', 't-heat', 't-thanes', 't-court', 't-danes', 't-danes-line']) map.getSource(k).setData(DATA[k]())
  })
  $('#body').addEventListener('change', (e) => {
    if (!st.on || !T) return
    const i = e.target
    if ('who' in i.dataset) use(i.value)
    else if (i.dataset.opt) { st[i.dataset.opt] = i.checked; if (i.dataset.opt === 'E') { map.getSource('t-stops').setData(stopsData()); home() }
      if (['ways', 'model', 'guess', 'straight', 'far'].includes(i.dataset.opt)) map.getSource('t-routes').setData(routesData()); vis() }
    else if (i.name === 'under') { st.under = i.value; under() }
  })

  async function use(id, lang) {
    const p = people.find((x) => x.id === id) || menu[0], read = async (url) => (await fetch(url)).json()
    const l = pickLanguage(lang, p.languages && Object.keys(p.languages), kept()), url = p.languages?.[l] || p.file
    const data = files[url] ||= await read(url)
    if (l !== 'en') dicts[l] ||= await read(`lang/${l}.json`)
    if (data.diary) files[data.diary] ||= await read(data.diary)
    setLanguage(l, dicts[l]); setWoman(data.lead?.woman); translatePage(document); setCalendar(data.calendar); setYearShift(data.year_shift)
    T = data; DI = data.diary ? diaryOf(files[data.diary], l) : null; st.who = p.id; st.leg = null; st.ground = null; st.under = ''; st.view = null; st.focus = null; st.year = null; st.man = null; st.person = null
    stop = Object.fromEntries(T.stops.map((s) => [s.id, s]))
    TR = T.terrain || null; pics = TR ? [...TR.trials, ...(TR.details || [])] : []
    for (const x of pics) if (!imgs.includes(x.id)) {
      map.addSource('t-img-' + x.id, { type: 'image', url: x.image, coordinates: x.corners })
      const l = { id: 't-img-' + x.id, type: 'raster', source: 't-img-' + x.id, paint: { 'raster-opacity': $('#op').value / 100, 'raster-fade-duration': 0 } }
      map.addLayer({ ...l, layout: { visibility: 'none' } }, 't-band'); L.push(l); imgs.push(x.id)
    }
    for (const k in DATA) map.getSource(k).setData(DATA[k]())
    if (!st.on) return
    history.replaceState(null, '', '#trail/' + p.id + (p.languages ? '/' + l : ''))
    $('#opacity').hidden = !!(T.hours || HAN()) && !T.overlays.length
    vis(); under(); home(); $('#body').scrollTop = 0
    map.fitBounds([[T.bbox[0], T.bbox[1]], [T.bbox[2], T.bbox[3]]], { padding: 60, duration: 0 })
  }

  return {
    people,
    get data() { return T },
    show(id) { st.on = true; const h = location.hash.match(/^#trail\/([^/]+)(?:\/(\w+))?/) || []; return use(id || st.who || h[1], h[2]) },
    hide() { st.on = false; $('#opacity').hidden = false; setLanguage('en'); setWoman(false); translatePage(document); vis(); if (map.getLayer('t-old')) map.setLayoutProperty('t-old', 'visibility', 'none'); pop.remove(); history.replaceState(null, '', location.pathname + location.search) }
  }
}
