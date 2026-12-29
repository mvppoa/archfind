import * as maplibregl from 'maplibre-gl'
import { WarpedMapLayer } from './vendor/allmaps.mjs'
import { initTrail } from './trail.js'

const $ = (s) => document.querySelector(s)
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c])
const data = await (await fetch('data.json')).json()
const byId = Object.fromEntries(data.maps.map((m) => [m.id, m]))
const STATUS = {
  cv: ['c', 'Checked', 'Read and linked by an AI image check, not yet by a person.'],
  ca: ['c', 'Strong match', 'Spelling and position agree. Linked by software; the spelling is a machine reading, so check it against the image.'],
  l: ['l', 'Possible match', 'The spelling or position is uncertain. Verify before citing.'],
  u: ['u', 'Not identified', 'Read on the map, but no modern place is linked.'],
  f: ['f', 'Label', 'An island, river, region or building.']
}
const status = (r) => STATUS[r[5] === 'c' ? 'c' + r[6] : r[5]]
const norm = (s) => s.normalize('NFKD').replace(/ſ/g, 's').replace(/[^a-zA-Z]/g, '').toLowerCase()
data.places.forEach((p, i) => { p.i = i; p.keys = [...new Set([p.n, ...p.m.map((r) => r[1])].filter(Boolean).map(norm))] })

const map = new maplibregl.Map({ container: 'map', style: 'https://tiles.openfreemap.org/styles/positron', center: [-3.5, 54.3], zoom: 5, maxPitch: 0, dragRotate: false, attributionControl: { compact: false, customAttribution: 'Old maps: David Rumsey Map Collection, David Rumsey Map Center, Stanford University Libraries (CC BY-NC-SA 3.0). Places: GeoNames (CC BY).' } })
map.touchZoomRotate.disableRotation()
map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right')
map.addControl(new maplibregl.ScaleControl(), 'bottom-right')
let layer, current, openPlace = null, mode = 'maps', trail
window._app = { map, data }

const err = (m) => m.id.startsWith('1525') ? 'Too distorted to overlay. Shown as the original image.'
  : m.error_km == null ? 'Aligned from the printed scale; error not measured.'
  : m.error_km < 0.1 ? `Typical error ${Math.round(m.error_km * 1000)} m` : `Typical error ${m.error_km < 3 ? m.error_km.toFixed(1) : Math.round(m.error_km)} km`

function points(m) {
  const f = []
  for (const p of data.places) for (const r of p.m) if (r[0] === m.id && p.c && r[5] !== 'f') f.push({ type: 'Feature', geometry: { type: 'Point', coordinates: p.c }, properties: { i: p.i, v: r[6], s: r[5], n: p.n || r[1], t: r[1], p: p.p } })
  return { type: 'FeatureCollection', features: f }
}

function select(id, fit = true) {
  const m = (current = byId[id])
  if (!layer) return home()
  layer.clear()
  if (m.annotation) { layer.addGeoreferenceAnnotation(m.annotation); closeOriginal(); if (fit) map.fitBounds(m.bbox, { padding: 30, duration: 0 }) } else openOriginal(m)
  map.getSource('pts').setData(points(m))
  for (const b of $('#timeline').querySelectorAll('button')) b.setAttribute('aria-pressed', b.dataset.id === id)
  const y = $('#timeline .y'); y.textContent = `${m.year} ${m.author.replace(/,.*/, '')}`; y.style.left = `clamp(90px, ${pos(m)}, calc(100% - 90px))`
  if (openPlace == null) { map.getSource('sel').setData({ type: 'FeatureCollection', features: [] }); if (!$('#q').value) home() }
}

const pos = (m) => `calc(34px + (100% - 68px) * ${(m.year + (m.id.includes('banbury') ? 6 : m.id.includes('london') ? -2 : 0) - 1500) / 405})`
$('#timeline').innerHTML = '<div class="axis"></div>' + [1500, 1600, 1700, 1800, 1900].map((c) => `<span class="cent" style="left:calc(34px + (100% - 68px) * ${(c - 1500) / 405})">${c}</span>`).join('') +
  data.maps.map((m) => `<button type="button" data-id="${m.id}" style="left:${pos(m)}" title="${m.year} ${esc(m.title)}" aria-label="${m.year} ${esc(m.title)}"><i></i></button>`).join('') + '<span class="y"></span>'
$('#timeline').onclick = (e) => { const b = e.target.closest('button'); if (b) { openPlace = null; $('#q').value = ''; select(b.dataset.id) } }

function home() {
  const m = current, n = m.counts
  $('#body').innerHTML = `<h1>${esc(m.title)}</h1><p class="soft">${esc(m.author)}, ${m.year}</p>
    <dl><dt>Alignment</dt><dd>${err(m)}</dd>${m.points ? `<dt>Based on</dt><dd>${m.points} points: ${esc(m.points_from)}</dd>` : ''}
    <dt>Names</dt><dd>${n.confirmed} linked, ${n.likely} possible, ${n.unidentified} not identified${n.feature ? `, ${n.feature} other labels` : ''}</dd>
    ${m.sample ? `<dt>Sample</dt><dd>Strong links right in ${m.sample.strong}${m.sample.possible ? `; possible links right in ${m.sample.possible}` : ''}</dd>` : ''}
    <dt>Source</dt><dd><a href="${esc(m.page)}" target="_blank" rel="noopener">David Rumsey ${esc(m.list_no)}</a></dd></dl>
    <button class="act" data-orig="${m.id}">View original</button><button class="act" data-csv="${m.id}">Download names (CSV)</button>
    <h2 style="margin-top:22px">All maps</h2>` + data.maps.map((x) => `<button class="row" data-map="${x.id}" aria-current="${x === m}"><b>${x.year}</b> ${esc(x.title)}<small>${esc(x.author)}. ${err(x)}</small></button>`).join('')
}

const crop = (m, r) => { const w = Math.max(r[4] * 1.8, 330), h = w * 0.31; const x = Math.max(0, Math.round(r[2] - w / 2)), y = Math.max(0, Math.round(r[3] - h / 2)); return `${m.iiif}/${x},${y},${Math.round(w)},${Math.round(h)}/${Math.min(620, Math.round(w))},/0/default.jpg` }

function place(i, fly = true) {
  const p = data.places[i]; openPlace = i
  const ms = [...p.m].sort((a, b) => byId[a[0]].year - byId[b[0]].year)
  $('#body').innerHTML = `<button class="act" data-back>Back</button><h1>${esc(p.n || ms[0][1])}</h1>
    <p class="soft">${p.id ? `${p.c[1].toFixed(4)}, ${p.c[0].toFixed(4)}. <a href="https://www.geonames.org/${p.id}" target="_blank" rel="noopener">GeoNames ${p.id}</a>` : 'No modern place linked. Position is approximate.'}</p>` +
    ms.map((r) => { const m = byId[r[0]], s = status(r); return `<div class="mention"><b>${m.year}</b>, ${esc(m.author)}: “${esc(r[1])}”
      <img class="crop" loading="lazy" alt="The name as printed on the ${m.year} map" src="${crop(m, r)}">
      <span class="tag ${s[0]}">${s[1]}</span> <span class="soft">${s[2]}</span><br>
      <button class="act" data-map="${m.id}" data-keep="1">Show this map</button><button class="act" data-orig="${m.id}" data-x="${r[2]}" data-y="${r[3]}" data-w="${r[4]}">Find on original</button></div>` }).join('')
  if (p.c && layer) { map.getSource('sel').setData({ type: 'Point', coordinates: p.c }); if (fly) map.easeTo({ center: p.c, zoom: Math.max(map.getZoom(), 7.5) }) }
}

function search(q) {
  const k = norm(q); if (k.length < 2) { openPlace = null; return home() }
  const score = (p) => Math.max(...p.keys.map((x) => x === k ? 3 : x.startsWith(k) ? 2 : x.includes(k) ? 1 : 0))
  const res = data.places.map((p) => [score(p), p]).filter((x) => x[0]).sort((a, b) => b[0] - a[0] || !!b[1].id - !!a[1].id || b[1].m.length - a[1].m.length || b[1].p - a[1].p).slice(0, 60)
  $('#body').innerHTML = (res.length ? '' : `<p>No name matches “${esc(q)}”. Try a shorter part of the word.</p>`) + res.map(([, p]) => `<button class="row" data-place="${p.i}"><b>${esc(p.n || p.m[0][1])}</b>${p.id ? '' : ' <span class="tag u">not identified</span>'}<small>${[...p.m].sort((a, b) => byId[a[0]].year - byId[b[0]].year).map((r) => `${byId[r[0]].year} ${esc(r[1])}`).join(', ')}</small></button>`).join('')
}
let tq; $('#q').oninput = (e) => { clearTimeout(tq); openPlace = null; tq = setTimeout(() => search(e.target.value), 120) }
$('#q').onkeydown = (e) => { if (e.key === 'Enter') { clearTimeout(tq); search(e.target.value); $('#body [data-place]')?.click() } }

$('#body').onclick = (e) => {
  if (mode !== 'maps') return
  const b = e.target.closest('button'); if (!b) return
  const d = b.dataset
  if ('back' in d) { openPlace = null; map.getSource('sel').setData({ type: 'FeatureCollection', features: [] }); $('#q').value ? search($('#q').value) : home() }
  else if (d.place) place(+d.place)
  else if (d.csv) csv(byId[d.csv])
  else if (d.orig) openOriginal(byId[d.orig], d.x && [+d.x, +d.y, +d.w])
  else if (d.map) { const p = data.places[openPlace]; if (!d.keep) openPlace = null; select(d.map, !d.keep); if (d.keep && p?.c) map.easeTo({ center: p.c }) }
}

let viewer
function openOriginal(m, hit, { rects: given, view } = {}) {
  $('#original').hidden = false; $('#otitle').textContent = `${m.year} ${m.title}`
  viewer?.destroy()
  viewer = OpenSeadragon({ element: $('#osd'), tileSources: m.iiif + '/info.json', drawer: 'canvas', showNavigationControl: false, gestureSettingsMouse: { clickToZoom: false }, maxZoomPixelRatio: 3 })
  viewer.addHandler('open-failed', () => { $('#osd').textContent = 'The David Rumsey server did not answer. Try again in a moment.' })
  viewer.addHandler('open', () => {
    const rects = hit ? [hit] : given ? given : view || m.annotation ? [] : data.places.flatMap((p) => p.m.filter((r) => r[0] === m.id).map((r) => [r[2], r[3], r[4], p]))
    for (const [x, y, w, p] of rects) { const el = document.createElement('div'); el.className = 'hit'; if (p) el.title = p.n; if (p?.i != null) { el.style.cursor = 'pointer'; new OpenSeadragon.MouseTracker({ element: el, clickHandler: () => place(p.i, false) }) }
      viewer.addOverlay({ element: el, location: viewer.viewport.imageToViewportRectangle(x - w * 0.6, y - w * 0.2, w * 1.2, w * 0.4) }) }
    if (hit) viewer.viewport.fitBounds(viewer.viewport.imageToViewportRectangle(hit[0] - 700, hit[1] - 450, 1400, 900), true)
    if (view) viewer.viewport.fitBounds(viewer.viewport.imageToViewportRectangle(...view), true)
  })
}
function closeOriginal() { $('#original').hidden = true; viewer?.destroy(); viewer = null }
$('#oclose').onclick = () => { closeOriginal(); if (mode === 'maps' && !current.annotation) select('1570-ortelius') }

function csv(m) {
  const q = (s) => `"${String(s ?? '').replace(/"/g, '""')}"`
  const rows = [['name_on_map', 'modern_place', 'geonames_id', 'lon', 'lat', 'status', 'checked_by', 'pixel_x', 'pixel_y', 'map_year', 'map_title', 'rumsey_list_no', 'source_url']]
  for (const p of data.places) for (const r of p.m) if (r[0] === m.id) rows.push([r[1], p.n, p.id, p.id ? p.c[0] : '', p.id ? p.c[1] : '', status(r)[1], r[6] === 'v' ? 'AI image check' : 'software only', r[2], r[3], m.year, m.title, m.list_no, m.page])
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob(['\ufeff' + rows.map((r) => r.map(q).join(',')).join('\r\n')], { type: 'text/csv' })); a.download = m.id + '-names.csv'; a.click()
}

$('#op').oninput = (e) => { layer?.setOpacity(e.target.value / 100); $('#opv').textContent = e.target.value + '%' }

current = byId['1648-sanson']; home()
map.once('style.load', () => {
  layer = new WarpedMapLayer({ layerId: 'old' }); map.addLayer(layer); layer.setOpacity(0.8); window._app.layer = layer
  const empty = { type: 'FeatureCollection', features: [] }
  map.addSource('pts', { type: 'geojson', data: empty }); map.addSource('sel', { type: 'geojson', data: empty })
  const sure = ['any', ['==', ['get', 's'], 'c'], ['all', ['==', ['get', 's'], 'l'], ['==', ['get', 'v'], 'v']]]
  $('#poss').onchange = (e) => map.setFilter('pts', e.target.checked ? null : sure)
  const col = ['match', ['get', 's'], 'c', '#1f6b5c', 'l', '#a86a12', '#7b818a']
  map.addLayer({ id: 'pts', type: 'circle', source: 'pts', filter: sure, paint: { 'circle-radius': ['interpolate', ['linear'], ['zoom'], 5, 3, 10, 6], 'circle-color': col, 'circle-stroke-color': '#fff', 'circle-stroke-width': 1.5 } })
  map.addLayer({ id: 'lab', type: 'symbol', source: 'pts', filter: ['==', ['get', 's'], 'c'], layout: { 'text-field': ['get', 'n'], 'text-font': ['Noto Sans Regular'], 'text-size': 13, 'text-anchor': 'top', 'text-offset': [0, 0.5], 'symbol-sort-key': ['-', ['get', 'p']] }, paint: { 'text-color': '#123f36', 'text-halo-color': '#fff', 'text-halo-width': 1.8 } })
  map.addLayer({ id: 'sel', type: 'circle', source: 'sel', paint: { 'circle-radius': 12, 'circle-color': 'transparent', 'circle-stroke-color': '#d2351e', 'circle-stroke-width': 3 } })
  const pop = new maplibregl.Popup({ closeButton: false, offset: 10 })
  map.on('mousemove', 'pts', (e) => { map.getCanvas().style.cursor = 'pointer'; const p = e.features[0].properties; pop.setLngLat(e.lngLat).setHTML(`${esc(p.n)}: “${esc(p.t)}”`).addTo(map) })
  map.on('mouseleave', 'pts', () => { map.getCanvas().style.cursor = ''; pop.remove() })
  map.on('click', 'pts', (e) => place(e.features[0].properties.i, false))
  select(current.id)
  initTrail({ map, maplibregl, getLayer: () => layer, $, esc, openOriginal }).then((t) => { trail = window._app.trail = t; if (location.hash.startsWith('#trail')) setMode('trail') })
})

function setMode(m) {
  if (m === mode || !layer || (m === 'trail' && !trail)) return
  mode = m; document.body.dataset.mode = m
  for (const b of $('#modes').querySelectorAll('button')) b.setAttribute('aria-selected', b.dataset.mode === m)
  closeOriginal(); openPlace = null; $('#q').value = ''
  const empty = { type: 'FeatureCollection', features: [] }
  map.getSource('sel').setData(empty)
  map.resize()
  if (m === 'trail') { map.getSource('pts').setData(empty); trail.show() } else { trail.hide(); select(current.id) }
}
$('#modes').onclick = (e) => { const b = e.target.closest('button'); if (b) setMode(b.dataset.mode) }
