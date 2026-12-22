// 用本機的 Edge／Chrome 無畫面模式開網頁，不需要另外安裝套件
import { spawn } from 'node:child_process'
import { createServer } from 'node:http'
import { existsSync, mkdtempSync, readFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

const EXE = [process.env.BROWSER_EXE, 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Google/Chrome/Application/chrome.exe', '/usr/bin/google-chrome', '/usr/bin/chromium', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'].find(p => p && existsSync(p))
const sleep = ms => new Promise(r => setTimeout(r, ms))
export const DIST = new URL('../../dist/index.html', import.meta.url)
export const page0 = () => readFileSync(DIST, 'utf8')

export async function launch() {
  if (!EXE) throw new Error('找不到 Edge 或 Chrome，請用環境變數 BROWSER_EXE 指定')
  const dir = mkdtempSync(join(tmpdir(), 'es300h-')), pages = new Map()
  const web = createServer((q, r) => { const h = pages.get(q.url); r.writeHead(h ? 200 : 404, { 'content-type': 'text/html; charset=utf-8' }); r.end(h || '') })
  await new Promise(r => web.listen(0, '127.0.0.1', r))
  const p = spawn(EXE, ['--headless=new', '--remote-debugging-port=0', '--user-data-dir=' + dir, '--no-first-run', '--no-default-browser-check', '--disable-extensions', '--enable-gpu', '--ignore-gpu-blocklist', '--hide-scrollbars', 'about:blank'], { stdio: 'ignore' })
  const f = join(dir, 'DevToolsActivePort')
  for (let i = 0; i < 100 && !existsSync(f); i++) await sleep(100)
  await sleep(150)
  const [port, path] = readFileSync(f, 'utf8').trim().split('\n'), ws = new WebSocket(`ws://127.0.0.1:${port}${path}`)
  await new Promise((ok, no) => { ws.onopen = ok; ws.onerror = no })
  let id = 0; const wait = new Map(), on = []
  ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id) { const w = wait.get(m.id); wait.delete(m.id); m.error ? w[1](new Error(m.error.message)) : w[0](m.result) } else on.forEach(f => f(m)) }
  const send = (method, params = {}, sessionId) => new Promise((ok, no) => { wait.set(++id, [ok, no]); ws.send(JSON.stringify({ id, method, params, sessionId })) })
  let n = 0
  return {
    async open(html, { w = 1280, h = 720, before = '', ready = true, reduce = true, mobile = false } = {}) {
      const u = '/' + ++n; pages.set(u, html)
      const { targetId } = await send('Target.createTarget', { url: 'about:blank' }), { sessionId: s } = await send('Target.attachToTarget', { targetId, flatten: true }), errors = []
      on.push(m => { if (m.sessionId !== s) return; if (m.method === 'Runtime.exceptionThrown') errors.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text); if (m.method === 'Runtime.consoleAPICalled' && ['error', 'assert'].includes(m.params.type)) errors.push(m.params.args.map(a => a.value ?? a.description).join(' ')) })
      await send('Runtime.enable', {}, s); await send('Page.enable', {}, s)
      const size = (w, h) => send('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile }, s)
      await size(w, h); if (mobile) await send('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 }, s)
      if (reduce) await send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: 'reduce' }] }, s)
      if (before) await send('Page.addScriptToEvaluateOnNewDocument', { source: before }, s)
      await send('Page.navigate', { url: `http://127.0.0.1:${web.address().port}${u}` }, s)
      const ev = async x => { const r = await send('Runtime.evaluate', { expression: `(async()=>{${x}})()`, awaitPromise: true, returnByValue: true }, s); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text); return r.result.value }
      if (ready) { let ok; for (let i = 0; i < 300 && !(ok = await ev('return !!window.__es').catch(() => 0)); i++) await sleep(100); if (!ok) throw new Error('網頁沒有載入完成：' + await ev("return document.querySelector('#lt')?.textContent")) }
      return { ev, errors, size, send: (m, p) => send(m, p, s), shot: async () => Buffer.from((await send('Page.captureScreenshot', { format: 'png' }, s)).data, 'base64'), close: () => send('Target.closeTarget', { targetId }) }
    },
    async quit() { await send('Browser.close').catch(() => 0); web.close(); await sleep(400); try { rmSync(dir, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }) } catch { /* 暫存資料夾清不掉不影響結果 */ } },
  }
}
export function tally(title) {
  let ok = 0; const bad = [], t = Date.now()
  return { check(n, v, d = '') { if (v) ok++; else { bad.push(n); console.log('  ✗', n, d) } }, end() { console.log(`${title} ${ok}/${ok + bad.length}${bad.length ? ' 失敗：' + bad.join('、') : ' 全部通過'}（${((Date.now() - t) / 1000).toFixed(0)} 秒）`); process.exitCode = bad.length ? 1 : process.exitCode || 0 } }
}
