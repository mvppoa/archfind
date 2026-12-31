// The places where finds may lie, as the day view shows them (site/public/finds.mjs), against small places and against the files on the site.
import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { findsOf, look, knownTo, checked, UNCHECKED } from '../../site/public/finds.mjs'
test('finds: a day that only begins a year or a month is not told as a day', () => {
  const S = [{ lo: '0885-01-01', hi: '0885-12-31' }, { lo: '1118-07-01', hi: '1118-07-31' }, { lo: '1471-05-04', hi: '1471-05-04' }, { lo: '0901-01-01', hi: '0901-01-01' }, { lo: '1039-01-01', hi: '1041-12-31' }]
  assert.deepEqual(['0885-01-01', '1118-07-01', '1471-05-04', '0901-01-01', '1039-01-01', '1500-01-01'].map((d) => knownTo(d, S)), ['year', 'month', 'day', 'day', 'year', 'day'])
})
const read = (f) => JSON.parse(readFileSync(new URL('../../site/public/' + f, import.meta.url), 'utf8'))
const t3 = (s) => ({ en: s, pt: s + ' (pt)', fr: s + ' (fr)' })
const place = (id, d, state, more = {}) => ({ id, d, kind: 'old', c: [-35, -8], km: 1.5, state, n: t3(id), why: t3('why ' + id), now: t3('now'), plus: ['seen', 'fixed'], minus: ['town'], for: 3, against: 1, pages: [{ url: 'https://example.org', title: t3('page'), opened: false }],
  quotes: [{ src: '3', page: 'p. 10', q: 'uns alicerces', tr: { en: 'some foundations', fr: 'des fondations' } }], ...more })
const F = { id: 'x', law: t3('law'), register: { t: t3('register') }, intro: t3('intro'), count: t3('count'), limits: t3('limits'), states: Object.fromEntries(['open', 'near', 'known', 'found', 'lost'].map((s) => [s, { t: t3(s), p: t3(s + ' says') }])), kinds: { old: t3('old'), own: t3('own') },
  reasons: { seen: { side: 'for', n: 2, t: t3('he saw it') }, fixed: { side: 'for', n: 1, t: t3('where') }, town: { side: 'against', n: 1, t: t3('a town') } }, sources: { 3: { url: 'https://example.org/3', short: t3('Diary') } },
  places: [place('wall', '1859-11-28', 'open', { was: 'near', reg: { n: 2, list: [{ code: 'PE1', name: 'Muro velho', t: t3('another wall') }] } }), place('hill', '1859-11-28', 'open'), place('wharf', '1843-09-04', 'found', { kind: 'own' })] }

test('finds: the places come in groups, in the order of the file, and a state without a place has no group', () => {
  const G = findsOf(F, 'en').groups
  assert.deepEqual(G.map((g) => [g.state, g.title, g.places.map((p) => p.id)]), [['open', 'open', ['wall', 'hill']], ['found', 'found', ['wharf']]])
})
test('finds: everything is in the language of the page; the words of a source stay as they are, with a translation only where the page is in another language', () => {
  const pt = findsOf(F, 'pt'), en = findsOf(F, 'en'), w = pt.get('wall')
  assert.deepEqual([pt.law, w.name, w.kindName, w.plus[0].t, w.pages[0].title], ['law (pt)', 'wall (pt)', 'old (pt)', 'he saw it (pt)', 'page (pt)'])
  assert.deepEqual([w.quotes[0].q, w.quotes[0].tr, w.quotes[0].short], ['uns alicerces', '', 'Diary (pt)']); assert.equal(en.get('wall').quotes[0].tr, 'some foundations')
})
test('finds: what the register lists in a zone, in the language of the page; a place abroad has none', () => {
  const pt = findsOf(F, 'pt'); assert.deepEqual(pt.get('wall').reg, { n: 2, list: [{ code: 'PE1', name: 'Muro velho', t: 'another wall (pt)' }] }); assert.equal(pt.get('hill').reg, null); assert.equal(pt.register, 'register (pt)')
})
test('finds: the key names only the kinds the life has places of', () => {
  assert.deepEqual(findsOf(F, 'en').kinds.map((k) => k.id), ['old', 'own']); assert.deepEqual(findsOf({ ...F, places: [F.places[2]] }, 'en').kinds.map((k) => k.id), ['own'])
})
test('finds: the places of a day, and a place that is not there', () => {
  const f = findsOf(F, 'en'); assert.deepEqual(f.on('1859-11-28').map((p) => p.id), ['wall', 'hill']); assert.deepEqual(f.on('1859-11-29'), []); assert.equal(f.get('nowhere'), null)
})
test('finds: a page known only from the summary of a search is told apart from one that was read', () => { assert.equal(findsOf(F, 'en').get('wall').pages[0].opened, false) })
test('finds: the look of a mark says how much is known: full where nothing was dug, white where it is seen or dug, grey where the ground is gone', () => {
  const [o, n, k, f, l] = ['open', 'near', 'known', 'found', 'lost'].map((state) => look({ kind: 'old', state }))
  assert.equal(o.fill, o.line); assert.notEqual(n.fill, o.fill); assert.equal(k.fill, '#ffffff'); assert.equal(f.fill, '#ffffff'); assert.equal(k.line, o.line); assert.notEqual(l.line, o.line)
  assert.notEqual(look({ kind: 'own', state: 'open' }).fill, o.fill)
})
test('finds: the files on the site can be shown in each language', () => {
  for (const id of ['pedro-i', 'pedro-ii']) for (const l of ['en', 'pt', 'fr']) { const f = findsOf(read(`trail-${id}-finds.json`), l)
    assert.equal(f.groups.reduce((n, g) => n + g.places.length, 0), f.places.length)
    for (const p of f.places) { assert.ok(p.name && p.why && p.now && p.quotes.length && p.plus.length, p.id); for (const q of p.quotes) { assert.ok(q.url.startsWith('https://') && q.short, p.id); assert.equal(!!q.tr, q.lang !== l, p.id) } } }
})
test('finds: beside each page stands how far it was checked, in every language of the site', () => {
  const says = [{ opened: true, how: 'says' }, { opened: true, how: 'place' }, { opened: false, how: 'part' }, { opened: false, how: 'around' }, { opened: false }, { opened: true }].map(checked)
  assert.equal(new Set(says).size, 6); assert.equal(says[5], ''); assert.match(says[4], /only the summary/)
  const G = findsOf({ ...F, places: [place('w', '1859-11-28', 'open', { unchecked: true, pages: [{ url: 'https://example.org', title: t3('page'), opened: true, how: 'place' }] })] }, 'en').get('w'); assert.equal(G.pages[0].how, 'place'); assert.equal(G.unchecked, true)
  for (const l of ['pt', 'fr', 'zh']) { const T = read(`lang/${l}.json`); for (const k of [...says.filter(Boolean), UNCHECKED]) assert.ok(JSON.stringify(T).includes(JSON.stringify(k) + ':'), `${l}: ${k}`) }
})
