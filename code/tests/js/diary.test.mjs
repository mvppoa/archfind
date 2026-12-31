// The days of the diary table: what is written of a day, the diary day before and after, his stays, how many days at each place. node --test tests/js/diary.test.mjs
import test from 'node:test'
import assert from 'node:assert/strict'
import { setCalendar } from '../../site/public/daylogic.mjs'
import { diaryOf } from '../../site/public/diary.mjs'
import { nearest } from '../../site/public/daylogic.mjs'

setCalendar('gregorian')
const n = (en, pt = en, fr = en) => ({ en, pt, fr })
const F = { places: [{ n: n('Cannes'), c: [7.01, 43.55], how: 'town' }, { n: n('Nice'), c: [7.27, 43.7], how: 'town' }, { n: n('at sea', 'no mar', 'en mer'), c: [-30, 0], how: 'sea' }, { n: n('Venice', 'Veneza', 'Venise'), c: [12.3, 45.4], how: 'inside' }, { n: n('Nice', 'Nice', 'Nice'), c: [7.27, 43.7], how: 'inside' }, { n: n('place not written'), c: null, how: 'none' }],
  types: [{ k: 'stay', ...n('the entry of the day', 'a entrada do dia', "l'entrée du jour") }, { k: 'departure', ...n('departure') }, { k: 'visit', ...n('visit') }],
  sources: { 30: { url: 'u30', short: n('Diary, vol. 30', 'Diário, vol. 30', 'Journal, vol. 30') }, 14: { url: 'u14', late: 1, short: n('Diary, vol. 14') } }, notes: [n('He means to go there.', 'Pretende ir.', 'Il compte y aller.')],
  rows: [{ row: 2, d: '1890-01-13', p: 0, t: 0, q: '13 de janeiro', s: '30', g: 1, say: 'Cannes (hotel)' }, { row: 3, d: '1890-01-14', p: 0, t: 0, q: '14', s: '30', g: 1, say: 'Cannes (hotel)' },
    { row: 4, d: '1890-01-15', p: 0, t: 0, q: '15', s: '30', g: 2, say: 'Cannes (hotel)' }, { row: 5, d: '1890-01-15', u: 600, p: 1, t: 1, q: 'Nice', s: '30', g: 2, say: 'Nice' }, { row: 6, d: '1890-01-15', u: 700, w: 720, p: 4, t: 2, q: 'Villa', s: '30', g: 2, say: 'Nice: villa', a: 1 },
    { row: 7, d: '1890-01-17', p: 0, t: 0, q: '17', s: '30', g: 3, say: 'Cannes (hotel)' }, { row: 8, d: '1890-02-20', p: 0, t: 0, q: '20', s: '30', g: 4, say: 'Cannes (hotel)' }, { row: 9, d: '1890-02-21', u: 60, p: 3, t: 2, q: 'x', s: '14', g: 1, say: 'Venice: church' }, { row: 10, d: '1890-02-21', p: 5, t: 0, q: 'y', s: '30', say: 'not stated' }, { row: 11, d: '1890-03-05', p: 1, t: 0, q: 'z', s: '30', say: 'Nice', note: 0, soft: 1 }],
  loose: [{ row: 12, a: '1890-01-01', b: '1890-01-31', p: 1, t: 2, q: 'some day', s: '30', say: 'Nice: garden' }] }
const D = diaryOf(F, 'fr')

test('a day holds its rows in order, with the place, the volume and the kind in the language of the page', () => {
  assert.ok(D.has('1890-01-15')); assert.ok(!D.has('1890-01-16')); assert.deepEqual(D.on('1890-01-16'), [])
  const r = D.on('1890-01-15'); assert.deepEqual(r.map((x) => x.row), [4, 5, 6]); assert.equal(r[2].assumed, true); assert.equal(r[1].assumed, false); assert.equal(r[2].hour, '11:40'); assert.equal(r[2].until, '12:00'); assert.equal(r[0].hour, '')
  assert.equal(r[0].kind, "l'entrée du jour"); assert.equal(r[0].source, 'Journal, vol. 30'); assert.equal(r[0].url, 'u30'); assert.equal(D.on('1890-02-21')[0].place, 'Venise'); assert.equal(D.on('1890-02-21')[0].late, true); assert.equal(r[0].late, false)
})
test('a record without a day says that its place is assumed only when it is', () => {
  assert.equal(D.loose('1890-01-10')[0].assumed, false); assert.equal(diaryOf({ ...F, loose: [{ ...F.loose[0], as: 1 }] }, 'en').loose('1890-01-10')[0].assumed, true)
})
test('the line of a day leaves out the middle of a town when spots inside that town are told', () => {
  const places = [{ n: n('Rio'), c: [-43.182, -22.906], how: 'town' }, { n: n('Arsenal'), c: [-43.177, -22.898], how: 'near' }, { n: n('Chapel'), c: [-43.176, -22.9035], how: 'near' }, { n: n('Santos'), c: [-46.33, -23.96], how: 'town' }], row = (row, p, say) => ({ row, d: '1817-11-06', p, t: 0, q: 'x', s: '30', say })
  const G = diaryOf({ ...F, places, rows: [row(2, 0, 'Rio [as dated]'), row(3, 1, 'Rio: the Arsenal'), row(4, 2, 'Rio: chapel'), row(5, 3, 'Santos')], loose: [] }, 'en'); assert.deepEqual(G.path('1817-11-06'), [places[1].c, places[2].c, places[3].c]); assert.equal(G.places('1817-11-06').length, 4)
  const H = diaryOf({ ...F, places, rows: [row(2, 0, 'Rio'), row(3, 1, 'Estrela: powder works')], loose: [] }, 'en'); assert.equal(H.path('1817-11-06').length, 2)          // a place beside the town, but not said to be in it
})
test('a day of several places in one town opens at its streets, a single place with its country around it', () => {
  assert.equal(nearest({ hours: false, spots: 4, points: 6 }), 13.4); assert.equal(nearest({ hours: true, spots: 0, points: 1 }), 13.4); assert.equal(nearest({ hours: false, spots: 1, points: 2 }), 10.2); assert.equal(nearest({ hours: false, spots: 1, points: 1 }), 8.6)
})
test('a date of which two things are said tells both', () => {
  const G = diaryOf({ ...F, notes: [...F.notes, n('About right.')], rows: [{ row: 2, d: '1890-01-13', p: 0, t: 0, q: 'x', s: '30', say: 'x', note: 0, more: 1, soft: 1 }] }, 'en'); assert.equal(G.on('1890-01-13')[0].note, 'He means to go there. About right.')
})
test('the line of a day leaves out a place where he is not said to have been, unless there is no other', () => {
  const G = diaryOf({ ...F, rows: [{ row: 2, d: '1890-01-13', p: 0, t: 0, q: 'x', s: '30', say: 'x', note: 0, soft: 1 }, { row: 3, d: '1890-01-13', p: 1, t: 0, q: 'x', s: '30', say: 'x' }, { row: 4, d: '1890-01-14', p: 0, t: 0, q: 'x', s: '30', say: 'x', note: 0, soft: 1 }] }, 'en')
  assert.deepEqual(G.path('1890-01-13'), [[7.27, 43.7]]); assert.deepEqual(G.path('1890-01-14'), [[7.01, 43.55]]); assert.deepEqual(G.places('1890-01-13').map((p) => p.sure), [false, true])
})
test('a day whose entry names no place is known by its place only as assumed, and is counted so', () => {
  const X = diaryOf({ ...F, rows: [{ ...F.rows[0] }, { ...F.rows[1], e: 1, from: '1890-01-13' }, { ...F.rows[2], e: 1, from: '1890-01-13' }, F.rows[3], { ...F.rows[5], e: 1 }] }, 'en')
  assert.equal(X.on('1890-01-14')[0].taken, true); assert.equal(X.on('1890-01-14')[0].from, '1890-01-13'); assert.equal(X.on('1890-01-13')[0].taken, false); assert.equal(X.on('1890-01-17')[0].from, '')
  assert.equal(X.known('1890-01-13'), 'recorded'); assert.equal(X.known('1890-01-14'), 'assumed'); assert.equal(X.known('1890-01-15'), 'recorded'); assert.equal(X.known('1890-01-17'), 'assumed')          // on the 15th he names Nice
  const cannes = X.towns.find((t) => t.name === 'Cannes'); assert.equal(cannes.days, 4); assert.equal(cannes.taken, 3); assert.equal(X.taken, 2); assert.equal(D.taken, 0)
})
test('the diary day before and the one after', () => {
  assert.equal(D.before('1890-01-17'), '1890-01-15'); assert.equal(D.after('1890-01-15'), '1890-01-17'); assert.equal(D.before('1890-01-13'), null); assert.equal(D.after('1890-03-05'), null); assert.equal(D.after('1870-01-01'), '1890-01-13')
})
test('the places of a day are its towns in order, each once, with the rows told there', () => {
  assert.deepEqual(D.places('1890-01-15').map((p) => [p.name, p.rows.length]), [['Cannes', 1], ['Nice', 2]])
})
test('a stay is the days written at one place, short silences bridged and counted', () => {
  assert.deepEqual(D.stays.map((s) => [s.a, s.b, s.name, s.days]), [['1890-01-13', '1890-01-17', 'Cannes', 4], ['1890-02-20', '1890-02-20', 'Cannes', 1], ['1890-02-21', '1890-02-21', 'Venise', 1]])
  assert.equal(D.count, 7); assert.equal(D.rows, 10)
})
test('how many days he wrote at each place', () => {
  assert.deepEqual(D.towns.map((t) => [t.name, t.days, t.first, t.last]), [['Cannes', 5, '1890-01-13', '1890-02-20'], ['Nice', 1, '1890-01-15', '1890-01-15'], ['Venise', 1, '1890-02-21', '1890-02-21']])
})
test('a record without a place stands in the list of the day and nowhere on the map', () => {
  assert.equal(D.on('1890-02-21').length, 2); assert.equal(D.on('1890-02-21').find((r) => r.row === 10).c, null); assert.deepEqual(D.places('1890-02-21').map((p) => p.name), ['Venise'])
})
test('a day only planned is not a day known: it is told with its note, and is no stay and no day of a town', () => {
  assert.equal(D.on('1890-03-05')[0].note, 'Il compte y aller.'); assert.equal(D.known('1890-03-05'), 'unsure'); assert.equal(D.known('1890-01-15'), 'recorded'); assert.equal(D.known('1890-01-16'), null)
  assert.equal(D.towns.find((t) => t.name === 'Nice').days, 1); assert.equal(D.stays.length, 3)
})
test('the thread of a day joins its places in the order told, each once in a row', () => {
  assert.deepEqual(D.path('1890-01-15'), [[7.01, 43.55], [7.27, 43.7]]); assert.deepEqual(D.path('1890-01-14'), [[7.01, 43.55]])
})
test('silent days inside a stay are counted, and only the towns of the time asked are given', () => {
  assert.equal(D.stays[0].silent, 1); assert.deepEqual(D.between('1890-02-01', '1890-03-01').map((s) => s.name), ['Cannes', 'Venise']); assert.deepEqual(D.between('1891-01-01', '1891-02-01'), [])
})
test('the stay a day falls in, a silent day inside it included', () => {
  assert.equal(D.stayOf('1890-01-16').name, 'Cannes'); assert.equal(D.stayOf('1890-01-14').name, 'Cannes'); assert.equal(D.stayOf('1890-01-30'), null)
})
test('the story of a span: month by month, the places in order, a place left out when the caller tells it otherwise', () => {
  const s = D.months('1890-01-01', '1890-12-31'); assert.deepEqual(s.map((m) => [m.year, m.month, m.stays.map((x) => x.name)]), [[1890, 1, ['Cannes']], [1890, 2, ['Cannes', 'Venise']]])
  assert.deepEqual(D.months('1890-02-01', '1890-12-31', (x) => x.name === 'Cannes').map((m) => m.stays.map((x) => x.name)), [['Venise']])
})
test('the times he was at a place: runs of days, a visit from another town counted, one day apart from the next by more than a week begins a new run', () => {
  const key = (name) => D.towns.find((t) => t.name === name).key
  assert.deepEqual(D.visits(key('Cannes')), [{ a: '1890-01-13', b: '1890-01-17', days: 4 }, { a: '1890-02-20', b: '1890-02-20', days: 1 }]); assert.deepEqual(D.visits(key('Nice')), [{ a: '1890-01-15', b: '1890-01-15', days: 1 }])
  for (const t of D.towns) assert.equal(D.visits(t.key).reduce((n, v) => n + v.days, 0), t.days)
})
test('a record that gives only a month or some years belongs to no day, and is told on every day of its span', () => {
  assert.deepEqual(D.loose('1890-01-20').map((r) => [r.day, r.end, r.place, r.q]), [['1890-01-01', '1890-01-31', 'Nice', 'some day']]); assert.deepEqual(D.loose('1890-02-01'), [])
  assert.ok(!D.has('1890-01-01')); assert.equal(D.count, 7); assert.equal(D.towns.find((t) => t.name === 'Nice').days, 1); assert.equal(D.all().length, 11); assert.deepEqual(D.spans.map((r) => r.row), [12])
})
test('what a record tells, in the language of the page: a table in three languages gives it in each, one in English only gives it to the English page', () => {
  const G = { ...F, sources: { ...F.sources, m: { url: 'um', short: n('Chronology'), other: 3, mute: 1 } }, loose: [], rows: [{ row: 2, d: '1807-11-29', p: 0, t: 1, q: '', s: 'm', say: 'x', did: n('leaves', 'parte', 'part') }, { row: 3, d: '1807-11-30', p: 0, t: 1, q: 'y', s: '30', say: 'x', did: 'leaves again', o: 2 }] }
  const [a, b, c] = ['en', 'pt', 'fr'].map((l) => diaryOf(G, l))
  assert.deepEqual([a, b, c].map((x) => x.on('1807-11-29')[0].did), ['leaves', 'parte', 'part']); assert.deepEqual([a, b, c].map((x) => x.on('1807-11-30')[0].did), ['leaves again', '', ''])
  assert.equal(a.on('1807-11-29')[0].other, 3); assert.equal(a.on('1807-11-30')[0].other, 2)          // the source says whose words, a record of its own may say otherwise
})
