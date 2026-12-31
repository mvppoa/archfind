// The sea page: the crossings of three ages on one map and side by side. Data: sea.json, built by tools/montar_mar.py.
// What to show for an age is worked out in sealogic.mjs, which has its own tests.
import * as maplibregl from 'maplibre-gl'
import { readHash, writeHash, settle, inAge, havenShown, havenName, bars, sameWay, yearWords, nextOnWay, nearest } from './sealogic.mjs'

const $ = (s) => document.querySelector(s)
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]))
const fc = (f) => ({ type: 'FeatureCollection', features: f })
const D = await (await fetch('sea.json')).json()
const ERA = Object.fromEntries(D.eras.map((e) => [e.id, e]))
const ERAS = D.eras.map((e) => e.id)
const HAVEN = Object.fromEntries(D.havens.map((h) => [h.id, h]))
const CROSS = Object.fromEntries(D.crossings.map((c) => [c.id, c]))
const COAST = Object.fromEntries(D.coast.map((c) => [c.id, c]))
const LENGTH = Object.fromEntries(D.lengths.map((l) => [l.id, l]))
const INK = '#1d2126'
const KIND = {
  recorded: 'Both havens are named by a text. The line over the water is drawn by the model, not recorded.',
  proposed: 'A proposal, not a record: who makes it is said below.',
  assumed: 'Assumed in William’s trail: where a haven is not named, the pair that takes the least time among the havens his texts name.',
  onward: 'A journey by sea that a text records. One end is the haven the text names; the other is the place his record next has him, which no text names as a haven.',
}
const RANK = { both: ['r', 'both havens named'], proposed: ['b', 'havens proposed'], one: ['x', 'one haven named'], none: ['x', 'no haven named'] }
// the address, made to agree with what the page has: an unknown age shows all ages, and the age follows the crossing chosen
function read() {
  const s = settle(readHash(location.hash), ERAS, CROSS)
  if (writeHash(s) !== location.hash) history.replaceState(null, '', writeHash(s) || location.pathname + location.search)
  return s
}
let st = read()

const src = (k) => D.sources[k] ? `<a href="${esc(D.sources[k].url)}" target="_blank" rel="noopener" title="${esc(D.sources[k].title)}">${esc(D.sources[k].short)}</a>` : esc(k)
const srcs = (ks) => ks.map(src).join('; ')
const dot = (era) => `<i class="dot" aria-hidden="true" style="background:${ERA[era].colour}"></i>`
const age = (era) => `${dot(era)} <span class="soft">${esc(ERA[era].title)}</span>`          // in a table cell: the dot and the name of the age
const quote = (q) => `<blockquote><q>${esc(q[0])}</q><cite>${src(q[1])}, ${esc(q[2])} ${q[3]
  ? '<span class="held" title="Checked word for word against the copy held in the collection, each time the page is built">held here</span>'
  : '<span class="page" title="Read on the linked page and checked there once; this text is not in the collection yet">read on its page</span>'}</cite></blockquote>`
const sel = (key, html, cls = '') => `<button type="button" class="${cls}" data-sel="${esc(key)}">${html}</button>`

// ---- the card: all crossings, or one crossing, one haven, one stretch of old shore -----------------------------------------------
function rowOf(c) {
  const main = c.lines.filter((l) => !l.along)
  const sum = main.length ? `${esc(main[0].label)}, ${main[0].nm} sea miles${main.length > 1 ? ` and ${main.length - 1} more` : ''}` : 'no line drawn'
  return sel(`x:${c.id}`, `<b>${yearWords(c.year)}</b><span>${esc(c.title)}<span class="st ${RANK[c.rank][0]}">${RANK[c.rank][1]}</span></span><small>${sum}</small>`, 'row')
}

const havenChip = (h) => sel(`h:${h.id}`, esc(h.label))
const noteChip = (n) => sel(`s:${n.id}`, `<i class="lz" aria-hidden="true"></i>${esc(n.title)}`)
// the havens of a crossing, each a button that opens its card
function places(c) {
  const ids = [...new Set([...c.a, ...c.b, ...c.then])].filter((x) => HAVEN[x])
  return ids.length ? `<div class="chips" aria-label="The havens of this crossing">${ids.map((x) => havenChip(HAVEN[x])).join('')}</div>` : ''
}
// the havens and the notes on the old shore of an age, each a button that opens its card
function placesOf(era) {
  const hs = D.havens.filter((h) => h.eras.includes(era)), ns = D.coast.filter((n) => n.eras.includes(era))
  return `<h3>Havens of this age</h3><div class="chips">${hs.map(havenChip).join('')}</div>${ns.length ? `<h3>Where the shore has moved</h3><div class="chips">${ns.map(noteChip).join('')}</div>` : ''}`
}

function home() {
  const shown = st.era === 'all' ? D.eras : [ERA[st.era]]
  return `<h1>${esc(D.title)}</h1>
    ${st.era === 'all' ? `<p>${esc(D.scope)}</p><p class="find">${esc(D.finding)}</p>` : ''}
    ${shown.map((e) => `<h2>${dot(e.id)}${esc(e.title)} <small>${esc(e.years)}</small></h2><p>${esc(e.text)}</p><p class="find">${esc(e.finding)}</p>
      ${inAge(D.crossings, e.id).map(rowOf).join('')}${placesOf(e.id)}`).join('')}
    <details><summary>How the ways are drawn, and how far to trust them</summary><p>${esc(D.model_note)}</p><p>${esc(D.units_note)}</p><p>${esc(D.hours_note)}</p>${D.method.map((m) => `<p>${esc(m)}</p>`).join('')}</details>`
}

function lengthsOf(c) {
  const ls = c.lengths.map((k) => LENGTH[k]).filter(Boolean)
  if (!ls.length) return ''
  const mine = new Set(c.lines.map((l) => [l.a, l.b].sort().join('|')))
  return `<h2>What the texts say it measures</h2>${ls.map((l) => {
    const rows = l.against.filter((r) => mine.has([r.a, r.b].sort().join('|')))
    return `<p><b>${l.n} ${esc(l.unit)}</b>, which is ${l.nm} sea miles: ${src(l.src)}, ${esc(l.where)}. ${esc(l.note)}</p>
      ${rows.map((r) => `<p class="soft">${esc(r.label)}, ${r.nm} sea miles as drawn: the text’s figure ${r.verdict === 'agrees' ? '<span class="ok">agrees</span> to within a fifth' : `is <span class="off">${r.verdict}</span>, ${Math.round(r.share * 100)}% of the way drawn`}.</p>`).join('')}`
  }).join('')}`
}

function crossingCard(c) {
  const others = sameWay(D.crossings, c)
  return `${sel('', '‹ All crossings', 'up')}
    <h1>${esc(c.title)}<small>${dot(c.era)} ${esc(ERA[c.era].title)} · ${esc(c.when)} · ${esc(c.who)}</small></h1>
    <p><span class="st ${RANK[c.rank][0]}">${RANK[c.rank][1]}</span> ${esc(c.rank_text)}</p>
    <dl><dt>From</dt><dd>${esc(c.from_says)}</dd><dt>To</dt><dd>${esc(c.to_says)}</dd></dl>
    <p>${esc(c.text)}</p>
    <h2>The way over the water</h2>
    ${c.lines.length ? c.lines.map((l) => `<div class="way ${l.kind}" style="border-left-color:${ERA[c.era].colour}"><b>${esc(l.label)}</b><span class="nm">${l.nm} sea miles</span>
        <small>${esc(KIND[l.kind])}${l.courses ? ` Courses: ${esc(l.courses)}.` : ''} ${l.notes.map(esc).join(' ')}</small></div>`).join('') : '<p class="soft">No line is drawn.</p>'}
    ${places(c)}
    ${Object.entries(c.by).map(([h, text]) => `<p class="why"><b>${esc(HAVEN[h]?.label || h)}.</b> ${esc(text)}</p>`).join('')}
    <h2>Hours and pace</h2>
    ${c.times.length ? c.times.map((tm) => `<p><b>${esc(tm.label)}:</b> ${esc(tm.knots_words)}. ${esc(tm.text)}</p><p class="why">${esc(tm.day_why)} ${src(tm.day_src)}</p>${tm.says.map(quote).join('')}`).join('')
      + '<p class="soft">A pace worked out here from the text’s own marks of time. It is not a record, and it counts any time at anchor.</p>'
      : `<p class="soft">The text gives no marks of time, so no pace is worked out${c.page && c.lines.length ? `. William’s trail takes ${D.william.knots} knots for such a passage` : ''}.</p>`}
    ${c.page && c.lines.length ? `<details><summary>Why William’s trail takes ${D.william.knots} knots</summary><p>${esc(D.william.knots_why)}</p></details>` : ''}
    ${lengthsOf(c)}
    ${c.says.length ? `<h2>The words</h2>${c.says.map(quote).join('')}` : ''}
    ${c.src.length ? `<h2>Where it is told</h2><p>Told here in other words, because the English of this text is still in copyright. Read it at: ${srcs(c.src)}.</p>` : ''}
    ${c.unknown ? `<h2>Not known</h2><p>${esc(c.unknown)}</p>` : ''}
    ${others.length ? `<h2>Also drawn on this way</h2><div class="chips">${others.map((o) => sel(`x:${o.id}`, `${yearWords(o.year)} ${esc(o.title)}`)).join('')}</div>` : ''}
    ${c.page ? `<a class="link" href="${esc(c.page)}">Open William’s trail</a>` : ''}
    ${c.not_in_trail ? '<p class="soft">This crossing is not in William’s trail yet.</p>' : ''}`
}

function havenCard(h) {
  return `${sel('', '‹ All crossings', 'up')}
    <h1>${esc(h.label)}<small>${esc(h.site_word)}. ${esc(h.site_text)}</small></h1>
    ${h.eras.length > 1 ? `<p class="find">Used, or proposed, in ${h.eras.length} of the three ages.</p>` : ''}
    ${h.eras.map((e) => { const a = h.ages[e]; return `<h2>${dot(e)}${esc(ERA[e].title)}</h2><p><b>${esc(a.name)}</b> ${a.proposed ? '<span class="st b">a proposal</span>' : ''}</p><p>${esc(a.text)}</p>
      ${a.src.length ? `<p class="soft">Sources: ${srcs(a.src)}</p>` : ''}
      ${a.crossings.length ? `<div class="chips">${a.crossings.map((id) => sel(`x:${id}`, `${yearWords(CROSS[id].year)} ${esc(CROSS[id].title)}`)).join('')}</div>` : ''}` }).join('')}`
}

const coastCard = (n) => `${sel('', '‹ All crossings', 'up')}
  <h1>${esc(n.title)}<small>The old shore: ${n.eras.map((e) => esc(ERA[e].title)).join('; ')}</small></h1>
  <p>${esc(n.text)}</p><p class="soft">Sources: ${srcs(n.src)}</p>
  <p class="why">The map of land and sea used on this page draws today’s shore. Old shores are noted here, not drawn, until a coastline is in the collection.</p>`

function card() {
  const [k, id] = (st.sel || '').split(/:(.*)/)
  if (k === 'x' && CROSS[id]) return crossingCard(CROSS[id])
  if (k === 'h' && HAVEN[id]) return havenCard(HAVEN[id])
  if (k === 's' && COAST[id]) return coastCard(COAST[id])
  return home()
}

// ---- side by side ---------------------------------------------------------------------------------------------------------------
function compare() {
  const bs = bars(D.crossings, ERAS), max = Math.max(...bs.map((b) => b.nm))
  const fill = (b) => b.kind === 'recorded' ? ERA[b.era].colour : b.kind === 'proposed'
    ? `repeating-linear-gradient(135deg, ${ERA[b.era].colour} 0 5px, #fff 5px 8px)` : b.kind === 'onward'
      ? `repeating-linear-gradient(90deg, ${ERA[b.era].colour} 0 14px, #fff 14px 17px, ${ERA[b.era].colour} 17px 20px, #fff 20px 23px)` : `repeating-linear-gradient(90deg, ${ERA[b.era].colour}99 0 3px, #fff 3px 6px)`
  return `<div><h1>${esc(D.title)}: the ages side by side</h1><p class="find">${esc(D.finding)}</p>
    <h2>The same water, measured by one rule</h2>
    <p class="soft">Each bar is a way drawn over the water, in sea miles. Solid: both havens are named by a text. Slanted stripes: a proposal. Fine stripes: assumed in William’s trail. Long and short dashes: a recorded journey by sea drawn on to a place that is not a haven. Choose a bar to see the crossing on the map.</p>
    <div class="bars">${ERAS.map((e) => `<div class="era">${dot(e)}${esc(ERA[e].title)}</div>` + bs.filter((b) => b.era === e).map((b) =>
      sel(`x:${b.ids[0]}`, `<span class="l" title="${esc(b.label)}">${esc(b.label)}${b.ids.length > 1 ? ` <small class="soft">(${b.ids.length} crossings)</small>` : ''}</span><span class="b" style="width:${(b.nm / max * 100).toFixed(1)}%;background:${fill(b)}"></span><span class="v">${b.nm} sea miles</span>`)).join('')).join('')}</div>
    <h2>What the texts say the sea measures</h2>
    <p class="soft">${esc(D.units_note)} A figure agrees when it is within a fifth of the way drawn.</p>
    <table><tr><th>Text</th><th>Its figure</th><th>In sea miles</th><th>Against the ways measured</th></tr>
    ${D.lengths.map((l) => `<tr><td>${src(l.src)}, ${esc(l.where)}<br><span class="soft">${esc(l.what)}</span></td><td class="n">${l.n} ${esc(l.unit)}</td><td class="n">${l.nm}</td>
      <td>${l.against.map((r) => `${esc(r.label)}, ${r.nm}: <span class="${r.verdict === 'agrees' ? 'ok' : 'off'}">${r.verdict}</span>`).join('<br>')}<br><span class="soft">${esc(l.note)}</span></td></tr>`).join('')}</table>
    <h2>Hours and pace</h2>
    <p class="soft">No text of any of the three ages gives a speed. The first rows are worked out here from the marks of time in the texts; the others are what modern copies of old ships have done, and the setting of one modern model.</p>
    <table><tr><th>Age</th><th>What</th><th>Figure</th><th>How it is known</th></tr>
    ${D.pace.map((p) => `<tr><td>${age(p.era)}</td><td>${p.crossing ? sel(`x:${p.crossing}`, `<u>${esc(p.who)}</u>`) : esc(p.who)}<br><span class="soft">${esc(p.what)}</span></td><td><b>${esc(p.figure)}</b>${p.worked_out ? '<br><span class="st b">worked out here</span>' : ''}</td>
      <td>${esc(p.basis)} ${src(p.src)}${p.src2 ? `; ${p.src2_for ? `${esc(p.src2_for)}, ` : ''}${src(p.src2)}` : ''}</td></tr>`).join('')}</table>
    <h2>Fleets</h2>
    <table><tr><th>Age</th><th>Fleet</th><th>Ships</th><th>What it carried</th><th>Sources</th></tr>
    ${D.fleets.map((f) => `<tr><td>${age(f.era)}</td><td>${esc(f.who)}</td><td>${esc(f.ships)}${f.says ? quote(f.says) : ''}</td><td>${esc(f.carried)}</td><td>${srcs(f.src)}</td></tr>`).join('')}</table>
    <h2>Old shores</h2>
    <p class="why">${esc(D.model_note)}</p>
    ${D.coast.map((n) => `<p><b>${esc(n.title)}.</b> ${esc(n.text)} <span class="soft">${srcs(n.src)}</span></p>`).join('')}
    <h2>How this page is made</h2>${D.method.map((m) => `<p>${esc(m)}</p>`).join('')}<p>${esc(D.hours_note)}</p>
    <h2>Sources</h2>
    <ul class="srcs">${Object.entries(D.sources).sort((a, b) => a[1].short.localeCompare(b[1].short)).map(([, s]) => `<li><a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.short)}</a>: ${esc(s.title)}. <span class="soft">${esc(s.kind[0].toUpperCase() + s.kind.slice(1))}.</span> ${s.held
      ? '<span class="held">held in the collection</span>' : '<span class="page">read on its page; not in the collection</span>'}</li>`).join('')}</ul></div>`
}

// ---- the map --------------------------------------------------------------------------------------------------------------------
const pad = () => ({ top: 60, bottom: 60, left: 60, right: 470 })
const map = new maplibregl.Map({ container: 'map', style: 'https://tiles.openfreemap.org/styles/positron', bounds: [[D.bbox[0], D.bbox[1]], [D.bbox[2], D.bbox[3]]], fitBoundsOptions: { padding: pad() }, dragRotate: false, attributionControl: { compact: true } })
map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-left')
const pop = new maplibregl.Popup({ closeButton: false, closeOnClick: false, offset: 12 })
let ready = false
window._m = map                                   // for checks from outside the page

const lineFeats = (cs) => cs.flatMap((c) => c.lines.map((l) => ({ type: 'Feature', geometry: { type: 'LineString', coordinates: l.coords },
  properties: { cid: c.id, kind: l.kind, col: ERA[c.era].colour, t: `${yearWords(c.year)}: ${c.title}`, n: `${l.label}, ${l.nm} sea miles` } })))

function havenFeats() {
  return D.havens.filter((h) => havenShown(h, st.era)).map((h) => {
    const ages = st.era === 'all' ? h.eras : [st.era]
    return { type: 'Feature', geometry: { type: 'Point', coordinates: h.c },
      properties: { id: h.id, t: havenName(h, st.era), col: ages.length > 1 ? INK : ERA[ages[0]].colour, hollow: ages.every((e) => h.ages[e].proposed), many: h.eras.length > 1 && st.era === 'all' } }
  })
}

function draw() {
  if (!ready) return
  const [k, id] = (st.sel || '').split(/:(.*)/)
  const c = k === 'x' ? CROSS[id] : null
  map.getSource('lines').setData(fc(lineFeats(inAge(D.crossings, st.era))))
  map.getSource('pick').setData(fc(c ? lineFeats([c]) : []))
  map.getSource('havens').setData(fc(havenFeats()))
  const ring = c ? [...c.a, ...c.b, ...c.then] : k === 'h' ? [id] : []
  map.getSource('ring').setData(fc(ring.filter((x) => HAVEN[x]).map((x) => ({ type: 'Feature', geometry: { type: 'Point', coordinates: HAVEN[x].c }, properties: {} }))
    .concat(k === 's' && COAST[id] ? [{ type: 'Feature', geometry: { type: 'Point', coordinates: COAST[id].c }, properties: {} }] : [])))
  map.getSource('coast').setData(fc(D.coast.filter((n) => st.era === 'all' || n.eras.includes(st.era)).map((n) => ({ type: 'Feature', geometry: { type: 'Point', coordinates: n.c }, properties: { id: n.id, t: n.title } }))))
}

function frame() {
  if (!ready) return
  const [k, id] = (st.sel || '').split(/:(.*)/)
  const pts = k === 'x' && CROSS[id]?.lines.length ? CROSS[id].lines.flatMap((l) => l.coords) : k === 'h' && HAVEN[id] ? null : D.havens.filter((h) => havenShown(h, st.era)).map((h) => h.c)
  if (!pts) return map.easeTo({ center: HAVEN[id].c, offset: [-205, 0], duration: 500 })          // half the width of the card; a padding given here would stay on the map
  const b = pts.reduce((bb, p) => bb.extend(p), new maplibregl.LngLatBounds(pts[0], pts[0]))
  map.fitBounds(b, { padding: pad(), maxZoom: 9, duration: 500 })
}

map.on('load', () => {
  const round = { 'line-cap': 'round', 'line-join': 'round' }
  for (const id of ['lines', 'pick', 'havens', 'ring', 'coast']) map.addSource(id, { type: 'geojson', data: fc([]) })
  const kind = (k) => ['==', ['get', 'kind'], k]
  const DASH = { assumed: [0.3, 2], proposed: [2.2, 1.8], onward: [4, 1.2, 0.8, 1.2] }
  map.addLayer({ id: 'l-assumed', type: 'line', source: 'lines', filter: kind('assumed'), layout: round, paint: { 'line-color': ['get', 'col'], 'line-width': 2.2, 'line-opacity': 0.55, 'line-dasharray': DASH.assumed } })
  map.addLayer({ id: 'l-proposed', type: 'line', source: 'lines', filter: kind('proposed'), paint: { 'line-color': ['get', 'col'], 'line-width': 2.6, 'line-opacity': 0.85, 'line-dasharray': DASH.proposed } })
  map.addLayer({ id: 'l-onward', type: 'line', source: 'lines', filter: kind('onward'), paint: { 'line-color': ['get', 'col'], 'line-width': 3, 'line-opacity': 0.9, 'line-dasharray': DASH.onward } })
  map.addLayer({ id: 'l-recorded', type: 'line', source: 'lines', filter: kind('recorded'), layout: round, paint: { 'line-color': ['get', 'col'], 'line-width': 3.6, 'line-opacity': 0.9 } })
  map.addLayer({ id: 'pick-glow', type: 'line', source: 'pick', layout: round, paint: { 'line-color': '#f5b301', 'line-width': 13, 'line-opacity': 0.5 } })
  map.addLayer({ id: 'pick-line', type: 'line', source: 'pick', paint: { 'line-color': ['get', 'col'], 'line-width': 4,
    'line-dasharray': ['match', ['get', 'kind'], 'proposed', ['literal', DASH.proposed], 'assumed', ['literal', DASH.assumed], 'onward', ['literal', DASH.onward], ['literal', [1, 0]]] } })
  map.addLayer({ id: 'coast', type: 'symbol', source: 'coast', layout: { 'text-field': '◆', 'text-font': ['Noto Sans Bold'], 'text-size': 17, 'text-allow-overlap': true }, paint: { 'text-color': '#7c5a3a', 'text-halo-color': '#fff', 'text-halo-width': 1.6 } })
  map.addLayer({ id: 'ring', type: 'circle', source: 'ring', paint: { 'circle-radius': 14, 'circle-color': '#f5b301', 'circle-opacity': 0.35, 'circle-stroke-color': '#b88600', 'circle-stroke-width': 1.5 } })
  map.addLayer({ id: 'havens', type: 'circle', source: 'havens', paint: { 'circle-radius': ['case', ['get', 'many'], 7.5, 6], 'circle-color': ['case', ['get', 'hollow'], '#fff', ['get', 'col']],
    'circle-stroke-color': ['case', ['get', 'hollow'], ['get', 'col'], '#fff'], 'circle-stroke-width': ['case', ['get', 'hollow'], 2.5, 1.6] } })
  map.addLayer({ id: 'havens-lab', type: 'symbol', source: 'havens', layout: { 'text-field': ['get', 't'], 'text-font': ['Noto Sans Bold'], 'text-size': 12, 'text-anchor': 'top', 'text-offset': [0, 0.8], 'text-max-width': 9, 'text-optional': true },
    paint: { 'text-color': INK, 'text-halo-color': '#fff', 'text-halo-width': 1.8 } })
  const WAYS = ['l-recorded', 'l-onward', 'l-proposed', 'l-assumed'], LINES = [...WAYS, 'pick-line']
  for (const id of [...LINES, 'havens', 'coast']) {
    map.on('mouseenter', id, () => { map.getCanvas().style.cursor = 'pointer' })
    map.on('mouseleave', id, () => { map.getCanvas().style.cursor = ''; pop.remove() })
  }
  for (const id of LINES) map.on('mousemove', id, (e) => { const fs = [...new Map(e.features.map((f) => [f.properties.cid, f.properties])).values()]
    pop.setLngLat(e.lngLat).setHTML(fs.slice(0, 4).map((p) => `<b>${esc(p.t)}</b><br>${esc(p.n)}`).join('<hr>') + (fs.length > 4 ? `<br>and ${fs.length - 4} more on this way` : '')).addTo(map) })
  map.on('mousemove', 'havens', (e) => { const h = HAVEN[e.features[0].properties.id]
    pop.setLngLat(e.lngLat).setHTML(`<b>${esc(h.label)}</b><br>${h.eras.map((x) => `${esc(ERA[x].title)}: ${esc(h.ages[x].name)}`).join('<br>')}`).addTo(map) })
  map.on('mousemove', 'coast', (e) => pop.setLngLat(e.lngLat).setHTML(`<b>${esc(e.features[0].properties.t)}</b><br>The old shore: click to read`).addTo(map))
  map.on('click', (e) => {
    const box = [[e.point.x - 6, e.point.y - 6], [e.point.x + 6, e.point.y + 6]]
    const marks = map.queryRenderedFeatures(box, { layers: ['havens', 'coast'] }).map((f) => {
      const haven = f.layer.id === 'havens', p = map.project((haven ? HAVEN : COAST)[f.properties.id].c)
      return { key: `${haven ? 'h' : 's'}:${f.properties.id}`, x: p.x, y: p.y }
    })
    const mark = nearest(marks, e.point)          // where markers lie on one another, the one whose centre is nearest to the click
    if (mark) return go({ sel: mark })
    const ids = [...new Set(map.queryRenderedFeatures(box, { layers: WAYS }).map((x) => x.properties.cid))]          // the chosen way's own copy is left out, or it would always come first
    if (ids.length) go({ sel: `x:${nextOnWay(ids, st.sel?.startsWith('x:') ? st.sel.slice(2) : null)}` })          // a second click on a shared way steps to the next crossing drawn on it
  })
  ready = true
  draw(); frame()
})

// ---- state ----------------------------------------------------------------------------------------------------------------------
function render(moved) {
  for (const b of document.querySelectorAll('#ages button')) b.setAttribute('aria-selected', String(b.dataset.era === st.era))
  for (const b of document.querySelectorAll('#views button')) b.setAttribute('aria-selected', String(b.dataset.view === st.view))
  const side = st.view === 'compare'
  $('#compare').hidden = !side; $('#card').hidden = side; $('#legend').hidden = side
  $('#ages').hidden = side          // side by side always shows the three ages, so the choice of an age has nothing to do there
  $('#map').inert = side          // and the map under it takes no focus
  if (side) $('#compare').innerHTML = compare()
  else { $('#card').innerHTML = card(); $('#card').scrollTop = 0 }
  draw()
  if (moved && !side) frame()
}

function go(change) {
  const next = settle({ ...st, ...change }, ERAS, CROSS)
  if (change.sel) next.view = 'map'
  const moved = next.era !== st.era || next.sel !== st.sel || next.view !== st.view
  st = next
  history.replaceState(null, '', writeHash(st) || location.pathname)
  render(moved)
}

$('#ages').innerHTML = `<button type="button" role="tab" data-era="all">All ages</button>` + D.eras.map((e) => `<button type="button" role="tab" data-era="${e.id}"><i style="background:${e.colour}"></i>${esc(e.title)}</button>`).join('')
$('#legend').innerHTML = `<span><u></u>both havens named by a text</span><span><u class="d"></u>a proposal, not a record</span><span><u class="o"></u>assumed in William’s trail</span><span><u class="dd"></u>recorded journey, one end not a haven</span>
  <span><i class="f"></i>haven named by a text</span><span><i class="h"></i>haven proposed, not named by a text</span><span><i class="s"></i>the shore has moved: a note</span>`
document.addEventListener('click', (e) => {
  const b = e.target.closest('button')
  if (!b) return
  if (b.dataset.era) go({ era: b.dataset.era, sel: null })
  else if (b.dataset.view) go({ view: b.dataset.view })
  else if ('sel' in b.dataset) go({ sel: b.dataset.sel || null, view: 'map' })
})
window.addEventListener('hashchange', () => { st = read(); render(true) })
render(false)
