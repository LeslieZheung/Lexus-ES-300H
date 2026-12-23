import * as T from 'three'

const G = 3.4, X0 = -6.7, X1 = 6.1, Y = 5.2                       // 車庫內側尺寸（公尺）
export const ROOM = { X0, X1, Y, H: G }
const c = (r, g, b) => new T.Color(r, g, b)
export const U = {                                                 // 全部材質共用
  uDown: { value: 1 }, uStrip: { value: 2.6 }, uStripCol: { value: c(1, .60, .30) }, uCabin: { value: .8 },
  uOpen: { value: [0, 0, 0, 0, 0] }, uAmb: { value: c(.25, .62, 1) }, uAmbI: { value: 1 }, uSpec: { value: 1 }, uPx: { value: new T.Vector2(1, 1) },
}
export const WARM = c(1, .60, .30), WHITE = c(.93, .96, 1)

// [底色, 粗糙, 金屬, 清漆, 其他]
const P = {
  漆面: [[.86, .86, .85], .42, 0, 1, { ior: 1.5, ccr: .012, neu: .55 }], 門框漆: [[.74, .74, .735], .42, 0, 1, { neu: .55 }],
  亮黑: [[.010, .010, .011], .18, 0, .8], 霧黑: [[.018, .018, .019], .62], 深灰塑膠: [[.035, .035, .037], .55],
  鍍鉻: [[.86, .87, .88], .12, 1], 銘牌銀: [[.30, .30, .31], .25, 1], 霧銀: [[.55, .56, .58], .3, 1],
  輪圈亮面: [[.80, .81, .83], .22, 1], 輪圈暗面: [[.055, .057, .062], .35, .7], 輪胎: [[.016, .016, .017], .82],
  煞車碟: [[.36, .36, .37], .34, 1], 卡鉗: [[.2, .2, .21], .45, .6],
  車窗玻璃: [[.018, .021, .022], .03, 0, 0, { a: .42 }], 隱私玻璃: [[.010, .011, .012], .03, 0, 0, { a: .66 }],
  前擋玻璃: [[.022, .027, .027], .03, 0, 0, { a: .22 }], 天窗玻璃: [[.008, .009, .010], .04, 0, 0, { a: .6 }], 燈罩: [[.02, .02, .022], .03, 0, 0, { a: .18 }],
  日行燈: [[.95, .97, 1], .35, 0, 0, { e: [.93, .97, 1], p: 5, g: 'head' }], 近燈: [[.30, .32, .35], .05, 0, 1, { e: [1, .98, .94], p: .25, g: 'low' }],
  方向燈: [[.16, .155, .15], .22, .5, .8], 燻銀: [[.24, .24, .25], .24, .8, .8],
  立尾燈: [[.42, .012, .012], .25, 0, .6, { e: [1, .004, .003], p: .10, g: 'tail' }], 尾燈: [[.55, .010, .010], .3, 0, .5, { e: [1, .004, .003], p: 1.5, g: 'tail' }],
  尾燈字: [[.8, .05, .04], .35, 0, .5, { e: [1, .02, .015], p: 2.4, g: 'tail' }], 尾燈罩: [[.022, .002, .003], .1, 0, 1],
  反光片: [[.55, .55, .57], .22, .7, 1], 紅反光片: [[.30, .012, .012], .15, 0, 1], 車牌: [[.8, .8, .79], .5], 車牌字: [[.05, .05, .055], .5],
  鏡面: [[.92, .93, .94], .02, 1], 膠條: [[.012, .012, .012], .85], 底板: [[.02, .02, .021], .9],
  皮革: [[.74, .73, .69], .48], 皮革打洞: [[.74, .73, .69], .55, 0, 0, { map: 'perf' }], 縫線: [[.42, .41, .38], .7], 門飾板: [[.74, .73, .69], .55, 0, 0, { map: 'door' }],
  內裝深色: [[.042, .044, .049], .6], 內裝軟質: [[.046, .049, .055], .66], 方向盤皮: [[.060, .062, .067], .5], 鞍座灰: [[.115, .118, .125], .46, .15],
  儀表麂皮: [[.27, .27, .274], .58], 格紋: [[.12, .12, .125], .5, 0, 0, { map: 'weave' }], 安全帶白: [[.62, .61, .57], .8], 安全帶: [[.2, .2, .19], .85],
  深銀: [[.26, .26, .265], .3, 1], 頂篷: [[.042, .042, .045], .92], 地毯: [[.030, .041, .046], .97], 內裝亮黑: [[.010, .010, .011], .12, 0, .6], 內裝銀: [[.62, .63, .65], .28, 1],
  飾板: [[.55, .56, .57], .38, .25, 0, { map: 'laser' }], 氛圍燈: [[.1, .1, .1], .4, 0, 0, { p: 2.2, g: 'amb' }],
  螢幕: [[0, 0, 0], .12, 0, .5, { em: 'screen' }], 儀表: [[0, 0, 0], .12, 0, .5, { em: 'cluster' }], 內裝標示: [[.75, .77, .8], .5, 0, 0, { e: [.8, .85, .9], p: .5 }],
  標示藍: [[.05, .22, .6], .5, 0, 0, { e: [.15, .5, 1], p: .8 }], 警示紅: [[.55, .03, .02], .4], 照後鏡面: [[.75, .77, .79], .03, 1],
  胡桃木: [[1, 1, 1], .5, 0, 0, { map: 'wood', b: 1 }], 木底: [[.012, .008, .006], .85, 0, 0, { b: 1 }], 天花板: [[.0125, .0118, .0112], .92, 0, 0, { b: 1 }],
  鐵捲門: [[.10, .10, .098], .40, .75, 0, { sp: 1, v: .5 }], 黑鐵件: [[.010, .010, .010], .36, .4, 0, { sp: .35 }], 黃銅: [[.62, .40, .18], .3, 1, 0, { sp: .6 }], 走道地: [[.27, .26, .24], .5, 0, 0, { b: 1 }], 地坪縫: [[.045, .043, .040], .8, 0, 0, { b: 1 }],
}

// 頂點帶的烘焙光：平方還原後乘上限；開門時改用另一組
const VERT = `
attribute vec4 l0; attribute vec4 l1; varying vec3 vE; varying float vO; varying vec3 vWP;
uniform float uDown,uStrip,uCabin,uAmbI; uniform vec3 uStripCol,uAmb; uniform float uOpen[5]; uniform float uSelf,uVm; uniform float uBody; uniform float uNeu;`
const VMAIN = `
{ vec4 a=l0*l0*LS, b=l1*l1*LS; float m=uSelf;
  if(uBody>.5){ vec3 p=position; float L=smoothstep(.0,.6,p.y),R=smoothstep(.0,.6,-p.y),F=smoothstep(-.45,.0,p.x)*(1.-smoothstep(1.1,1.4,p.x)),B=smoothstep(-1.65,-1.2,p.x)*(1.-smoothstep(-.35,.05,p.x));
    m=1.-(1.-uOpen[0]*L*F)*(1.-uOpen[1]*R*F)*(1.-uOpen[2]*L*B)*(1.-uOpen[3]*R*B)*(1.-uOpen[4]*(1.-smoothstep(-1.75,-1.45,p.x))); }
  float dl=dot(a.rgb,vec3(.2126,.7152,.0722)); vec3 tint=dl>.004?a.rgb/dl:vec3(1.); vec3 d=mix(a.rgb,b.g*tint,m); float s=mix(a.a,b.b,m);
  vE=d*uDown+s*uStrip*uStripCol+b.r*uCabin*vec3(1.,.95,.88)+b.r*uAmb*uAmb*uAmbI*.16;   // 氛圍燈把車室染上一點顏色
  vE=mix(vE,vec3(dot(vE,vec3(.2126,.7152,.0722))),uNeu);   // 相機白平衡：白漆不被木牆染黃
  vO=clamp(mix(dl,b.g,m)*2.6+b.r*.35,uVm,1.); vWP=(modelMatrix*vec4(transformed,1.)).xyz; }`

// 反射方向先跟車庫的牆面求交點：相機或曲面一動，木格柵與線燈的倒影就會跟著滑動
const BOX = `
{ vec3 bmin=vec3(${X0},0.,${-Y}.),bmax=vec3(${X1},${G},${Y}); vec3 iv=1./reflectVec; vec3 q=max((bmax-vWP)*iv,(bmin-vWP)*iv); float t=min(min(q.x,q.y),q.z);
  if(t>0.&&t<40.) reflectVec=normalize(vWP+reflectVec*t-vec3(0.,.95,0.)); }`.replace(`${-Y}.`, `${-Y}`)
const chunk = T.ShaderChunk.envmap_physical_pars_fragment.replace('reflectVec = transformDirectionByInverseViewMatrix( reflectVec, viewMatrix );', s => s + BOX)

export function patch(m, { self = null, body = false, neu = 0, basic = false, glass = false, amb = false, vmin = 0, scale = 2 } = {}) {
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, U, { uSelf: self || { value: 0 }, uBody: { value: body ? 1 : 0 }, uNeu: { value: neu }, uVm: { value: vmin } })
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>' + VERT.replace(/LS/g, scale.toFixed(1))).replace('#include <project_vertex>', '#include <project_vertex>' + VMAIN.replace(/LS/g, scale.toFixed(1)))
    let f = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vE; varying float vO; varying vec3 vWP; uniform vec3 uAmb; uniform float uAmbI,uSpec;')
    if (basic) f = f.replace('#include <opaque_fragment>', 'outgoingLight*=vE;\n#include <opaque_fragment>')
    else {
      f = f.replace('#include <envmap_physical_pars_fragment>', chunk)
        .replace('#include <lights_fragment_maps>', `
          irradiance+=vE*PI;
          float so=vO*uSpec;
          #ifdef USE_ENVMAP
          radiance+=getIBLRadiance(geometryViewDir,geometryNormal,material.roughness)*so;
          #ifdef USE_CLEARCOAT
          clearcoatRadiance+=getIBLRadiance(geometryViewDir,geometryClearcoatNormal,material.clearcoatRoughness)*so;
          #endif
          #endif`)
      if (amb) f = f.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance=uAmb*uAmb*uAmbI*1.25;')
      if (glass) f = f.replace('#include <opaque_fragment>', `
          float ga=diffuseColor.a; gl_FragColor=vec4(totalDiffuse*ga+totalSpecular,ga);`)
    }
    s.fragmentShader = f
  }
  m.customProgramCacheKey = () => [basic, glass, amb].join()
  return m
}

export function make(name, tex, opt) {
  const [col, rough, metal = 0, coat = 0, o = {}] = P[name] || [[.5, .5, .5], .6]
  const color = c(...col)
  if (o.b) return patch(new T.MeshBasicMaterial({ color, map: o.map ? tex[o.map] : null }), { ...opt, basic: true })
  const m = new T[coat || o.ior ? 'MeshPhysicalMaterial' : 'MeshStandardMaterial']({ color, roughness: rough, metalness: metal, map: o.map ? tex[o.map] : null })
  if (coat) { m.clearcoat = coat; m.clearcoatRoughness = o.ccr ?? .03 }
  if (o.ior) m.ior = 1.5
  if (o.e) { m.emissive = c(...o.e); m.emissiveIntensity = o.p; m.userData.p = o.p }
  if (o.em) { m.emissive = c(1, 1, 1); m.emissiveMap = tex[o.em]; m.emissiveIntensity = .95; m.userData.p = .95 }
  if (o.a) {
    m.transparent = true; m.opacity = o.a; m.depthWrite = false; m.side = T.DoubleSide
    m.blending = T.CustomBlending; m.blendSrc = T.OneFactor; m.blendDst = T.OneMinusSrcAlphaFactor
  }
  m.userData.g = o.g; m.envMapIntensity = o.sp ?? 1
  return patch(m, { ...opt, neu: o.neu || 0, glass: !!o.a, amb: o.g === 'amb', vmin: o.v || 0 })
}

// 地坪：混凝土底色 × 烘焙光影 ＋ 即時鏡射（越平視越明顯）
export function floorMat(tex, scale = 2) {
  return new T.ShaderMaterial({
    uniforms: { ...U, map: { value: tex.floor }, lit: { value: tex.floorlit }, refl: { value: null }, tm: { value: new T.Matrix4() }, uR: { value: 1 }, uHead: { value: 0 }, uTail: { value: 0 }, uCap: { value: 0 } },
    vertexShader: 'varying vec3 w; varying vec4 r; uniform mat4 tm; void main(){ w=(modelMatrix*vec4(position,1.)).xyz; r=tm*vec4(w,1.); gl_Position=projectionMatrix*viewMatrix*vec4(w,1.); }',
    fragmentShader: `varying vec3 w; varying vec4 r; uniform sampler2D map,lit,refl; uniform float uDown,uStrip,uR,uHead,uTail,uCap; uniform vec3 uStripCol;
      float cone(vec2 p,vec2 o,float dir){ vec2 d=(p-o)*vec2(dir,1.); float x=max(d.x,0.); return smoothstep(.05,.7,x)*exp(-x*.42)*exp(-pow(d.y/(.30+x*.42),2.)*1.1); }
      void main(){ vec2 g=vec2(w.x,-w.z); vec2 lu=vec2((g.x-(${X0}))/${(X1 - X0).toFixed(2)},(g.y+${Y})/${(2 * Y).toFixed(2)});
        vec3 a=texture2D(map,(g+vec2(${-X0},${Y}))/6.4).rgb; float tone=a.g; a*=.56; vec4 l=texture2D(lit,lu); l*=l*${scale.toFixed(1)};
        vec3 E=l.r*uDown*vec3(1.,.965,.92)+l.g*uStrip*uStripCol;
        E+=uHead*vec3(1.,.97,.92)*(cone(g,vec2(2.35,.62),1.)+cone(g,vec2(2.35,-.62),1.))*1.5+uTail*vec3(1.,.03,.02)*exp(-length((g-vec2(-3.05,0.))*vec2(1.5,.75))*1.5)*.30;
        vec3 col=a*E;
        if(uR>.0){ vec3 v=normalize(cameraPosition-w); float c=clamp(v.y,0.,1.); float f=.035+.62*pow(1.-c,3.6); vec2 q=r.xy/r.w; vec3 s=vec3(0.); float k=0.;
          float rg=mix(3.4,2.0,smoothstep(.22,.42,tone));
          for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++){ float ww=(i==0?2.:1.)*(j==0?2.:1.); s+=textureLod(refl,q+vec2(float(i)*.006,float(j)*.014),rg).rgb*ww; k+=ww; }
          col=col*(1.-f*.5)+s/k*f*uR; }
        gl_FragColor=vec4(col,1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  })
}

// 板縫：遠看不到一個像素寬時改用淡化處理，線條才會連續、不會變成虛線
export function seams(list, U) {
  const by = {}
  for (const s of list) (by[s.ax] ||= []).push(s)
  const mat = new T.ShaderMaterial({
    transparent: true, depthWrite: false, side: T.DoubleSide, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4, uniforms: U,
    vertexShader: `attribute vec3 nx; attribute vec3 dir; attribute vec3 sw; varying float so; varying float a; varying float s; varying float hw; uniform vec2 uPx; uniform float uOpen[5];
      void main(){ vec3 p=position+nx*.0006; vec4 m=modelViewMatrix*vec4(p,1.); vec4 c=projectionMatrix*m, d=projectionMatrix*modelViewMatrix*vec4(p+dir*.004,1.);
        vec2 t=(d.xy/d.w-c.xy/c.w)*uPx; t=length(t)>1e-5?normalize(t):vec2(1.,0.); vec2 q=vec2(-t.y,t.x);
        vec3 nv=normalize(normalMatrix*nx); float f=abs(dot(nv,normalize(m.xyz))); float w=sw.y*projectionMatrix[1][1]*uPx.y*.5/c.w*mix(.45,1.,f);
        float o=1.;
        #ifndef DOOR
        float F=smoothstep(-.12,-.05,p.x)*(1.-smoothstep(1.1,1.3,p.x)),B=smoothstep(-1.5,-1.35,p.x)*(1.-smoothstep(-.05,.02,p.x)),K=1.-smoothstep(-1.85,-1.7,p.x),L=step(.45,p.y),R=step(.45,-p.y);
        o=(1.-min(1.,uOpen[0]*8.)*L*F)*(1.-min(1.,uOpen[1]*8.)*R*F)*(1.-min(1.,uOpen[2]*8.)*L*B)*(1.-min(1.,uOpen[3]*8.)*R*B)*(1.-min(1.,uOpen[4]*8.)*K);
        #endif
        float W=max(w,1.); a=min(1.,w/W)*o*(1.-smoothstep(3.,6.,w)*step(sw.z,0.))*step(0.,-dot(nv,normalize(m.xyz))); hw=W*.5+.7; s=sw.x*hw; c.xy+=q*s*2./uPx*c.w; gl_Position=c; hw=W*.5; so=sw.z; }`,
    fragmentShader: `varying float so; varying float a; varying float s; varying float hw; void main(){ float k=so>0.?a*so*(1.-smoothstep(0.,hw+.6,abs(s))):a*(1.-smoothstep(hw-.6,hw+.6,abs(s))); if(k<.01)discard; gl_FragColor=vec4(vec3(.012),k*.92); }`,
  })
  const door = mat.clone(); door.uniforms = U; door.defines = { DOOR: 1 }
  return Object.entries(by).map(([ax, L]) => {
    const P = [], N = [], D = [], S = [], I = []
    for (const { p, n, w, soft = 0 } of L) {                       // soft：柔邊陰影（門板摺線），寬度可逐點變化
      const k = P.length / 3
      p.forEach((q, i) => {
        const a = p[Math.max(0, i - 1)], b = p[Math.min(p.length - 1, i + 1)], d = b.map((v, j) => v - a[j]), l = Math.hypot(...d) || 1
        for (const s of [-1, 1]) { P.push(...q); N.push(...n[i]); D.push(...d.map(v => v / l)); S.push(s, Array.isArray(w) ? w[i] : w, soft) }
        if (i) { const o = k + i * 2; I.push(o - 2, o - 1, o, o - 1, o + 1, o) }
      })
    }
    const g = new T.BufferGeometry()
    for (const [nm, v, c] of [['position', P, 3], ['nx', N, 3], ['dir', D, 3], ['sw', S, 3]]) g.setAttribute(nm, new T.Float32BufferAttribute(v, c))
    g.setIndex(I)
    const o = new T.Mesh(g, ax === '車身' ? mat : door); o.name = '板縫/' + ax; o.renderOrder = 1; o.raycast = () => {}
    return [ax, o]
  })
}
