// What the sea page shows for an age, kept apart from the map and the page so that it can be tested without a browser.
// Tests: tests/js/sealogic.test.mjs

const VIEWS = ['map', 'compare']

// the address of the page: #era=roman&sel=x:c54&view=compare
export function readHash(hash) {
  const p = new URLSearchParams(String(hash || '').replace(/^#/, ''))
  return { era: p.get('era') || 'all', sel: p.get('sel') || null, view: VIEWS.includes(p.get('view')) ? p.get('view') : 'map' }
}

export function writeHash(st) {
  const parts = []
  if (st.era && st.era !== 'all') parts.push(`era=${encodeURIComponent(st.era)}`)
  if (st.sel) parts.push(`sel=${encodeURIComponent(st.sel).replace(/%3A/g, ':')}`)
  if (st.view && st.view !== 'map') parts.push(`view=${st.view}`)
  return parts.length ? `#${parts.join('&')}` : ''
}

// The state read from an address, made to agree with what the page has: an age it does not have becomes all ages, a crossing it
// does not have is not chosen, and one age gives way to the age of the crossing chosen. eras: the ids of the ages; cross: id -> crossing.
export function settle(st, eras, cross) {
  const out = { ...st, era: st.era === 'all' || eras.includes(st.era) ? st.era : 'all' }
  if (out.sel?.startsWith('x:')) {
    const c = cross[out.sel.slice(2)]
    if (!c) out.sel = null
    else if (out.era !== 'all') out.era = c.era
  }
  return out
}

export const inAge = (items, era) => era === 'all' ? items : items.filter((x) => x.era === era)
export const havenShown = (h, era) => era === 'all' || h.eras.includes(era)
export const havenName = (h, era) => (era !== 'all' && h.ages[era]?.on_map) || h.label      // the old name is printed only where the hand file gives one for the map

// the two havens of a way, in either order; a way with an end that is not a haven of the page is known by its own label
const pair = (l) => l.a && l.b ? [l.a, l.b].sort().join('|') : `label:${l.label}`

// one bar for each way drawn in an age, the shortest first; crossings drawn on the same way share a bar
export function bars(crossings, eras) {
  const out = []
  for (const era of eras) {
    const seen = new Map()
    for (const c of crossings.filter((x) => x.era === era)) {
      for (const l of c.lines) {
        if (l.along) continue
        const k = `${pair(l)}|${l.kind}`
        if (!seen.has(k)) seen.set(k, { era, label: l.label, nm: l.nm, kind: l.kind, ids: [] })
        seen.get(k).ids.push(c.id)
      }
    }
    out.push(...[...seen.values()].sort((a, b) => a.nm - b.nm))
  }
  return out
}

// the other crossings of the same age drawn on a way of this one
export function sameWay(crossings, c) {
  const mine = new Set(c.lines.filter((l) => !l.along).map(pair))
  return crossings.filter((x) => x.id !== c.id && x.era === c.era && x.lines.some((l) => !l.along && mine.has(pair(l))))
}

// a click on a way that several crossings share: the one after the crossing now chosen, the first when none of them is
export const nextOnWay = (ids, now) => ids[(ids.indexOf(now) + 1) % ids.length]

// a click near several markers: the key of the one whose centre is nearest. marks: [{ key, x, y }] in pixels of the map
export function nearest(marks, point) {
  let best = null, least = Infinity
  for (const m of marks) {
    const d = (m.x - point.x) ** 2 + (m.y - point.y) ** 2
    if (d < least) { least = d; best = m.key }
  }
  return best
}

export const yearWords = (y) => y < 0 ? `${-Math.trunc(y)} BC` : y < 500 ? `AD ${Math.trunc(y)}` : String(Math.trunc(y))
