// Search inside the saved documents of the great people. The questions go to the small server on this PC (tools/servidor.py), which reads the index made by tools/busca.py.
import { linkOf, when } from './people.mjs'
import { finder } from './finder.mjs'
import { setYearShift } from './daylogic.mjs'
const $ = (s) => document.querySelector(s), esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])), num = (n) => n.toLocaleString('en')
const load = async (f) => { const r = await fetch(f); if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || ''); return r.json() }
const [R, L] = await Promise.all([load('people.json'), load('links.json')]), P = R.people, by = Object.fromEntries(P.map((p) => [p.id, p]))
const st = { who: [], q: '', named: false, loose: true, book: null, read: null }, PAGE = 30
let books = [], got = null, turn = 0

const read = () => { const h = new URLSearchParams(location.hash.slice(1)); Object.assign(st, { who: (h.get('who') || '').split(',').filter((w) => by[w]), q: h.get('q') || '', named: h.get('named') === '1', loose: h.get('loose') !== '0', book: +h.get('book') || null, read: +h.get('read') || null }) }
const address = () => '#' + Object.entries({ who: st.who.join(','), q: st.q, named: st.named ? '1' : '', loose: st.loose ? '' : '0', book: st.book, read: st.read }).filter(([, v]) => v).map(([k, v]) => `${k}=${k === 'who' ? v : encodeURIComponent(v)}`).join('&')
const go = (v) => { Object.assign(st, v); history.pushState(null, '', address()); draw() }
const names = (list) => list.map((w) => by[w].name).join(' and '), mine = () => books.filter((b) => !st.who.length || st.who.some((w) => b.people.includes(w)))
const year = (d) => d.replace(/^printed /, ''), later = (b) => /study|modern|biograph/i.test(b.kind)
const told = (t) => { setYearShift(by[t.person].shift); const w = when({ lo: t.date, hi: t.to }); setYearShift(0); return w }
const dayOf = (t) => `<a class="day" href="day.html#trail=${t.person}&day=${esc(t.date)}">${esc(by[t.person].name)}: ${esc(t.place.split(' | ').at(-1))}, ${told(t)}</a>`
const spot = (h) => h.page ? `p. ${esc(h.page)}` : `${Math.round(h.at * 100)}% of the way through`

function drawTop() {
  $('#who').innerHTML = `<button type="button" data-all aria-pressed="${!st.who.length}">Everybody</button>` + st.who.map((w) => `<button type="button" data-who="${w}" aria-pressed="true" title="Take ${esc(by[w].name)} out">${esc(by[w].name)} ×</button>`).join('')
  $('#q').value = st.q; $('#named').checked = st.named && !!st.who.length; $('#named').disabled = !st.who.length; $('#loose').checked = st.loose
  $('#named-t').textContent = st.who.length ? `Only passages that name ${st.who.length === 1 ? by[st.who[0]].name : 'one of them'}` : 'Only passages that name them'
  const x = st.who.length === 2 ? linkOf(L, ...st.who) : null, tries = x?.people.length ? [...x.people.slice(0, 5).map((p) => p.name), ...new Set(x.days.filter((d) => d.kind === 'both').map((d) => d.place))].slice(0, 9) : st.who.length ? [...new Set(st.who.flatMap((w) => by[w].words))].slice(0, 10) : []
  // a title is searched by the word the texts use: "Richard Neville, Earl of Warwick" by Warwick, a town by its name
  const short = (n) => x?.people.length ? n.includes(',') ? n.split(' ').at(-1) : n.replace(/^The /, '') : n
  $('#try').innerHTML = tries.length ? `Words to try:${[...new Set(tries.map(short))].map((t) => `<button type="button" data-try="${esc(t.replace(/ \(.*$/, ''))}">${esc(t)}</button>`).join('')}` : ''
}
function drawBooks() {
  const count = got && st.q ? Object.fromEntries(got.books.map((b) => [b.id, b.n])) : null, list = mine().filter((b) => !count || count[b.id])
  const line = (b) => `<button type="button" class="book" data-book="${b.id}" aria-pressed="${st.book === b.id}"><b>${esc(b.title.length > 110 ? b.title.slice(0, 108) + '…' : b.title)}</b><i>${count ? num(count[b.id]) : ''}</i><small>${[year(b.date), b.kind, Object.entries(b.quotes).filter(([w]) => !st.who.length || st.who.includes(w)).map(([w, n]) => `${num(n)} quoted on the trail of ${by[w].name}`).join(', '), b.open ? '' : 'only a few words can be shown'].filter(Boolean).map(esc).join(' · ')}</small></button>`
  const quoted = (b) => st.who.reduce((n, w) => n + (b.quotes[w] || 0), 0) + (st.who.length ? 0 : Object.values(b.quotes).reduce((a, n) => a + n, 0)), order = (a) => count ? a.sort((x, y) => count[y.id] - count[x.id]) : a.sort((x, y) => quoted(y) - quoted(x) || x.title.localeCompare(y.title))
  const old = order(list.filter((b) => !later(b))), late = order(list.filter(later))
  $('#list').innerHTML = `${st.book ? `<button type="button" class="more" data-book="">Search all the books again</button>` : ''}${old.length ? `<h2>Records and old texts <span class="soft">${old.length}</span></h2>${old.map(line).join('')}` : ''}${late.length ? `<h2>Later studies <span class="soft">${late.length}</span></h2>${late.map(line).join('')}` : ''}` || '<p class="soft">No book holds these words.</p>'
}
const hit = (h) => `<article class="hit"><h3>${esc(h.doc.title.length > 120 ? h.doc.title.slice(0, 118) + '…' : h.doc.title)}<small>${esc(year(h.doc.date))}${h.doc.date ? ', ' : ''}${spot(h)}</small></h3>
  <p class="said">… ${h.snippet.map(([t, on]) => on ? `<mark>${esc(t)}</mark>` : esc(t)).join('')} …</p>
  <div class="go">${h.doc.open ? `<a href="${esc(readAt(h.id))}">Read this passage</a>` : '<span class="soft">Not free to republish: a few words only.</span>'}${h.scan ? `<a href="${esc(h.scan)}" target="_blank" rel="noopener">${h.scan.includes('archive.org') ? 'Find it in the scan' : 'Open the source'}</a>` : ''}${h.trail.slice(0, 3).map(dayOf).join('')}</div></article>`
const readAt = (id) => { const was = st.read; st.read = id; const a = address(); st.read = was; return a }
function drawHits() {
  const said = got.hits.flatMap((h) => h.snippet.filter(([, on]) => on).map(([t]) => t.toLowerCase().replace(/['’]s$/, ''))), met = [...new Set(said)].filter((t) => !st.q.toLowerCase().includes(t)).slice(0, 14)
  $('#links').innerHTML = `<h2>${got.total ? `${num(got.total)} ${got.total === 1 ? 'passage' : 'passages'} with ${esc(st.q)}` : `Nothing found for ${esc(st.q)}`}</h2><p class="soft">${st.who.length ? `In the books of ${esc(names(st.who))}` : 'In every saved book'}${st.book ? `, in one of them only` : ''}. The passages quoted on a trail and those with the most of your words come first.</p>${met.length ? `<p class="also">Spellings and word forms met in the passages below: ${met.map(esc).join(', ')}.</p>` : ''}
    ${got.total ? '' : '<p>Try one word less, another spelling, or everybody\'s books. Words in quotation marks must stand together.</p>'}${got.hits.map(hit).join('')}${got.hits.length < got.total ? `<button type="button" class="more" data-more>Show ${Math.min(PAGE, got.total - got.hits.length)} more</button>` : ''}`
}
function drawIntro() {
  const M = mine(), free = M.filter((b) => b.open).length, n = M.reduce((a, b) => a + b.passages, 0)
  $('#links').innerHTML = `<h2>${st.who.length ? `The documents of ${esc(names(st.who))}` : 'All the saved documents'}</h2>
    <p>${num(M.length)} books and texts, cut into ${num(n)} passages. Type a word above, or choose a book to search in it alone.</p>
    ${st.who.map((w) => { const own = M.filter((b) => b.people.includes(w)); return `<p><b>${esc(by[w].name)}:</b> ${num(own.length)} books, ${num(own.reduce((a, b) => a + (b.named[w] || 0), 0))} passages with the name, ${num(own.reduce((a, b) => a + (b.quotes[w] || 0), 0))} quotations on the trail. <a href="day.html#trail=${w}">Open the trail</a></p>` }).join('')}
    ${st.who.length === 2 ? `<p><a class="do alt" href="people.html#a=${st.who[0]}&b=${st.who[1]}">See what links the two</a></p>` : ''}
    <h3>How the search reads</h3><p class="soft">Old spellings are read as one: Kynge and king, Berwyk and Berwick, Iohn and John. With “Take old spellings too”, words that look alike are searched as well, such as Clarens for Clarence, and the page says which. The beginning of a word is enough: Tewkes finds Tewkesbury. All your words must stand in the same passage, of about two hundred words. Words in quotation marks must stand together.</p>
    <p class="soft">Most texts are machine readings of printed pages and keep their mistakes, so a word may be there and not be found. “Passages with the name” counts every King Edward or Duke of Gloucester, and some of them are other men. ${free < M.length ? `${num(M.length - free)} of these books are not free to republish: they are searched too, but only a few words are shown, with the way to the source.` : ''}</p>`
}
async function drawRead() {
  const me = ++turn, p = await load(`api/passage?id=${st.read}&q=${encodeURIComponent(st.q)}`); if (me !== turn) return
  let h = '', at = 0; for (const [a, b] of p.marks) { h += esc(p.text.slice(at, a)) + `<mark>${esc(p.text.slice(a, b))}</mark>`; at = b } h += esc((p.text || '').slice(at))
  $('#links').innerHTML = `<button type="button" class="back" data-read="">‹ ${st.q ? 'What was found' : 'The books'}</button><h2>${esc(p.doc.title)}</h2><p class="soft">${esc([p.doc.date, p.doc.kind].filter(Boolean).join(', '))}. ${cap(spot(p))}. ${esc(cap(p.doc.licence))}. ${p.doc.url ? `<a href="${esc(p.doc.url)}" target="_blank" rel="noopener">Open the source</a>` : ''}</p>
    ${p.trail.length ? `<p>Quoted on a trail: ${p.trail.map(dayOf).join(' ')}</p>` : ''}${p.text ? `<p class="text">${h}</p>` : '<p>This book is not free to republish, so the passage is not shown here.</p>'}
    <div class="step"><button type="button" data-read="${p.prev || ''}" ${p.prev ? '' : 'disabled'}>‹ Passage before</button><button type="button" data-read="${p.next || ''}" ${p.next ? '' : 'disabled'}>Next passage ›</button></div>`
  $('#links').scrollTop = 0
}
const cap = (s) => s ? s[0].toUpperCase() + s.slice(1) : ''
const ask = (skip = 0) => load('api/search?' + new URLSearchParams({ q: st.q, who: st.who.join(','), named: st.named && st.who.length ? '1' : '0', loose: st.loose ? '1' : '0', book: st.book || '', limit: PAGE, skip }))
async function draw() {
  drawTop()
  if (!st.q.trim()) { got = null; drawBooks(); return st.read ? drawRead() : st.book ? firstOf() : drawIntro() }
  const me = ++turn; $('#links').classList.add('wait')
  const g = await ask(); if (me !== turn) return
  got = g; $('#links').classList.remove('wait'); drawBooks()
  if (st.read) return drawRead()
  drawHits(); $('#links').scrollTop = 0
}
// a book chosen with no word typed: what it is, and where it begins
function firstOf() {
  const b = books.find((x) => x.id === st.book), used = Object.entries(b.quotes)
  $('#links').innerHTML = `<button type="button" class="back" data-book="">‹ The books</button><h2>${esc(b.title)}</h2><p class="soft">${esc([b.date, b.kind].filter(Boolean).join(', '))}. ${esc(cap(b.licence))}.</p><p>${num(b.passages)} passages. ${used.map(([w, n]) => `${num(n)} quotations on the trail of ${esc(by[w].name)}.`).join(' ')} ${Object.entries(b.named).filter(([, n]) => n).map(([w, n]) => `${esc(by[w].name)} is named in ${num(n)}.`).join(' ')}</p><p>Type a word above to search in this book alone.</p>
    ${b.open ? `<a class="do" href="${esc(readAt(b.first))}">Read from the beginning</a>` : ''}${b.url ? `<a class="do alt" href="${esc(b.url)}" target="_blank" rel="noopener">Open the source</a>` : ''}`
}
document.addEventListener('click', async (e) => {
  const d = e.target.closest('[data-who],[data-all],[data-try],[data-book],[data-read],[data-more]')?.dataset
  if (!d) return
  if ('all' in d) go({ who: [], book: null, read: null }); else if (d.who) go({ who: st.who.includes(d.who) ? st.who.filter((w) => w !== d.who) : [...st.who, d.who], book: null, read: null })
  else if (d.try) go({ q: d.try, read: null, book: null }); else if ('book' in d) go({ book: +d.book === st.book ? null : +d.book || null, read: null }); else if ('read' in d) go({ read: +d.read || null })
  else if ('more' in d) { const me = turn, g = await ask(got.hits.length); if (me === turn) { got.hits.push(...g.hits); drawHits() } }
})
$('#ask').addEventListener('submit', (e) => { e.preventDefault(); go({ q: $('#q').value, read: null }) })
$('#named').addEventListener('change', (e) => go({ named: e.target.checked, read: null })); $('#loose').addEventListener('change', (e) => go({ loose: e.target.checked, read: null }))
for (const w of ['popstate', 'hashchange']) window.addEventListener(w, () => { read(); draw() })
finder($('#person'), $('#found'), { people: P, nations: R.nations, href: (p) => '#who=' + [...st.who.filter((w) => w !== p.id), p.id].join(',') + (st.q ? '&q=' + encodeURIComponent(st.q) : '') })
read(); drawTop()
try { books = await load('api/books'); await draw() } catch (e) { $('#links').innerHTML = `<h2>The search is not running</h2><p>${esc(e.message) || 'This page needs the small server of the site. Close the site window and open it again with open-site.cmd.'}</p>` }
