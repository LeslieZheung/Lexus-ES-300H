import { PAINT, TRIM, AMB, VIEW, INSIDE, SPOT, TAG, SPEC } from './data.js'

// 版面照 Lexus 官網的語彙：寬字距文字導覽、選取底線、直角細框按鈕、大量留白
const el = (t, c, h) => { const e = document.createElement(t); if (c) e.className = c; if (h != null) e.textContent = h; return e }
const DR = ['左前門', '右前門', '左後門', '右後門']
export function buildUI(S, act) {
  const top = document.querySelector('#top'), card = document.querySelector('#card'), hint = document.querySelector('#hint'), syncs = []
  const bar = el('div', 'bar'), brand = el('div', 'brand'), nav = el('nav'), all = el('button', 'btn', '全景'), panel = el('div', 'panel'), inn = el('div', 'inn')
  brand.append(el('b', '', 'ES 300h'), el('span', '', '頂級版')); nav.setAttribute('aria-label', '操控分類')
  all.onclick = () => { act.go('全車'); show(null) }
  bar.append(brand, nav, all); panel.append(inn); top.append(bar, panel)

  // ---- 元件 ----
  const press = (b, on) => syncs.push(() => b.setAttribute('aria-pressed', !!on()))
  const link = (t, f, on) => { const b = el('button', 'lk', t); b.onclick = f; if (on) press(b, on); return b }
  const btn = (t, f, on) => { const b = el('button', 'btn sm', t); b.onclick = f; if (on) press(b, on); return b }
  const group = (t, ...c) => { const g = el('section', 'g'); if (t) g.append(el('h3', '', t)); const r = el('div', 'row'); r.append(...c); g.append(r); return g }
  const swatch = (n, bg, f, on) => { const b = el('button', 'sw'), i = el('i'); i.style.background = bg; b.append(i, el('span', '', n)); b.onclick = f; press(b, on); return b }
  const slider = (n, k) => {
    const l = el('label', 'sl'), i = el('input'), o = el('output'); i.type = 'range'; i.min = 0; i.max = 150; i.step = 5; i.oninput = () => act.light(k, i.value)
    l.append(el('span', '', n), i, o); syncs.push(() => { i.value = S[k]; i.style.setProperty('--v', S[k] / 1.5 + '%'); o.textContent = Math.round(S[k]) + '%' }); return l
  }
  const views = o => Object.keys(o).map(n => link(n, () => act.go(n), () => S.view === n))
  const rgb = a => `rgb(${a.join()})`
  const spec = () => { const d = el('div', 'spec'); for (const [t, x] of SPEC) { const s = el('section'); s.append(el('h4', '', t), el('p', '', x)); d.append(s) } return d }

  const TAB = {
    外觀: () => [group('視角', ...views(VIEW))],
    內裝: () => [group('座艙視角', ...views(INSIDE)), group('內裝色系', ...TRIM.map((p, i) => swatch(p[0], rgb(p[1]), () => act.trim(i), () => S.trim === i))),
      group('情境氛圍燈', ...AMB.map((p, i) => swatch(p[0], rgb(p[1].map(v => Math.round(255 * v ** .45))), () => act.amb(i), () => S.ambOn && S.amb === i)), swatch('關閉', 'transparent', () => act.amb(-1), () => !S.ambOn))],
    車庫: () => [group('換個位置，看車身光影', ...views(SPOT), btn('自動巡禮', () => act.tour(), () => S.tour))],
    車色: () => [group('外觀色系', ...PAINT.map((p, i) => swatch(p[0], rgb(p[2]), () => act.paint(i), () => S.paint === i)))],
    開啟: () => [group('車門', link('全部', () => act.doors(DR.every(d => S.open[d].goal) ? 0 : 1), () => DR.every(d => S.open[d].goal)), ...DR.map(d => link(d, () => act.toggle(d), () => S.open[d].goal))),
      group('車尾與車頂', link('行李廂', () => act.toggle('尾蓋'), () => S.open.尾蓋.goal), link('天窗', () => act.toggle('天窗'), () => S.open.天窗.goal))],
    燈光: () => [group('車輛', link('頭燈', () => act.lamp('head'), () => S.head), link('尾燈', () => act.lamp('tail'), () => S.tail), link('車室燈', () => act.lamp('cabinLight'), () => S.cabinLight)),
      group('線燈色溫', link('暖光', () => act.warm(true), () => S.warm), link('白光', () => act.warm(false), () => !S.warm)), group('車庫亮度', slider('嵌燈', 'down'), slider('線燈', 'strip'))],
    規格: () => [spec()],
    設定: () => [group('部位標籤', link('全部', () => act.tags(!S.tags), () => S.tags), ...TAG.map(t => link(t[0], () => act.tag(t[0]), () => S.tags && !S.tagOff.has(t[0])))),
      group('畫質', ...[['自動', 'auto'], ['高', 'high'], ['省電', 'low']].map(([n, q]) => link(n, () => act.quality(q), () => S.quality === q)))],
  }
  let cur = null
  const tabs = {}, pages = {}
  for (const [n, f] of Object.entries(TAB)) {
    const b = tabs[n] = el('button', 'tab', n), p = pages[n] = el('div', 'page'); p.append(...f()); p.hidden = true; inn.append(p)
    b.setAttribute('aria-expanded', 'false'); b.onclick = () => show(cur === n ? null : n); nav.append(b)
  }
  function show(n) {
    if (n) for (const k in pages) pages[k].hidden = k !== n
    for (const k in tabs) tabs[k].setAttribute('aria-expanded', String(k === n))
    cur = n; top.classList.toggle('open', !!n); panel.inert = !n
    if (n) { inn.scrollTop = 0; tabs[n].scrollIntoView({ block: 'nearest', inline: 'center' }) }
    act.wake(900)
  }
  // ---- 部位說明 ----
  const hide = () => { card.hidden = true }
  const open = (t, p) => {
    const x = el('button', 'cx', '✕'); x.setAttribute('aria-label', '關閉說明'); x.onclick = hide
    card.replaceChildren(el('b', '', t), el('p', '', p), x); card.hidden = false
  }
  panel.inert = true
  hint.textContent = matchMedia('(pointer: coarse)').matches ? '單指旋轉　兩指縮放　點兩下靠近看' : '拖曳旋轉　滾輪縮放　點兩下靠近看'
  hint.classList.add('on'); setTimeout(() => hint.classList.remove('on'), 6000)
  return {
    sync: () => syncs.forEach(f => f()), bottom: () => top.getBoundingClientRect().bottom,
    card: (c, keep) => { if (c) open(...c); else if (!keep) hide() },
    escape: () => { if (!card.hidden) hide(); else show(null) }, show,
  }
}
