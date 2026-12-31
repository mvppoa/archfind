// The search box for the great people: type a name, a country, or both. Empty, it offers the countries. The reckoning is in people.mjs (pick, countries).
import { pick, countries, byNation } from './people.mjs'
import { tr } from './lang.mjs'
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]))

export function finder(input, list, { people, nations, href, now = () => null }) {
  let at = -1
  const row = (p) => `<a role="option" id="f-${p.id}" href="${esc(href(p))}"${p.id === now() ? ' aria-current="true"' : ''}><b>${esc(p.name)}</b><span>${esc(p.years)}</span><small>${esc(p.nations.join(', '))}: ${esc(p.role)}</small></a>`
  const open = (on) => { list.hidden = !on; input.setAttribute('aria-expanded', on); if (!on) { at = -1; input.removeAttribute('aria-activedescendant') } }
  const rows = () => [...list.querySelectorAll('[role=option]')]
  const mark = (i) => { const r = rows(); at = r.length ? (i + r.length) % r.length : -1; r.forEach((e, k) => e.classList.toggle('on', k === at)); if (at >= 0) { r[at].scrollIntoView({ block: 'nearest' }); input.setAttribute('aria-activedescendant', r[at].id) } }
  function draw() {
    const q = input.value.trim(), found = q ? pick(people, { q }) : [], land = q ? countries(people, q)[0] : null, mine = land ? found.filter((p) => p.nations.includes(land)) : [], rest = found.filter((p) => !mine.includes(p)), first = mine.length && found[0] === mine[0]
    const group = (title, l) => l.length ? `<h3>${esc(title)} <i>${l.length}</i></h3>${l.map(row).join('')}` : ''
    const by = (l) => byNation(l).map((g) => group(g.nation, g.people)).join('')
    list.innerHTML = !q ? `<h3>${tr('Choose a country, or type a name')}</h3><div class="lands">${nations.map((n) => `<button type="button" data-land="${esc(n.name)}">${esc(n.name)} <i>${n.n}</i></button>`).join('')}</div>`
      : !found.length ? `<p>${tr('Nobody here is called “{q}”. Try another spelling or a country.', { q: esc(q) })}</p>`
        : land && first ? group(land, mine) + by(rest) : found.length > 12 && land ? group(tr('By name'), rest) + group(land, mine) : found.map(row).join('')
    open(true); list.scrollTop = 0; if (q && found.length) mark(0)
  }
  input.setAttribute('role', 'combobox'); input.setAttribute('aria-expanded', 'false'); input.setAttribute('aria-controls', list.id); list.setAttribute('role', 'listbox')
  input.addEventListener('input', draw); input.addEventListener('focus', draw); input.addEventListener('click', () => { if (list.hidden) draw() })
  input.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); if (list.hidden) draw(); else mark(at < 0 && e.key === 'ArrowUp' ? -1 : at + (e.key === 'ArrowDown' ? 1 : -1)) }
    else if (e.key === 'Enter') { e.preventDefault(); rows()[at]?.click() } else if (e.key === 'Escape') { open(false); input.blur() }
  })
  list.addEventListener('mousedown', (e) => { if (e.target.closest('button')) e.preventDefault() })          // the box keeps the keyboard
  list.addEventListener('click', (e) => { const l = e.target.closest('[data-land]'); if (l) { input.value = l.dataset.land; draw() } else if (e.target.closest('a') && !e.ctrlKey && !e.metaKey && !e.shiftKey) { input.value = ''; open(false); input.blur() } })
  document.addEventListener('pointerdown', (e) => { if (!list.contains(e.target) && e.target !== input) open(false) })
  input.addEventListener('blur', () => setTimeout(() => { if (!list.contains(document.activeElement) && document.activeElement !== input) open(false) }, 150))
}
