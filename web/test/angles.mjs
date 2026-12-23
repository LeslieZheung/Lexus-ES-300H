// 角度測試：車側黑飾條從正常到很斜的角度都要看得到、粗細一致，左右兩側都量
import { mkdirSync, writeFileSync } from 'node:fs'
import { launch, page0, tally } from './browser.mjs'

// 飾條上的取樣點（公尺，車輛座標）：[飾條中央, 外側漆面, 內側門板]，由前門頂端一路到後門
const PTS = [[[.858, .948, .787], [.923, .952, .771], [.793, .937, .803]], [[.769, .952, .671], [.827, .955, .635], [.711, .941, .706]], [[.659, .948, .525], [.706, .948, .47], [.612, .94, .58]],
  [[.532, .945, .445], [.5, .939, .381], [.564, .937, .512]], [[.349, .945, .444], [.324, .94, .379], [.374, .937, .511]], [[.165, .945, .442], [.149, .94, .377], [.182, .938, .509]], [[-.018, .945, .44], [-.025, .94, .376], [-.011, .938, .506]],
  [[-.274, .944, .438], [-.268, .94, .377], [-.28, .938, .501]], [[-.492, .943, .436], [-.476, .94, .378], [-.509, .937, .496]], [[-.756, .938, .421], [-.7, .938, .368], [-.812, .935, .474]]]
// [名稱, 偏離正側面的角度（正＝往車頭）, 俯角, 距離]
const VIEW = [['正側面', 0, 8, 2.9], ['斜前', 40, 10, 3], ['很斜前', 62, 14, 3.4], ['斜後', -40, 10, 3], ['很斜後', -62, 14, 3.4], ['貼地', 15, -2, 2.6], ['俯看', 10, 48, 2.6], ['俯看斜後', -45, 42, 2.8]]
const T = tally('角度測試'), B = await launch(), out = process.env.SHOTS
if (out) mkdirSync(out, { recursive: true })
try {
  const p = await B.open(page0())
  await p.ev(`window.look=async(side,a,pt,d)=>{const r=Math.PI/180,g={yaw:-side*(90-a)*r,pitch:pt*r,dist:d,fov:36,inside:false};__es.act.tags(false);__es.act.go('側面');for(let i=0;i<60;i++)__es.step(.05);for(const o of [__es.cur,__es.goal]){Object.assign(o,g);o.tgt.set(.12,.58,-side*.94)}for(let i=0;i<4;i++)__es.step(.001);__es.draw()}
    window.read=pts=>{const c=__es.renderer.domElement,k=document.createElement('canvas');k.width=c.width;k.height=c.height;const x=k.getContext('2d',{willReadFrequently:true});x.drawImage(c,0,0);const V=__es.cam.position.constructor;
      return pts.map(q=>{const v=new V(q[0],q[2],-q[1]).project(__es.cam),X=Math.round((v.x+1)/2*k.width),Y=Math.round((1-v.y)/2*k.height);if(X<2||Y<2||X>k.width-3||Y>k.height-3)return null;const d=x.getImageData(X-1,Y-1,3,3).data;let s=0;for(let i=0;i<d.length;i+=4)s+=d[i]*.3+d[i+1]*.59+d[i+2]*.11;return s/9})}`)
  for (const side of [1, -1]) for (const [n, a, pt, d] of VIEW) {
    const pts = PTS.flat().map(q => [q[0], q[1] * side, q[2]])
    const v = await p.ev(`await look(${side},${a},${pt},${d});return read(${JSON.stringify(pts)})`)
    let seen = 0, ok = 0
    for (let i = 0; i < v.length; i += 3) if (v[i] !== null && v[i + 1] !== null && v[i + 2] !== null) { seen++; if (v[i] < v[i + 1] * .72 && v[i] < v[i + 2] * .72) ok++ }
    T.check(`飾條 ${side > 0 ? '左' : '右'}側 ${n}`, seen >= 6 && ok / seen >= .8, `看得到 ${ok}/${seen}`)
    if (out && side > 0) writeFileSync(`${out}/飾條_${n}.png`, await p.shot())
  }
  T.check('全程沒有錯誤', !p.errors.length, p.errors[0])
} catch (e) { T.check('測試中斷', false, e.message) } finally { await B.quit() }
T.end()
