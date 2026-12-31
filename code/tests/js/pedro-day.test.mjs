// What the day view and the trail page need for a trail with hours and languages: the address, the days of the church, the page's own sentences.
import test from 'node:test'
import assert from 'node:assert/strict'
import { dayHash, readDayHash, askedLanguage, sunday, churchDay, setCalendar } from '../../site/public/daylogic.mjs'
import { setLanguage, tr, translatePage } from '../../site/public/lang.mjs'

const DAYS = ['1825-12-02', '1891-12-05'], known = (id) => ['pedro-ii', 'lages'].includes(id)
const inGregorian = (f) => { setCalendar('gregorian'); try { f() } finally { setCalendar('julian'); setLanguage('en') } }

test('an address keeps the language and the hour, and one without them is written as before', () => {
  assert.equal(dayHash({ trail: 'pedro-ii', lang: 'pt', day: '1861-06-23', h: '08:20', who: ['pedro-ii', 'lages'], zoom: 'hours', view: 'map' }), '#trail=pedro-ii&lang=pt&day=1861-06-23&h=08:20&who=pedro-ii,lages&zoom=hours&view=map')
  assert.equal(dayHash({ trail: 'alfred', day: '0878-05-06', who: ['alfred'], zoom: 'months', view: 'map' }), '#trail=alfred&day=0878-05-06&who=alfred&zoom=months&view=map')
})
test('the hour of an address is read back, and one that is no hour is left out', () => inGregorian(() => {
  assert.deepEqual(readDayHash('#trail=pedro-ii&lang=pt&day=1861-06-23&h=08:20&who=pedro-ii,lages&zoom=hours', DAYS, known), { day: '1861-06-23', who: ['pedro-ii', 'lages'], zoom: 'hours', h: '08:20' })
  assert.equal('h' in readDayHash('#h=8h20', DAYS, known), false)
}))
test('the language an address asks for', () => {
  assert.equal(askedLanguage('#trail=pedro-ii&lang=fr'), 'fr'); assert.equal(askedLanguage('#trail=pedro-ii'), null); assert.equal(askedLanguage(''), null)
})
test('a Sunday is a Sunday in every language', () => inGregorian(() => {
  for (const l of ['en', 'pt', 'fr']) { setLanguage(l, {}); assert.equal(sunday('1861-06-23'), true); assert.equal(sunday('1861-06-24'), false) }
}))
test('the days after Easter are named in the language of the page', () => inGregorian(() => {
  assert.equal(churchDay('1861-03-31'), 'Easter Day'); assert.equal(churchDay('1861-04-02'), 'Easter week'); assert.equal(churchDay('1861-04-10'), 'second week after Easter')
  setLanguage('pt', { 'Easter Day': 'Domingo de Páscoa', '{n} week after Easter': '{n} semana depois da Páscoa' })
  assert.equal(churchDay('1861-03-31'), 'Domingo de Páscoa'); assert.equal(churchDay('1861-04-10'), '2ª semana depois da Páscoa')
  setLanguage('fr', { '{n} week after Easter': '{n} semaine après Pâques' })
  assert.equal(churchDay('1861-04-10'), '2e semaine après Pâques')
}))
test('the sentences written in the page itself change with the language, and change back', () => {
  const make = (d) => ({ dataset: d, attrs: {}, textContent: d.tr ?? '', setAttribute(k, v) { this.attrs[k] = v } })
  const els = [make({ tr: 'Map' }), make({ trTitle: 'One day back', trLabel: 'Back' }), make({ trPlaceholder: 'Add a person' })]
  const page = { querySelectorAll: () => els, documentElement: {} }
  setLanguage('pt', { Map: 'Mapa', 'One day back': 'Um dia atrás', Back: 'Voltar', 'Add a person': 'Acrescente uma pessoa' }); translatePage(page)
  assert.equal(page.documentElement.lang, 'pt'); assert.equal(els[0].textContent, 'Mapa'); assert.deepEqual(els[1].attrs, { title: 'Um dia atrás', 'aria-label': 'Voltar' }); assert.equal(els[1].textContent, ''); assert.equal(els[2].attrs.placeholder, 'Acrescente uma pessoa')
  setLanguage('en'); translatePage(page)
  assert.equal(page.documentElement.lang, 'en'); assert.equal(els[0].textContent, 'Map'); assert.equal(tr('Map'), 'Map')
})
