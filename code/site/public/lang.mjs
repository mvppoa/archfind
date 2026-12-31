// The language of a trail. English is the language the pages are written in: there, tr() gives a sentence back as it is, with its blanks filled.
// A trail that offers other languages (its line in trails.json) has a dictionary for each in lang/<code>.json, made ahead of time and kept in the
// project: nothing is sent to a translation service. Tests: tests/js/lang.test.mjs; tests/test_idiomas.py checks that no sentence is missing.
let code = 'en', words = {}
export const setLanguage = (c, dictionary = {}) => { code = c; words = c === 'en' ? {} : dictionary }
export const language = () => code
// The pages speak of "him". Of a woman's life the same sentences say "her": only the page's own English, for the words of a source come in through the blanks.
const HERS = { he: 'she', him: 'her', his: 'her', himself: 'herself' }
let woman = false
export const setWoman = (w) => { woman = !!w }
export const say = (s) => woman ? s.replace(/\b(he|him|his|himself)\b/gi, (w) => { const h = HERS[w.toLowerCase()]; return w[0] === 'H' ? h[0].toUpperCase() + h.slice(1) : h }) : s
export const tr = (s, v = {}) => (words[s] ?? say(s)).replace(/\{(\w+)\}/g, (m, k) => k in v ? v[k] : m)
// The language to open a trail in: the one the address asks for, then the one chosen before, then English; only a language the trail offers.
export const pickLanguage = (asked, offered, before) => [asked, before].find((l) => l && offered?.includes(l)) || 'en'
// The sentences that stand in the page itself: data-tr holds the English of a text, data-tr-title, data-tr-placeholder and data-tr-label that of an attribute.
export function translatePage(page) {
  page.documentElement.lang = code
  for (const e of page.querySelectorAll('[data-tr],[data-tr-title],[data-tr-placeholder],[data-tr-label]')) {
    const d = e.dataset
    if (d.tr) e.textContent = tr(d.tr)
    for (const [k, a] of [['trTitle', 'title'], ['trPlaceholder', 'placeholder'], ['trLabel', 'aria-label']]) if (d[k]) e.setAttribute(a, tr(d[k]))
  }
}
// The language chosen before, where the browser keeps it; with a code, keeps that one.
export const kept = (l) => { try { return l ? localStorage.setItem('language', l) : localStorage.getItem('language') } catch { return null } }
export const amount = (n) => n.toLocaleString(code, { minimumFractionDigits: 1, maximumFractionDigits: 1 })          // 138.5 in English, 138,5 in the other two
export const NAMES = { en: 'English', pt: 'Português', fr: 'Français', zh: '中文' }

export const MONTHS = {
  en: ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'],
  pt: ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro'],
  fr: ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre'],
  zh: ['1月', '2月', '3月', '4月', '5月', '6月', '7月', '8月', '9月', '10月', '11月', '12月']
}
export const WEEKDAYS = {
  en: ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'],
  pt: ['segunda-feira', 'terça-feira', 'quarta-feira', 'quinta-feira', 'sexta-feira', 'sábado', 'domingo'],
  fr: ['lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi', 'dimanche'],
  zh: ['星期一', '星期二', '星期三', '星期四', '星期五', '星期六', '星期日']
}
