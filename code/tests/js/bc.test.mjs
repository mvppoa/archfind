// Tests for the years before Christ in site/public/daylogic.mjs: a life told in years BC is kept 2,800 years later in its file, and shown, typed and exported as it was.
// Run: node --test tests/js/bc.test.mjs
import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { setYearShift, yearName, words, parseDay, realDay, setCalendar } from '../../site/public/daylogic.mjs'
import { setLanguage } from '../../site/public/lang.mjs'
const DEATH = '2606-06-01'
const zh = JSON.parse(readFileSync(new URL('../../site/public/lang/zh.json', import.meta.url), 'utf8'))
const shifted = (lang, f) => { setCalendar('julian'); setYearShift(2800); setLanguage(lang, lang === 'zh' ? zh : {}); try { f() } finally { setYearShift(0); setLanguage('en') } }

test('years BC are shown and typed in English', () => shifted('en', () => {
  assert.equal(words(DEATH), '1 June 195 BC'); assert.equal(yearName(2606), '195 BC'); assert.equal(yearName(2800), '1 BC'); assert.equal(yearName(2801), 'AD 1')
  assert.equal(parseDay('1 June 195 BC'), DEATH); assert.equal(parseDay('195 BC'), '2606-01-01'); assert.equal(parseDay('前195年6月1日'), DEATH); assert.equal(parseDay(DEATH), DEATH)
}))
test('years BC are shown and typed in Chinese', () => shifted('zh', () => {
  assert.equal(words(DEATH), '前195年6月1日'); assert.equal(parseDay('前195年6月1日'), DEATH); assert.equal(parseDay('公元前195年'), '2606-01-01'); assert.equal(parseDay('195 BC'), '2606-01-01')
}))
test('what is no day BC is refused', () => shifted('en', () => {
  for (const t of ['202', '0 BC', '1 June 0 BC', '前0年', '前0年6月1日', '31 June 195 BC', '前195年13月1日', '前195年0月1日', '9999 BC']) assert.equal(parseDay(t), null, t)
}))
test('a file that leaves the page holds the real year', () => shifted('en', () => {
  assert.equal(realDay(DEATH), '-0194-06-01'); assert.equal(realDay('2800-01-01'), '0000-01-01'); assert.equal(realDay('2801-01-01'), '0001-01-01')
}))
test('with the shift back at 0 Alfred is as before', () => {
  setYearShift(2800); setYearShift(0)
  assert.equal(words('0878-05-06'), '6 May 878'); assert.equal(parseDay('6 May 878'), '0878-05-06'); assert.equal(parseDay('878'), '0878-01-01'); assert.equal(realDay('0878-05-06'), '0878-05-06'); assert.equal(yearName('0878'), '878')
})
