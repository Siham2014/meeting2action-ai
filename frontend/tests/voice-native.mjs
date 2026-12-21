// Local QA API only. Pass an absolute path to a synthetic French WAV.
import {chromium} from 'playwright'
import {existsSync} from 'node:fs'
import {resolve} from 'node:path'
import assert from 'node:assert/strict'
const file = resolve(process.argv[2] || 'missing.wav')
assert(existsSync(file) && file.endsWith('.wav'))
const browser = await chromium.launch({channel:'chrome',args:[
  '--use-fake-device-for-media-stream','--use-file-for-fake-audio-capture='+file
]})
try {
  const ctx = await browser.newContext({reducedMotion:'reduce'})
  const page = await ctx.newPage()
  page.on('pageerror',e=>console.error(e.message))
  page.on('console',m=>{if(m.type()==='error') console.error(m.text().slice(0,100))})
  const base = 'http://127.0.0.1:3178'
  await page.goto(base+'/meetings/live')
  await page.locator('#live-title').fill('QA voix synthétique')
  await page.getByLabel('Nom 1',{exact:true}).fill('Ahmed')
  await page.getByText('Créer et ouvrir la salle').click()
  await page.getByText('Démarrer la réunion').click()
  const consent = page.locator('.dictation input')
  const start = page.getByText('Activer le micro',{exact:true})
  const draft = page.getByLabel('Saisie manuelle')
  await consent.waitFor()
  await ctx.grantPermissions([],{origin:base})
  await consent.check()
  await start.click()
  await page.locator('.dictation [role=alert]').waitFor()
  console.log('Denied',await page.locator('.dictation [role=alert]').innerText())
  assert.match(await page.locator('.dictation [role=alert]').innerText(),/refusé/)
  assert(!await page.locator('.rec-on').count())
  await ctx.grantPermissions(['microphone'],{origin:base})
  console.log('Virtual mic',await page.evaluate(async()=>{
    const stream=await navigator.mediaDevices.getUserMedia({audio:true})
    const track=stream.getAudioTracks()[0]
    const status=[track.readyState,track.label.includes('Fake'),track.getSettings().sampleRate]
    track.stop()
    return status
  }))
  await page.reload()
  await consent.waitFor()
  const install = page.getByText('Télécharger le français pour la dictée locale')
  if(process.env.TEST_PACK && await install.isVisible()){
    await install.click()
    await page.locator('.dictation select,.dictation [role=alert]').first().waitFor({timeout:60000}).catch(()=>{})
  }
  if(process.env.TEST_PACK && await page.locator('.dictation select').count()) await page.locator('.dictation select').selectOption('local')
  console.log(await page.locator('.dictation strong').innerText())
  await consent.check()
  await start.click()
  await page.locator('.rec-on,.dictation [role=alert]').first().waitFor({timeout:35000})
  console.log('Capture indicator',await page.locator('.rec-indicator').innerText())
  await page.waitForTimeout(11500)
  const finish = page.getByText('Terminer la dictée',{exact:true})
  if(await finish.isVisible()) await finish.click()
  await start.waitFor({timeout:10000})
  const text=await draft.inputValue()
  console.log('Result',text.slice(0,180),await page.locator('.dictation [role=alert]').allTextContents())
  await page.getByText('Arrêter la réunion',{exact:true}).click()
  await page.getByText('Rouvrir la réunion').waitFor()
  if(text==='simulation') console.log('Chrome simulated the speech service. French recognition NOT verified.')
  else assert.match(text,/rapport|vendredi|bonjour/i)
}finally{await browser.close()}
