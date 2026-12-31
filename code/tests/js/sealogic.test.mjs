// Tests for site/public/sealogic.mjs: what the sea page shows for an age, without a browser.
// Run: node --test tests/js/sealogic.test.mjs
import test from 'node:test'
import assert from 'node:assert/strict'
import { readHash, writeHash, settle, inAge, havenShown, havenName, bars, sameWay, yearWords, nextOnWay, nearest } from '../../site/public/sealogic.mjs'

const line = (a, b, nm, kind = 'recorded', extra = {}) => ({ a, b, nm, kind, label: `${a} to ${b}`, ...extra })
const X = [
  { id: 'c54', era: 'roman', year: -54, lines: [line('boulogne', 'deal', 39.9, 'proposed'), line('wissant', 'deal', 27.7, 'proposed')] },
  { id: 'c360', era: 'roman', year: 360, lines: [line('boulogne', 'richborough', 40.9)] },
  { id: 'c368', era: 'roman', year: 368, lines: [line('boulogne', 'richborough', 40.9)] },
  { id: 'c55', era: 'roman', year: -55, lines: [line('boulogne', 'dover', 27.6, 'proposed'), line('dover', 'deal', 6.8, 'proposed', { along: true })] },
  { id: 'c669', era: 'early', year: 669, lines: [] },
  { id: 'x1075', era: 'norman', year: 1075, lines: [line('dieppe', 'pevensey', 61.1, 'assumed')] },
  { id: 'x1081', era: 'norman', year: 1082, lines: [line('pevensey', 'dieppe', 61.1, 'assumed')] },
  { id: 'x1066', era: 'norman', year: 1066, lines: [line('st-valery', 'pevensey', 62.7)] },
]
const ERAS = ['roman', 'early', 'norman']
const boulogne = { id: 'boulogne', label: 'Boulogne', eras: ['roman', 'early'], ages: { roman: { name: 'Gesoriacum, later Bononia' }, early: { name: 'Bologne' } } }

test('an empty address shows every age on the map', () => {
  assert.deepEqual(readHash(''), { era: 'all', sel: null, view: 'map' })
})
test('the address carries the age, the thing chosen and the view', () => {
  assert.deepEqual(readHash('#era=roman&sel=x:c54&view=compare'), { era: 'roman', sel: 'x:c54', view: 'compare' })
})
test('a view the page does not have falls back to the map', () => {
  assert.equal(readHash('#view=nonsense').view, 'map')
})
test('an address written from a state reads back the same', () => {
  const st = { era: 'norman', sel: 'h:pevensey', view: 'map' }
  assert.deepEqual(readHash(writeHash(st)), st)
})
test('the plain state writes an empty address', () => {
  assert.equal(writeHash({ era: 'all', sel: null, view: 'map' }), '')
})

test('all ages keeps every crossing', () => {
  assert.equal(inAge(X, 'all').length, X.length)
})
test('one age keeps only its own crossings', () => {
  assert.deepEqual(inAge(X, 'early').map((c) => c.id), ['c669'])
})

test('a haven is shown in an age it was used in', () => {
  assert.equal(havenShown(boulogne, 'early'), true)
})
test('a haven is not shown in an age it was not used in', () => {
  assert.equal(havenShown(boulogne, 'norman'), false)
})
test('every haven is shown when all ages are', () => {
  assert.equal(havenShown(boulogne, 'all'), true)
})
test('a haven carries the old name the hand file gives for the map in the age shown', () => {
  const b = { ...boulogne, ages: { ...boulogne.ages, roman: { ...boulogne.ages.roman, on_map: 'Gesoriacum' } } }
  assert.equal(havenName(b, 'roman'), 'Gesoriacum')
})
test('a haven whose age entry is a description, with no old name for the map, keeps its plain label', () => {
  const pevensey = { id: 'pevensey', label: 'Pevensey', eras: ['roman'], ages: { roman: { name: 'a shore fort', proposed: false } } }
  assert.equal(havenName(pevensey, 'roman'), 'Pevensey')
})
test('a haven that is only proposed in an age keeps its plain label, since the proposal is not a name', () => {
  const deal = { id: 'deal', label: 'Deal and Walmer', eras: ['roman'], ages: { roman: { name: 'the landing place by tradition', proposed: true } } }
  assert.equal(havenName(deal, 'roman'), 'Deal and Walmer')
})
test('a haven carries its plain label when all ages are shown', () => {
  assert.equal(havenName(boulogne, 'all'), 'Boulogne')
})

test('two crossings on one way make one bar that names both', () => {
  const b = bars(X, ERAS).filter((r) => r.era === 'roman' && r.nm === 40.9)
  assert.equal(b.length, 1)
  assert.deepEqual(b[0].ids, ['c360', 'c368'])
})
test('a way drawn in either direction is one bar', () => {
  const b = bars(X, ERAS).filter((r) => r.era === 'norman' && r.nm === 61.1)
  assert.equal(b.length, 1)
  assert.deepEqual(b[0].ids, ['x1075', 'x1081'])
})
test('a hop along the coast is not a bar', () => {
  assert.equal(bars(X, ERAS).some((r) => r.nm === 6.8), false)
})
test('bars run age by age, the shortest way first within an age', () => {
  assert.deepEqual(bars(X, ERAS).map((r) => `${r.era} ${r.nm}`), ['roman 27.6', 'roman 27.7', 'roman 39.9', 'roman 40.9', 'norman 61.1', 'norman 62.7'])
})

test('the other crossings drawn on the same way are found', () => {
  assert.deepEqual(sameWay(X, X[1]).map((c) => c.id), ['c368'])
})
test('a crossing with no line shares its way with none', () => {
  assert.deepEqual(sameWay(X, X[4]), [])
})

test('a year before Christ is written BC', () => {
  assert.equal(yearWords(-55), '55 BC')
})
test('a year of the first centuries is written AD', () => {
  assert.equal(yearWords(43), 'AD 43')
})
test('a later year is written plain, without the half that only sorts it', () => {
  assert.equal(yearWords(892.5), '892')
})

// ---- the address is made to agree with what the page has ----
const CROSS = Object.fromEntries(X.map((c) => [c.id, c]))
test('an age the page does not have falls back to all ages', () => {
  assert.equal(settle(readHash('#era=bogus'), ERAS, CROSS).era, 'all')
})
test('an age the page has is kept', () => {
  assert.equal(settle(readHash('#era=early'), ERAS, CROSS).era, 'early')
})
test('the age moves to that of the crossing chosen in the address', () => {
  assert.deepEqual(settle(readHash('#era=roman&sel=x:x1066'), ERAS, CROSS), { era: 'norman', sel: 'x:x1066', view: 'map' })
})
test('all ages stay all ages when a crossing is chosen', () => {
  assert.equal(settle(readHash('#sel=x:x1066'), ERAS, CROSS).era, 'all')
})
test('a crossing the page does not have is not chosen', () => {
  assert.deepEqual(settle(readHash('#era=roman&sel=x:nothing'), ERAS, CROSS), { era: 'roman', sel: null, view: 'map' })
})
test('a haven or a note chosen in the address is left as it is', () => {
  assert.equal(settle(readHash('#era=roman&sel=h:pevensey'), ERAS, CROSS).sel, 'h:pevensey')
})
test('an address with the side by side view reads back the same', () => {
  const st = { era: 'all', sel: null, view: 'compare' }
  assert.equal(writeHash(st), '#view=compare')
  assert.deepEqual(readHash(writeHash(st)), st)
})

// ---- bars and shared ways, the cases a wrong version used to pass ----
test('one pair drawn both as recorded and as a proposal makes two bars', () => {
  const two = [{ id: 'a', era: 'roman', year: 1, lines: [line('boulogne', 'dover', 27, 'recorded')] }, { id: 'b', era: 'roman', year: 2, lines: [line('dover', 'boulogne', 27, 'proposed')] }]
  assert.deepEqual(bars(two, ERAS).map((b) => `${b.kind} ${b.ids}`), ['recorded a', 'proposed b'])
})
test('a bar carries the label of the first crossing drawn on it', () => {
  assert.equal(bars(X, ERAS).find((r) => r.nm === 61.1).label, 'dieppe to pevensey')
})
test('the same pair in two ages makes a bar in each, and neither crossing shares its way with the other', () => {
  const two = [{ id: 'r', era: 'roman', year: 43, lines: [line('boulogne', 'richborough', 39)] }, { id: 'e', era: 'early', year: 700, lines: [line('boulogne', 'richborough', 39)] }]
  assert.deepEqual(bars(two, ERAS).map((b) => `${b.era} ${b.ids}`), ['roman r', 'early e'])
  assert.deepEqual(sameWay(two, two[0]), [])
})
test('a hop along the coast is not a way two crossings share', () => {
  const hop = line('dover', 'deal', 6.8, 'proposed', { along: true })
  const two = [{ id: 'a', era: 'roman', year: 1, lines: [line('boulogne', 'dover', 27), hop] }, { id: 'b', era: 'roman', year: 2, lines: [line('wissant', 'deal', 22), hop] }]
  assert.deepEqual(sameWay(two, two[0]), [])
  const mine = [{ id: 'a', era: 'roman', year: 1, lines: [hop] }, { id: 'b', era: 'roman', year: 2, lines: [line('dover', 'deal', 6.8)] }]
  assert.deepEqual(sameWay(mine, mine[0]), [])
  assert.deepEqual(sameWay(mine, mine[1]), [])          // nor does the other crossing's hop make it share a way drawn across
})
test('ways that leave one haven for places that are not havens are not one way', () => {
  const far = (id, to) => ({ id, era: 'norman', year: 1067, lines: [{ a: 'pevensey', b: null, nm: 60 + id.length, kind: 'onward', label: `Pevensey to ${to}` }] })
  const three = [far('n1', 'Fécamp'), far('n22', 'Caen'), far('n333', 'Rouen')]
  assert.equal(bars(three, ERAS).length, 3)
  assert.deepEqual(sameWay(three, three[0]), [])
})
test('a year from 100 to 499 is written AD', () => {
  assert.equal(yearWords(360), 'AD 360')
  assert.equal(yearWords(499), 'AD 499')
  assert.equal(yearWords(500), '500')
})
test('a haven keeps its plain label when all ages are shown, even where an age gives an old name for the map', () => {
  const b = { ...boulogne, ages: { ...boulogne.ages, roman: { ...boulogne.ages.roman, on_map: 'Gesoriacum' } } }
  assert.equal(havenName(b, 'all'), 'Boulogne')
})

// ---- clicks on the map ----
test('a second click on a way that several crossings share steps to the next, and round again', () => {
  const ids = ['x1085', 'x1081', 'x1080', 'x1075']
  assert.equal(nextOnWay(ids, null), 'x1085')
  assert.equal(nextOnWay(ids, 'x1085'), 'x1081')
  assert.equal(nextOnWay(ids, 'x1080'), 'x1075')
  assert.equal(nextOnWay(ids, 'x1075'), 'x1085')
  assert.equal(nextOnWay(ids, 'c54'), 'x1085')
})
test('a click opens the marker whose centre is nearest to it, a haven or a note alike', () => {
  const marks = [{ key: 'h:sandwich', x: 100, y: 100 }, { key: 'h:richborough', x: 104, y: 97 }, { key: 's:wantsum', x: 108, y: 104 }]
  assert.equal(nearest(marks, { x: 104, y: 96 }), 'h:richborough')
  assert.equal(nearest(marks, { x: 109, y: 105 }), 's:wantsum')
  assert.equal(nearest(marks, { x: 98, y: 101 }), 'h:sandwich')
  assert.equal(nearest([], { x: 0, y: 0 }), null)
})
