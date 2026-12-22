// 打包成單一 HTML：模型、貼圖、程式全部內嵌，雙擊就能開。
import { rolldown } from 'rolldown'
import { gzipSync } from 'node:zlib'
import { readFileSync, writeFileSync, mkdirSync, readdirSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const H = dirname(fileURLToPath(import.meta.url))
const r = (...p) => readFileSync(join(H, ...p))
const bundle = await rolldown({ input: join(H, 'src/main.js'), platform: 'browser' })
const { output } = await bundle.generate({ format: 'iife', minify: true })
const js = output[0].code.replaceAll('</script', '<\\/script')
const meta = r((process.env.DATA || 'data') + '/model.json').toString()
const model = gzipSync(r((process.env.DATA || 'data') + '/model.bin'), { level: 9 }).toString('base64')
const img = {}
for (const f of readdirSync(join(H, 'assets'))) img[f.replace('.webp', '')] = 'data:image/webp;base64,' + r('assets', f).toString('base64')
const html = r('src/index.html').toString()
  .replace('/*CSS*/', () => r('src/style.css').toString())
  .replace('/*META*/', () => meta)
  .replace('/*IMG*/', () => JSON.stringify(img))
  .replace('/*MODEL*/', () => model)
  .replace('/*JS*/', () => js)
mkdirSync(join(H, '../dist'), { recursive: true })
writeFileSync(join(H, '../dist/index.html'), html)
console.log('dist/index.html', (html.length / 1e6).toFixed(2), 'MB', '模型', (model.length / 1e6).toFixed(2), '程式', (js.length / 1e6).toFixed(2))
