// Capture d'écrans via Chrome DevTools Protocol (Node >= 22). Usage: node shoot.mjs outDir base mid
import { spawn } from 'node:child_process'
import fs from 'node:fs'
const [out, base, mid] = process.argv.slice(2)
fs.mkdirSync(out, { recursive: true })
const chromePath = 'C:/Program Files/Google/Chrome/Application/chrome.exe'
const ud = out + '/_profile'
const ch = spawn(chromePath, ['--headless=new', '--disable-gpu', '--hide-scrollbars', '--remote-debugging-port=9333', `--user-data-dir=${ud}`, '--window-size=1440,900', 'about:blank'], { stdio: 'ignore' })
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
let targets
for (let i = 0; i < 40; i++) { try { targets = await (await fetch('http://127.0.0.1:9333/json')).json(); if (targets.length) break } catch {} await sleep(500) }
const page = targets.find((t) => t.type === 'page')
const ws = new WebSocket(page.webSocketDebuggerUrl)
await new Promise((r) => (ws.onopen = r))
let id = 0; const pend = new Map()
ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id && pend.has(d.id)) { pend.get(d.id)(d.result ?? d); pend.delete(d.id) } }
const send = (method, params = {}) => new Promise((r) => { const i = ++id; pend.set(i, r); ws.send(JSON.stringify({ id: i, method, params })) })
await send('Page.enable'); await send('Runtime.enable')
await send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 1000, deviceScaleFactor: 1.5, mobile: false })
const only = process.argv[5]; const lid = process.argv[6]
const pages = only === 'live2' ? { livedemo: `meetings/${lid}/live`, review: `meetings/${lid}/review` } : { dashboard: 'dashboard', import: 'meetings/import', detail: `meetings/${mid}`, proposals: `meetings/${mid}/proposals`, actions: 'actions', validation: 'validation', history: 'history', live: `meetings/${mid}/live` }
for (const [n, p] of Object.entries(pages)) {
  await send('Page.navigate', { url: `${base}/${p}` })
  await sleep(n === 'dashboard' ? 12000 : 6000)
  const h = ['proposals','livedemo','detail','review'].includes(n) ? 1450 : 1000
  const r = await send('Page.captureScreenshot', { format: 'png' })
  fs.writeFileSync(`${out}/${n}.png`, Buffer.from(r.data, 'base64'))
  console.log('ok', n, h)
}
ws.close(); ch.kill(); process.exit(0)
