
const VIEWS = ['map', 'compare']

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
export const havenName = (h, era) => (era !== 'all' && h.ages[era]?.on_map) || h.label

const pair = (l) => l.a && l.b ? [l.a, l.b].sort().join('|') : `label:${l.label}`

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

export function sameWay(crossings, c) {
  const mine = new Set(c.lines.filter((l) => !l.along).map(pair))
  return crossings.filter((x) => x.id !== c.id && x.era === c.era && x.lines.some((l) => !l.along && mine.has(pair(l))))
}

export const nextOnWay = (ids, now) => ids[(ids.indexOf(now) + 1) % ids.length]

export function nearest(marks, point) {
  let best = null, least = Infinity
  for (const m of marks) {
    const d = (m.x - point.x) ** 2 + (m.y - point.y) ** 2
    if (d < least) { least = d; best = m.key }
  }
  return best
}

export const yearWords = (y) => y < 0 ? `${-Math.trunc(y)} BC` : y < 500 ? `AD ${Math.trunc(y)}` : String(Math.trunc(y))
