// 冒煙測試：每個按鈕、每個視角都實際按一遍，確認沒有錯誤、畫面真的有變
import { mkdirSync, writeFileSync } from 'node:fs'
import { launch, page0, tally } from './browser.mjs'

const T = tally('冒煙測試'), B = await launch(), out = process.env.SHOTS
if (out) mkdirSync(out, { recursive: true })
try {
  const p = await B.open(page0())
  // 縮成 48×27 的亮度格，用來比較畫面差異
  await p.ev(`window.sig=()=>{__es.draw();const c=document.createElement('canvas');c.width=48;c.height=27;const x=c.getContext('2d');x.drawImage(__es.renderer.domElement,0,0,48,27);const d=x.getImageData(0,0,48,27).data,o=[];for(let i=0;i<d.length;i+=4)o.push(d[i],d[i+1],d[i+2]);return o};
    window.peak=(a,b)=>a.reduce((m,v,i)=>Math.max(m,Math.abs(v-b[i])),0); window.diff=(a,b)=>a.reduce((s,v,i)=>s+Math.abs(v-b[i]),0)/a.length; window.rest=async()=>{for(let i=0;i<80;i++)__es.step(.05);await new Promise(r=>setTimeout(r,60));for(let i=0;i<20;i++)__es.step(.05)};
    window.hit=t=>{const b=[...document.querySelectorAll('#top button')].filter(b=>b.textContent===t&&!b.closest('[hidden]'));if(b.length!==1)throw Error('按鈕數量不對：'+t+' '+b.length);b[0].click();return b[0]}`)
  const shot = async n => out && writeFileSync(`${out}/${n}.png`, await p.shot())
  T.check('載入後沒有錯誤', !p.errors.length, p.errors[0]); T.check('載入畫面消失', await p.ev("return document.querySelector('#load').classList.contains('done')"))
  const s0 = await p.ev('await rest();return sig()'), avg = s0.reduce((a, b) => a + b) / s0.length
  T.check('畫面不是全黑或全白', avg > 20 && avg < 235, avg)
  await shot('全車')
  // 視角：每個都要讓畫面不同，相機都在車庫裡
  let prev = s0
  for (const [tab, names] of [['外觀', ['車頭', '側面', '車尾', '後斜', '頭燈', '尾燈', '輪圈', '俯視', '全車']], ['車庫', ['木牆側', '捲門前', '門洞旁', '牆角高處', '貼地低角', '後方低角']], ['內裝', ['駕駛座', '副駕座', '中控', '前座椅', '後座', '看後座', '天窗', '門板']]]) {
    await p.ev(`hit('${tab}')`)
    for (const n of names) {
      const s = await p.ev(`hit('${n}');await rest();return sig()`), d = s.reduce((a, v, i) => a + Math.abs(v - prev[i]), 0) / s.length
      T.check('視角 ' + n, d > 4 && s.reduce((a, b) => a + b) / s.length > 8, d.toFixed(1)); prev = s
      T.check('選取底線 ' + n, await p.ev(`return [...document.querySelectorAll('.page:not([hidden]) .lk')].find(b=>b.textContent==='${n}').getAttribute('aria-pressed')==='true'`))
      await shot(n)
    }
  }
  // 開關：打開畫面要變，關上要回到原樣
  const sw = async (tab, name, view, min = .4) => {
    const r = await p.ev(`__es.act.go('${view}');await rest();const a=sig();__es.ui.show('${tab}');await rest();const a1=sig();hit('${name}');await rest();const b=sig();hit('${name}');await rest();const c=sig();__es.ui.show(null);return [diff(a1,b),diff(a1,c),peak(a1,b)]`)
    T.check(`${name} 有作用`, r[0] > min || r[2] > 12, `平均 ${r[0].toFixed(2)} 局部 ${r[2]}`)   // 細燈條、小開口看局部變化
   ; T.check(`${name} 可復原`, r[1] < .35, r[1].toFixed(2))
  }
  for (const [n, v] of [['全部', '全車'], ['左前門', '門洞旁'], ['右前門', '全車'], ['左後門', '門洞旁'], ['右後門', '全車'], ['行李廂', '後斜'], ['天窗', '俯視']]) await sw('開啟', n, v)
  for (const [n, v] of [['頭燈', '頭燈'], ['尾燈', '尾燈'], ['車室燈', '看後座']]) await sw('燈光', n, v, .25)
  // 顏色
  const many = async (tab, view, names) => {
    const s = []; await p.ev(`__es.act.go('${view}');__es.ui.show('${tab}');await rest()`)
    for (const n of names) s.push(await p.ev(`const b=[...document.querySelectorAll('.page:not([hidden]) .sw')].find(b=>b.textContent==='${n}');b.click();await rest();return sig()`))
    names.forEach((n, i) => { const j = (i + 1) % names.length, d = s[i].reduce((a, v, k) => a + Math.abs(v - s[j][k]), 0) / s[i].length; const pk = s[i].reduce((m, v, k) => Math.max(m, Math.abs(v - s[j][k])), 0); T.check(`${tab} ${n}`, d > .12 || pk > 8, `平均 ${d.toFixed(2)} 局部 ${pk}`) })
  }
  await many('車色', '側面', ['星塵銀', '極光鈦', '星耀灰', '星熠黑', '蒼映藍', '光焰銅', 'LFA 白'])
  await many('內裝', '看後座', ['尊爵黑', '金耀棕', '煥映白'])
  await many('內裝', '駕駛座', ['極光綠', '琥珀', '夕紅', '紫羅蘭', '月白', '關閉', '冰藍'])
  // 燈光滑桿、色溫
  for (const [k, n] of [[0, '嵌燈'], [1, '線燈']]) { const d = await p.ev(`__es.act.go('全車');__es.ui.show('燈光');await rest();const a=sig(),i=document.querySelectorAll('.sl input')[${k}];i.value=20;i.oninput();await new Promise(r=>setTimeout(r,400));const b=sig();i.value=100;i.oninput();await new Promise(r=>setTimeout(r,400));return diff(a,b)`); T.check('亮度 ' + n, d > .8, d.toFixed(2)) }
  T.check('暖光／白光切換', await p.ev(`const a=sig();hit('白光');await new Promise(r=>setTimeout(r,400));const b=sig();hit('暖光');await new Promise(r=>setTimeout(r,400));return diff(a,b)>.4`))
  // 換角度時車身倒影要跟著動：同一塊引擎蓋、不同相機，亮度分布不同
  T.check('車身倒影隨角度變化', await p.ev(`__es.ui.show(null);const o=[];for(const v of ['全車','牆角高處','木牆側']){__es.act.go(v);await rest();__es.U.uSpec.value=1;const a=sig();__es.U.uSpec.value=0;const b=sig();__es.U.uSpec.value=1;o.push(diff(a,b))}return o.every(v=>v>.5)&&new Set(o.map(v=>v.toFixed(2))).size===3`))
  // 標籤、說明卡、規格、巡禮、畫質、鍵盤
  T.check('部位標籤會出現', await p.ev("__es.act.tags(true);__es.act.go('全車');await rest();__es.draw();return document.querySelectorAll('#tags button:not(.off)').length>=3"))
  T.check('點標籤會飛過去並顯示說明', await p.ev("[...document.querySelectorAll('#tags button:not(.off)')].find(b=>b.textContent==='18 吋輪圈').click();await rest();return __es.S.view==='輪圈'&&!document.querySelector('#card').hidden&&document.querySelector('#card').textContent.includes('235/60 R18')"))
  T.check('Esc 關閉說明', await p.ev("dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'}));return document.querySelector('#card').hidden"))
  T.check('標籤可全部關閉', await p.ev("__es.act.tags(false);__es.act.go('全車');await rest();__es.draw();const n=document.querySelectorAll('#tags button:not(.off)').length;__es.act.tags(true);return n===0"))
  T.check('規格內容完整', await p.ev("hit('規格');const t=document.querySelector('.spec').textContent;return ['197 PS','5,140','25.4','493','LSS+ 4.0','不是原廠 CAD'].every(k=>t.includes(k))"))
  T.check('自動巡禮會換角度', await p.ev("__es.ui.show(null);__es.act.tour(true);__es.step(.05);const a=__es.S.view;for(let i=0;i<200;i++)__es.step(.05);const b=__es.S.view;__es.act.tour(false);return a!==b"))
  for (const q of ['high', 'low', 'auto']) T.check('畫質 ' + q, await p.ev(`__es.act.quality('${q}');const s=sig();return s.some(v=>v>30)`))
  T.check('鍵盤方向鍵旋轉', await p.ev("__es.act.go('全車');await rest();const y=__es.goal.yaw;dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowLeft'}));return __es.goal.yaw!==y"))
  // 真的用滑鼠拖曳、滾輪
  const y0 = await p.ev("__es.act.go('全車');await rest();return [__es.goal.yaw,__es.goal.dist]"), M = (type, x, y, o = {}) => p.send('Input.dispatchMouseEvent', { type, x, y, button: 'left', buttons: 1, clickCount: 1, ...o })
  await M('mousePressed', 640, 600); await M('mouseMoved', 760, 600); await M('mouseReleased', 760, 600); await M('mouseWheel', 640, 500, { deltaX: 0, deltaY: -240, button: 'none', buttons: 0 })
  const y1 = await p.ev('return [__es.goal.yaw,__es.goal.dist]'); T.check('滑鼠拖曳旋轉', Math.abs(y1[0] - y0[0]) > .2, y1[0] - y0[0]); T.check('滾輪縮放', y1[1] < y0[1])
  T.check('全程沒有錯誤', !p.errors.length, p.errors[0])
  // 手機
  const m = await B.open(page0(), { w: 390, h: 844, mobile: true })
  T.check('手機版不會左右溢出', await m.ev('return document.documentElement.scrollWidth<=innerWidth'))
  T.check('手機版車子看得到', await m.ev("__es.draw();return __es.info().tri>1e5"))
  if (out) { await new Promise(r => setTimeout(r, 1500)); writeFileSync(`${out}/手機.png`, await m.shot()); await m.ev("__es.ui.show('內裝');__es.act.go('駕駛座');await new Promise(r=>setTimeout(r,1500))"); writeFileSync(`${out}/手機內裝.png`, await m.shot()) }
  T.check('手機版沒有錯誤', !m.errors.length, m.errors[0])
} catch (e) { T.check('測試中斷', false, e.message) } finally { await B.quit() }
T.end()
