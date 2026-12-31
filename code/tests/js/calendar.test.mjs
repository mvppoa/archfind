// The calendar of the trail: the old one for Alfred and William, today's for Dom Pedro II. node --test tests/js/calendar.test.mjs
import test from 'node:test'
import assert from 'node:assert/strict'
import { setLanguage } from '../../site/public/lang.mjs'
import { setCalendar, dayNo, isoOf, addDays, weekday, words, dayMonth, easter, parseDay, dayExamples } from '../../site/public/daylogic.mjs'

test('the old calendar is the one in use until another is set', () => {
  assert.equal(weekday('0878-05-06'), 'Tuesday'); assert.equal(weekday('1066-10-14'), 'Saturday'); assert.equal(easter(878), '0878-03-23')
})
test('in the calendar of today his own diary gives the days of the week', () => {
  setCalendar('gregorian')
  assert.equal(weekday('1881-03-26'), 'Saturday')          // "26 de Março de 1881 (sábado)"
  assert.equal(weekday('1881-03-27'), 'Sunday')            // "27 de março de 1881 (domingo)"
  assert.equal(weekday('1859-10-02'), 'Sunday')            // he missed mass that day
  assert.equal(weekday('1861-06-23'), 'Sunday')
  setCalendar('julian')
  assert.notEqual(weekday('1881-03-26'), 'Saturday')
})
test('days count on over the end of a month and of a leap year, and 1900 has no 29 February', () => {
  setCalendar('gregorian')
  assert.equal(addDays('1859-10-31', 1), '1859-11-01'); assert.equal(addDays('1860-02-28', 1), '1860-02-29'); assert.equal(addDays('1900-02-28', 1), '1900-03-01')
  for (const d of ['1825-12-02', '1859-10-01', '1891-12-05', '2000-02-29']) assert.equal(isoOf(dayNo(d)), d)
  assert.equal(parseDay('29 February 1900'), null)
  setCalendar('julian')
  assert.equal(addDays('1900-02-28', 1), '1900-02-29')
})
test('Easter by the rule of today', () => {
  setCalendar('gregorian')
  assert.equal(easter(1881), '1881-04-17'); assert.equal(easter(1861), '1861-03-31'); assert.equal(easter(2000), '2000-04-23')
  setCalendar('julian')
})
test('a day in words, in the three languages', () => {
  setCalendar('gregorian')
  assert.equal(words('1861-06-23'), '23 June 1861'); assert.equal(dayMonth('1861-06-23'), '23 June')
  setLanguage('pt', {})
  assert.equal(words('1861-06-23'), '23 de junho de 1861'); assert.equal(words('1859-10-01'), '1º de outubro de 1859'); assert.equal(dayMonth('1859-10-01'), '1º de outubro'); assert.equal(weekday('1881-03-26'), 'sábado')
  setLanguage('fr', {})
  assert.equal(words('1859-10-01'), '1er octobre 1859'); assert.equal(words('1861-06-23'), '23 juin 1861'); assert.equal(weekday('1861-06-23'), 'dimanche')
  setLanguage('en'); setCalendar('julian')
})
test('a day can be typed in the language on screen, and in English in any of them', () => {
  setCalendar('gregorian'); setLanguage('pt', {})
  assert.equal(parseDay('26 de março de 1881'), '1881-03-26'); assert.equal(parseDay('1º de outubro de 1859'), '1859-10-01'); assert.equal(parseDay('26 marco 1881'), '1881-03-26'); assert.equal(parseDay('26 March 1881'), '1881-03-26')
  assert.equal(dayExamples('1861-06-23'), '23 de junho de 1861, junho de 1861, 1861, 1861-06-23')
  setLanguage('fr', {})
  assert.equal(parseDay('1er octobre 1859'), '1859-10-01'); assert.equal(parseDay('aout 1861'), '1861-08-01')
  setLanguage('en'); setCalendar('julian')
  assert.equal(parseDay('6 May 878'), '0878-05-06')
})
