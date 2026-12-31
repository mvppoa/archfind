// The page of the great people: choose by nation or by name, see how two of them are linked, and open them together.
// people.json and links/<person>.json are made by tools/montar_gente.py; the reckoning is in people.mjs.
import { pick, countries, byNation, linkOf, linksOf, together, atYear, when } from './people.mjs'
import { words } from './daylogic.mjs'
const $ = (s) => document.querySelector(s), esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]))
const load = async (f) => (await fetch(f)).json()
const R = await load('people.json'), kept = {}
let L = []          // what links the person chosen with the others: read when they are chosen
const P = R.people, by = Object.fromEntries(P.map((p) => [p.id, p])), st = { nation: '', q: '', a: null, b: null, all: false }
const n_ = (n, w, more = w + 's') => `${n} ${n === 1 ? w : more}`

const read = () => { const h = new URLSearchParams(location.hash.slice(1)); st.nation = R.nations.some((n) => n.name === h.get('nation')) ? h.get('nation') : ''; st.a = by[h.get('a')] ? h.get('a') : null; st.b = st.a && by[h.get('b')] && h.get('b') !== st.a ? h.get('b') : null; st.q = h.get('q') || '' }
const address = () => '#' + ['nation', 'q', 'a', 'b'].filter((k) => st[k]).map((k) => `${k}=${encodeURIComponent(st[k])}`).join('&')
const go = (v) => { Object.assign(st, { all: false }, v); history.pushState(null, '', address()); draw(); if ('a' in v || 'b' in v) $('#links').scrollTop = 0 }

function drawList() {
  $('#nations').innerHTML = `<button type="button" data-nation="" aria-pressed="${!st.nation}">All<span>${P.length}</span></button>` + R.nations.map((n) => `<button type="button" data-nation="${esc(n.name)}" aria-pressed="${st.nation === n.name}">${esc(n.name)}<span>${n.n}</span></button>`).join('')
  const found = pick(P, st), land = st.nation || countries(P, st.q)[0], under = land && found.every((p) => p.nations.includes(land)) ? land : ''
  $('#list').innerHTML = byNation(found, under).map((g) => `<h2>${esc(g.nation)}</h2>` + g.people.map((p) => `<article class="p" aria-current="${p.id === st.a || p.id === st.b}"><button type="button" data-a="${p.id}"><b>${esc(p.name)}</b><span>${esc(p.years)}</span>
    <small>${esc(p.role[0].toUpperCase() + p.role.slice(1))}. ${n_(p.stops, 'record')} on the map, ${n_(p.finds, 'possible find')}.</small></button>
    <div class="go"><a href="day.html#trail=${p.id}">Day by day</a><a href="index.html#trail/${p.id}">Whole trail</a><a href="day.html#trail=${p.id}&view=finds">Possible finds</a><a href="documents.html#who=${p.id}">Documents</a>${p.old.map((o) => `<a href="index.html#trail/${o.id}">${esc(o.what)}</a>`).join('')}</div></article>`).join('')).join('')
    || `<p>Nobody here is called “${esc(st.q)}”${st.nation ? ` in ${esc(st.nation)}` : ''}. <button type="button" class="more" data-clear>Show everybody</button></p>`
}

// ---- the lives in time, and the lines of family between them ----
function lives() {
  const W = 1000, ROW = 32, TOP = 26, L0 = 128, R0 = 116, great = new Set(pick(P, st).map((p) => p.id)), T = R.tree
  const old = P.filter((p) => p.to < 500), forks = T.nodes.filter((n) => !n.great).map((n) => ({ ...n, from: n.at, to: n.at, fork: true, first: Math.min(...T.edges.filter((e) => e.a === n.id).map((e) => by[e.b]?.from ?? 9999)) - 1 })), rest = [...P.filter((p) => p.to >= 500), ...forks].sort((a, b) => (a.first ?? a.from) - (b.first ?? b.from)), rows = [...old, ...rest]
  const lo = Math.floor(Math.min(...rest.map((p) => p.from)) / 100) * 100, hi = Math.ceil(Math.max(...rest.map((p) => p.to)) / 100) * 100, x = (y) => L0 + (y - lo) / (hi - lo) * (W - L0 - R0), row = Object.fromEntries(rows.map((p, i) => [p.id, TOP + 16 + i * ROW])), H = TOP + rows.length * ROW + 6
  let h = ''
  for (let y = lo; y <= hi; y += 100) h += `<line class="grid" x1="${x(y)}" x2="${x(y)}" y1="${TOP - 4}" y2="${H}"/><text class="s" x="${x(y)}" y="14" text-anchor="middle">${y}</text>`
  const at = Object.fromEntries(rows.map((p) => [p.id, p]))
  for (const e of T.edges) { const a = at[e.a], b = at[e.b], down = Math.min(Math.max(b.fork ? a.to : Math.min(a.to, b.from), a.from), a.to), y0 = row[e.a], y1 = row[e.b], px = x(down)
    h += `<path class="line" d="M${px} ${y0}V${y1}H${Math.max(px, x(b.from))}"/>` + (e.n > 1 ? `<text class="s" x="${(px + x(b.from)) / 2}" y="${y1 - 5}" text-anchor="middle" data-tip="${esc(`${a.name}, then ${e.via.join(', ')}, then ${b.name}`)}">${e.n} generations</text>` : '') }
  for (const p of rows) { const y = row[p.id]
    if (p.fork) { h += `<g><circle class="fork" cx="${x(p.at)}" cy="${y}" r="5"/><text class="s" x="${x(p.at) + 10}" y="${y + 4}">${esc(p.name)}</text></g>`; continue }
    const a = p.to < 500 ? 8 : x(p.from), b = p.to < 500 ? 34 : Math.max(x(p.to), x(p.from) + 9)
    h += `<g class="hit" tabindex="0" role="button" data-a="${p.id}" data-tip="${esc(`${p.name}, ${p.years}: ${p.role}`)}"><rect x="${a - 6}" y="${y - 15}" width="${b - a + 200}" height="30" fill="transparent"/><rect class="life${great.has(p.id) ? '' : ' off'}" x="${a}" y="${y - 6}" width="${b - a}" height="12" rx="4"/><text class="b" x="${b + 9}" y="${y + 5}">${esc(p.name)}${p.to < 500 ? `<tspan class="s" dx="7">${esc(p.years)}, before the scale begins</tspan>` : ''}</text></g>` }
  return `<svg viewBox="0 0 ${W} ${H}" role="group" aria-label="The lives in time, with the family lines that join them">${h}</svg>`
}
const all = () => `<h2>Their lives in time, and the family lines between them</h2><p class="soft">Choose a person to see everything that links them with the others. A line goes from parent to child; where several generations lie between, it says how many.</p>${lives()}
  <p class="soft">A line of family that no text saved here tells is taken from reference works: ${R.pages.map((p) => `<a href="${esc(p.url)}" target="_blank" rel="noopener">${esc(p.title)}</a>`).join('; ')}. The other steps are well known and were not checked one by one. Liu Bang has no known kin here.</p>`

// ---- one person and everybody else ----
const tell = (x) => { const o = by[x.other], bits = [x.kin?.short, x.together && `on record at the same place ${n_(x.together, 'time')}`, x.named && `${n_(x.named, 'more record names', 'more records name')} the other`, x.people.length && `${n_(x.people.length, 'person', 'people')} known to both`].filter(Boolean)
  return bits.length ? bits.map((b, i) => i ? b : b[0].toUpperCase() + b.slice(1)).join('; ') + '.' : x.both_alive ? `No link is known. They lived in the same years, ${x.both_alive[0]} to ${x.both_alive[1]}.` : `No link is known. ${o.name} lived ${o.years.startsWith('about') ? '' : 'from '}${o.years}.` }
function one(a) {
  const p = by[a], X = linksOf(L, a)
  return `<button type="button" class="back" data-a="">‹ Everybody</button><h2>${esc(p.name)} and the others</h2><p class="soft">Choose one to see the family line, the days and the people they share.</p>
    ${X.map((x) => `<button type="button" class="with" data-b="${x.other}"><b>${esc(by[x.other].name)}</b><span>${esc(tell(x))}</span><i>See the link ›</i></button>`).join('')}`
}

// ---- two people ----
const dayLink = (x, d) => { const t = d.kind === 'named' ? d.by : x.a, u = t === x.a ? x.b : x.a; return `day.html#trail=${t}&day=${d.lo}&who=${t},${by[u].same[t] || u}&zoom=days` }
function lanes(x) {
  const W = 1000, A = by[x.a], B = by[x.b], lo = Math.min(A.from, B.from), hi = Math.max(A.to, B.to), step = [1, 5, 10, 25, 50, 100, 250, 500].find((s) => (hi - lo) / s <= 11) || 500, L0 = 190, X = (y) => L0 + (y - lo) / Math.max(1, hi - lo) * (W - L0 - 20), Y = [48, 88]
  const year = (iso) => { const [y, m, d] = iso.split('-').map(Number); return y + (m - 1 + d / 31) / 12 }
  let h = x.both_alive ? `<rect x="${X(x.both_alive[0])}" y="26" width="${Math.max(3, X(x.both_alive[1]) - X(x.both_alive[0]))}" height="84" fill="#eef3f1"/>` : ''
  for (let y = Math.ceil(lo / step) * step; y <= hi; y += step) h += `<line class="grid" x1="${X(y)}" x2="${X(y)}" y1="24" y2="112"/><text class="s" x="${X(y)}" y="14" text-anchor="middle">${atYear(y)}</text>`
  ;[A, B].forEach((p, i) => { h += `<text class="b" x="${L0 - 14}" y="${Y[i] + 4}" text-anchor="end">${esc(p.name)}</text><rect class="life off" x="${X(p.from)}" y="${Y[i] - 5}" width="${Math.max(4, X(p.to) - X(p.from))}" height="10" rx="4"/>` })
  for (const d of [...x.days].sort((a) => a.kind === 'both' ? 1 : -1)) { const c = X(year(d.lo)), tip = `${when(d)}, ${d.place}: ${d.kind === 'both' ? 'both on record here' : `${by[d.by].name}'s records name ${by[d.by === x.a ? x.b : x.a].name}`}`
    h += `<a href="${esc(dayLink(x, d))}" data-tip="${esc(tip)}" aria-label="${esc(tip)}">${d.kind === 'both' ? `<line x1="${c}" x2="${c}" y1="${Y[0]}" y2="${Y[1]}" stroke="#1f6b5c" stroke-width="2"/><circle class="dot" cx="${c}" cy="${Y[0]}" r="6"/><circle class="dot" cx="${c}" cy="${Y[1]}" r="6"/>` : `<circle class="dot named" cx="${c}" cy="${Y[d.by === x.a ? 0 : 1]}" r="5"/>`}</a>` }
  return `<svg viewBox="0 0 ${W} 116" role="group" aria-label="The two lives, and the days on record together">${h}</svg>`
}
function two(a, b) {
  const x = linkOf(L, a, b), A = by[a], B = by[b], both = x.days.filter((d) => d.kind === 'both'), few = st.all ? x.days : x.days.slice(0, 14), open = together(x, B.same[a] || b), docs = `documents.html#who=${a},${b}`
  const list = (k) => `<tr><td><span class="k ${k.kind}"></span><a href="${esc(dayLink(x, k))}">${when(k)}</a></td><td>${esc(k.place)}</td><td>${k.kind === 'both' ? `${esc(k.ta)}${k.tb && k.tb !== k.ta ? ` <span class="soft">· ${esc(k.tb)}</span>` : ''}` : `<span class="soft">In the records of ${esc(by[k.by].name)}:</span> ${esc(by[k.by === a ? b : a].name)} ${esc(k.what)}`}</td></tr>`
  return `<button type="button" class="back" data-b="">‹ ${esc(A.name)} and the others</button><h2>${esc(x.kin?.short || `${A.name} and ${B.name}`)}</h2>
    <p>${x.both_alive ? `Both were alive from ${atYear(x.both_alive[0])} to ${atYear(x.both_alive[1])}.` : 'They never lived in the same years.'} ${both.length ? `The records put them at the same place on ${n_(both.length, 'occasion')}.` : x.both_alive ? 'No record used here puts them at the same place on the same days.' : ''}</p>
    ${open ? `<a class="do" href="${esc(open)}">Follow both on one map</a>` : ''}<a class="do alt" href="${docs}">Search the documents of both</a>
    ${lanes(x)}
    ${x.kin ? `<h3>The family line</h3><ol class="kin">${x.kin.steps.map((s) => `<li class="${s.great ? 'g' : ''}">${s.word ? `<em>${esc(s.word)}</em>` : ''}<span title="${esc(s.who)}">${esc(s.name)}</span></li>`).join('')}</ol>` : `<h3>Family</h3><p class="soft">No family line between them is known here.</p>`}
    ${x.days.length ? `<h3>Days and places they share</h3><p class="soft"><span class="k both"></span>both on record at one place, within five miles&ensp; <span class="k named"></span>a record of one that names the other</p><table><tbody>${few.map(list).join('')}</tbody></table>${few.length < x.days.length ? `<button type="button" class="more" data-all>Show all ${x.days.length}</button>` : ''}` : ''}
    ${x.people.length ? `<h3>People known to both</h3><table><thead><tr><th>Name</th><th>Who</th><th class="n">Records with ${esc(A.name)}</th><th class="n">With ${esc(B.name)}</th></tr></thead><tbody>${x.people.map((p) => `<tr><td><a href="day.html#trail=${a}&who=${a},${esc(p.a)}">${esc(p.name)}</a></td><td>${esc(p.role)}</td><td class="n">${p.na}</td><td class="n">${p.nb}</td></tr>`).join('')}</tbody></table>` : ''}`
}
async function draw() {
  drawList(); const a = st.a
  if (a && !kept[a]) { $('#links').innerHTML = '<p class="soft">Loading the links…</p>'; try { kept[a] = await load(`links/${a}.json`) } catch { if (st.a === a) $('#links').innerHTML = '<p>The links could not be loaded. Please choose the person again.</p>'; return } }
  if (st.a !== a) return          // another was chosen meanwhile
  L = kept[a] || []; $('#links').innerHTML = st.b ? two(st.a, st.b) : st.a ? one(st.a) : all(); if ($('#q').value !== st.q) $('#q').value = st.q
}

document.addEventListener('click', (e) => {
  const d = e.target.closest('[data-nation],[data-a],[data-b],[data-all],[data-clear]')?.dataset
  if (!d) return
  if ('nation' in d) go({ nation: d.nation }); else if ('clear' in d) go({ nation: '', q: '' }); else if ('all' in d) { st.all = true; draw() }
  else if ('b' in d) go({ b: d.b || null }); else go({ a: d.a || null, b: null })
})
document.addEventListener('keydown', (e) => { if (['Enter', ' '].includes(e.key) && e.target.matches?.('g.hit')) { e.preventDefault(); go({ a: e.target.dataset.a, b: null }) } })
$('#q').addEventListener('input', () => { st.q = $('#q').value; history.replaceState(null, '', address() || ' '); drawList(); if (!st.a) $('#links').innerHTML = all() })
$('#q').addEventListener('keydown', (e) => { if (e.key === 'Enter') { const p = pick(P, st)[0]; if (p) go({ a: p.id, b: null }) } })
const tip = $('#tip'), show = (e) => { const t = e.target.closest?.('[data-tip]'); tip.hidden = !t; if (!t) return; tip.textContent = t.dataset.tip; const r = t.getBoundingClientRect(), x = e.clientX || r.left + r.width / 2, y = e.clientY || r.top; tip.style.left = Math.min(x + 12, innerWidth - tip.offsetWidth - 8) + 'px'; tip.style.top = (y + 18 + tip.offsetHeight > innerHeight ? y - tip.offsetHeight - 10 : y + 18) + 'px' }
document.addEventListener('mousemove', show); document.addEventListener('focusin', show)
window.addEventListener('popstate', () => { read(); draw() }); window.addEventListener('hashchange', () => { read(); draw() })
read(); draw()
