// Choosing great people and following two together (site/public/people.mjs), against small people and against the files on the site.
import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { pick, countries, byNation, linkOf, linksOf, greatHere, borrowed, joined, when, chain, together, atYear } from '../../site/public/people.mjs'
const read = (f) => JSON.parse(readFileSync(new URL('../../site/public/' + f, import.meta.url), 'utf8'))
const P = [
  { id: 'ann', name: 'Ann the Elder', role: 'a queen', also: ['Anna'], nations: ['Kent'], from: 100, to: 130, same: {}, stops: 4 },
  { id: 'bob', name: 'Bob', role: 'her son', also: [], nations: ['Kent', 'Sark'], from: 110, to: 140, same: { ann: 'robert' }, stops: 3 },
  { id: 'cat', name: 'Cat', role: 'a cook', also: [], nations: ['Sark'], from: 120, to: 150, same: {}, stops: 2 },
  { id: 'dan', name: '劉邦 Dan', role: 'far away', also: ['Gaozu'], nations: ['China'], from: -255, to: -194, same: {}, stops: 9 }]
const L = [{ a: 'ann', b: 'bob', kin: { short: 'Ann is the mother of Bob', near: 1, steps: [{ id: 'ann', name: 'Ann', word: '' }, { id: 'bob', name: 'Bob', word: 'mother of' }] }, both_alive: [110, 130], people: [{ a: 'x', b: 'y', name: 'X', na: 3, nb: 1 }], days: [{ kind: 'both', lo: '0111-01-01', hi: '0111-01-02', a: 's1', b: 't1', ta: 'one', tb: 'two', place: 'Deal' }, { kind: 'named', lo: '0112-01-01', hi: '0112-01-01', a: null, b: 't2', by: 'bob', place: 'Dover' }] },
  { a: 'ann', b: 'cat', kin: null, both_alive: [120, 130], people: [], days: [] }, { a: 'ann', b: 'dan', kin: null, both_alive: null, people: [], days: [] }, { a: 'bob', b: 'cat', kin: null, both_alive: [120, 140], people: [], days: [] }]

test('people: found by nation, by name, by another name, by what they were, and by both at once', () => {
  assert.deepEqual(pick(P, {}).map((p) => p.id), ['ann', 'bob', 'cat', 'dan']); assert.deepEqual(pick(P, { nation: 'Sark' }).map((p) => p.id), ['bob', 'cat'])
  assert.deepEqual(pick(P, { q: 'anna' }).map((p) => p.id), ['ann']); assert.deepEqual(pick(P, { q: 'gaozu' }).map((p) => p.id), ['dan']); assert.deepEqual(pick(P, { q: '劉' }).map((p) => p.id), ['dan'])
  assert.deepEqual(pick(P, { q: 'cook', nation: 'Kent' }), []); assert.deepEqual(pick(P, { q: 'sark' }).map((p) => p.id), ['bob', 'cat'])
})
test('people: listed under the first of their nations, each of them once', () => {
  assert.deepEqual(byNation(P).map((g) => [g.nation, g.people.map((p) => p.id)]), [['Kent', ['ann', 'bob']], ['Sark', ['cat']], ['China', ['dan']]])
  assert.deepEqual(byNation(pick(P, { nation: 'Sark' }), 'Sark').map((g) => [g.nation, g.people.length]), [['Sark', 2]])
})
test('people: a link reads the same from either side', () => {
  const x = linkOf(L, 'bob', 'ann'); assert.deepEqual([x.a, x.b, x.people[0].a, x.people[0].na, x.days[0].a, x.days[0].ta, x.days[1].a], ['bob', 'ann', 'y', 1, 't1', 'two', 't2']); assert.equal(x.kin.short, 'Ann is the mother of Bob')
  assert.equal(linkOf(L, 'ann', 'ann'), null); assert.equal(linkOf(L, 'ann', 'bob').a, 'ann')
})
test('people: the links of one person, the strongest first and those without any last', () => {
  assert.deepEqual(linksOf(L, 'ann').map((x) => [x.other, x.together, x.named, x.people.length]), [['bob', 1, 1, 1], ['cat', 0, 0, 0], ['dan', 0, 0, 0]])
})
test('people: a chain of family is told in one line', () => { assert.equal(chain(L[0].kin), 'Ann, mother of Bob') })

test('people: who else of the great ones can be followed on a trail', () => {
  const G = greatHere(P, L, 'ann', new Set(['ann', 'robert']))
  assert.deepEqual([G.own, G.beside, G.away], [{ robert: 'bob' }, ['cat'], ['dan']])          // Bob stands in her index as Robert; Cat lived in her time; Dan did not
})
test('people: the trail of another is read as his records, with his own words and sources', () => {
  const T = { id: 'bob', grades: { A: ['Exact', 'x'], C: ['Loose', 'x'], D: ['Office', 'x'] }, sources: { book: { short: 'Book', url: 'https://example.org/' } }, stops: [{ id: 't1', lo: '0111-01-01', hi: '0111-01-02', when: '1 to 2 January 111', c: [1, 2], label: 'Deal', title: 'Deal: he lands', grade: 'A', how_text: 'The text gives the day.', quotes: [['he landed at Deal', 'book', 'p. 4', 'in English']] }, { id: 't0', lo: '0110-01-01', hi: '0110-01-01', when: '1 January 110', c: null, label: 'Rome', title: 'Born', grade: 'D', how_text: 'Worked out.', quotes: [] }] }
  const B = borrowed(T); assert.deepEqual(B.seen.map((x) => x.own), ['t0', 't1'])          // in the order of the days
  assert.deepEqual(B.seen[1], { lo: '0111-01-01', hi: '0111-01-02', when: '1 to 2 January 111', c: [1, 2], place: 'Deal', rough: '', what: 'he lands', quote: 'he landed at Deal', src: 'bob/book', where: 'p. 4', quote_tr: 'in English', how: 'The text gives the day.', trust: 'A: Exact', own: 't1' })
  assert.deepEqual([B.seen[0].what, B.seen[0].quote, B.seen[0].stop, B.seen[0].office], ['Born', '', undefined, true]);          // grade D shows where his office was, not where he was
  assert.equal(B.sources['bob/book'].short, 'Book')
})
test('people: what the index says of days the other trail does not reach is kept', () => {
  const own = [{ lo: '0111-01-01', hi: '0111-01-31', own: 't1' }], index = [{ lo: '0109-01-01', hi: '0109-01-01' }, { lo: '0111-01-05', hi: '0111-01-05' }]
  assert.deepEqual(joined(own, index).map((x) => x.lo), ['0109-01-01', '0111-01-01'])
})
test('people: days are told as short as they can be', () => {
  assert.deepEqual([['1471-05-04', '1471-05-04'], ['1471-05-04', '1471-05-06'], ['1471-05-30', '1471-06-02'], ['1471-01-01', '1471-12-31'], ['1039-01-01', '1041-12-31']].map(([lo, hi]) => when({ lo, hi })), ['4 May 1471', '4 to 6 May 1471', '30 May 1471 to 2 June 1471', '1471', '1039 to 1041'])
})
test('people: the day on which two are first on record together opens the view of both', () => {
  assert.equal(together(linkOf(L, 'ann', 'bob'), 'robert'), 'day.html#trail=ann&day=0111-01-01&who=ann,robert&zoom=months'); assert.equal(together(linkOf(L, 'ann', 'cat')), 'day.html#trail=ann&day=0120-01-01&who=ann,cat&zoom=year'); assert.equal(together(linkOf(L, 'ann', 'dan')), null)
})
test('people: years before Christ are counted back', () => { assert.deepEqual([atYear(-255), atYear(0), atYear(849)], ['256 BC', '1 BC', '849']) })

test('people: on the site, every pair has its line and every person a nation', () => {
  const R = read('people.json'), links = read('links.json'); assert.equal(links.length, R.people.length * (R.people.length - 1) / 2)
  for (const p of R.people) { assert.equal(linksOf(links, p.id).length, R.people.length - 1); assert.ok(byNation([p]).length) }
  const G = greatHere(R.people, links, 'edward-iv', new Set(read('trail-edward-iv.json').people.map((p) => p.id))); assert.deepEqual(G.own, { clarence: 'clarence', edward5: 'edward-v', gloucester: 'richard-iii', henry6: 'henry-vi' }); assert.ok(G.away.includes('alfred')); assert.deepEqual(G.beside.slice(0, 5), ['henry-vii', 'charles-vii', 'louis-xi', 'charles-viii', 'louis-xii']); assert.ok(G.beside.includes('isabella') && G.beside.includes('afonso-v-portugal') && !G.beside.includes('pombal'))
})
const G = read('people.json').people, ids = (q) => pick(G, { q }).map((p) => p.id), of = (n) => G.filter((p) => p.nations.includes(n)).map((p) => p.id)
test('search: a country gives everybody of it, first, in English, Portuguese and French and by its adjective', () => {
  for (const [n, words] of [['England', ['England', 'english', 'Inglaterra', 'Angleterre']], ['Brazil', ['Brazil', 'brasil', 'Brésil', 'brazilian']], ['Spain', ['Spain', 'Espanha', 'spanish']], ['France', ['france', 'French', 'França']], ['United States', ['usa', 'united states']], ['India', ['India', 'indian', 'Índia']]])
    for (const q of words) { const got = ids(q), want = of(n); assert.deepEqual([...got.slice(0, want.length)].sort(), [...want].sort(), q); assert.deepEqual(countries(G, q)[0], n, q) }
})
test('search: a name puts that person first', () => {
  for (const [q, id] of [['Alfred', 'alfred'], ['alexander', 'alexander'], ['Buddha', 'buddha'], ['napoleon', 'napoleon'], ['victoria', 'victoria'], ['cleopatra', 'cleopatra'], ['genghis', 'genghis-khan']]) assert.equal(ids(q)[0], id, q)
})
test('search: a name and a country together, in any order, keep only those who fit both', () => {
  for (const q of ['henry england', 'England Henry']) { const got = ids(q); assert.ok(got.includes('henry-viii') && got.includes('henry-i')); assert.ok(got.every((i) => of('England').includes(i)), q) }
})
test('search: a slip of the pen still finds the name, and nonsense finds nobody', () => {
  assert.equal(ids('Alexandre')[0], 'alexander'); assert.equal(ids('Napolion')[0], 'napoleon'); assert.deepEqual(ids('zzqqxv'), [])
})
test('search: every country of the list can be found by its own name', () => { for (const n of read('people.json').nations) assert.equal(countries(G, n.name)[0], n.name) })

// 30 Dec 2026: the first visit fetched the files of all 368 people (25 MB), and every day view the table of all pairs (31 MB unpacked).
test('the pages read the links of one person, and never the files of everybody', () => {
  for (const f of ['people.js', 'day.js']) { const t = readFileSync(new URL('../../site/public/' + f, import.meta.url), 'utf8')
    assert.ok(!t.includes("'links.json'"), f); assert.match(t, /links\/\$\{/, f); assert.ok(!/P\.map\(\(p\) => `trail-/.test(t), f) }
})
