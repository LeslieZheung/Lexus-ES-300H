import * as T from 'three'
import { make, floorMat, seams, U, WARM, WHITE, ROOM } from './materials.js'
import { PAINT, TRIM, AMB, VIEW, INSIDE, SPOT, TOUR, TAG } from './data.js'
import { buildUI } from './ui.js'

const $ = s => document.querySelector(s), canvas = $('#c')
const REDUCE = matchMedia('(prefers-reduced-motion: reduce)').matches
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), lerp = (a, b, t) => a + (b - a) * t
const fail = m => { $('#lt').textContent = m; $('.ring').style.display = 'none' }
const B = p => new T.Vector3(p[0], p[2], -p[1])                    // Blender → three 座標
const AX = ['左前門', '右前門', '左後門', '右後門', '尾蓋']

async function bytes() {
  const s = $('#model').textContent.trim(); $('#model').remove()
  let u
  if (Uint8Array.fromBase64) u = Uint8Array.fromBase64(s)
  else { const b = atob(s); u = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i) }
  return new Response(new Blob([u]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
}

async function textures(renderer) {
  const j = JSON.parse($('#img').textContent), out = {}
  $('#img').remove()
  await Promise.all(Object.entries(j).map(([k, u]) => new Promise((ok, no) => {
    const im = new Image()
    im.onload = () => {
      const t = out[k] = new T.Texture(im)
      if (!['floorlit', 'perf', 'door', 'weave', 'laser'].includes(k)) t.colorSpace = T.SRGBColorSpace
      if (!['floorlit', 'screen', 'cluster', 'door'].includes(k)) t.wrapS = t.wrapT = T.RepeatWrapping
      t.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy()); t.needsUpdate = true; ok()
    }
    im.onerror = () => no(new Error('貼圖讀取失敗：' + k)); im.src = u
  })))
  return out
}

async function main() {
  if (typeof DecompressionStream === 'undefined') return fail('這個瀏覽器版本太舊，請改用最新版的 Chrome、Edge 或 Safari 開啟。')
  let renderer
  try { renderer = new T.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' }) }
  catch { return fail('這台裝置的瀏覽器沒有開啟 3D 顯示（WebGL2），請換一個瀏覽器或開啟硬體加速。') }
  renderer.toneMapping = T.AgXToneMapping; renderer.toneMappingExposure = 1.12
  const scene = new T.Scene(), garage = new T.Group(), car = new T.Group(), cabin = new T.Group()
  scene.background = new T.Color(.004, .004, .004)
  for (const g of [garage, car]) { g.rotation.x = -Math.PI / 2; scene.add(g) }
  car.add(cabin)
  const meta = JSON.parse($('#meta').textContent), [tex, buf] = await Promise.all([textures(renderer), bytes()])

  // ---------- 模型 ----------
  const pivot = {}, open = {}
  for (const [k, p] of Object.entries(meta.pivots)) {
    const g = pivot[k] = new T.Group(); g.position.set(...p); g.userData.home = g.position.clone()
    open[k] = { value: 0, goal: 0 }; car.add(g)
  }
  const mats = {}, cache = {}, CABIN = /^(皮革|皮革打洞|縫線|門飾板|內裝|方向盤皮|鞍座灰|儀表|格紋|安全帶|深銀|頂篷|地毯|飾板|氛圍燈|螢幕|標示藍|警示紅|照後鏡面)/
  let floor
  for (const g of meta.groups) {
    const geo = new T.BufferGeometry(), n = g.n, q = new Uint16Array(buf, g.p, n * 4), pos = new Float32Array(n * 3)
    for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) pos[i * 3 + k] = g.lo[k] + q[i * 4 + k] / 65535 * g.sz[k]
    geo.setAttribute('position', new T.BufferAttribute(pos, 3))
    geo.setAttribute('normal', new T.InterleavedBufferAttribute(new T.InterleavedBuffer(new (g.hn ? Int16Array : Int8Array)(buf, g.nr, n * 4), 4), 3, 0, true))
    if (g.uv !== undefined) {
      const s = new Uint16Array(buf, g.uv, n * 2), uv = new Float32Array(n * 2)
      for (let i = 0; i < n; i++) for (let k = 0; k < 2; k++) uv[i * 2 + k] = g.ul[k] + s[i * 2 + k] / 65535 * g.us[k]
      geo.setAttribute('uv', new T.BufferAttribute(uv, 2))
    }
    geo.setAttribute('l0', new T.BufferAttribute(new Uint8Array(buf, g.l0, n * 4), 4, true))
    geo.setAttribute('l1', new T.BufferAttribute(new Uint8Array(buf, g.l1, n * 4), 4, true))
    geo.setIndex(new T.BufferAttribute(g.w === 2 ? new Uint16Array(buf, g.i, g.c) : new Uint32Array(buf, g.i, g.c), 1))
    const own = AX.includes(g.ax), body = g.ax === '車身', key = g.mat + (own ? g.ax : body ? '身' : '')
    let m
    if (g.mat === '地坪') m = floor = floorMat(tex, meta.scale)
    else if (g.mat === '線燈' || g.mat === '嵌燈面') m = cache[g.mat] ||= new T.MeshBasicMaterial({ color: 0xffffff })
    else m = cache[key] ||= make(g.mat, tex, { self: own ? open[g.ax] : null, body, scale: meta.scale })
    ;(mats[g.mat] ||= new Set()).add(m)
    const o = new T.Mesh(geo, m), isCab = CABIN.test(g.mat)
    o.name = g.ax + '/' + g.mat; o.frustumCulled = g.ax !== '車庫'
    if (m.transparent) o.renderOrder = g.mat === '燈罩' ? 1 : 2
    if (g.ax === '車庫') garage.add(o)
    else if (pivot[g.ax]) pivot[g.ax].add(o)
    else (isCab ? cabin : car).add(o)
    if (isCab) o.userData.cab = true
  }
  for (const [ax, o] of seams(meta.seams, U)) (pivot[ax] || car).add(o)
  const each = (n, f) => mats[n]?.forEach(f)
  const strip = [...mats.線燈][0], lamp = [...mats.嵌燈面][0]

  // ---------- 環境倒影：從車子的位置把車庫拍成立方圖 ----------
  const pm = new T.PMREMGenerator(renderer)
  let env = null
  const glow = capture => {                                        // 倒影裡的燈要比眼睛直接看到的亮，才會像真的
    strip.color.copy(U.uStripCol.value).multiplyScalar((capture ? 5 : 2.6) * U.uStrip.value / 2.6)
    lamp.color.setRGB(1, .965, .91).multiplyScalar((capture ? 2.4 : 3.2) * Math.min(1.3, U.uDown.value))
  }
  const soft = new T.Group(), softMat = new T.ShaderMaterial({ transparent: true, depthWrite: false, side: T.DoubleSide, uniforms: { k: { value: 1 } }, vertexShader: 'varying vec2 q; void main(){ q=uv*2.-1.; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: 'varying vec2 q; uniform float k; void main(){ vec2 e=smoothstep(vec2(1.),vec2(.25,.62),abs(q.yx)); gl_FragColor=vec4(vec3(1.,.985,.96)*k,e.x*e.y); }' })
  for (const [x, z, l, w] of [[-.1, 0, 9.4, 1.5], [-.1, 3.35, 10.4, .62], [-.1, -3.35, 10.4, .62]]) {
    const o = new T.Mesh(new T.PlaneGeometry(l, w), softMat); o.rotation.x = Math.PI / 2; o.position.set(x, ROOM.H - .06, z); soft.add(o)
  }
  soft.visible = false; scene.add(soft)
  function capture() {
    soft.visible = true; softMat.uniforms.k.value = 3.4 * Math.min(1.3, U.uDown.value)
    car.visible = false; floor.uniforms.uR.value = 0; glow(true)
    const e = pm.fromScene(scene, 0, .05, 40, { size: 512, position: new T.Vector3(0, .95, 0) })
    glow(false); soft.visible = false; car.visible = true; floor.uniforms.uR.value = Q.refl ? 1 : 0
    scene.environment = e.texture; env?.dispose(); env = e
  }
  let capT = 0
  const recapture = () => { clearTimeout(capT); glow(false); capT = setTimeout(() => { capture(); wake() }, 90) }

  // ---------- 地板鏡射 ----------
  const rt = new T.WebGLRenderTarget(512, 288, { type: T.HalfFloatType, generateMipmaps: true, minFilter: T.LinearMipmapLinearFilter, magFilter: T.LinearFilter })
  const vc = new T.PerspectiveCamera(), bias = new T.Matrix4().set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1)
  floor.uniforms.refl.value = rt.texture
  const floorMesh = garage.children.find(o => o.material === floor)
  function mirror() {
    const l = new T.Vector3(0, 0, -1).applyQuaternion(cam.quaternion)
    vc.position.set(cam.position.x, -cam.position.y, cam.position.z); vc.up.set(0, 1, 0)
    vc.lookAt(vc.position.x + l.x, vc.position.y - l.y, vc.position.z + l.z)
    vc.projectionMatrix.copy(cam.projectionMatrix); vc.updateMatrixWorld()
    // 從地面下往上看：上下顛倒的正常畫面，再由投影矩陣對回地面
    floor.uniforms.tm.value.copy(bias).multiply(vc.projectionMatrix).multiply(vc.matrixWorldInverse)
    floorMesh.visible = false; cabin.visible = false
    renderer.setRenderTarget(rt); renderer.clear(); renderer.render(scene, vc); renderer.setRenderTarget(null)
    floorMesh.visible = true; cabin.visible = true
  }

  // ---------- 相機 ----------
  const cam = new T.PerspectiveCamera(33, 1, .03, 40)
  const parse = (v, inside) => {
    const p = B(v.p), t = B(v.t), d = p.clone().sub(t), r = d.length()
    return { inside, tgt: inside ? p : t, yaw: Math.atan2(d.z, d.x), pitch: Math.asin(d.y / r), dist: r, fov: v.f }
  }
  const cur = parse(VIEW.全車), goal = { ...cur, tgt: cur.tgt.clone() }
  let tween = null, auto = null, aspect = 1, until = 0, shift = 0
  const wake = (ms = 700) => { until = Math.max(until, performance.now() + ms) }
  // 直立螢幕：車外視角把左右拍寬到整台車入鏡；車內只放寬一部分，免得變形
  const wide = (f, inside) => { const k = clamp(1.5 / aspect, 1, inside ? 2.05 : 3.3); return 2 * Math.atan(Math.tan(f * Math.PI / 360) * (1 + (k - 1) * (inside ? .72 : .88))) * 180 / Math.PI }
  const off = (y, p) => new T.Vector3(Math.cos(p) * Math.cos(y), Math.sin(p), Math.cos(p) * Math.sin(y))
  function room(t, o, d) {                                         // 相機不會穿出牆外
    let m = d
    const lim = [[ROOM.X0 + .3, ROOM.X1 - .3], [.16, ROOM.H - .32], [-ROOM.Y + .3, ROOM.Y - .3]]
    ;['x', 'y', 'z'].forEach((k, i) => { if (o[k] > 1e-4) m = Math.min(m, (lim[i][1] - t[k]) / o[k]); if (o[k] < -1e-4) m = Math.min(m, (lim[i][0] - t[k]) / o[k]) })
    return Math.max(.5, m)
  }
  const veil = $('#veil')
  function go(name, slow) {
    const v = [VIEW, SPOT, INSIDE].find(o => Object.hasOwn(o, name))?.[name]
    if (!v) return false
    const g = parse(v, !!INSIDE[name])
    S.view = name; ui.sync()
    const jump = g.inside || cur.inside
    if (jump) {
      veil.classList.add('on'); tween = null
      setTimeout(() => { Object.assign(cur, g, { tgt: g.tgt.clone() }); Object.assign(goal, g, { tgt: g.tgt.clone() }); veil.classList.remove('on'); ui.card(null, true); wake() }, REDUCE ? 10 : 230)
    } else {
      const from = { ...cur, tgt: cur.tgt.clone() }
      from.yaw = g.yaw + ((from.yaw - g.yaw + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI
      tween = { from, to: g, t: 0, d: REDUCE ? .01 : slow || 1.5 }
      Object.assign(goal, g, { tgt: g.tgt.clone() })
    }
    wake(2000); return true
  }
  function place() {
    const o = off(cur.yaw, cur.pitch)
    if (cur.inside) { cam.position.copy(cur.tgt); cam.lookAt(cur.tgt.clone().sub(o)) }
    else { cam.position.copy(cur.tgt).addScaledVector(o, room(cur.tgt, o, cur.dist)); cam.lookAt(cur.tgt) }
    cam.fov = clamp(cur.inside && aspect >= 1 ? cur.fov : wide(cur.fov, cur.inside), 12, 96)
    cam.setViewOffset(innerWidth, innerHeight, 0, -shift, innerWidth, innerHeight); cam.updateProjectionMatrix(); cam.updateMatrixWorld(); U.uPx.value.set(renderer.domElement.width, renderer.domElement.height)
  }

  // ---------- 操作 ----------
  const pt = new Map()
  let moved = 0, pinch = 0, mid = null
  const stopAuto = () => { if (auto) { auto = null; S.tour = false; ui.sync() } }
  const grab = () => { if (tween) { Object.assign(goal, cur, { tgt: cur.tgt.clone() }); tween = null } stopAuto(); wake() }
  const zoom = k => { if (goal.inside) goal.fov = clamp(goal.fov * k, 24, 88); else goal.dist = clamp(Math.min(goal.dist, room(goal.tgt, off(goal.yaw, goal.pitch), 99)) * k, 1.15, 7.2) }
  const turn = (dx, dy) => { const s = goal.inside ? -.0042 * goal.fov / 60 : .0052; goal.yaw += dx * s; goal.pitch = clamp(goal.pitch + dy * s, goal.inside ? -1.35 : -.05, goal.inside ? 1.35 : 1.35) }
  function pan(dx, dy) {
    if (goal.inside) return turn(dx, dy)
    const k = goal.dist * .0011, r = new T.Vector3(1, 0, 0).applyQuaternion(cam.quaternion), u = new T.Vector3(0, 1, 0).applyQuaternion(cam.quaternion)
    goal.tgt.addScaledVector(r, -dx * k).addScaledVector(u, dy * k)
    goal.tgt.set(clamp(goal.tgt.x, -3.2, 3.2), clamp(goal.tgt.y, .25, 1.8), clamp(goal.tgt.z, -1.8, 1.8))
  }
  canvas.addEventListener('pointerdown', e => { canvas.setPointerCapture?.(e.pointerId); pt.set(e.pointerId, [e.clientX, e.clientY, e.button]); moved = 0; canvas.classList.add('g'); grab(); pinch = 0 })
  canvas.addEventListener('pointermove', e => {
    const p = pt.get(e.pointerId); if (!p) return
    const dx = e.clientX - p[0], dy = e.clientY - p[1]; p[0] = e.clientX; p[1] = e.clientY; moved += Math.abs(dx) + Math.abs(dy)
    if (pt.size === 1) (p[2] === 2 || e.shiftKey ? pan : turn)(dx, dy)
    else if (pt.size === 2) {
      const [a, b] = [...pt.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]), m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]
      if (pinch) { zoom(clamp(pinch / Math.max(d, 1), .8, 1.25)); pan(m[0] - mid[0], m[1] - mid[1]) }
      pinch = d; mid = m
    }
    wake()
  })
  const up = e => { pt.delete(e.pointerId); pinch = 0; if (!pt.size) canvas.classList.remove('g') }
  canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', up); canvas.addEventListener('contextmenu', e => e.preventDefault())
  canvas.addEventListener('wheel', e => { e.preventDefault(); grab(); zoom(Math.exp(clamp(e.deltaY, -120, 120) * .0011)); wake() }, { passive: false })
  const ray = new T.Raycaster()
  canvas.addEventListener('dblclick', e => {
    if (cur.inside) return zoom(.7), wake()
    ray.setFromCamera(new T.Vector2(e.clientX / innerWidth * 2 - 1, 1 - e.clientY / innerHeight * 2), cam)
    const h = ray.intersectObject(car, true)[0]
    if (!h) return go('全車')
    grab(); const to = { ...cur, tgt: h.point.clone().setY(Math.max(.25, h.point.y)), dist: clamp(h.distance * .5, 1.15, 3), fov: 30 }
    tween = { from: { ...cur, tgt: cur.tgt.clone() }, to, t: 0, d: 1.1 }; Object.assign(goal, to, { tgt: to.tgt.clone() }); S.view = ''; ui.sync(); wake(1800)
  })
  addEventListener('keydown', e => {
    if (e.key === 'Escape') return ui.escape()
    if (e.target.closest?.('#top,#card,#tags')) return
    const k = { ArrowLeft: [40, 0], ArrowRight: [-40, 0], ArrowUp: [0, 26], ArrowDown: [0, -26] }[e.key]
    if (k) { e.preventDefault(); grab(); turn(...k) } else if (e.key === '+' || e.key === '=') { grab(); zoom(.88) } else if (e.key === '-') { grab(); zoom(1.14) }
  })

  // ---------- 狀態 ----------
  const S = { view: '全車', paint: 0, trim: 0, amb: 0, ambOn: true, head: true, tail: true, cabinLight: true, down: 100, strip: 100, warm: true, tour: false, tags: true, tagOff: new Set(), quality: 'auto', open }
  const act = {
    wake,
    go: n => { stopAuto(); return go(n) },
    toggle(n, v) { const o = Object.hasOwn(open, n) && open[n]; if (!o || !('goal' in o)) return; o.goal = v ?? (o.goal ? 0 : 1); ui.sync(); wake(2600) },
    doors(v) { for (const k of AX.slice(0, 4)) open[k].goal = v; ui.sync(); wake(2600) },
    paint(i) { const p = PAINT[i]; if (!p) return; S.paint = i; each('漆面', m => { m.color.setRGB(...p[3]); m.roughness = p[4]; m.metalness = p[5] }); each('門框漆', m => { m.color.setRGB(...p[3]).multiplyScalar(.86); m.metalness = p[5] * .8 }); ui.sync(); wake() },
    trim(i) { const t = TRIM[i]; if (!t) return; S.trim = i; for (const n of ['皮革', '皮革打洞', '門飾板']) each(n, m => m.color.setRGB(...t[2])); each('安全帶白', m => m.color.setRGB(...(i ? [.05, .05, .052] : [.62, .61, .57]))); ui.sync(); wake() },
    amb(i) { S.amb = i; S.ambOn = i >= 0; if (AMB[i]) U.uAmb.value.setRGB(...AMB[i][1]); U.uAmbI.value = S.ambOn ? 1 : 0; ui.sync(); wake() },
    lamp(k, v) {
      S[k] = v ?? !S[k]
      const h = S.head ? 1 : 0, t = S.tail ? 1 : 0
      each('日行燈', m => m.emissiveIntensity = h * m.userData.p); each('近燈', m => m.emissiveIntensity = h ? 6 : 0)
      for (const n of ['尾燈', '立尾燈', '尾燈字']) each(n, m => m.emissiveIntensity = t * m.userData.p)
      floor.uniforms.uHead.value = h; floor.uniforms.uTail.value = t; U.uCabin.value = S.cabinLight ? .8 : 0
      ui.sync(); wake()
    },
    light(k, v) { S[k] = clamp(+v || 0, 0, 150); U.uDown.value = S.down / 100; U.uStrip.value = 2.6 * S.strip / 100; recapture(); ui.sync(); wake() },
    warm(v) { S.warm = v; U.uStripCol.value.copy(v ? WARM : WHITE); recapture(); ui.sync(); wake() },
    tour(v) { S.tour = v ?? !S.tour; auto = S.tour ? { i: -1, t: 0 } : null; ui.sync(); wake() },
    tags(v) { S.tags = v; ui.sync(); wake() },
    tag(n) { S.tagOff.has(n) ? S.tagOff.delete(n) : S.tagOff.add(n); ui.sync(); wake() },
    quality(q) { S.quality = q; setQ(q === 'high' ? 0 : q === 'low' ? 3 : 1); ui.sync(); wake() },
  }
  const ui = buildUI(S, act)

  // ---------- 畫質 ----------
  const LV = [{ dpr: 2, refl: .7 }, { dpr: 1.5, refl: .5 }, { dpr: 1, refl: .36 }, { dpr: .8, refl: 0 }], Q = { i: 1, refl: 1 }
  function setQ(i) { Q.i = clamp(i, 0, 3); Q.refl = LV[Q.i].refl; resize() }
  function resize() {
    const w = innerWidth || 1, h = innerHeight || 1
    aspect = w / h; cam.aspect = aspect; renderer.setPixelRatio(Math.min(devicePixelRatio || 1, LV[Q.i].dpr)); renderer.setSize(w, h, false)
    if (Q.refl) { const k = Math.min(1, 1100 / w) * Q.refl; rt.setSize(Math.max(64, w * k | 0), Math.max(64, h * k | 0)) }
    floor.uniforms.uR.value = Q.refl ? 1 : 0; wake()
  }
  addEventListener('resize', resize)

  // ---------- 標籤 ----------
  const tags = TAG.map(([name, p, n, title, text, view]) => {
    const b = document.createElement('button'); b.textContent = name; b.className = 'off'
    b.onclick = () => { act.go(view); ui.card([title, text]) }
    $('#tags').append(b)
    return { b, name, p: B(p), n: n ? B(n) : null }
  })
  const v3 = new T.Vector3()
  function placeTags() {
    const used = []
    for (const t of tags) {
      v3.copy(t.p).sub(cam.position)
      const d = v3.length(), dot = t.n ? v3.dot(t.n) / d : -1
      let on = S.tags && !S.tagOff.has(t.name) && !tween && (!!t.n === !cur.inside) && dot < -.12
      if (on) {
        v3.copy(t.p).project(cam)
        const x = (v3.x + 1) / 2 * innerWidth, y = (1 - v3.y) / 2 * innerHeight - 40
        on = v3.z < 1 && Math.abs(v3.x) < .92 && Math.abs(v3.y) < .9 && !used.some(u => Math.abs(u[0] - x) < 112 && Math.abs(u[1] - y) < 32) && y > ui.bottom() + 20
        if (on) { used.push([x, y]); t.b.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px) translate(-50%,-50%)` }
      }
      t.b.classList.toggle('off', !on)
    }
  }

  // ---------- 主迴圈：沒有變化就不重畫，省電 ----------
  let last = performance.now(), slow = 0, frames = 0
  const ease = t => t < .5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2
  function step(dt) {
    const to = Math.min(ui.bottom(), innerHeight * .5) * .5
    if (Math.abs(to - shift) > .3) { shift += (to - shift) * (1 - Math.exp(-dt * 9)); wake(200) }
    if (auto) {
      auto.t -= dt
      if (auto.t <= 0) { auto.i = (auto.i + 1) % TOUR.length; go(TOUR[auto.i], 3.4); auto.t = 8.5 }
      if (!tween && !cur.inside) goal.yaw += dt * .05
      wake()
    }
    if (tween) {
      tween.t = Math.min(1, tween.t + dt / tween.d)
      const k = ease(tween.t), a = tween.from, b = tween.to
      for (const q of ['yaw', 'pitch', 'dist', 'fov']) cur[q] = lerp(a[q], b[q], k)
      cur.tgt.lerpVectors(a.tgt, b.tgt, k)
      if (tween.t >= 1) tween = null
      wake()
    } else {
      const k = 1 - Math.exp(-dt * 12)
      let e = 0
      for (const q of ['yaw', 'pitch', 'dist', 'fov']) { const d = goal[q] - cur[q]; cur[q] += d * k; e += Math.abs(d) }
      e += cur.tgt.distanceTo(goal.tgt); cur.tgt.lerp(goal.tgt, k)
      if (e > .002) wake(200)
    }
    for (const [n, o] of Object.entries(open)) {
      if (o.value === o.goal) continue
      const d = o.goal - o.value; o.value = REDUCE || Math.abs(d) < .002 ? o.goal : o.value + d * (1 - Math.exp(-dt * 3.4)); wake()
      const g = pivot[n], h = g.userData.home, i = AX.indexOf(n)
      if (i >= 0) U.uOpen.value[i] = o.value
      if (n === '尾蓋') g.rotation.y = o.value * 1.08
      else if (n === '天窗') { const a = clamp(o.value * 2.5, 0, 1), b = clamp(o.value * 1.4 - .4, 0, 1); g.position.set(h.x - .42 * b, h.y, h.z + .034 * a - .012 * b); g.rotation.y = .055 * a }   // 外滑式：先抬起，再沿車頂往後
      else if (i >= 0) g.rotation.z = (n[0] === '左' ? -1 : 1) * o.value * 1.08
    }
  }
  function draw() {
    place()
    if (Q.refl && !cur.inside) mirror()
    renderer.render(scene, cam); placeTags(); frames++
  }
  function loop(now) {
    requestAnimationFrame(loop)
    const raw = (now - last) / 1000; last = now
    if (now > until || document.hidden) return
    step(Math.min(raw, .05)); draw()
    if (S.quality === 'auto' && raw < .5) {                        // 連續偏慢就自動降一級
      slow = raw > .042 ? slow + 1 : Math.max(0, slow - .5)
      if (slow > 26 && Q.i < 3) { slow = 0; setQ(Q.i + 1) }
    }
  }
  shift = ui.bottom() / 2; resize(); act.lamp('head', true); capture(); act.paint(0); act.trim(0); act.amb(0)
  await renderer.compileAsync?.(scene, cam)
  draw(); $('#load').classList.add('done'); wake(1500)
  requestAnimationFrame(loop)
  window.__es = { S, U, cam, ui, act, cur, goal, open, renderer, draw, step, info: () => ({ frames, q: Q.i, tri: renderer.info.render.triangles, calls: renderer.info.render.calls, busy: !!tween }) }
}
main().catch(e => { console.error(e); fail('載入時發生錯誤：' + e.message) })
