// The language of a trail: English unless the trail offers others and the reader chose one. node --test tests/js/lang.test.mjs
import test from 'node:test'
import assert from 'node:assert/strict'
import { amount, tr, say, setWoman, setLanguage, language, pickLanguage, MONTHS, WEEKDAYS } from '../../site/public/lang.mjs'

test('in English a sentence is given back as it is, its blanks filled', () => {
  setLanguage('en')
  assert.equal(tr('No record'), 'No record')
  assert.equal(tr('{n} records at {place}', { n: 3, place: 'Bahia' }), '3 records at Bahia')
  assert.equal(tr('a {blank} nobody fills'), 'a {blank} nobody fills')
})
test('in another language the sentence comes from its dictionary, with the same blanks', () => {
  setLanguage('pt', { 'No record': 'Sem registro', '{n} records at {place}': '{n} registros em {place}' })
  assert.equal(language(), 'pt')
  assert.equal(tr('No record'), 'Sem registro')
  assert.equal(tr('{n} records at {place}', { n: 3, place: 'Bahia' }), '3 registros em Bahia')
  setLanguage('en')
  assert.equal(tr('No record'), 'No record')
})
test('a sentence with no translation is shown in English and not left out', () => {
  setLanguage('fr', {})
  assert.equal(tr('No record'), 'No record')
  setLanguage('en')
})
test('the language asked for is used only when the trail offers it', () => {
  const T = ['en', 'pt', 'fr']
  assert.equal(pickLanguage('pt', T, null), 'pt')
  assert.equal(pickLanguage(null, T, 'fr'), 'fr')
  assert.equal(pickLanguage('de', T, 'fr'), 'fr')
  assert.equal(pickLanguage(null, T, null), 'en')
  assert.equal(pickLanguage('pt', undefined, 'pt'), 'en')          // Alfred's trail has English only
})
test('twelve months and seven days in each language', () => {
  for (const l of ['en', 'pt', 'fr']) { assert.equal(new Set(MONTHS[l]).size, 12); assert.equal(new Set(WEEKDAYS[l]).size, 7) }
  assert.equal(MONTHS.pt[2], 'março'); assert.equal(MONTHS.fr[7], 'août'); assert.equal(WEEKDAYS.pt[5], 'sábado'); assert.equal(WEEKDAYS.fr[6], 'dimanche')
})
test('of a woman the page says her and she, and the words of a source stay as they are', () => {
  setLanguage('en'); setWoman(true)
  assert.equal(tr('Where he is recorded most'), 'Where she is recorded most')
  assert.equal(tr('The records on both sides of it put him at {place}.', { place: 'his camp' }), 'The records on both sides of it put her at his camp.')
  assert.equal(say('His own hours, by himself. The theme of this.'), 'Her own hours, by herself. The theme of this.')
  setLanguage('pt', { 'Where he is recorded most': 'Onde há mais registros' }); assert.equal(tr('Where he is recorded most'), 'Onde há mais registros')
  setLanguage('en'); setWoman(false); assert.equal(tr('Where he is recorded most'), 'Where he is recorded most')
})
test('a distance has one decimal always, written the way of the language', () => {
  setLanguage('en'); assert.equal(amount(374), '374.0'); assert.equal(amount(62.54), '62.5'); assert.equal(amount(1399.8), '1,399.8')
  setLanguage('pt', {}); assert.equal(amount(138.5), '138,5'); setLanguage('fr', {}); assert.equal(amount(138.5), '138,5'); setLanguage('en')
})
