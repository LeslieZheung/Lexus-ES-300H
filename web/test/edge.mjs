// 邊界測試：資料毀損、不支援的瀏覽器、離譜的數值、極端視窗、亂按亂拖
import { gunzipSync, gzipSync } from 'node:zlib'
import { launch, page0, tally } from './browser.mjs'

const T = tally('邊界測試'), html = page0(), tag = (id, h = html) => h.match(new RegExp(`id="${id}">([\\s\\S]*?)</script>`))[1], put = (id, v, h = html) => { const o = tag(id, h); return h.replace(o, () => v) }

// ---- 模型資料本身 ----
const meta = JSON.parse(tag('meta')), buf = gunzipSync(Buffer.from(tag('model'), 'base64')), ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.length)
let nm = 0, idx = 0, rng = 0, dark = 0, dup = 0
for (const g of meta.groups) {
  const end = [[g.p, g.n * 8], [g.nr, g.n * (g.hn ? 8 : 4)], [g.l0, g.n * 4], [g.l1, g.n * 4], [g.i, g.c * g.w], ...(g.uv === undefined ? [] : [[g.uv, g.n * 4]])]
  if (end.some(([o, l]) => o % 4 || o + l > ab.byteLength) || ![...g.lo, ...g.sz].every(Number.isFinite)) { rng++; continue }
  const I = g.w === 2 ? new Uint16Array(ab, g.i, g.c) : new Uint32Array(ab, g.i, g.c); for (const v of I) if (v >= g.n) idx++
  if (g.c % 3) idx++
  const N = new (g.hn ? Int16Array : Int8Array)(ab, g.nr, g.n * 4), k = g.hn ? 32767 : 127; for (let i = 0; i < g.n; i++) { const l = Math.hypot(N[i * 4], N[i * 4 + 1], N[i * 4 + 2]) / k; if (l < .97 || l > 1.03) nm++ }
  if (g.mat === '漆面') { const L = new Uint8Array(ab, g.l0, g.n * 4); for (let i = 0; i < g.n; i++) if (L[i * 4 + 1] < 6) dark++; dup += g.n }
}
T.check('資料區段都在檔案範圍內', !rng, rng); T.check('三角形索引都有效', !idx, idx); T.check('法線長度正確', !nm, nm)
T.check('漆面幾乎沒有全黑的點', dark / dup < .03, (dark / dup * 100).toFixed(1) + '%')
T.check('11 個活動部位都有轉軸', Object.keys(meta.pivots).length === 11)
// 車庫各面要朝向室內，朝外的面在網頁裡會整片消失
const face = (mat, axis) => { const g = meta.groups.find(g => g.ax === '車庫' && g.mat === mat), N = new (g.hn ? Int16Array : Int8Array)(ab, g.nr, g.n * 4); let s = 0; for (let i = 0; i < g.n; i++) s += N[i * 4 + axis]; return s / g.n / (g.hn ? 32767 : 127) }
T.check('鐵捲門朝向車庫內', face('鐵捲門', 0) > .5, face('鐵捲門', 0)); T.check('天花板朝下、地坪朝上', face('天花板', 2) < -.5 && face('地坪', 2) > .5)
T.check('門板摺線左右各一條', ['左前門', '右前門'].every(d => meta.seams.filter(s => s.soft && s.ax === d && s.w.length === s.p.length && s.w[0] > s.w.at(-1)).length === 1))
T.check('左右車門零件對稱', Math.abs(meta.groups.filter(g => g.ax === '左前門').reduce((a, g) => a + g.c, 0) / meta.groups.filter(g => g.ax === '右前門').reduce((a, g) => a + g.c, 0) - 1) < .02)
T.check('單一檔案小於 25 MB', html.length < 25e6, html.length); T.check('沒有連到外部的資源', !/<(script|link|img)[^>]+(src|href)=["']https?:/.test(html))

const B = await launch()
try {
  // ---- 載入失敗要有看得懂的訊息，不能卡在轉圈 ----
  const fail = async (n, h, o = {}) => {
    const p = await B.open(h, { ready: false, ...o }); let t = ''
    for (let i = 0; i < 80 && !/錯誤|請|失敗/.test(t); i++) { await new Promise(r => setTimeout(r, 100)); t = await p.ev("return document.querySelector('#lt')?.textContent||''").catch(() => '') }
    T.check(n, /錯誤|請|失敗/.test(t) && await p.ev("return document.querySelector('.ring').style.display==='none'"), t); await p.close()
  }
  await fail('模型資料被截斷', put('model', tag('model').slice(0, 40000)))
  await fail('模型解壓後不完整', put('model', gzipSync(buf.subarray(0, 5000)).toString('base64')))
  await fail('模型是空的', put('model', ''))
  await fail('說明資料格式錯誤', put('meta', '{"groups":['))
  await fail('貼圖毀損', put('img', JSON.stringify({ ...JSON.parse(tag('img')), wood: 'data:image/webp;base64,AAAA' })))
  await fail('瀏覽器沒有 DecompressionStream', html, { before: 'delete window.DecompressionStream' })
  await fail('瀏覽器沒有 WebGL2', html, { before: "const g=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(t,...a){return /webgl/.test(t)?null:g.call(this,t,...a)}" })

  const p = await B.open(html), t = async (n, code) => { let v, d = ''; try { v = await p.ev(code) } catch (e) { d = e.message } T.check(n, v === true, d || JSON.stringify(v)) }
  await p.ev("window.fin=()=>['yaw','pitch','dist','fov'].every(k=>Number.isFinite(__es.cur[k]))&&__es.cur.tgt.toArray().every(Number.isFinite);window.run=(n=40)=>{for(let i=0;i<n;i++)__es.step(.05);__es.draw()}")
  // ---- 離譜的數值 ----
  await t('不存在的視角', "return __es.act.go('不存在')===false&&__es.act.go('')===false&&__es.act.go(undefined)===false&&fin()")
  await t('原型鏈名稱不會誤中', "__es.act.go('constructor');__es.act.toggle('constructor');run();return fin()")
  await t('不存在的車門、車色、內裝', "__es.act.toggle('第五門');__es.act.paint(99);__es.act.paint(-1);__es.act.trim(99);run();return __es.S.paint===0&&__es.S.trim===0")
  for (const [v, w] of [['-50', 0], ['99999', 150], ['abc', 0], ['', 0], [null, 0], [NaN, 0], [Infinity, 150], [100, 100]]) await t('亮度輸入 ' + v, `__es.act.light('down',${typeof v === 'string' ? `'${v}'` : v});return __es.S.down===${w}`)
  await t('全部燈關掉不會當掉', "for(const k of ['head','tail','cabinLight'])__es.act.lamp(k,false);__es.act.light('down',0);__es.act.light('strip',0);__es.act.amb(-1);await new Promise(r=>setTimeout(r,300));run();for(const k of ['head','tail','cabinLight'])__es.act.lamp(k,true);__es.act.light('down',100);__es.act.light('strip',100);__es.act.amb(0);return fin()")
  // ---- 狂按、同時動作 ----
  await t('連續切換 200 次視角', "for(let i=0;i<200;i++)__es.act.go(['全車','駕駛座','俯視','天窗','車尾'][i%5]);await new Promise(r=>setTimeout(r,500));run();return fin()&&!document.querySelector('#veil').classList.contains('on')")
  await t('車門狂按 101 次停在打開', "for(let i=0;i<101;i++){__es.act.toggle('左前門');__es.step(.01)}run(120);const v=__es.open.左前門.value;__es.act.toggle('左前門',0);run(120);return v===1&&__es.open.左前門.value===0")
  await t('所有動作同時進行', "__es.act.doors(1);__es.act.toggle('尾蓋',1);__es.act.toggle('天窗',1);__es.act.tour(true);__es.act.paint(3);__es.act.warm(false);run(200);__es.act.tour(false);__es.act.doors(0);__es.act.toggle('尾蓋',0);__es.act.toggle('天窗',0);__es.act.paint(0);__es.act.warm(true);run(200);return fin()&&Object.values(__es.open).every(o=>o.value===0)")
  await t('每個按鈕連點三下', "for(const b of document.querySelectorAll('#top button'))for(let i=0;i<3;i++)b.click();__es.act.tour(false);await new Promise(r=>setTimeout(r,500));run(200);__es.act.quality('auto');__es.ui.show(null);return fin()")
  // ---- 相機永遠在車庫裡、不會鑽到地下 ----
  await t('亂拖亂縮 400 次相機不出車庫', `__es.act.go('全車');run(60);const c=document.querySelector('#c');let bad=0,s=7;const R=()=>(s=(s*16807)%2147483647)/2147483647;const E=(t,x,y,o={})=>c.dispatchEvent(new PointerEvent(t,{pointerId:1,clientX:x,clientY:y,bubbles:true,...o}));
    c.setPointerCapture=()=>{};for(let i=0;i<400;i++){const b=i%4===3?2:0;E('pointerdown',600,400,{button:b});E('pointermove',600+(R()-.5)*1600,400+(R()-.5)*1200);E('pointerup',0,0);c.dispatchEvent(new WheelEvent('wheel',{deltaY:(R()-.5)*4000,cancelable:true}));run(4);const q=__es.cam.position;if(!(q.x>-6.45&&q.x<5.85&&q.y>.1&&q.y<3.15&&Math.abs(q.z)<4.95))bad++}return bad===0||bad`)
  await t('車內環顧不會離開座位', "__es.act.go('駕駛座');await new Promise(r=>setTimeout(r,300));const a=__es.cur.tgt.clone();for(let i=0;i<60;i++){__es.goal.yaw+=1;__es.step(.05)}run();return __es.cam.position.distanceTo(a)<.01")
  await t('時間差異常', "for(const d of [0,1e-9,.05])__es.step(d);__es.draw();return fin()")
  // ---- 極端視窗 ----
  for (const [w, h] of [[320, 480], [280, 653], [844, 390], [2560, 1080], [3840, 2160], [120, 90]]) { await p.size(w, h); await new Promise(r => setTimeout(r, 250)); await t(`視窗 ${w}×${h}`, `__es.act.go('全車');__es.ui.show('設定');run(60);const o=document.documentElement.scrollWidth<=innerWidth&&fin();__es.ui.show(null);return o`) }
  await p.size(1280, 720)
  T.check('全程沒有未處理的錯誤', !p.errors.length, p.errors[0])
} catch (e) { T.check('測試中斷', false, e.message) } finally { await B.quit() }
T.end()
