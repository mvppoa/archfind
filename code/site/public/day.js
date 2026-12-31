// The day view: pick people, pick a day, and see where each was, how sure that is, and why.
// Everything shown is read from one person's trail file: the one named by trail=<id> in the address, Alfred's when none is named.
// One page shows one trail: when the address comes to name another, the page is loaded again.
// The files are built by tools/montar_alfred.py, tools/montar_william.py and tools/montar_pedro.py; the reckoning is in daylogic.mjs.
// A trail whose source writes down hours (T.hours) also has the hours of a day (hours.mjs), and one that offers languages (its line in trails.json) opens in the one
// chosen: tr() turns the page's own sentences (lang.mjs), the rest comes from that language's file.
import * as maplibregl from 'maplibre-gl'
import { search, present, days, records, dayNo, isoOf, addDays, weekday, sunday, words, dayMonth, share, dayInfo, toCsv, easter, churchDay, parseDay, guessKind, errorFor, spanDays, dayTag, monthName, monthYear, sameDay, setCalendar, setYearShift, yearName, realDay,
  askedTrail, askedLanguage, pickTrail, otherTrail, trailNote, dayRange, clampDay, opening, readDayHash, dayHash, dayExamples, placeLabels as sidesOf, nearest } from './daylogic.mjs'
import { setLanguage, setWoman, say, pickLanguage, translatePage, tr, kept, amount, NAMES } from './lang.mjs'
import { hoursOf, clock, readHour } from './hours.mjs'
import { diaryOf } from './diary.mjs'
import { findsOf, knownTo, checked, UNCHECKED } from './finds.mjs'
import { greatHere, borrowed, joined, pick, countries } from './people.mjs'

const $ = (s, el = document) => el.querySelector(s)
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]))
const cap = (s) => s ? s[0].toUpperCase() + s.slice(1) : ''
const fc = (f) => ({ type: 'FeatureCollection', features: f })
const load = async (f) => (await fetch(f)).json()
const TRAILS = await load('trails.json'), ASKED = askedTrail(location.hash)
const LINE = pickTrail(TRAILS, ASKED), LANGS = LINE.languages || null
const LANG = pickLanguage(askedLanguage(location.hash), LANGS && Object.keys(LANGS), kept())
if (LANG !== 'en') setLanguage(LANG, await load(`lang/${LANG}.json`))
let T = await load(LANGS?.[LANG] || LINE.file)
if (!T.days) T = await load(pickTrail(TRAILS, null).file)          // a trail with no day model cannot be shown here
setCalendar(T.calendar); setYearShift(T.year_shift); setWoman(T.lead?.woman)
const CHURCH = T.church !== false, HAN = !!T.roman?.own          // CHURCH: the days of the church are shown; HAN: a trail with roads of its own, in kilometres
const HR = T.hours ? hoursOf(T.hours) : null, KM = T.units === 'km', OWN = !T.roman?.own && T.hours?.own !== false          // OWN: the hours are the person's own words
const DI = T.diary ? diaryOf(await load(T.diary), LANG) : null          // every record of a whole life, day by day, for a trail that has such a table
if (DI?.taken) { const e = document.querySelector('.key [data-tr="known to a range"]'); e.removeAttribute('data-tr'); e.textContent = tr('place assumed, or known to a range') }
// the great people of the site and what links them (tools/montar_gente.py): this one's possible finds, and the others who can be followed here with the records of their own trails
const GREAT = await load('people.json'), ME = GREAT.people.find((p) => p.id === T.id), KIN = ME ? await load(`links/${ME.id}.json`) : []
const FINDS = T.finds || ME?.finds_file, FI = FINDS ? findsOf(await load(FINDS), LANG) : null          // the places where finds may lie, for a trail that has them
const LEAD = T.lead?.id || 'alfred', LEADNAME = T.lead?.name || 'Alfred'   // the person whose trail this is
const NOT_ASKED = trailNote(TRAILS, ASKED, T.id, LEADNAME)          // said on every view when the trail shown is not the one the address asked for
const D = T.days, SRC = T.sources
const stop = Object.fromEntries(T.stops.map((s) => [s.id, s]))
const HERE = greatHere(GREAT.people, KIN, T.id, new Set(T.people.map((p) => p.id))), greatOf = (id) => GREAT.people.find((p) => p.id === id)
for (const id of HERE.beside) { const g = greatOf(id); T.people.push({ id, name: g.name, also: g.also, role: g.role, kind: '', seen: [] }); HERE.own[id] = id }          // one who lived in the same years and is not in this index
const person = Object.fromEntries(T.people.map((p) => [p.id, p]))
// one of the great people is followed with every record of a trail of their own, read when first asked for
async function fetchOwn(ids) {
  await Promise.all(ids.filter((id) => HERE.own[id] && !person[id].trail).map(async (id) => {
    const g = greatOf(HERE.own[id]), line = TRAILS.find((t) => t.id === g.id), B = borrowed(await load(line.languages?.[LANG] || line.file))
    Object.assign(SRC, B.sources); Object.assign(person[id], { trail: g.id, seen: joined(B.seen, person[id].seen) })
  }))
}
const seenAt = Object.fromEntries(person[LEAD].seen.map((x) => [x.stop, x]))
const pos = (id) => stop[id].abroad ? null : seenAt[id]?.c || null
const legOf = Object.fromEntries(T.legs.map((l) => [l.a + '>' + l.b, l]))
const [FIRST, LAST] = dayRange(D), ACC = '#1f6b5c', PALETTE = ['#6d28d9', '#b91c1c', '#1d4ed8', '#b45309']
const clamp = (iso) => clampDay(iso, [FIRST, LAST])
const miles = (a, b) => { const k = Math.PI / 180, x = (b[0] - a[0]) * k * Math.cos((a[1] + b[1]) * k / 2), y = (b[1] - a[1]) * k; return 3958.8 * Math.hypot(x, y) }
const far = (mi) => KM ? tr('{n} km', { n: amount(mi * 1.609344) }) : `${Math.round(mi)} miles`
const long = (w) => KM ? tr('{n} km', { n: amount(w.km) }) : `${w.miles} miles`
const cite = (k, where, plain) => { const s = SRC[k]; return s ? `${s.url ? `<a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.short)}</a>` : esc(s.short)}${where ? ', ' + esc(where) : ''}` : esc(plain || '') }
const shortWhen = (w) => w.replace(/^some day (in|from) /, '')
const inEnglish = (t) => t ? `<span class="tr">“${esc(t)}” <small>${esc(T.quote_note)}</small></span>` : ''          // a translation under the words of the source, and who made it

const START = opening(D, LEAD, (id) => !!person[id])
const st = { day: START.day, h: null, who: [...START.who], zoom: D.start?.zoom || 'months', view: 'map', colors: {}, win: null, hold: false, ctx: '', timer: null, sort: ['lo', 1], filter: '', only: false, find: null }
const readHash = () => { const g = readDayHash(location.hash, [FIRST, LAST], (id) => !!person[id]); if (g.zoom === 'hours' && !HR) delete g.zoom
  if (g.view === 'finds' && !FI) delete g.view
  if (g.view === 'finds') { const p = FI.get(g.find); g.find = p?.id || null; if (p && !g.day) g.day = p.d }
  Object.assign(st, g, { h: HR && g.h ? snap(g.day || st.day, readHour(g.h), 1) : null }) }
const writeHash = () => history.replaceState(null, '', dayHash({ trail: T.id, lang: LANGS ? LANG : undefined, day: st.day, h: HR?.has(st.day) && st.h != null ? clock(st.h) : undefined, who: st.who, zoom: st.zoom, view: st.view, find: st.find }))
// an hour chosen within so many minutes of one he wrote is taken to be that one
const snap = (iso, u, within) => { if (u == null) return null; const m = HR.marks(iso).reduce((a, b) => !a || Math.abs(b.u - u) < Math.abs(a.u - u) ? b : a, null); return m && Math.abs(m.u - u) <= within ? m.u : u }
const asked = () => NOT_ASKED ? `<p class="asked">${esc(NOT_ASKED)}</p>` : ''
const color = (id) => id === LEAD ? ACC : (st.colors[id] ??= (['dane', 'army'].includes(person[id].kind) ? ['#b91c1c', '#7c2d12', ...PALETTE] : PALETTE).find((c) => !st.who.some((w) => st.colors[w] === c)) || PALETTE[0])

// ---- what the texts and the day model say of Alfred on a day ---------------------------------------------------------------
function stateWords(s) {
  const A = stop[s.a], B = s.b && stop[s.b]
  if (s.kind === 'at') return { label: `At ${A.label}${s.then ? `, then ${stop[s.then].label} the same day` : ''}`, ids: s.then ? [s.a, s.then] : [s.a], stopId: s.a }
  if (s.kind === 'between') return { label: `On the way, ${A.label} to ${B.label}`, ids: [s.a, s.b], leg: legOf[s.a + '>' + s.b] }
  if (s.kind === 'base') return { label: `Based at ${A.label}`, ids: [s.a], stopId: s.a, base: true }
  return s.kind === 'before' ? { label: `Not yet at ${A.label}`, ids: [] } : { label: `Gone from ${A.label}, not known where`, ids: [] }
}
function reading(iso) {
  const R = drawnReading(iso), known = DI?.known(iso)
  R.diary = DI ? DI.on(iso) : []; R.loose = DI ? DI.loose(iso) : []
  if (R.kind === 'none' && known) R.kind = known
  return R
}
function drawnReading(iso) {
  const info = dayInfo(D, iso), seg = info.seg, held = (seg?.has || []).map((id) => stop[id]).sort((a, b) => a.days - b.days)
  if (info.chain && info.states.length) {
    const inChain = new Set(info.chain.records.map((r) => r.id))
    const states = sameDay(info.states, info.chain.records).map((s) => ({ ...s, ...stateWords(s) })).sort((a, b) => b.n - a.n)
    return { kind: states.length === 1 && states[0].kind === 'at' ? 'recorded' : 'between', chain: info.chain, states, seg,
      also: held.filter((s) => !inChain.has(s.id) && s.days <= 366), wide: held.filter((s) => s.days > 366) }
  }
  const exact = held.filter((s) => s.days === 1), near = held.filter((s) => s.days > 1 && s.days <= 366)
  return { kind: exact.length ? 'recorded' : near.length ? 'range' : 'none', exact, near, wide: held.filter((s) => s.days > 366), seg, guess: exact.length || (near.length && near.every((s) => s.how === 'lodged')) ? null : seg?.guess }
}
// The places Alfred may be on the day, for telling who is at the same place.
const alfredPlaces = (R) => (R.chain ? R.states.flatMap((s) => s.kind === 'between' ? [] : s.ids) : [...R.exact, ...R.near].map((s) => s.id)).map(pos).concat(R.diary.map((r) => r.how === 'sea' ? null : r.c)).filter(Boolean)
function guessWords(g, iso) {
  const s = g.id && stop[g.id], name = s ? s.label : g.name
  const off = s ? (iso < s.lo ? dayNo(s.lo) - dayNo(iso) : iso > s.hi ? dayNo(iso) - dayNo(s.hi) : 0) : 0
  const kind = guessKind(g.rule, off), err = errorFor(D.error.by, kind, iso)
  const because = g.rule === 'that year' ? `${say('a record dated to this year puts him there')} (${esc(s.title)}), though not on a known day`
    : g.rule === 'court' ? `a charter of this year was issued in his name (${esc(g.source)}), and the court is assumed at the nearest royal estate`
      : `it is the record nearest in time: ${esc(s.title)}, ${days(off)} ${iso < s.lo ? 'later' : 'earlier'}`
  return { name, kind, err, c: g.c, text: `<b>Best guess: about ${esc(name)}.</b> Because ${because}. ${err ? `Tested against ${err.n} hidden records, a guess of this kind fell a median of ${far(err.median)} from the place the record gives, and ${far(err.worst)} at worst.` : D.error.text} A guess, not a record.` }
}

// ---- the pieces of the day card ------------------------------------------------------------------------------------------------
const said = ([q, k, pg, t]) => `<q dir="auto">${esc(q)}</q>${T.quote_note ? inEnglish(t) : ''}<cite>${cite(k, pg)}</cite>`
// who the texts put there: in the words of the record where it has them, or else from the index of people; the same for every life
const met = (s) => s.why.some((w) => w.k === 'with' && !w.silent) ? [] : present(s, T.people, LEAD)
const there = (s) => { const P = met(s); return P.length ? `<dt>${tr('Who was there')}</dt><dd>${P.map((p) => `<button type="button" class="act" data-add="${esc(p.id)}">${esc(p.name)}</button>${p.what ? ', ' + esc(p.what) : ''}`).join('; ')}.</dd>` : '' }
const withHim = (s) => { const w = s.why.find((x) => x.k === 'with' && !x.silent), P = met(s); return w || P.length ? `<p class="soft"><b>${tr('Who was there')}:</b> ${esc(w ? w.text : P.map((p) => p.name).join('; ') + '.')}</p>` : '' }          // for the story
const six = (s) => `<dl class="six">${s.why.filter((w) => !w.silent).map((w) => `<dt>${esc(w.label)}</dt><dd>${esc(w.text)}${w.quotes.map(said).join('')}</dd>`).join('')}${there(s)}${s.quotes.length ? `<dt>${OWN && !T.words ? tr('His words') : tr('The words')}</dt><dd>${s.quotes.map(said).join('')}</dd>` : ''}${s.refs?.length ? `<dt>${tr('What other works say, in short')}</dt><dd>${s.refs.map(([k, t]) => `${esc(t)}<cite>${cite(k)}</cite>`).join('')}</dd>` : ''}<dt>${tr('What this does not show')}</dt><dd class="soft">${esc(s.limits)}</dd>
  ${s.why.some((w) => w.silent) ? `<dt>The texts do not say</dt><dd class="soft">${s.why.filter((w) => w.silent).map((w) => esc(w.label.toLowerCase())).join('; ')}.</dd>` : ''}</dl>`
const stopBlock = (s, open, note = '') => `<details data-block="${s.id}" ${open ? 'open' : ''}><summary>${s.n ? `<span class="n">${s.n}</span>` : ''}${esc(s.title)}<small>${esc(shortWhen(s.when))}</small></summary>
  ${note}<p>${esc(s.what)}</p><p class="soft">${s.days === 1 ? tr('On {day}.', { day: esc(s.when) }) : tr('Earliest {a}, latest {b}.', { a: esc(words(s.lo)), b: esc(words(s.hi)) })} ${esc(s.how_text)}${s.days_why && s.days_why !== s.how_text ? ' ' + esc(s.days_why) : ''}${s.stay ? ` He stayed ${s.stay} nights.` : ''}
  ${tr('Grade {g}: {what}.', { g: s.grade, what: esc(T.grades[s.grade][0].toLowerCase()) })}${s.site === 'disputed' ? ' ' + tr('The site is disputed; the map uses the first one proposed.') : s.place_uncertain ? ' ' + tr('The site is not certain.') : ''}</p>${six(s)}</details>`
function legBlock(l, open, reach) {
  const r = l.routes[0], tv = r.travel
  if (!tv) return ''
  return `<details data-leg="${l.id}" ${open ? 'open' : ''}><summary>${tr('The way: {a} to {b}', { a: esc(r.places[0]), b: esc(r.places[1]) })}<small>${long(tv)}, ${esc(tv.days_text)}</small></summary>
    ${tv.fits === false && HAN ? `<p class="why">${tr('This move does not fit the time the texts leave.')}</p>` : ''}<p>${l.assumed ? `<b>${tr('Assumed link.')}</b> ` : `<b>${tr('Recorded journey.')}</b> `}${esc(l.cls_text)}</p>${l.time?.says ? `<p><q>${esc(l.time.says)}</q><cite>${cite(l.time.src, l.time.where)}</cite></p>` : ''}
    <p>${esc(tv.text)}</p>${reach ? `<p class="why">${reach}</p>` : ''}
    ${tv.directions ? `<ol class="dir">${tv.directions.map((d, i) => `<li data-hl="${l.id}:${i}"><span class="g ${d.ground}"></span>${esc(d.text)}</li>`).join('')}</ol>
    <p class="soft"><b>${tr('Why this way.')}</b> ${esc(tv.why_way)}${HAN ? '' : ' The places passed are today\'s names from the gazetteer, so the way can be followed; the texts do not name them.'}${l.routes.length > 1 ? ` This is one of ${l.routes.length} lines, one for each proposed site; the others are on the whole-trail screen.` : ''}</p>` : ''}</details>`
}
const jump = (s) => `<span class="jump" role="link" tabindex="0" data-day="${s.lo}">${s.n ? `${s.n}. ` : ''}${esc(s.title)}, ${esc(shortWhen(s.when))}</span>`
function reachOf(l, iso) {
  const r = l?.reach
  if (!r || iso < r.leave || iso > r.arrive) return null
  const da = dayNo(iso) - dayNo(r.leave), db = dayNo(r.arrive) - dayNo(iso), cells = r.cells.filter((c) => c[2] <= da && c[3] <= db)
  return cells.length ? { cells, m: r.cell, text: `The shaded ground is everywhere he could have been on this day and still have left ${esc(r.places[0])} no earlier than ${words(r.leave)} and reached ${esc(r.places[1])} by ${words(r.arrive)}, at the pace of ${esc(r.party.toLowerCase())}: about ${(cells.length * r.cell * r.cell).toLocaleString('en')} square miles.` } : null
}

// ---- the records of the day from the table of a whole life ---------------------------------------------------------------------
const spotNo = () => Object.fromEntries(DI.places(st.day).map((p, i) => [p.key, i + 1]))
const bare = (t) => t.replace(/^\(([^()]*)\)$/, '$1').replace(/^\[([^\[\]]*)\]$/, '$1')          // the table puts in brackets a place his words do not name
const WHOSE = { 1: () => tr('Told by another person of the time, not by him.'), 2: () => tr('An official text. Where another person stood in for him, it says so.'), 3: () => tr('From a later work, not from a record of the day.') }
function diaryRow(r, no) {
  const name = LANG === 'en' ? bare(r.say) : r.place, same = LANG !== 'en' || r.say.includes(r.place) || !r.c
  const soft = [same ? '' : tr('On the map: {place}.', { place: esc(r.place) }), r.from ? tr('This entry names no place. He is taken to be still where he was: the last entry that names it is of {day}.', { day: words(r.from) }) : r.assumed ? tr('The words quoted do not name the place; it is taken from other records.') : '', r.how === 'near' ? tr('The spot is approximate.') : '', r.other ? WHOSE[r.other]() : '', esc(r.note)].filter(Boolean).join(' ')
  return `<li${no[r.key] ? ` data-spot="${no[r.key]}"` : ''}>${no[r.key] ? `<span class="n">${no[r.key]}</span>` : ''}${r.hour ? `<b class="h">${r.until ? tr('{a} to {b}', { a: r.hour, b: r.until }) : r.hour}</b> ` : ''}<b>${esc(name)}</b>, ${esc(r.did || r.kind)}${r.other === 3 && !DI.on(r.day).some((x) => x.other < 3) ? ` <span class="later">${tr('not yet confirmed')}</span>` : ''}
    ${r.q ? `<q lang="${r.lang}">${esc(r.q)}</q>` : ''}<cite><a href="${esc(r.url)}" target="_blank" rel="noopener">${esc(r.source)}</a>${r.page ? `, PDF, p. ${r.page}` : ''}</cite>${soft ? `<small>${soft}</small>` : ''}${r.doubt ? `<p class="why">${esc(r.doubt)}</p>` : ''}</li>`
}
function diaryBlock(R) {
  const no = spotNo(), stay = DI.stayOf(st.day), n = stay && dayNo(stay.b) - dayNo(stay.a) + 1, list = `<ol class="diary">${R.diary.map((r) => diaryRow(r, no)).join('')}</ol>`
  const late = R.diary.some((r) => r.late) ? `<p class="soft">${tr('He wrote this volume in French. It is read here in a later Portuguese translation, so only a few words of it are shown.')}</p>` : ''
  if (HR?.has(st.day)) return `<details><summary>${tr('The table of this day')}<small>${records(R.diary.length)}</small></summary>${list}${late}</details>`
  return `${n > 1 ? `<p>${((v) => stay.silent ? tr('Part of a stay at {place}, {a} to {b}: there is a record for {n} of its {m} days.', v) : tr('Part of a stay at {place}, {a} to {b}, with a record for each of its {n} days.', v))({ place: `<b>${esc(stay.name)}</b>`, a: words(stay.a), b: words(stay.b), n: stay.days, m: n })}</p>` : ''}${list}${late}
    ${DI.path(st.day).length > 1 ? `<p class="soft">${OWN ? tr('The dotted line joins the places in the order he gives them. The way itself is not traced for this day.') : tr('The dotted line joins the places in the order of the records. The way itself is not traced for this day.')}</p>` : ''}
    <p class="soft">${tr('The words are in the language of the source and are not translated on these days.')}</p>`
}
// records of a month or of some years, told on every day of their span
const looseBlock = (R) => R.loose.map((r) => `<div class="loose"><p>${tr('On some day from {a} to {b}; the source does not say which:', { a: words(r.day), b: words(r.end) })}</p><ol class="diary">${diaryRow(r, {})}</ol></div>`).join('')
// the day with a record next to the one shown, from the records drawn in full or from the table: { day, text }
function beside(R, dir) {
  const s = R.seg?.[dir < 0 ? 'prev' : 'next'] && stop[R.seg[dir < 0 ? 'prev' : 'next']], d = DI[dir < 0 ? 'before' : 'after'](st.day), at = s && (dir < 0 ? s.hi : s.lo)
  if (d && (!at || (dir < 0 ? d > at : d < at))) { const b = DI.base(d) || DI.on(d)[0]; return { day: d, c: b.c, name: b.place, text: `<span class="jump" role="link" tabindex="0" data-day="${d}">${esc(b.place)}, ${words(d)}</span>` } }
  return s && { day: at, c: pos(s.id), name: s.label, text: jump(s) }
}

// a day for which nothing but a later work speaks is not called recorded
const onlyLater = (R) => !!DI && R.kind === 'recorded' && R.diary.every((r) => r.other === 3) && R.exact.every((s) => !OWN && s.grade === 'C')
// a day with a record that does not tell where he was
const placeless = (R) => R.kind === 'none' && !!R.diary?.length
function alfredCard(R) {
  const lodged = R.kind === 'range' && R.near.length && R.near.every((s) => s.how === 'lodged')          // a table gives the whole stay: every day of it is on record
  const soft = R.kind === 'recorded' && !R.diary?.length && !R.chain && dayTag(R.exact)          // the day was estimated, or comes from later books
  const tag = lodged ? ['r', 'Lodged here'] : { later: ['b', tr('not yet confirmed')], soft: ['b', soft], recorded: ['r', tr('Recorded')], between: ['b', 'Between records'], range: ['b', tr('Day not known')], none: ['x', tr('No record')], unsure: ['b', tr('Not certain')], assumed: ['b', tr('Place assumed')], placeless: ['b', tr('No place given')] }[onlyLater(R) ? 'later' : soft ? 'soft' : placeless(R) ? 'placeless' : R.kind]
  let h = `<h2><i style="background:${ACC}"></i>${esc(LEADNAME)} <span class="st ${tag[0]}">${tag[1]}</span></h2>`
  if (HR?.has(st.day)) h += hoursBlock()
  if (R.chain) {
    h += R.states.map((s) => `<button class="bar" ${s.stopId ? `data-open="${s.stopId}"` : s.leg ? `data-openleg="${s.leg.id}"` : ''}><span>${esc(s.label)}</span><u style="width:${Math.max(5, 100 * s.n / s.total)}%"></u><span>${share(s.n, s.total)}</span></button>`).join('')
    h += `<p class="why">${R.kind === 'recorded' ? 'Every calendar that fits the texts puts him here on this day. ' : `${R.chain.total} calendars fit the texts. The bars give the share of them that puts him in each place on this day. `}${esc(R.chain.note)}</p>`
    const done = new Set()
    R.states.forEach((s, i) => {
      if (s.leg && !done.has(s.leg.id)) { done.add(s.leg.id); h += legBlock(s.leg, i === 0, reachOf(s.leg, st.day)?.text) }
      if (s.stopId && !done.has(s.stopId)) { done.add(s.stopId); const rec = R.chain.records.find((r) => r.id === s.stopId)
        h += stopBlock(stop[s.stopId], i === 0, s.base && rec.base_says ? `<p class="why">Between this record and the next he is taken to be here, because the text says <q>${esc(rec.base_says)}</q> (${cite(rec.src, rec.where)}).</p>` : '') }
    })
    R.chain.records.forEach((r, i) => { const l = i && legOf[R.chain.records[i - 1].id + '>' + r.id]
      if (l && l.close && !done.has(l.id) && addDays(R.chain.records[i - 1].lo, stop[R.chain.records[i - 1].id].stay) <= st.day && st.day <= r.hi) { done.add(l.id); h += legBlock(l, false) } })
    h += `<details><summary>How these shares are reckoned</summary><p>${esc(D.share_note)}</p>${R.chain.records.filter((r) => r.says).map((r) => `<p><b>${esc(stop[r.id].label)}:</b> <q>${esc(r.says)}</q><cite>${cite(r.src, r.where)}${r.about ? '. ' + esc(r.about) : ''}</cite></p>`).join('')}</details>`
    if (R.also.length) h += `<p class="soft">Also dated to this year, day not known: ${R.also.map((s) => jump(s)).join('; ')}.</p>`
  } else {
    if (R.kind === 'recorded') h += R.exact.map((s, i) => stopBlock(s, i === 0)).join('')
    if (R.diary.length) h += diaryBlock(R)
    if (HR) h += T.legs.filter((l) => l.close && stop[l.b].lo === st.day).map((l) => legBlock(l, false)).join('')
    if (R.kind === 'range') h += `<p>${lodged ? 'This day lies inside a stay that the table gives from its first day to its last.' : R.near.length > 1 ? tr('Each of these records falls on some day of a span that holds this one. Which day is not known; they stand in the order of the texts.') : tr('The texts put him here on some day of a span that holds this one. Which day is not known.')}</p>` + R.near.map((s, i) => stopBlock(s, i === 0 && R.near.length === 1)).join('')
    if (R.kind === 'none') h += `<p>${placeless(R) ? tr('What is written of this day does not fix the place where he was.') : tr('No text used here puts him anywhere on this day.')}${DI?.stayOf(st.day) ? ` ${tr('The records on both sides of it are at {place}.', { place: `<b>${esc(DI.stayOf(st.day).name)}</b>` })}` : ''}</p>${HR ? `<p class="soft">${esc(D.guess_note)}</p>` : ''}`
    if (R.loose.length) h += looseBlock(R)
    if (R.guess && R.guess.rule !== 'none') h += `<div class="guess">${guessWords(R.guess, st.day).text}</div>`
    const p = R.seg?.prev && stop[R.seg.prev], n = R.seg?.next && stop[R.seg.next]
    if (DI) { const b = beside(R, -1), a = beside(R, 1)
      if (b) h += `<p><b>${tr('Before:')}</b> ${tr('{record}, {days} earlier at the latest.', { record: b.text, days: days(dayNo(st.day) - dayNo(b.day)) })}</p>`
      if (a) h += `<p><b>${tr('After:')}</b> ${tr('{record}, {days} later at the earliest.', { record: a.text, days: days(dayNo(a.day) - dayNo(st.day)) })}</p>`
      return h }
    if (p) h += `<p><b>${tr('Before:')}</b> ${tr('{record}, {days} earlier at the latest.', { record: jump(p), days: days(dayNo(st.day) - dayNo(p.hi)) })}</p>`
    if (n) h += `<p><b>${tr('After:')}</b> ${tr('{record}, {days} later at the earliest.', { record: jump(n), days: days(dayNo(n.lo) - dayNo(st.day)) })}</p>`
    const l = p && n && legOf[p.id + '>' + n.id]
    if (l) h += l.close ? legBlock(l, false) : `<p class="soft">${tr('No way is drawn between the two: {why}. The dotted thread on the map shows the order only.', { why: esc(l.gap_text) })}</p>`
  }
  if (R.wide.length) h += `<p class="soft">${tr('At some time in these years, no closer:')} ${R.wide.map((s) => jump(s)).join('; ')}.</p>`
  return h
}
function otherCard(p, places) {
  const held = p.seen.filter((x) => x.lo <= st.day && st.day <= x.hi).sort((a, b) => spanDays(a) - spanDays(b))
  const before = p.seen.filter((x) => x.hi < st.day).sort((a, b) => a.hi < b.hi ? 1 : -1)[0], after = p.seen.find((x) => x.lo > st.day)
  const tag = !held.length ? ['x', tr('No record')] : spanDays(held[0]) === 1 ? ((k) => k ? ['b', k] : ['r', tr('Recorded')])(dayTag(held.filter((x) => spanDays(x) === 1))) : HR ? ['b', tr('Day not known')] : spanDays(held[0]) <= 366 ? ['b', spanDays(held[0]) > 45 && !HAN ? 'Year only' : tr('Day not known')] : ['x', tr('Loose date')]
  const one = (x) => `<p><b>${esc(x.place || tr('No place given'))}</b>${x.rough ? ` <span class="soft">(${esc(x.rough)})</span>` : ''}, ${esc(shortWhen(x.when))}: ${esc(x.what)}.
    ${x.c && !x.office && places.some((c) => miles(c, x.c) <= 5) ? `<span class="together">${tr('Same place as {name}', { name: esc(LEADNAME) })}</span>` : ''}${x.quote ? `<br><q dir="auto">${esc(x.quote)}</q>${T.quote_note ? inEnglish(x.quote_tr) : ''}<cite>${cite(x.src, x.where, x.source)}${x.trust ? '. ' + esc(x.trust) : ''}</cite>` : ''}</p>`
  return `<h2><i style="background:${color(p.id)}"></i>${esc(p.name)} <span class="st ${tag[0]}">${tag[1]}</span></h2><p class="soft">${esc(cap(p.role))}.${p.trail ? ` ${tr('Shown here with all {n} records of a trail of their own.', { n: p.seen.filter((x) => x.own).length })} <a href="${esc(dayHash({ trail: p.trail, day: st.day, view: 'map' }))}">${tr('Open that trail on this day')}</a>` : ''}</p>
    ${held.slice(0, 4).map(one).join('')}${held.length > 4 ? `<p class="soft">And ${held.length - 4} more records that hold this day; see the evidence table.</p>` : ''}
    ${!held.length ? `<p>${tr('No record used here holds this day.')}</p>` : ''}
    ${before ? `<p class="soft">${tr('Last record before:')} <span class="jump" role="link" tabindex="0" data-day="${before.lo}">${esc(before.place || tr('no place given'))}, ${esc(shortWhen(before.when))}</span></p>` : ''}
    ${after ? `<p class="soft">${tr('Next record:')} <span class="jump" role="link" tabindex="0" data-day="${after.lo}">${esc(after.place || tr('no place given'))}, ${esc(shortWhen(after.when))}</span></p>` : ''}`
}
const CALENDAR = T.calendar === 'gregorian' ? tr('Days are in the calendar of today.') : tr('Days are in the old calendar.')
function drawCard(R) {
  const church = CHURCH && churchDay(st.day)
  $('#card').innerHTML = `${asked()}<h1>${words(st.day)}<small>${cap(weekday(st.day))}${church ? ', ' + church : ''}. ${CALENDAR}</small></h1>${findsHere()}
    ${st.who.map((id) => id === LEAD ? alfredCard(R) : otherCard(person[id], st.who.includes(LEAD) ? alfredPlaces(R) : [])).join('')}
    <details><summary>${tr('How sure is all this')}</summary><p>${esc(D.note)}</p><p>${esc(D.guess_note)}</p><p>${esc(D.error.text)}</p>${HR ? `<p>${Object.values(T.hours.untested).map(esc).join(' ')}</p>` : ''}${D.seasons ? `<p>${esc(D.seasons)}</p>` : ''}${D.reach_note ? `<p>${esc(D.reach_note)}</p>` : ''}</details>`
}

const hourOf = (m) => m.level === 'day' ? tr('on this day') : clock(m.u), unproved = (m) => !OWN && stop[m.id]?.grade === 'C', sure = (m) => m.level !== 'worked' && m.spot === 'record' && !unproved(m)          // a day without an hour stands at noon on the band, and is not called noon
// ---- the hours of a day ----------------------------------------------------------------------------------------------------------
const MODE = { sea: '#0369a1', road: '#9a5b1f', rail: '#2b2f36' }
// what is said of a moment: where he is, how that is known, and the words it rests on
function hourWords(at) {
  const m = at.mark
  if (at.kind === 'none') return { title: tr('No hour is written before this one'), tag: ['x', tr('Not known')], body: '' }
  if (at.kind === 'way') return { title: tr('On the way'), tag: ['b', tr('Worked out')],
    body: `<p>${esc(cap(at.run.name))}.</p><p>${OWN ? '' : esc(words(at.a.iso)) + ', '}<b>${at.a.leave ? clock(at.a.leave) : hourOf(at.a)}</b> ${esc(at.a.place)}<br>${OWN ? '' : esc(words(at.b.iso)) + ', '}<b>${hourOf(at.b)}</b> ${esc(at.b.place)}</p><p class="soft">${tr('Between these two an even pace is assumed.')}</p>` }
  const written = m.level === 'written', known = m.level === 'day', own = known ? '' : m.clock === 'Bahia' ? ` ${tr('By the clocks of Bahia it was {hour}.', { hour: m.said })}` : m.clock === 'ship' ? ` ${tr('By the ship\'s own clock, which follows the sun as she sails.')}` : ''
  const stay = m.leave ? ` ${tr('He was here from {a} to {b}.', { a: clock(m.u), b: clock(m.leave) })}` : ''
  return { title: at.kind === 'after' ? known ? tr('Last known at {place}', { place: m.place }) : tr('Last known at {place}, {hour}', { place: m.place, hour: clock(m.leave ?? m.u) }) : m.place, tag: at.kind === 'after' ? ['x', tr('No later hour')] : unproved(m) ? ['b', tr('not yet confirmed')] : known ? ['r', m.spot === 'record' ? tr('Day recorded') : tr('Day recorded, place worked out')] : written ? ['r', OWN ? tr('Hour written by him') : tr('Hour recorded')] : !OWN ? ['b', tr('Worked out')] : ['b', tr('Hour worked out')],
    body: `${m.q ? `<q>${esc(m.q)}</q>${inEnglish(m.tr)}<cite>${cite(m.src, m.page)}</cite>` : ''}<p>${esc(m.note)}${stay}${own}</p>${m.doubt ? `<p class="why">${esc(m.doubt)}</p>` : ''}
      <p class="soft">${esc(m.how)}${m.off != null ? ` ${tr('Hidden and worked out again from the hours on each side, this hour was missed by {n} minutes.', { n: Math.abs(Math.round(m.off)) })}` : ''}${m.near ? ` ${tr('The ring on the map is as wide as that: half of such places fell inside it.')}` : ''}</p>` }
}
const hoursBlock = () => `<section class="hours" aria-label="${tr('The hours of the day')}"><div id="hour-now"></div>
  <input type="range" id="hour" min="0" max="1440" step="1" aria-label="${HR.clockOf(st.day) === 'ship' ? tr('The hour of the day, by the clock of the ship') : tr('The hour of the day, by the clock of Rio')}">
  <ol class="marks">${HR.marks(st.day).map((m) => `<li><button type="button" data-hour="${m.u}" class="${unproved(m) ? 'worked' : m.level}${m.spot === 'worked' ? ' pace' : ''}"><b>${hourOf(m)}</b> ${esc(m.place)}</button></li>`).join('')}</ol>
  <p class="soft">${OWN ? tr('Filled dot: he wrote the hour at a place the record fixes. Half dot: he wrote the hour, and the place is worked out from the pace. Empty dot: the hour is worked out.') : tr('Filled dot: the day and the place are recorded. Half dot: the day is recorded, and the place is worked out. Empty dot: worked out, or told only by a later work.')}</p></section>`
// the hour shown: the card, the map and the band follow it, and the rest of the page stays as it is
function drawHour() {
  if (!HR?.has(st.day) || st.h == null) return
  const at = HR.at(st.day, st.h), w = hourWords(at), now = $('#hour-now'), told = at.kind === 'at' && at.mark.level === 'day' ? '' : clock(st.h)          // told: a day without an hour is not given one
  if (now) {
    now.innerHTML = `<h3>${told ? `<b>${told}</b> ` : ''}${esc(w.title)} <span class="st ${w.tag[0]}">${w.tag[1]}</span></h3>${w.body}`
    if (document.activeElement !== $('#hour') || +$('#hour').value !== Math.round(st.h)) $('#hour').value = Math.round(st.h)
    $('#hour').setAttribute('aria-valuetext', `${clock(st.h)}, ${w.title}`)
    for (const b of document.querySelectorAll('.marks button')) b.setAttribute('aria-current', !!at.mark && +b.dataset.hour === at.mark.u)
  }
  if (mapReady && st.view === 'map') {
    const [past, ahead] = HR.lines(st.day, st.h), line = (k) => (w) => ({ type: 'Feature', geometry: { type: 'LineString', coordinates: w.coords }, properties: { k, c: MODE[w.mode] } })
    map.getSource('hr').setData(fc([...[HR.passage(st.day)].filter(Boolean).map(line('whole')), ...ahead.map(line('ahead')), ...past.map(line('past'))]))
    map.getSource('hr-marks').setData(fc(HR.marks(st.day).map((m) => ({ type: 'Feature', geometry: { type: 'Point', coordinates: m.c }, properties: { u: m.u, t: m.level === 'day' || m.u === st.h ? '' : clock(m.u), solid: sure(m), done: m.u <= st.h, c: m.run ? MODE[HR.runs.find((r) => r.id === m.run).mode] : ACC,
      h: `<b>${hourOf(m)}</b> ${esc(m.place)}` } }))))
    map.getSource('usual').setData(fc(HR.within(st.day).filter((r) => r.band).map((r) => ({ type: 'Feature', geometry: { type: 'Polygon', coordinates: [r.band] }, properties: {} }))))
    const near = HR.near(at); map.getSource('guess').setData(fc(near && at.c ? [{ type: 'Feature', geometry: { type: 'Polygon', coordinates: [ring(at.c, near / 1.609344)] }, properties: {} }] : []))
    hereMark ??= new maplibregl.Marker({ element: el('here-now', '<i></i><span></span>') })
    if (at.c) { const e = hereMark.getElement(); e.classList.toggle('sure', !!at.level && at.level !== 'worked'); $('span', e).textContent = told; $('span', e).hidden = !told; hereMark.setLngLat(at.c).addTo(map) } else hereMark.remove()
  }
  if (st.zoom === 'hours') drawBand()
  writeHash()
}
const setHour = (u, within = 0) => { st.h = snap(st.day, Math.min(1440, Math.max(0, u)), within); drawHour() }

// ---- the places where finds may lie --------------------------------------------------------------------------------------------
const zoneWords = (p) => tr('A zone of {n} km around its middle, never an exact point.', { n: p.km.toLocaleString(LANG) })
const pips = (p) => `<span class="pips"><span title="${tr('Reasons for')}">${'<i class="f"></i>'.repeat(p.for)}<b>${tr('{n} for', { n: p.for })}</b></span><span title="${tr('Reasons against')}">${'<i class="a"></i>'.repeat(p.against)}<b>${tr('{n} against', { n: p.against })}</b></span></span>`
const dotOf = (k) => `<i class="dot" style="background:${k.fill};border-color:${k.line}"></i>`
// on a day of the map: the places of that day, in a line that leads to them
const findsHere = () => { const P = FI?.on(st.day) || []; return P.length ? `<p class="here-finds"><b>${tr('Finds may lie here:')}</b> ${P.map((p) => `<span class="jump" role="link" tabindex="0" data-find="${p.id}">${dotOf(p.look)}${esc(p.name)}</span>`).join(' ')}</p>` : '' }
// what the national register of sites has in the zone: names and codes, never where they lie
const registered = (p) => !p.reg ? '' : `<dt>${tr('In the IPHAN register')}</dt><dd>${p.was ? `<p>${tr('This place was first listed here as not dug. The register shows otherwise.')}</p>` : ''}${p.reg.n ? tr('Sites listed in this zone: {n}.', { n: p.reg.n }) : tr('No site is listed in this zone. Known sites are missing from the register too, so this proves nothing.')}
    ${p.reg.list.length ? `<ul class="reg">${p.reg.list.map((x) => `<li><b lang="pt">${esc(x.name)}</b> <small>${esc(x.code)}</small><br>${esc(x.t)}</li>`).join('')}</ul>` : ''}<cite>${esc(FI.register)}</cite></dd>`
function findItem(p) {
  const on = p.id === st.find, reasons = (list) => list.length ? `<ul>${list.map((r) => `<li>${esc(r.t)}${r.n > 1 ? ` <small>${tr('(counts {n})', { n: r.n })}</small>` : ''}</li>`).join('')}</ul>` : `<p class="soft">${tr('None listed.')}</p>`
  return `<article class="find${on ? ' on' : p.d === st.day ? ' day' : ''}" data-place="${p.id}"><button type="button" data-find="${p.id}" aria-expanded="${on}">${dotOf(p.look)}<b>${esc(p.name)}</b><small>${{ year: yearName(p.d.slice(0, 4)), month: monthYear(p.d), day: words(p.d) }[knownTo(p.d, T.stops)]}</small>${pips(p)}</button>${!on ? '' : `<div class="in">
    <p>${esc(p.why)}</p>${p.quotes.map((q) => `<q lang="${q.lang}">${esc(q.q)}</q>${inEnglish(q.tr)}<cite><a href="${esc(q.url)}" target="_blank" rel="noopener">${esc(q.short)}</a>${q.page ? ', ' + esc(q.page) : ''}</cite>`).join('')}
    <dl class="six"><dt>${tr('Reasons for')}: ${p.for}</dt><dd>${reasons(p.plus)}</dd><dt>${tr('Reasons against')}: ${p.against}</dt><dd>${reasons(p.minus)}</dd>
    <dt>${tr('Known today')}</dt><dd>${esc(p.now)}${p.pages.map((x) => `<cite><a href="${esc(x.url)}" target="_blank" rel="noopener">${esc(x.title)}</a>${checked(x) ? ` (${tr(checked(x))})` : ''}</cite>`).join('')}${p.unchecked ? `<cite>${tr(UNCHECKED)}</cite>` : ''}</dd>${registered(p)}</dl>
    <p class="soft">${esc(p.kindName)}. ${zoneWords(p)}</p><p><span class="jump" role="link" tabindex="0" data-day="${p.d}">${tr('See this day on the map: {day}', { day: words(p.d) })}</span></p></div>`}</article>`
}
function drawFinds() {
  const card = $('#card'), top = card.scrollTop
  card.innerHTML = `${asked()}<h1>${tr('Where finds may lie')}<small>${esc(LEADNAME)}: ${tr('{n} places', { n: FI.places.length })}</small></h1><p>${esc(FI.intro)}</p><p class="law">${esc(FI.law)}</p>
    <p class="kinds">${FI.kinds.map((k) => `<span>${dotOf({ fill: k.color, line: k.color })}${esc(k.t)}</span>`).join('')}</p>
    <details><summary>${tr('How to read this, and how it was tested')}</summary><p>${esc(FI.count)}</p><p>${esc(FI.limits)}</p></details>
    ${FI.groups.map((g) => `<h2>${[...new Map(g.places.map((p) => [p.look.line, p.look])).values()].map(dotOf).join('')}${esc(g.title)} <span class="soft">${g.places.length}</span></h2><p class="soft">${esc(g.says)}</p>${g.places.map(findItem).join('')}`).join('')}`
  card.scrollTop = top
  if (st.find !== shownFind) { shownFind = st.find; if (st.find) { const e = $(`[data-place="${st.find}"]`, card), y = e.offsetTop - 12; if (y < card.scrollTop || e.offsetTop + e.offsetHeight > card.scrollTop + card.clientHeight) card.scrollTop = y } }          // the place just chosen is brought into sight, from its top
}
let shownFind = null
const ID_FINDS = ['finds-zone', 'finds-dot']
function drawFindsMap() {
  if (!mapReady) return
  const P = !FI ? [] : st.view === 'finds' ? FI.places : FI.on(st.day), f = (geometry) => (p, i) => ({ type: 'Feature', geometry: geometry(p), properties: { id: p.id, name: p.name, fill: p.look.fill, line: p.look.line, on: st.view === 'finds' && p.id === st.find, rank: p.id === st.find ? -1 : i } })
  map.getSource('finds').setData(fc(P.map(f((p) => ({ type: 'Polygon', coordinates: [ring(p.c, p.km / 1.609344)] }))))); map.getSource('finds-at').setData(fc(P.map(f((p) => ({ type: 'Point', coordinates: p.c })))))
  if (st.view !== 'finds') return
  for (const id of ['ways', 'reach', 'guess', 'others', 'all', ...(HR ? ['hr', 'hr-marks', 'usual'] : [])]) map.getSource(id).setData(fc([]))          // the day itself is on the first view
  for (const m of marks) m.marker.remove()
  marks = []; hereMark?.remove()
  const ctx = 'finds#' + st.find, one = FI.get(st.find)
  if (ctx === st.ctx) return
  st.ctx = ctx; showZones(one ? [one] : FI.places)
}
function showZones(P) {
  const b = P.flatMap((p) => ring(p.c, p.km / 1.609344)).reduce((b, c) => [Math.min(b[0], c[0]), Math.min(b[1], c[1]), Math.max(b[2], c[0]), Math.max(b[3], c[1])], [180, 90, -180, -90]), cardW = $('#card').offsetWidth + 30, wide = $('#map').offsetWidth > cardW + 420
  map.fitBounds([[b[0], b[1]], [b[2], b[3]]], { padding: { top: 50, bottom: 50, left: 60, right: wide ? cardW + 50 : 50 }, maxZoom: 12.5, duration: 800 })
}
// choose a place, from the list, the map or the card of a day; chosen again in the list, it closes
function chooseFind(id) {
  const open = st.view === 'finds' && st.find === id
  if (st.view !== 'finds') { st.view = 'finds'; st.ctx = ''; shownFind = null; $('#card').scrollTop = 0 }
  st.find = open ? null : id; play(false)
  if (open) return render()
  setDay(FI.get(id).d)
}

// ---- the map -------------------------------------------------------------------------------------------------------------------
const map = new maplibregl.Map({ container: 'map', style: 'https://tiles.openfreemap.org/styles/positron', bounds: T.lead ? [[T.bbox[0] - 0.6, T.bbox[1] - 0.4], [T.bbox[2] + 0.6, T.bbox[3] + 0.4]] : [[-6.2, 49.9], [1.9, 53.7]], dragRotate: false, attributionControl: { compact: true } })
map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-left')
const pop = new maplibregl.Popup({ closeButton: false, closeOnClick: false, offset: 12 })
let marks = [], mapReady = false, hereMark = null
const el = (cls, html) => { const d = document.createElement('div'); d.className = cls; d.innerHTML = html; return d }
const ring = (c, mi) => { const pts = []; for (let i = 0; i <= 64; i++) { const a = i / 64 * 2 * Math.PI; pts.push([c[0] + mi / (69.17 * Math.cos(c[1] * Math.PI / 180)) * Math.cos(a), c[1] + mi / 69.05 * Math.sin(a)]) } return pts }
$('.back').href = `index.html#trail/${T.id}${LANGS ? '/' + LANG : ''}`; $('#people').href = `people.html#a=${T.id}`; $('#docs').href = `documents.html#who=${T.id}`
if (LANGS) { translatePage(document)
  $('#langs').hidden = false; $('#langs').innerHTML = Object.keys(LANGS).map((l) => `<button type="button" data-lang="${l}" lang="${l}" aria-pressed="${l === LANG}" title="${NAMES[l]}">${NAMES[l]}</button>`).join('') }
if (HR) $('#zoom [data-zoom=hours]').hidden = false
if (FI) $('#views [data-view=finds]').hidden = false
$('#who').placeholder = tr('Name or country: Alfred, Brazil')
$('#date').setAttribute('aria-label', tr('The day shown. Type a day: {day}', { day: words(START.day) }))          // the example is a day of this trail, not of another's
document.title = tr('Archeology Mapper: {name} day by day', { name: LEADNAME })
map.on('load', () => {
  map.addSource('roman', { type: 'geojson', data: HR ? fc([]) : T.roman?.file || 'roman-roads.geojson' })
  map.addLayer({ id: 'roman', type: 'line', source: 'roman', paint: { 'line-color': '#8a5a2b', 'line-width': 1, 'line-opacity': 0.32 } })
  if (HAN) {          // roads of his own time: whole where a text or remains prove the road, dashed where it is assumed, and each tells its name and its evidence
    const sure = (k) => ['==', ['get', 'sure'], k]
    map.removeLayer('roman')
    map.addLayer({ id: 'roman', type: 'line', source: 'roman', filter: ['!', sure('assumed')], layout: { 'line-cap': 'round', 'line-join': 'round' }, paint: { 'line-color': '#8a5a2b', 'line-width': ['case', sure('known'), 2.6, 1.6], 'line-opacity': 0.6 } })
    map.addLayer({ id: 'roman-may', type: 'line', source: 'roman', filter: sure('assumed'), paint: { 'line-color': '#8a5a2b', 'line-width': 1.3, 'line-opacity': 0.6, 'line-dasharray': [3, 2] } })
    map.addLayer({ id: 'roman-hit', type: 'line', source: 'roman', paint: { 'line-color': '#8a5a2b', 'line-width': 12, 'line-opacity': 0.01 } })
    map.on('mousemove', 'roman-hit', (e) => { if (map.queryRenderedFeatures(e.point, { layers: ['all', 'others'] }).length) return
      const p = e.features[0].properties, l = LANG === 'zh' ? 'zh' : 'en'; pop.setLngLat(e.lngLat).setHTML(`<b>${esc(p[l])}</b><br>${esc(p['why_' + l])}<br><span style="color:#5d636c">${{ known: tr('Road proved by a text or remains'), likely: tr('Road likely, not proved'), assumed: tr('Road assumed') }[p.sure]}</span>`).addTo(map) })
    map.on('mouseleave', 'roman-hit', () => pop.remove())
  }
  for (const id of ['reach', 'guess', 'ways', 'hl', 'all', 'others']) map.addSource(id, { type: 'geojson', data: fc([]) })
  if (HR) { map.addSource('usual', { type: 'geojson', data: fc([]) }); map.addLayer({ id: 'usual',          // the waters where most other ships passed
     type: 'fill', source: 'usual', paint: { 'fill-color': MODE.sea, 'fill-opacity': 0.09 } }) }
  const round = { 'line-cap': 'round', 'line-join': 'round' }, k = (v) => ['==', ['get', 'k'], v]
  map.addLayer({ id: 'reach', type: 'fill', source: 'reach', paint: { 'fill-color': ACC, 'fill-opacity': 0.2, 'fill-antialias': false } })
  map.addLayer({ id: 'guess-fill', type: 'fill', source: 'guess', paint: { 'fill-color': '#e2b93b', 'fill-opacity': 0.13 } })
  map.addLayer({ id: 'guess-line', type: 'line', source: 'guess', paint: { 'line-color': '#8a5a00', 'line-width': 2, 'line-dasharray': [2, 2] } })
  map.addLayer({ id: 'ways-thread', type: 'line', source: 'ways', filter: k('thread'), layout: round, paint: { 'line-color': '#7b818a', 'line-width': 1.6, 'line-dasharray': [0.4, 3] } })
  map.addLayer({ id: 'ways-order', type: 'line', source: 'ways', filter: k('order'), layout: round, paint: { 'line-color': ACC, 'line-width': 3, 'line-dasharray': [0.2, 2.2] } })          // the places of a day in the order told, no way traced
  map.addLayer({ id: 'ways-ahead', type: 'line', source: 'ways', filter: k('ahead'), layout: round, paint: { 'line-color': '#8fa8a1', 'line-width': 3, 'line-dasharray': [1, 2] } })
  map.addLayer({ id: 'ways-past', type: 'line', source: 'ways', filter: k('past'), layout: round, paint: { 'line-color': '#8fa8a1', 'line-width': 3.5 } })
  map.addLayer({ id: 'ways-glow', type: 'line', source: 'ways', filter: k('now'), layout: round, paint: { 'line-color': ACC, 'line-width': 20, 'line-opacity': 0.16 } })
  map.addLayer({ id: 'ways-now', type: 'line', source: 'ways', filter: ['in', ['get', 'k'], ['literal', ['now', 'may']]], layout: round, paint: { 'line-color': ACC, 'line-width': 4 } })
  map.addLayer({ id: 'ways-sea', type: 'line', source: 'ways', filter: k('sea'), layout: round, paint: { 'line-color': '#bae6fd', 'line-width': 2, 'line-dasharray': [1, 1.8] } })   // a passage by sea: a pale dashed core on the way
  map.addLayer({ id: 'ways-arrow', type: 'symbol', source: 'ways', filter: ['!=', ['get', 'k'], 'sea'], layout: { 'symbol-placement': 'line', 'symbol-spacing': 70, 'text-field': '›', 'text-font': ['Noto Sans Bold'], 'text-size': ['case', k('thread'), 15, 21], 'text-keep-upright': false, 'text-allow-overlap': true, 'text-ignore-placement': true },
    paint: { 'text-color': ['match', ['get', 'k'], ['now', 'may', 'order'], '#0e4a3e', 'thread', '#5d636c', '#6f8a83'], 'text-halo-color': '#fff', 'text-halo-width': 2 } })
  map.addLayer({ id: 'hl', type: 'line', source: 'hl', layout: round, paint: { 'line-color': '#f5b301', 'line-width': 9, 'line-opacity': 0.75 } })
  map.addLayer({ id: 'all', type: 'circle', source: 'all', paint: { 'circle-radius': 9, 'circle-color': '#fff', 'circle-stroke-color': '#9aa3ad', 'circle-stroke-width': 1.5, 'circle-opacity': 0.92 } })
  map.addLayer({ id: 'all-n', type: 'symbol', source: 'all', layout: { 'text-field': ['to-string', ['get', 'n']], 'text-font': ['Noto Sans Bold'], 'text-size': 10, 'text-allow-overlap': true, 'text-ignore-placement': true }, paint: { 'text-color': '#5d636c' } })
  map.addLayer({ id: 'others', type: 'circle', source: 'others', paint: { 'circle-radius': 7, 'circle-color': ['case', ['get', 'solid'], ['get', 'c'], '#fff'], 'circle-stroke-color': ['case', ['get', 'solid'], '#fff', ['get', 'c']], 'circle-stroke-width': 2.5, 'circle-translate': [-15, -15] } })
  map.addLayer({ id: 'others-lab', type: 'symbol', source: 'others', layout: { 'text-field': ['get', 't'], 'text-font': ['Noto Sans Bold'], 'text-size': 12, 'text-anchor': 'bottom-right', 'text-offset': [-1.9, -1.0], 'text-justify': 'right', 'text-optional': true },
    paint: { 'text-color': ['get', 'c'], 'text-halo-color': '#fff', 'text-halo-width': 2 } })
  if (HR) {          // the ways of the day by the hour, under the markers of the records
    for (const id of ['hr', 'hr-marks']) map.addSource(id, { type: 'geojson', data: fc([]) })
    map.addLayer({ id: 'hr-whole', type: 'line', source: 'hr', filter: k('whole'), layout: round, paint: { 'line-color': ['get', 'c'], 'line-width': 2, 'line-opacity': 0.4 } }, 'all')
    map.addLayer({ id: 'hr-case', type: 'line', source: 'hr', filter: ['!=', ['get', 'k'], 'whole'], layout: round, paint: { 'line-color': '#fff', 'line-width': 8, 'line-opacity': 0.8 } }, 'all')
    map.addLayer({ id: 'hr-ahead', type: 'line', source: 'hr', filter: k('ahead'), layout: round, paint: { 'line-color': ['get', 'c'], 'line-width': 3.5, 'line-opacity': 0.38 } }, 'all')
    map.addLayer({ id: 'hr-past', type: 'line', source: 'hr', filter: k('past'), layout: round, paint: { 'line-color': ['get', 'c'], 'line-width': 5 } }, 'all')
    map.addLayer({ id: 'hr-marks', type: 'circle', source: 'hr-marks', paint: { 'circle-radius': 5.5, 'circle-color': ['case', ['get', 'solid'], ['get', 'c'], '#fff'], 'circle-stroke-color': ['case', ['get', 'solid'], '#fff', ['get', 'c']], 'circle-stroke-width': 2, 'circle-opacity': ['case', ['get', 'done'], 1, 0.75] } })
    map.addLayer({ id: 'hr-lab', type: 'symbol', source: 'hr-marks', layout: { 'text-field': ['get', 't'], 'text-font': ['Noto Sans Bold'], 'text-size': 11.5, 'text-anchor': 'right', 'text-offset': [-0.8, 0], 'text-optional': true }, paint: { 'text-color': '#3a3e44', 'text-halo-color': '#fff', 'text-halo-width': 1.8 } })
    map.on('mouseenter', 'hr-marks', (e) => { map.getCanvas().style.cursor = 'pointer'; pop.setLngLat(e.features[0].geometry.coordinates).setHTML(e.features[0].properties.h).addTo(map) })
    map.on('mouseleave', 'hr-marks', () => { map.getCanvas().style.cursor = ''; pop.remove() })
    map.on('click', 'hr-marks', (e) => { play(false); setHour(e.features[0].properties.u) })
  }
  for (const id of ['all', 'others']) {
    map.on('mouseenter', id, (e) => { map.getCanvas().style.cursor = 'pointer'; pop.setLngLat(e.features[0].geometry.coordinates).setHTML(e.features[0].properties.h).addTo(map) })
    map.on('mouseleave', id, () => { map.getCanvas().style.cursor = ''; pop.remove() })
    map.on('click', id, (e) => setDay(e.features[0].properties.day))
  }
  if (FI) {          // the places where finds may lie: the zone at its true size, and a dot over it while the map is too small to show it
    for (const id of ['finds', 'finds-at']) map.addSource(id, { type: 'geojson', data: fc([]) })
    const g = (k) => ['get', k], fade = (v) => ['interpolate', ['linear'], ['zoom'], 10, v, 11.2, 0]
    map.addLayer({ id: 'finds-zone', type: 'fill', source: 'finds', paint: { 'fill-color': g('line'), 'fill-opacity': ['case', g('on'), 0.22, 0.12] } }, 'all')
    map.addLayer({ id: 'finds-line', type: 'line', source: 'finds', paint: { 'line-color': g('line'), 'line-width': ['case', g('on'), 3, 1.6], 'line-dasharray': [2, 1.5] } }, 'all')
    map.addLayer({ id: 'finds-dot', type: 'circle', source: 'finds-at', layout: { 'circle-sort-key': ['-', 0, g('rank')] }, paint: { 'circle-radius': ['case', g('on'), 10, 7], 'circle-color': g('fill'), 'circle-stroke-color': ['case', ['==', g('fill'), g('line')], '#fff', g('line')], 'circle-stroke-width': 2.5, 'circle-opacity': fade(1), 'circle-stroke-opacity': fade(1) } }, 'all')
    map.addLayer({ id: 'finds-lab', type: 'symbol', source: 'finds-at', layout: { 'text-field': g('name'), 'text-font': ['Noto Sans Bold'], 'text-size': 12, 'text-variable-anchor': ['left', 'right', 'top', 'bottom'], 'text-radial-offset': 0.9, 'text-justify': 'auto', 'text-max-width': 14, 'symbol-sort-key': g('rank') }, paint: { 'text-color': g('line'), 'text-halo-color': '#fff', 'text-halo-width': 2 } })
    for (const id of ID_FINDS) {
      map.on('mousemove', id, (e) => { map.getCanvas().style.cursor = 'pointer'; const p = FI.get(e.features[0].properties.id); pop.setLngLat(p.c).setHTML(`<b>${esc(p.name)}</b><br>${esc(p.kindName)}<br><span style="color:#5d636c">${esc(p.stateName)}</span>`).addTo(map) })
      map.on('mouseleave', id, () => { map.getCanvas().style.cursor = ''; pop.remove() }) }
    map.on('click', (e) => { const ids = [...new Set(map.queryRenderedFeatures(e.point, { layers: ID_FINDS }).map((f) => f.properties.id))]
      if (!ids.length || map.queryRenderedFeatures(e.point, { layers: ['all', 'others'] }).length) return
      const P = ids.map(FI.get), near = map.getZoom() < 11 && P.some((p) => miles(p.c, P[0].c) > 0.5)
      if (near) return showZones(P)          // several under one spot, and they lie apart: go nearer first
      const i = ids.indexOf(st.find); if (ids.length > 1 || i < 0 || st.view !== 'finds') chooseFind(ids[(i + 1) % ids.length]) })          // several in the same place: one after the other
  }
  map.on('moveend', placeLabels)
  mapReady = true; render()
})

// the places of a day from the table: numbered in the order told and joined by a dotted line, with the record before and the one after in pale when they are near in time
function diarySpots(R, here, view, ways, fit) {
  const at = DI.places(st.day), path = DI.path(st.day), sort = DI.known(st.day), known = sort === 'recorded' || sort === 'assumed', near = [[-1, 'past', tr('the record before')], [1, 'ahead', tr('the next record')]]
  at.forEach((p, i) => { view.push({ c: p.c, spot: { num: i + 1, title: p.name, when: p.rows.filter((r) => r.hour).map((r) => r.hour).slice(0, 2).join(', '), label: p.name, go: i + 1 }, own: at.length < 6 || !i || i === at.length - 1, cls: known && p.sure ? '' : 'ahead', em: !known || !p.sure ? tr('not certain') : sort === 'assumed' ? tr('place assumed') : at.length === 1 ? tr('on this day') : '' }); fit.push(p.c) })
  if (path.length > 1) ways.push({ k: 'order', coords: path })
  if (!at.length) for (const r of R.loose) if (r.c) { view.push({ c: r.c, spot: { num: '~', title: r.place, when: '', label: r.place, day: st.day }, cls: 'ahead', em: tr('day not known') }); fit.push(r.c) }
  for (const [dir, cls, em] of near) { const b = beside(R, dir), end = dir < 0 ? path[0] : path[path.length - 1]
    if (!b?.c || at.some((p) => miles(p.c, b.c) < 1) || (at.length && Math.abs(dayNo(b.day) - dayNo(st.day)) > 10)) continue
    view.push({ c: b.c, spot: { num: '·', title: b.name, when: words(b.day), label: b.name, day: b.day }, cls, em })
    if (end) ways.push({ k: 'thread', coords: dir < 0 ? [b.c, end] : [end, b.c] })
    if (!at.length || miles(end, b.c) < 150) fit.push(b.c) }
}
function drawMap(R) {
  if (!mapReady) return
  const withAlfred = st.who.includes(LEAD), ways = [], view = [], fit = []
  let reach = null, guess = null
  const way = (a, b, kind) => { const l = legOf[a + '>' + b], pa = pos(a), pb = pos(b)
    if (l?.close && l.routes[0].travel) { ways.push({ k: kind, coords: l.routes[0].travel.coords }); for (const part of l.routes[0].travel.parts || []) if (part.kind === 'sea') ways.push({ k: 'sea', coords: part.coords }) }
    else if (pa && pb) ways.push({ k: 'thread', coords: [pa, pb] }) }
  if (withAlfred && R.chain) {
    const recs = R.chain.records, nowLegs = new Set(R.states.filter((s) => s.kind === 'between').map((s) => s.a + '>' + s.b)), at = Object.fromEntries(R.states.filter((s) => s.stopId).map((s) => [s.stopId, s]))
    recs.forEach((r, i) => {
      const s = stop[r.id], gone = addDays(r.hi, s.stay) < st.day, sh = at[r.id]
      view.push({ s, own: !!sh, cls: sh ? '' : gone ? 'past' : r.lo > st.day ? 'ahead' : '', ring: sh ? 30 + 56 * sh.n / sh.total : 0, em: sh ? `${sh.base ? 'based here: ' : ''}${share(sh.n, sh.total)}${sh.n < sh.total ? ' on this day' : ' agree: here'}` : '' })
      if (i) way(recs[i - 1].id, r.id, nowLegs.has(recs[i - 1].id + '>' + r.id) ? 'now' : r.hi < st.day ? 'past' : recs[i - 1].lo > st.day ? 'ahead' : 'may')
    })
    for (const s of R.states.filter((x) => x.kind === 'between')) { const r = reachOf(s.leg, st.day); if (r && !reach) reach = r
      const cs = s.leg?.close && s.leg.routes[0].travel?.coords; if (cs) view.push({ wayLabel: `on the way: ${share(s.n, s.total)}`, c: cs[Math.floor(cs.length / 2)] }) }
  } else if (withAlfred) {
    const here = [...R.exact, ...R.near].sort((a, b) => (a.n || 99) - (b.n || 99)), p = R.seg?.prev && stop[R.seg.prev], n = R.seg?.next && stop[R.seg.next]
    const hourly = HR?.has(st.day)          // a day with hours is drawn by itself, at its own scale: its ways are those of the hours
    for (const s of here) if (hourly || !DI?.places(st.day).some((p) => pos(s.id) && miles(p.c, pos(s.id)) < 1)) view.push({ s, own: true, cls: '', ring: s.days > 1 ? 44 : 0, em: s.how === 'lodged' ? 'lodged here in these days' : s.days > 1 ? tr('some day of this span') : tr('on this day') })
    if (DI && !hourly) diarySpots(R, here, view, ways, fit)
    else if (p && !here.includes(p) && !hourly) view.push({ s: p, cls: 'past', em: tr('the record before') })
    if (!DI && n && !here.includes(n) && !hourly) view.push({ s: n, cls: 'ahead', em: tr('the next record') })
    if (hourly) { const sea = HR.passage(st.day); if (sea?.mode === 'sea') fit.push(...sea.coords)          // out at sea all day: the whole passage, so that land is in sight
      for (const w of HR.lines(st.day, 1440)[0]) fit.push(...w.coords); for (const m of HR.marks(st.day)) fit.push(m.c) }
    const seq = hourly || DI ? [] : [p, ...here, n].filter((s) => s && pos(s.id))
    seq.forEach((s, i) => { if (i) way(seq[i - 1].id, s.id, 'past') })
    if (R.guess?.c && R.guess.rule !== 'none') { const g = guessWords(R.guess, st.day); guess = { c: g.c, mi: g.err ? g.err.median : D.error.median, name: g.name } }
  }
  const shown = view.filter((v) => v.s && pos(v.s.id))
  const spotDay = (v) => v.spot.day || st.day
  for (const v of shown) fit.push(pos(v.s.id))
  for (const w of ways) fit.push(...w.coords.filter((_, i) => i % 4 === 0))
  if (reach) for (const c of reach.cells) fit.push(c)
  if (guess) fit.push(...ring(guess.c, guess.mi).filter((_, i) => i % 16 === 0))
  // the other people followed: where their records put them on this day, or their last and next record
  const others = []
  for (const id of st.who.filter((w) => w !== LEAD)) {
    const p = person[id], c = color(id), held = p.seen.filter((x) => x.c && x.lo <= st.day && st.day <= x.hi && spanDays(x) <= 366)
    const before = p.seen.filter((x) => x.c && x.hi < st.day).sort((a, b) => a.hi < b.hi ? 1 : -1)[0], after = p.seen.find((x) => x.c && x.lo > st.day)
    const add = (x, solid, note) => others.push({ type: 'Feature', geometry: { type: 'Point', coordinates: x.c }, properties: { c, solid, day: x.lo, t: p.name + note, h: `<b>${esc(p.name)}</b>, ${esc(x.place)}, ${esc(shortWhen(x.when))}<br>${esc(x.what)}` } })
    for (const x of held) { add(x, true, ''); fit.push(x.c) }
    if (!held.length) { if (before) add(before, false, ', ' + tr('last record')); if (after) add(after, false, ', ' + tr('next record')) }
    if (!withAlfred && !held.length) for (const x of [before, after]) if (x) fit.push(x.c)
  }
  map.getSource('ways').setData(fc(ways.map((w) => ({ type: 'Feature', geometry: { type: 'LineString', coordinates: w.coords }, properties: { k: w.k } }))))
  map.getSource('reach').setData(fc(reach ? [{ type: 'Feature', properties: {}, geometry: { type: 'MultiPolygon', coordinates: reach.cells.map((c) => { const dy = reach.m / 2 / 69.05, dx = reach.m / 2 / (69.17 * Math.cos(c[1] * Math.PI / 180))
    return [[[c[0] - dx, c[1] - dy], [c[0] + dx, c[1] - dy], [c[0] + dx, c[1] + dy], [c[0] - dx, c[1] + dy], [c[0] - dx, c[1] - dy]]] }) } }] : []))
  map.getSource('guess').setData(fc(guess ? [{ type: 'Feature', geometry: { type: 'Polygon', coordinates: [ring(guess.c, guess.mi)] }, properties: {} }] : []))
  map.getSource('others').setData(fc(others))
  const inView = new Set(shown.map((v) => v.s.id))
  map.getSource('all').setData(fc(withAlfred ? T.stops.filter((s) => s.n && pos(s.id) && !inView.has(s.id)).map((s) => ({ type: 'Feature', geometry: { type: 'Point', coordinates: pos(s.id) }, properties: { n: s.n, day: s.lo, h: `<b>${s.n}. ${esc(s.title)}</b><br>${esc(shortWhen(s.when))}<br><span style="color:#5d636c">${tr('Click to go to this record.')}</span>` } })) : []))
  for (const m of marks) m.marker.remove()
  marks = []
  for (const v of view) {
    const c = v.s ? pos(v.s.id) : v.c
    if (!c) continue
    // the marker of a place he is at on the day lies over its neighbours (here); the number of a marker says its name and days when pointed at, since a neighbour's label may be left out
    const e = v.spot ? el(`mk ${v.cls}${v.own ? ' here' : ''}`, `<div class="num" title="${esc(v.spot.title)}${v.spot.when ? ', ' + esc(v.spot.when) : ''}">${v.spot.num}</div><div class="lab lab-e"><b>${esc(v.spot.label)}</b>${v.spot.when ? `<small>${esc(v.spot.when)}</small>` : ''}${v.em ? `<em>${esc(v.em)}</em>` : ''}</div>`)
      : v.s ? el(`mk ${v.cls}${v.own ? ' here' : ''}`, `${v.ring ? `<div class="ring" style="width:${v.ring}px;height:${v.ring}px"></div>` : ''}<div class="num" title="${esc(v.s.title)}, ${esc(shortWhen(v.s.when))}">${v.s.n ?? '·'}</div><div class="lab lab-e"><b>${esc(v.s.label)}</b><small>${esc(shortWhen(v.s.when))}</small>${v.em ? `<em>${esc(v.em)}</em>` : ''}</div>`)
      : el('mk way here', `<div class="lab lab-c">${esc(v.wayLabel)}</div>`)          // the label of a way: on the middle of the way, or beside it when a marker is there
    const r = Math.max(13, (v.ring || 0) / 2)
    e.style.setProperty('--r', r + 'px')
    if (v.s) $('.num', e).addEventListener('click', () => { const b = $(`#card [data-block="${v.s.id}"]`); if (b) { b.open = true; b.scrollIntoView({ block: 'nearest', behavior: 'smooth' }) } else setDay(v.s.lo) })
    if (v.spot) $('.num', e).addEventListener('click', () => { if (v.spot.day) return setDay(v.spot.day); const li = $(`#card [data-spot="${v.spot.go}"]`); if (li) { const d = li.closest('details'); if (d) d.open = true; li.scrollIntoView({ block: 'nearest', behavior: 'smooth' }) } })
    marks.push({ marker: new maplibregl.Marker({ element: e }).setLngLat(c).addTo(map), c, r, lab: $('.lab', e), own: !!v.own || !(v.s || v.spot), mid: !(v.s || v.spot),
      rank: v.spot ? Math.abs(dayNo(spotDay(v)) - dayNo(st.day)) : !v.s ? 1 : st.day < v.s.lo ? dayNo(v.s.lo) - dayNo(st.day) : st.day > v.s.hi ? dayNo(st.day) - dayNo(v.s.hi) : 0 })          // rank: the days between the day shown and the record; the places of the day before the ways
  }
  if (guess) { const e = el('mk way here', `<div class="lab lab-c" style="border-color:#8a5a00;color:#8a5a00">Guess: about ${esc(guess.name)}${Math.round(guess.mi) ? `, give or take ${far(guess.mi)}` : ''}</div>`), at = ring(guess.c, guess.mi)[16]
    marks.push({ marker: new maplibregl.Marker({ element: e }).setLngLat(at).addTo(map), c: at, r: 13, lab: $('.lab', e), own: true, mid: true, rank: 2 }) }
  if (HR && !(withAlfred && HR.has(st.day))) { for (const id of ['hr', 'hr-marks', 'usual']) map.getSource(id).setData(fc([])); hereMark?.remove() }
  const ctx = [DI ? view.map((v) => (v.s ? pos(v.s.id) : v.c)?.join()).join('|') || st.day : R.chain?.id || `${R.seg?.prev}|${R.seg?.has}|${R.seg?.next}`, st.who.join(), !!guess].join('#')
  if (ctx !== st.ctx && fit.length) {
    st.ctx = ctx
    const b = fit.reduce((b, c) => [Math.min(b[0], c[0]), Math.min(b[1], c[1]), Math.max(b[2], c[0]), Math.max(b[3], c[1])], [180, 90, -180, -90])
    const cardW = $('#card').offsetWidth + 30, wide = $('#map').offsetWidth > cardW + 420
    map.fitBounds([[b[0], b[1]], [b[2], b[3]]], { padding: { top: 70, bottom: 60, left: 80, right: wide ? cardW + 70 : 60 }, maxZoom: nearest({ hours: withAlfred && !!HR?.has(st.day), spots: withAlfred && DI ? DI.places(st.day).length : 0, points: fit.length }), duration: st.timer ? 500 : 800 })
  }
  placeLabels()          // now, for the view as it is; the end of a move places them again
}
// Put each label on the side of its marker where it covers nothing. The labels that say where he is on the day (a place, a way, a guess) are always shown;
// a neighbour's label that finds no free side is left out until the map is drawn larger (the rule is placeLabels in daylogic.mjs).
function placeLabels() {
  for (const m of marks) if (!m.size && m.lab.offsetWidth) m.size = [m.lab.offsetWidth, m.lab.offsetHeight]          // measured once, before any label is taken off the page
  const card = $('#card'), cover = card.hidden ? [] : [{ x: card.offsetLeft + card.offsetWidth / 2, y: card.offsetTop + card.offsetHeight / 2, r: 0, fixed: [card.offsetWidth, card.offsetHeight] }]   // the card lies over the map: a label under it would be cut
  const sides = sidesOf([...marks.map((m) => { const p = map.project(m.c), [w, h] = m.size || [120, 34]
    return { x: p.x, y: p.y, r: m.r, own: m.own, rank: m.rank, mid: m.mid, w, h } }), ...cover])
  marks.forEach((m, i) => { m.lab.className = 'lab lab-' + (sides[i] || 'e'); m.lab.hidden = !sides[i] })
}

// ---- the time band -------------------------------------------------------------------------------------------------------------
const BAND_L = 150, BAND_R = 16
function win() {
  const n = dayNo(st.day)
  if (st.zoom === 'life') return [dayNo(FIRST), dayNo(LAST)]
  if (st.zoom === 'year') return [dayNo(st.day.slice(0, 4) + '-01-01'), dayNo(st.day.slice(0, 4) + '-12-31')]
  const half = st.zoom === 'months' ? 106 : 17, edge = Math.round(half / 5)
  if (!st.win || st.win.zoom !== st.zoom || (!st.hold && (n < st.win.a + edge || n > st.win.b - edge)) || n < st.win.a || n > st.win.b) st.win = { zoom: st.zoom, a: n - half, b: n + half }
  return [st.win.a, st.win.b]
}
function drawBand() {
  if (st.zoom === 'hours') return drawHoursBand()
  const svg = $('#tl'), W = svg.clientWidth, H = svg.clientHeight, L = BAND_L, R = W - BAND_R, [d0, d1] = win(), n = dayNo(st.day)
  const px = (R - L) / (d1 - d0 + 1), x = (k) => L + (k - d0) * px, top = 26, bot = H - 36, pad = (v, k) => String(v).padStart(k, '0')
  let h = `<defs><pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="6" height="6" fill="#fff"/><rect width="3" height="6" fill="#cfd3d8"/></pattern><clipPath id="clip"><rect x="${L}" y="0" width="${R - L}" height="${H}"/></clipPath></defs>`
  const tick = (k, label, strong) => `<line x1="${x(k)}" x2="${x(k)}" y1="${top - 6}" y2="${bot + 4}" stroke="${strong ? '#d5d9de' : '#eceef0'}"/>${label ? `<text x="${x(k) + 4}" y="${H - 6}" class="tk">${label}</text>` : ''}`
  if (st.zoom === 'life') for (let y = Math.ceil(+FIRST.slice(0, 4) / 5) * 5; y <= +LAST.slice(0, 4); y += 5) h += tick(dayNo(`${String(y).padStart(4, '0')}-01-01`), yearName(y), y % 10 === 0)
  else {
    let [y, m] = isoOf(d0).split('-').map(Number)
    for (;;) { const k = dayNo(`${pad(y, 4)}-${pad(m, 2)}-01`); if (k > d1) break
      if (k >= d0) { const yr = m === 1 || st.zoom === 'days'; h += tick(k, LANG === 'zh' ? (yr ? yearName(y) : '') + monthName(m) : monthName(m) + (yr ? ' ' + yearName(y) : ''), true) }
      if (++m > 12) { m = 1; y++ } }
    if (x(dayNo(isoOf(d0).slice(0, 8) + '01') + 31) - L > 70 && isoOf(d0).slice(8) !== '01') h += `<text x="${L + 4}" y="${H - 6}" class="tk">${LANG === 'zh' ? yearName(isoOf(d0).slice(0, 4)) + monthName(Number(isoOf(d0).slice(5, 7))) : monthName(Number(isoOf(d0).slice(5, 7))) + ' ' + yearName(isoOf(d0).slice(0, 4))}</text>`
    if (st.zoom === 'days') for (let k = d0; k <= d1; k++) { const iso = isoOf(k)
      h += `${CHURCH && sunday(iso) ? `<rect x="${x(k)}" y="${top - 6}" width="${px}" height="${bot - top + 10}" fill="#f6f3e8"/>` : ''}<text x="${x(k) + px / 2}" y="${H - 21}" text-anchor="middle" class="tk">${Number(iso.slice(8))}</text>` }
    if (CHURCH) for (let y = Number(isoOf(d0).slice(0, 4)); y <= Number(isoOf(d1).slice(0, 4)); y++) { const e = easter(y), k = dayNo(e)
      if (k >= d0 && k <= d1) h += `<line x1="${x(k) + px / 2}" x2="${x(k) + px / 2}" y1="${top - 6}" y2="${bot + 4}" stroke="#e2b93b" stroke-dasharray="3 3"/><text x="${x(k) + px / 2 + 4}" y="${st.zoom === 'days' ? top + 3 : H - 21}" class="ea">${tr('Easter, {day}', { day: dayMonth(e) })}</text>` }
  }
  const lanes = st.who.map((id, i) => ({ p: person[id], c: color(id), y: top + (i + 0.5) * (bot - top) / st.who.length })), laneH = (bot - top) / st.who.length
  for (const { p, c, y } of lanes) {
    const me = p.id === LEAD, a = me ? Math.max(d0, dayNo(D.born)) : d0, b = me ? Math.min(d1, dayNo(D.died)) + 1 : d1 + 1
    h += `<text x="12" y="${y + 4}" class="ln" fill="${c}">${esc(p.name.length > 19 ? p.name.slice(0, 18) + '…' : p.name)}</text>`
    if (b > a) h += `<rect x="${x(a)}" y="${y - 4}" width="${x(b) - x(a)}" height="8" rx="4" fill="url(#hatch)"/>`
    if (me) for (const ch of D.chains) { const u = Math.max(d0, dayNo(ch.first)), v = Math.min(d1 + 1, dayNo(ch.last) + 1); if (v > u) h += `<rect x="${x(u)}" y="${y - 1.5}" width="${x(v) - x(u)}" height="3" fill="${c}" opacity=".55"/>` }
    const stays = me && DI ? DI.between(isoOf(d0), isoOf(d1)) : [], bar = (u, v, o, t) => { const x1 = Math.max(L, x(u)), x2 = Math.min(R, Math.max(x(v), x(u) + 1.5)); return x2 > x1 ? `<rect x="${x1}" y="${y - 7}" width="${x2 - x1}" height="14" rx="${Math.min(3, (x2 - x1) / 2)}" fill="${c}" opacity="${o}"><title>${esc(t)}</title></rect>` : '' }
    if (me && DI) for (const r of DI.spans) if (dayNo(r.end) >= d0 && dayNo(r.day) <= d1) h += bar(Math.max(d0, dayNo(r.day)), Math.min(d1, dayNo(r.end)) + 1, 0.3, `${r.place}, ${words(r.day)} – ${words(r.end)}`)
    for (const s of stays) { const t = `${s.name}, ${words(s.a)}${s.b > s.a ? ` – ${words(s.b)}` : ''}`          // a bar for each day with a record; where a day is too thin to see, one bar for the stay
      if (px < 3) h += bar(dayNo(s.a), dayNo(s.b) + 1, 0.8, t); else for (let k = Math.max(d0, dayNo(s.a)); k <= Math.min(d1, dayNo(s.b)); k++) { const w = DI.known(isoOf(k)); if (w) h += bar(k, k + 1, w === 'assumed' ? 0.42 : 0.8, w === 'assumed' ? `${t} (${tr('place assumed')})` : t) } }
    const vis = p.seen.map((r) => ({ r, d: spanDays(r), a: dayNo(r.lo), b: dayNo(r.hi) + 1 + (me && r.stop ? stop[r.stop].stay : 0) })).filter((v) => v.b > d0 && v.a <= d1)
    for (const v of [...vis].sort((u, w) => w.d - u.d)) {
      const x1 = Math.max(L, x(v.a)), x2 = Math.min(R, Math.max(x(v.b), x(v.a) + 3)), [hg, op] = v.d <= 1 ? [14, dayTag([v.r]) ? 0.5 : 1] : v.d <= 45 ? [14, 0.5] : v.d <= 366 ? [8, 0.4] : [4, 0.28]
      if (x2 > x1) h += `<rect x="${x1}" y="${y - hg / 2}" width="${Math.max(3, x2 - x1)}" height="${hg}" rx="${Math.min(hg / 2, 7)}" fill="#fff"/><rect x="${x1}" y="${y - hg / 2}" width="${Math.max(3, x2 - x1)}" height="${hg}" rx="${Math.min(hg / 2, 7)}" fill="${c}" opacity="${op}"><title>${esc(`${v.r.place || tr('No place given')}, ${shortWhen(v.r.when)}: ${v.r.what}`)}</title></rect>`
    }
    const taken = laneH >= 46 ? [[], []] : [[]], seen = vis.filter((v) => v.d <= 366 && v.a >= d0 - 200).sort((u, w) => u.a - w.a || u.d - w.d).map((v) => [`${me && v.r.n ? v.r.n + ' ' : ''}${v.r.place || tr('no place')}`, v.a])
    const long = [...stays].filter((s) => s.how !== 'sea' && !(HR?.has(s.a) && s.days < 3)).sort((u, w) => w.days - u.days || (u.a < w.a ? -1 : 1)).map((s) => [s.name, dayNo(s.a)])          // the stays of a whole life, the longest named first
    for (const [text, at] of st.zoom === 'life' || st.zoom === 'year' ? [...long, ...seen] : [...seen, ...long]) {          // a name is written where there is room for it
      const tx = Math.max(L + 3, x(at)), w = text.length * 6.3 + 10, row = taken.findIndex((t) => t.every(([a, b]) => tx + w < a || tx > b))
      if (row < 0 || tx > R - 30) continue
      taken[row].push([tx, tx + w]); h += `<text x="${tx}" y="${row ? y + 21 : y - 11}" class="lb" clip-path="url(#clip)">${esc(text)}</text>`
    }
  }
  const cx = x(n) + px / 2, flag = words(st.day), fw = flag.length * (LANG === 'zh' ? 9 : 6.6) + 18, fx = Math.min(Math.max(cx, L + fw / 2 - 20), R - fw / 2 + 10)
  h += `${st.zoom === 'days' ? `<rect x="${x(n)}" y="${top - 6}" width="${px}" height="${bot - top + 10}" fill="#1d2126" opacity=".07"/>` : ''}<line x1="${cx}" x2="${cx}" y1="14" y2="${bot + 6}" stroke="#1d2126" stroke-width="2.2"/><rect x="${fx - fw / 2}" y="1" width="${fw}" height="18" rx="9" fill="#1d2126"/><text x="${fx}" y="14" text-anchor="middle" class="ph">${flag}</text>`
  svg.innerHTML = h
}
// The band of one day: the ways he went, a dot at each hour he wrote, and the hour shown. The others followed have no hours: a pale bar says that the day is known.
function drawHoursBand() {
  const svg = $('#tl'), W = svg.clientWidth, H = svg.clientHeight, L = BAND_L, R = W - BAND_R, x = (u) => L + (R - L) * u / 1440, top = 26, bot = H - 36, laneH = (bot - top) / st.who.length
  let h = `<defs><pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="6" height="6" fill="#fff"/><rect width="3" height="6" fill="#cfd3d8"/></pattern></defs>`
  for (let k = 0; k <= 24; k++) h += `<line x1="${x(k * 60)}" x2="${x(k * 60)}" y1="${top - 6}" y2="${bot + 4}" stroke="${k % 6 ? '#eceef0' : '#d5d9de'}"/>${k % 2 || k === 24 ? '' : `<text x="${x(k * 60) + 4}" y="${H - 6}" class="tk">${String(k).padStart(2, '0')}:00</text>`}`
  st.who.forEach((id, i) => {
    const p = person[id], c = color(id), y = top + (i + 0.5) * laneH, held = p.seen.filter((r) => r.lo <= st.day && st.day <= r.hi)
    h += `<text x="12" y="${y + 4}" class="ln" fill="${c}">${esc(p.name.length > 19 ? p.name.slice(0, 18) + '…' : p.name)}</text><rect x="${L}" y="${y - 4}" width="${R - L}" height="8" rx="4" fill="url(#hatch)"/>`
    if (id !== LEAD) {
      if (!held.length) return
      const timed = held.filter((r) => r.h), said = (r) => `${r.when.split(', ').at(-1)} ${r.place || tr('No place given')}`; let end = -Infinity          // the hour as its record gives it: at, about or by
      h += `<rect x="${L}" y="${y - 4}" width="${R - L}" height="8" rx="4" fill="${c}" opacity=".35"/>`
      for (const r of timed) { const u = x(r.h.split(':')[0] * 60 + +r.h.split(':')[1]), w = said(r).length * 6.2 + 10, tx = Math.min(u - 4, R + 14 - w)
        h += `<circle cx="${u}" cy="${y}" r="5" fill="${c}" stroke="#fff" stroke-width="2"><title>${esc(`${said(r)}: ${r.what}`)}</title></circle>`
        if (tx > end) { end = tx + w; h += `<text x="${tx}" y="${y - 9}" class="lb">${esc(said(r))}</text>` } }
      if (!timed.length) h += `<text x="${L + 4}" y="${y - 9}" class="lb">${esc(tr('{place}: this day, the hour is not written', { place: held[0].place || tr('No place given') }))}</text>`
      return
    }
    const a = dayNo(st.day) * 1440
    for (const r of HR.runs) { const u = Math.max(0, r.from - a), v = Math.min(1440, r.to - a); if (v > u) h += `<rect x="${x(u)}" y="${y - 6}" width="${x(v) - x(u)}" height="12" rx="6" fill="#fff"/><rect x="${x(u)}" y="${y - 6}" width="${x(v) - x(u)}" height="12" rx="6" fill="${MODE[r.mode]}" opacity=".45"><title>${esc(r.name)}</title></rect>` }
    const rows = laneH >= 90 ? [-Infinity, -Infinity, -Infinity, -Infinity] : laneH >= 46 ? [-Infinity, -Infinity] : [-Infinity], at = [-13, 23, -27, 37]
    for (const m of HR.marks(st.day)) {
      const solid = sure(m), mc = m.run ? MODE[HR.runs.find((r) => r.id === m.run).mode] : c
      if (m.leave) h += `<rect x="${x(m.u)}" y="${y - 2}" width="${Math.max(2, x(m.leave) - x(m.u))}" height="4" fill="${mc}"/>`
      h += `<circle cx="${x(m.u)}" cy="${y}" r="5" fill="${solid ? mc : '#fff'}" stroke="${solid ? '#fff' : mc}" stroke-width="2"><title>${hourOf(m)} ${esc(m.place)}</title></circle>`
      const text = `${hourOf(m)} ${m.place}`, w = text.length * 6.2 + 10, row = rows.findIndex((end) => end < x(m.u) - 4)
      if (row >= 0 && x(m.u) + w < R + 14) { rows[row] = x(m.u) + w; h += `<text x="${x(m.u) - 4}" y="${y + at[row]}" class="lb">${esc(text)}</text>` }
    }
    const told = !HR.has(st.day) && DI ? DI.on(st.day).filter((r) => r.minutes != null) : []          // a day of the table: a dot at each hour he wrote, no way between
    for (const r of told) { const text = `${r.hour} ${r.place}`, w = text.length * 6.2 + 10, row = rows.findIndex((end) => end < x(r.minutes) - 4)
      h += `<circle cx="${x(r.minutes)}" cy="${y}" r="5" fill="${c}" stroke="#fff" stroke-width="2"><title>${esc(text)}</title></circle>`
      if (row >= 0 && x(r.minutes) + w < R + 14) { rows[row] = x(r.minutes) + w; h += `<text x="${x(r.minutes) - 4}" y="${y + at[row]}" class="lb">${esc(text)}</text>` } }
    if (!HR.has(st.day) && !told.length) h += `<text x="${L + 4}" y="${y - 10}" class="lb">${esc(tr('No hour is written for this day.'))}</text>`
  })
  if (HR.has(st.day) && st.h != null) { const cx = x(st.h), flag = `${words(st.day)}, ${clock(st.h)}`, fw = flag.length * 6.6 + 18, fx = Math.min(Math.max(cx, L + fw / 2 - 20), R - fw / 2 + 10)
    h += `<line x1="${cx}" x2="${cx}" y1="14" y2="${bot + 6}" stroke="#1d2126" stroke-width="2.2"/><rect x="${fx - fw / 2}" y="1" width="${fw}" height="18" rx="9" fill="#1d2126"/><text x="${fx}" y="14" text-anchor="middle" class="ph">${flag}</text>` }
  svg.innerHTML = h
}
function pickFromBand(e) {
  if (st.zoom === 'hours') { const r = $('#tl').getBoundingClientRect(); return HR.has(st.day) && setHour(1440 * (e.clientX - r.left - BAND_L) / (r.width - BAND_R - BAND_L), 5) }
  const r = $('#tl').getBoundingClientRect(), [d0, d1] = win(), k = Math.floor(d0 + (e.clientX - r.left - BAND_L) / ((r.width - BAND_R - BAND_L) / (d1 - d0 + 1)))
  setDay(isoOf(Math.min(d1, Math.max(d0, k))))
}

// ---- the evidence table and the story ------------------------------------------------------------------------------------------
const COLS = [['who', tr('Who')], ['n', tr('No.')], ['lo', tr('Earliest day')], ['hi', tr('Latest day')], ...(HR ? [['h', tr('Hour')]] : []), ['how', tr('How it is dated')], ['place', tr('Place')], ['what', tr('What')], ['trust', tr('Standing of the record')], ['source', tr('Source')], ['words', tr('Words of the source')],
  ...(T.quote_note ? [['tr', tr('Translation by Claude, not checked')]] : [])]
const hourRows = () => T.hours.marks.filter((m) => OWN || !stop[m.id]).map((m) => ({ id: LEAD, who: LEADNAME, n: '', lo: m.iso, hi: m.iso, h: clock(m.u), u: m.u, place: m.place, what: m.note, how: m.level === 'written' ? tr('He wrote the hour.') : OWN ? tr('The hour is worked out from the hours on each side.') : m.how,
  trust: !OWN ? tr('Worked out') : ((g) => `${g}: ${T.grades[g][0]}`)(m.level === 'written' && m.spot === 'record' ? 'A' : 'C'), source: m.src ? `${SRC[m.src].short}, ${m.page}` : '', words: m.q, tr: m.tr || '' }))
function evidence() {
  return [...(HR && st.who.includes(LEAD) ? hourRows() : []), ...recordRows(), ...(DI && st.who.includes(LEAD) ? diaryRows() : [])]
}
// the table of a whole life, but for the hours that stand in the list already
let kept_rows = null
const diaryRows = () => kept_rows ??= DI.all().filter((r) => r.minutes == null || !HR?.marks(r.day).some((m) => m.u === r.minutes)).map((r) => ({ id: LEAD, who: LEADNAME, n: '', lo: r.day, hi: r.end, h: r.hour, u: r.minutes, place: r.place, what: LANG === 'en' ? `${cap(r.did || r.kind)}: ${r.say}` : cap(r.did || r.kind),
  how: r.end > r.day ? tr('The day is not given, only the span.') : r.note || (r.hour ? r.other ? tr('The record gives the hour.') : tr('He wrote the hour.') : tr('The record gives the day.')), trust: r.other ? WHOSE[r.other]() : r.late ? tr('Written by him, read in a later translation') : `A: ${T.grades.A[0]}`, source: `${r.source}${r.page ? `, PDF, p. ${r.page}` : ''}`, words: r.q, lang: r.lang, tr: '' }))
const SHOWN = 400          // rows written on the page at a time, when a table has thousands
function recordRows() {
  return st.who.flatMap((id) => person[id].seen.map((x) => {
    const s = id === LEAD && x.stop ? stop[x.stop] : null, q = s?.quotes?.[0]
    return { id, who: person[id].name, n: s?.n ?? '', lo: x.lo, hi: x.hi, place: x.place || '', what: s ? s.title : x.what,
      how: s ? s.how_text : x.how || (HAN ? x.when : x.stop && stop[x.stop] && !HR ? `${stop[x.stop].how_text} The days are those of ${LEADNAME}'s record at the same place.` : spanDays(x) === 1 ? x.h ? tr('The record gives the hour.') : tr('The record gives the day.') : HR ? tr('The day is not given, only the span.') : spanDays(x) <= 366 ? 'The record gives the year only.' : 'The record gives no year, only limits.'),
      trust: s ? `${s.grade}: ${T.grades[s.grade][0]}` : x.trust || (x.src ? tr('Named in the text') : ''),
      source: s ? (q ? `${SRC[q[1]].short}${q[2] ? ', ' + q[2] : ''}` : s.refs?.length ? s.refs.map(([k]) => SRC[k].short).join('; ') : '') : x.src ? `${SRC[x.src].short}${x.where ? ', ' + x.where : ''}` : x.source || '', words: s ? (q ? q[0] : '') : x.quote || '', h: x.h || '', tr: (T.quote_note && (s ? q?.[3] : x.quote_tr)) || '' }
  }))
}
function drawTable() {
  const f = st.filter.trim().toLowerCase(), [key, dir] = st.sort
  const rows = evidence().filter((r) => (!st.only || (r.lo <= st.day && st.day <= r.hi)) && (!f || COLS.some(([k]) => (HAN && (k === 'lo' || k === 'hi') ? words(r[k]) : String(r[k])).toLowerCase().includes(f))))
    .sort((a, b) => HR && a[key] === b[key] && a.lo === b.lo ? (a.h < b.h ? -1 : a.h > b.h ? 1 : 0) : (a[key] === b[key] ? (a.lo < b.lo ? -1 : 1) : (a[key] === '' ? 1 : b[key] === '' ? -1 : a[key] < b[key] ? -1 : 1) * dir))
  st.rows = rows
  const on = DI && rows.length > SHOWN && key === 'lo' ? rows.findIndex((r) => dir > 0 ? r.lo >= st.day : r.lo <= st.day) : 0, from = Math.max(0, Math.min((on < 0 ? rows.length : on) - 60, rows.length - SHOWN)), part = DI ? rows.slice(from, from + SHOWN) : rows
  $('#table').innerHTML = `${asked()}<div class="tools"><input type="search" id="tf" placeholder="${tr('Filter: a place, a year, a word of the source')}" value="${esc(st.filter)}" aria-label="${tr('Filter the records')}">
    <label><input type="checkbox" id="only" ${st.only ? 'checked' : ''}> ${tr('Only records that hold {day}', { day: words(st.day) })}</label><button class="btn" id="csv">${tr('Download these {n} rows as CSV', { n: rows.length })}</button>
    <span class="soft">${part.length < rows.length ? `<b>${tr('Rows {a} to {b} of {n} are on the page. Another day or a filter brings others; the CSV has them all.', { a: from + 1, b: from + part.length, n: rows.length })}</b> ` : ''}${tr('Click a heading to sort, a row to see that day on the map.')} ${CALENDAR}</span></div>
    <table class="ev"><thead><tr>${COLS.map(([k, t]) => `<th data-sort="${k}">${t}${key === k ? (dir > 0 ? ' ▲' : ' ▼') : ''}</th>`).join('')}</tr></thead><tbody>
    ${part.map((r, i) => `<tr data-row="${from + i}" class="${r.lo <= st.day && st.day <= r.hi ? 'on' : ''}"><td class="d"><i style="background:${color(r.id)}"></i>${esc(r.who)}</td><td>${r.n}</td><td class="d">${words(r.lo)}</td><td class="d">${words(r.hi)}</td>${HR ? `<td class="d">${r.h}</td>` : ''}<td>${esc(r.how)}</td><td>${esc(r.place)}</td><td>${esc(r.what)}</td><td>${esc(r.trust)}</td><td>${esc(r.source)}</td><td class="w"${r.lang ? ` lang="${r.lang}"` : ''}>${esc(r.words)}</td>${T.quote_note ? `<td class="w">${esc(r.tr)}</td>` : ''}</tr>`).join('')}
    </tbody></table>${rows.length ? '' : `<p class="soft">${tr('No record matches.')}</p>`}`
}
const shortSpan = (r) => { const a = r.day.slice(0, 4), b = r.end.slice(0, 4); return a !== b ? `${a} – ${b}` : r.day.slice(5, 7) === r.end.slice(5, 7) ? `${cap(monthName(+r.day.slice(5, 7)))} ${a}` : a }
function drawStory() {
  const others = st.who.filter((w) => w !== LEAD).flatMap((id) => person[id].seen.map((x) => ({ x, id }))).sort((a, b) => a.x.lo < b.x.lo ? -1 : 1)
  const other = ({ x, id }) => `<article class="other${x.lo <= st.day && st.day <= x.hi ? ' on' : ''}" data-day="${x.lo}" style="border-color:${color(id)}"><h3 style="color:${color(id)}">${esc(person[id].name)}<small>${esc(shortWhen(x.when))}${x.place ? ', ' + esc(x.place) : ''}</small></h3><p>${esc(cap(x.what))}.${x.quote ? ` <q dir="auto">${esc(x.quote)}</q>${T.quote_note ? ' ' + inEnglish(x.quote_tr) : ''} <span class="soft">${cite(x.src, x.where, x.source)}</span>` : ''}</p></article>`
  let h = '', k = 0
  const lead = st.who.includes(LEAD), inGroup = (s) => HR?.has(s.a) && HR.has(s.b)
  let told = '0000', year = 0
  const between = (to) => { if (!DI || !lead) return ''          // the stays of the diary up to a day, month by month
    const M = DI.months(told, to, inGroup), W = DI.spans.filter((r) => r.day >= told && r.day <= to); told = addDays(to, 1)
    return W.map((r) => `<p class="run"><b>${esc(shortSpan(r))}</b> <span class="jump" role="link" tabindex="0" data-day="${r.day}">${esc(r.place)}</span> <small>${tr('day not known')}</small></p>`).join('') + M.map((m) => { const head = m.year !== year ? `<h2>${m.year}</h2>` : ''; year = m.year
      return `${head}<p class="run"><b>${esc(cap(monthName(m.month)))} ${m.year}</b> ${m.stays.map((s) => `<span class="jump${s.a <= st.day && st.day <= s.b ? ' on' : ''}" role="link" tabindex="0" data-day="${s.a}">${esc(s.name)}</span>${s.days > 1 ? ` <small>${days(s.days)}</small>` : ''}`).join(' › ')}</p>` }).join('') }
  // where the stops lie years apart, the other records are told between them, and take the place of the line that says nothing joins the two
  let pend = '', loose = false
  const flush = (to) => { const mid = between(to); h += (mid && loose ? '' : pend) + mid; pend = '' }
  if (lead) for (const g of T.groups) {
    flush(addDays(stop[g.stops[0]].lo, -1))
    h += `<h2>${esc(g.title)}</h2>`
    g.stops.map((id) => stop[id]).forEach((s) => {
      if (HR && !OWN) { flush(addDays(s.lo, -1)); told = addDays(s.lo, 1) }
      while (k < others.length && others[k].x.lo < s.lo) h += other(others[k++])
      const why = s.why.find((w) => w.k === 'why'), end = s.why.find((w) => w.k === 'end'), nx = T.stops.find((t) => t.n === s.n + 1), l = s.n && nx && legOf[s.id + '>' + nx.id]
      h += `<article data-day="${s.lo}" class="${s.lo <= st.day && st.day <= s.hi && s.days <= 366 ? 'on' : ''}"><h3>${s.n ? `<span class="n">${s.n}</span>` : ''}${esc(s.title)}<small>${esc(shortWhen(s.when))}</small></h3><p>${esc(s.what)}</p>
        ${why && !why.silent ? `<p><b>${tr('Why:')}</b> ${esc(why.text)}</p>` : ''}${end && !end.silent ? `<p><b>How it ended:</b> ${esc(end.text)}</p>` : ''}${withHim(s)}</article>`
      if (l) { loose = !l.close; pend = `<p class="gap">${l.close && l.routes[0].travel ? (HR || HAN ? ((v) => OWN ? tr('Then to {place}: {long}, {time} by his own hours.', v) : tr('Then to {place}: {long}, {time}.', v))({ place: esc(nx.label), long: long(l.routes[0].travel), time: l.routes[0].travel.days_text }) : `Then to ${esc(nx.label)}: ${l.routes[0].travel.miles} miles, ${esc(l.routes[0].travel.days_text)} by the travel model${l.assumed ? ' (an assumed link)' : ''}.`) : tr('Nothing ties this to the next record: {why}.', { why: esc(l.gap_text) })}</p>`; if (!HR || OWN) { h += pend; pend = '' } }
    })
  }
  flush(LAST)
  while (k < others.length) h += other(others[k++])
  $('#story').innerHTML = `<div class="in">${asked()}<p class="soft">${tr('The records of the people followed, in the order of time. Each paragraph rests on the texts; open a day on the map to see the words. Click a paragraph to go to its day.')}</p>${h}</div>`
  $('#story .on')?.scrollIntoView({ block: 'center' })
}

// ---- the people bar ------------------------------------------------------------------------------------------------------------
function drawChips() {
  $('#chips').innerHTML = st.who.map((id) => `<span class="chip"><i style="background:${color(id)}"></i>${esc(person[id].name)}<button type="button" data-drop="${id}" title="${esc(tr('Stop following {name}', { name: person[id].name }))}" aria-label="${esc(tr('Stop following {name}', { name: person[id].name }))}">×</button></span>`).join('')
}
function drawDrop() {
  const q = $('#who').value, pool = T.people.filter((p) => !st.who.includes(p.id)), found = search(pool, q, 8), all = q.trim() ? search(pool, q).length : pool.length
  $('#drop').hidden = false
  const trails = elsewhere(q), land = !!q.trim() && countries(GREAT.people, q).length > 0          // a country was typed: its people come before those of this index
  $('#drop').innerHTML = (land ? trails.replace('class="others"', 'class="others top"') : '') + (st.who.length >= 4 ? `<p>${tr('Four people at most. Remove one with its × first.').replace(/^[^.]+\./, (m) => `<b>${m}</b>`)}</p>` : '')
    + found.map((p, i) => `<button type="button" data-add="${esc(p.id)}" class="${i === 0 && q.trim() ? 'first' : ''}"><b>${esc(p.name)}</b><small>${esc(p.role)}${p.also.length ? ` · ${tr('also {names}', { names: p.also.slice(0, 3).map(esc).join(', ') })}` : ''}</small><em>${HERE.own[p.id] ? `${records(greatOf(HERE.own[p.id]).stops)}<br>${tr('own trail')}` : `${records(p.seen.length)}<br>${tr('{n} placed', { n: p.seen.filter((x) => x.c).length })}`}</em></button>`).join('')
    + `<p>${q.trim() ? `${all === 1 ? tr('1 person matches “{q}”.', { q: esc(q.trim()) }) : tr('{n} people match “{q}”.', { n: all, q: esc(q.trim()) })}${HR || HAN ? '' : ' Æ, Ae and E, th and ð or þ, c and k are read as the same.'}` : tr('{n} people are in the index: {who}. Type a few letters.', { n: T.people.length, who: esc(T.index_note || 'kings, bishops, Danish leaders and his own men') })}${all ? '' : ' ' + tr('Nobody of that name is in the records used here.')}</p>` + (land ? '' : trails)
}
// the other great people, whose trails open by themselves: those whose name is typed, or a line that leads to all of them
function elsewhere(q) {
  const P = q.trim() ? pick(GREAT.people, { q }).filter((p) => p.id !== T.id) : []
  return `<div class="others">${P.length ? `<b>${tr('Open another trail')}</b>${P.map((p) => `<a href="day.html#trail=${p.id}">${esc(p.name)} <small>${esc(p.nations.join(', '))}, ${esc(p.years)}</small></a>`).join('')}` : ''}<a href="people.html#a=${T.id}">${tr('All the great people, by nation')} ›</a></div>`
}
async function addPerson(id) {
  if (st.who.length >= 4 || st.who.includes(id) || !person[id]) return
  $('#who').value = ''; $('#drop').hidden = true; await fetchOwn([id]); if (st.who.length >= 4 || st.who.includes(id)) return
  st.who.push(id); st.ctx = ''; drawChips(); render()
}

// ---- putting it together -------------------------------------------------------------------------------------------------------
function render() {
  if (HR && st.h == null && HR.has(st.day)) st.h = HR.first(st.day)
  writeHash()
  $('#date').value = words(st.day); $('#date').removeAttribute('aria-invalid')
  for (const b of document.querySelectorAll('#views button')) b.setAttribute('aria-selected', b.dataset.view === st.view)
  for (const b of document.querySelectorAll('#zoom button')) b.setAttribute('aria-selected', b.dataset.zoom === st.zoom)
  $('#table').hidden = st.view !== 'table'; $('#story').hidden = st.view !== 'story'; $('#card').hidden = !['map', 'finds'].includes(st.view)
  drawBand()
  const R = reading(st.day)
  if (st.view === 'map') { drawCard(R); drawMap(R); if (st.who.includes(LEAD)) drawHour() } else if (st.view === 'finds') drawFinds(); else if (st.view === 'table') drawTable(); else drawStory()
  if (FI && ['map', 'finds'].includes(st.view)) drawFindsMap()
  window._day = { ready: mapReady, st, map, R, marks }
}
function setDay(iso, h = null) { st.day = clamp(iso); st.h = h; render() }
// The hours of a day run by themselves too, on into the next day while his way goes on.
const nextMinute = () => { if (st.h != null && st.h + 4 <= 1440 && HR.has(st.day)) return setHour(st.h + 4, 1.99); const nx = addDays(st.day, 1); if (HR.has(nx) && HR.runs.some((r) => r.from < dayNo(nx) * 1440 && dayNo(nx) * 1440 < r.to)) setDay(nx, 0); else play(false) }
function play(on) {
  clearInterval(st.timer); st.timer = null
  if (on && st.zoom === 'hours') { if (!HR.has(st.day) || st.h >= 1436) return $('#play').textContent = tr('▶ Play'); st.timer = setInterval(nextMinute, 80); $('#play').textContent = tr('❚❚ Pause'); return }
  if (on) st.timer = setInterval(() => { const nx = addDays(st.day, { life: 61, year: 5, months: 1, days: 1 }[st.zoom]); if (nx > LAST) play(false); else setDay(nx) }, st.zoom === 'days' ? 1000 : 480)
  $('#play').textContent = on ? tr('❚❚ Pause') : tr('▶ Play')
}
function record(dir) {
  const los = [...new Set(st.who.flatMap((id) => person[id].seen.map((x) => x.lo)))].sort()
  const to = dir < 0 ? los.filter((d) => d < st.day).at(-1) : los.find((d) => d > st.day)
  const near = DI && st.who.includes(LEAD) ? DI[dir < 0 ? 'before' : 'after'](st.day) : null, first = [to, near].filter(Boolean).sort().at(dir < 0 ? -1 : 0)
  if (first) setDay(first)
}

$('#who').addEventListener('input', drawDrop); $('#who').addEventListener('focus', drawDrop)
$('#who').addEventListener('keydown', (e) => { if (e.key === 'Enter') { const a = $('#drop .others.top a'), b = $('#drop [data-add]'); if (a) a.click(); else if (b) addPerson(b.dataset.add); else $('#drop .others a')?.click() } else if (e.key === 'Escape') { $('#drop').hidden = true; e.target.blur() } })
document.addEventListener('click', (e) => {
  const d = e.target.closest('[data-add],[data-drop],[data-find],[data-view],[data-zoom],[data-go],[data-step],[data-day],[data-open],[data-openleg],[data-sort],[data-row],[data-lang],[data-hour],#play,#csv')?.dataset, id = e.target.closest('#play,#csv')?.id
  if (!e.target.closest('.q')) $('#drop').hidden = true
  if (id === 'play') return play(!st.timer)
  if (id === 'csv') { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob(['\ufeff' + toCsv([COLS.map((c) => c[1]), ...st.rows.map((r) => COLS.map(([k]) => k === 'lo' || k === 'hi' ? realDay(r[k]) : r[k]))])], { type: 'text/csv' })); a.download = `evidence-${st.who.join('-')}.csv`; a.click(); return }
  if (!d) return
  if (d.lang) { if (d.lang !== LANG) { kept(d.lang); history.replaceState(null, '', location.hash.replace(/lang=\w+/, 'lang=' + d.lang)); location.reload() } }
  else if (d.hour) { play(false); setHour(Number(d.hour)) }
  else if (d.add) addPerson(d.add)
  else if (d.drop) { st.who = st.who.filter((w) => w !== d.drop); delete st.colors[d.drop]; if (!st.who.length) st.who = [LEAD]; st.ctx = ''; drawChips(); render() }
  else if (d.find) chooseFind(d.find)
  else if (d.view) { st.view = d.view; st.ctx = ''; shownFind = null; $('#card').scrollTop = 0; render(); if (['map', 'finds'].includes(d.view)) map.resize() }
  else if (d.zoom) { st.zoom = d.zoom; st.win = null; play(false); render() }
  else if (d.go) record(d.go === 'prev' ? -1 : 1)
  else if (d.step) setDay(addDays(st.day, Number(d.step)))
  else if (d.sort) { st.sort = [d.sort, st.sort[0] === d.sort ? -st.sort[1] : 1]; drawTable() }
  else if (d.row) { st.view = 'map'; st.ctx = ''; setDay(st.rows[Number(d.row)].lo, st.rows[Number(d.row)].u) }
  else if (d.day) { if (['story', 'finds'].includes(st.view)) { st.view = 'map'; st.ctx = ''; $('#card').scrollTop = 0 } setDay(d.day) }
  else if (d.open || d.openleg) { const b = $(d.open ? `#card [data-block="${d.open}"]` : `#card [data-leg="${d.openleg}"]`); if (b) { b.open = true; b.scrollIntoView({ block: 'nearest', behavior: 'smooth' }) } }
})
$('#table').addEventListener('input', (e) => { if (e.target.id === 'tf') { st.filter = e.target.value; const at = e.target.selectionStart; drawTable(); $('#tf').focus(); $('#tf').setSelectionRange(at, at) } else if (e.target.id === 'only') { st.only = e.target.checked; drawTable() } })
$('#date').addEventListener('change', (e) => { const d = parseDay(e.target.value); if (d) setDay(d); else { e.target.setAttribute('aria-invalid', 'true'); e.target.title = tr('Type a day such as {examples}', { examples: dayExamples(START.day) }) } })
$('#date').addEventListener('keydown', (e) => { if (e.key === 'Enter') e.target.blur() })
$('#card').addEventListener('mouseover', (e) => { const k = e.target.closest('[data-hl]')?.dataset.hl; if (!k || !mapReady) return
  const [leg, i] = k.split(':'), d = T.legs.find((l) => l.id === leg).routes[0].travel.directions[Number(i)]
  map.getSource('hl').setData(fc([{ type: 'Feature', geometry: { type: 'LineString', coordinates: d.coords }, properties: {} }])) })
$('#card').addEventListener('mouseout', (e) => { if (e.target.closest('[data-hl]') && mapReady) map.getSource('hl').setData(fc([])) })
$('#card').addEventListener('input', (e) => { if (e.target.id === 'hour') { play(false); setHour(+e.target.value, Math.abs(e.target.value - st.h) > 3 ? 3 : 0) } })
const tl = $('#tl')
tl.addEventListener('pointerdown', (e) => { tl.setPointerCapture(e.pointerId); st.hold = true; play(false); pickFromBand(e) })
tl.addEventListener('pointermove', (e) => { if (st.hold) pickFromBand(e) })
for (const ev of ['pointerup', 'pointercancel']) tl.addEventListener(ev, () => { st.hold = false })
document.addEventListener('keydown', (e) => {
  if (e.target.matches('input,textarea')) return
  if (e.key === 'Enter' && e.target.matches('.jump')) return e.target.click()
  if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') { e.preventDefault(); setDay(addDays(st.day, (e.key === 'ArrowLeft' ? -1 : 1) * (e.shiftKey ? 7 : 1))) }
  else if (e.key === ' ') { e.preventDefault(); play(!st.timer) }
})
window.addEventListener('resize', () => { drawBand(); if (mapReady) placeLabels() })
window.addEventListener('hashchange', async () => { if (otherTrail(location.hash, T.id)) return location.reload(); if (LANGS && (askedLanguage(location.hash) || LANG) !== LANG) return location.reload(); readHash(); await fetchOwn(st.who); st.ctx = ''; drawChips(); render() })
if (!NOT_ASKED) readHash()          // the day and the people of an address that asks for another trail are not read against this one
await fetchOwn(st.who)
drawChips(); render()
