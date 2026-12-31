// The hours of a day: where he is at each minute, between the hours that are written down. node --test tests/js/hours.test.mjs
import test from 'node:test'
import assert from 'node:assert/strict'
import { setCalendar, dayNo } from '../../site/public/daylogic.mjs'
import { hoursOf, clock, readHour } from '../../site/public/hours.mjs'

setCalendar('gregorian')
const km = 111.19493          // a degree of latitude on a globe of 6,371 km
const H = {
  runs: [{ id: 'road', mode: 'road', leg: 'l1', coords: [[-43, -22], [-43, -21.5], [-43, -21]] }, { id: 'ship', mode: 'sea', leg: 'l2', coords: [[-40, -20], [-40, -18]] }],
  marks: [
    { id: 'start', iso: '1861-06-23', u: 300, run: 'road', km: 0, c: [-43, -22], level: 'written' },
    { id: 'stop', iso: '1861-06-23', u: 360, leave: 380, run: 'road', km: km / 2, c: [-43, -21.5], level: 'written' },
    { id: 'noted', iso: '1861-06-23', u: 440, run: 'road', km: km * 0.75, c: [-43, -21.25], level: 'worked' },
    { id: 'end', iso: '1861-06-23', u: 500, run: 'road', km, c: [-43, -21], level: 'written' },
    { id: 'evening', iso: '1861-06-23', u: 1200, c: [-43.01, -21], level: 'written' },
    { id: 'sail', iso: '1861-07-01', u: 1200, run: 'ship', km: 0, c: [-40, -20], level: 'written' },
    { id: 'land', iso: '1861-07-02', u: 720, run: 'ship', km: 2 * km, c: [-40, -18], level: 'written' }]
}
const h = hoursOf(H)
const near = (a, b, d = 1e-3) => assert.ok(Math.abs(a - b) < d, `${a} is not ${b}`)

test('clock and typed hours', () => {
  assert.equal(clock(312), '05:12'); assert.equal(clock(0), '00:00'); assert.equal(clock(1439.6), '24:00')
  assert.equal(readHour('07:10'), 430); assert.equal(readHour('24:00'), 1440); assert.equal(readHour('25:00'), null); assert.equal(readHour('nine'), null)
})
test('a day with marks has hours, a day on the way at sea has them too, another day has none', () => {
  assert.ok(h.has('1861-06-23')); assert.ok(h.has('1861-07-01')); assert.ok(!h.has('1861-06-24'))
  assert.deepEqual(h.marks('1861-06-23').map((m) => m.id), ['start', 'stop', 'noted', 'end', 'evening'])
})
test('at a written hour he is at its place, and it is called written', () => {
  const p = h.at('1861-06-23', 360)
  assert.equal(p.kind, 'at'); assert.equal(p.mark.id, 'stop'); assert.equal(p.level, 'written'); near(p.c[1], -21.5)
  assert.equal(h.at('1861-06-23', 370).kind, 'at')          // a stop lasts until he leaves
  assert.equal(h.at('1861-06-23', 440).level, 'worked')     // a mark whose own hour is worked out is not called written
})
test('between two hours he is part of the way, and it is called worked out', () => {
  const p = h.at('1861-06-23', 410)
  assert.equal(p.kind, 'way'); assert.equal(p.level, 'worked'); assert.equal(p.a.id, 'stop'); assert.equal(p.b.id, 'noted'); assert.equal(p.run.mode, 'road'); near(p.c[1], -21.375, 0.002)
})
test('after the last mark of a way he stays where the last hour puts him, and before the first hour nothing is said', () => {
  const p = h.at('1861-06-23', 900)
  assert.equal(p.kind, 'after'); assert.equal(p.mark.id, 'end'); assert.equal(p.level, 'worked')
  assert.equal(h.at('1861-06-23', 100).kind, 'none')
})
test('a passage over midnight goes on into the next day', () => {
  const p = h.at('1861-07-02', 0)
  assert.equal(p.kind, 'way'); near(p.c[1], -20 + 2 * 240 / 960, 0.002)
  assert.equal(h.first('1861-07-02'), 0); assert.equal(h.first('1861-06-23'), 300)
})
test('the line of a day is cut at the hour: what is behind him and what is before him', () => {
  const [past, ahead] = h.lines('1861-06-23', 380)
  assert.equal(past.length, 1); near(past[0].coords.at(-1)[1], -21.5); near(ahead[0].coords[0][1], -21.5); assert.equal(past[0].mode, 'road')
  const [p2, a2] = h.lines('1861-07-01', 1439)          // only the part of the passage that belongs to the day
  assert.equal(a2.length, 1); near(a2[0].coords.at(-1)[1], -19.5, 0.003); assert.ok(p2.length)
})
test('a day at sea is told by the clock of the ship, a day on land by the clock of the trail', () => {
  const H = hoursOf({ runs: [{ id: 's', mode: 'sea', coords: [[0, 0], [10, 0]] }], marks: [
    { id: 'a', iso: '1871-06-01', u: 720, run: 's', km: 0, c: [0, 0], level: 'written', clock: 'ship' }, { id: 'b', iso: '1871-06-03', u: 720, run: 's', km: 1111, c: [10, 0], level: 'written', clock: 'ship' },
    { id: 'c', iso: '1881-03-26', u: 360, c: [1, 1], level: 'written', clock: '' }] })
  assert.equal(H.clockOf('1871-06-01'), 'ship'); assert.equal(H.clockOf('1871-06-02'), 'ship'); assert.equal(H.clockOf('1881-03-26'), ''); assert.equal(H.clockOf('1881-03-27'), '')
})
test('where the source gives days and no hours, a day at sea opens at its own mark, and the ring says how far off such a place may be', () => {
  const H = hoursOf({ own: false, runs: [{ id: 's', mode: 'sea', coords: [[0, 0], [10, 0]] }], marks: [
    { id: 'a', iso: '1807-12-01', u: 720, run: 's', km: 0, c: [0, 0], level: 'day' }, { id: 'n', iso: '1807-12-02', u: 720, run: 's', km: 555, c: [5, 0], level: 'worked', near: 241 }, { id: 'b', iso: '1807-12-03', u: 720, run: 's', km: 1111, c: [10, 0], level: 'day' }] })
  assert.equal(H.first('1807-12-02'), 720); assert.equal(H.first('1807-12-03'), 720)
  assert.equal(H.near(H.at('1807-12-02', 720)), 241); assert.equal(H.near(H.at('1807-12-02', 400)), 241); assert.equal(H.near(H.at('1807-12-01', 720)), null); assert.equal(h.near(h.at('1861-06-23', 410)), null)
})
test('a day wholly on the way belongs to one passage, which the map then shows from end to end; a day of leaving or landing does not', () => {
  const H = hoursOf({ runs: [{ id: 's', mode: 'sea', coords: [[0, 0], [10, 0]] }], marks: [{ id: 'a', iso: '1871-06-01', u: 720, run: 's', km: 0, c: [0, 0], level: 'written' }, { id: 'b', iso: '1871-06-04', u: 720, run: 's', km: 1111, c: [10, 0], level: 'written' }] })
  assert.equal(H.passage('1871-06-01'), null); assert.equal(H.passage('1871-06-02').id, 's'); assert.equal(H.passage('1871-06-03').id, 's'); assert.equal(H.passage('1871-06-04'), null); assert.equal(h.passage('1861-06-23'), null)
})
