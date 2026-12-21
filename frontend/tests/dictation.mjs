// Isolated local FastAPI. Only the browser recognition events are simulated.
import {chromium} from 'playwright'
import assert from 'node:assert/strict'
const browser=await chromium.launch({channel:'chrome'})
try {
  const page=await browser.newPage({viewport:{width:390,height:844},reducedMotion:'reduce'})
  const errors=[], writes=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,100))})
  page.on('request',r=>{
    if(r.method()==='POST' && /\/(segments|audio|approve)$/.test(new URL(r.url()).pathname)) writes.push(r.postDataJSON())
  })
  await page.addInitScript(()=>{
    class Voice {
      start(){window.mic=this}
      stop(){this.onend()}
      abort(){this.aborted=true}
      emit(...parts){this.onresult({results:parts.map(([transcript,isFinal])=>({0:{transcript},isFinal}))})}
    }
    Voice.prototype.processLocally=false
    Voice.available=async()=>sessionStorage.pack||'downloadable'
    Voice.install=()=>new Promise(()=>{})
    window.SpeechRecognition=undefined
    window.webkitSpeechRecognition=sessionStorage.unsupported?undefined:Voice
  })
  await page.goto('http://127.0.0.1:3178/meetings/live')
  await page.locator('#live-title').fill('QA transcription')
  await page.getByLabel('Nom 1',{exact:true}).fill('Ahmed')
  await page.getByText('Créer et ouvrir la salle').click()
  await page.getByText('Démarrer la réunion').click()
  const button=name=>page.getByRole('button',{name,exact:true})
  const consent=page.locator('.dictation input')
  const draft=page.getByLabel('Saisie manuelle')
  const start=button('Activer le micro')
  await start.waitFor()
  assert(await start.isDisabled())
  await button('Télécharger le français pour la dictée locale').click()
  await consent.check()
  await start.click()
  await page.getByText('En attente du micro…').waitFor()
  assert.equal(await page.locator('.rec-on').count(),0)
  assert.equal(await page.evaluate(()=>window.mic.lang),'fr-FR')
  await page.evaluate(()=>window.mic.onerror({error:'network'}))
  await page.getByText(/Service vocal inaccessible/).waitFor()
  await start.click()
  await page.evaluate(()=>window.mic.onaudiostart())
  await page.locator('.rec-on').waitFor()
  await page.evaluate(()=>window.mic.emit(['Ahmed prend',false]))
  await page.locator('.dictation-preview').waitFor()
  assert.equal(await draft.inputValue(),'')
  await consent.uncheck()
  await page.evaluate(()=>window.mic.emit(['stale',true]))
  assert.equal(await draft.inputValue(),'')
  assert(await page.evaluate(()=>window.mic.aborted))
  await consent.check()
  await start.click()
  await page.evaluate(()=>{
    const m=window.mic
    m.onaudiostart()
    m.emit(['Ahmed prend en charge la partie IA.',true])
    m.emit(['Ahmed prend en charge la partie IA.',true],['Nous avons décidé de choisir Azure.',true])
  })
  assert.equal(await draft.inputValue(),'Ahmed prend en charge la partie IA. Nous avons décidé de choisir Azure.')
  assert(await button('Ajouter').isDisabled())
  await button('Terminer la dictée').click()
  const text=(await draft.inputValue())+' Il faudra vérifier le prototype RAG pour le 10 janvier 2027.'
  await draft.fill(text)
  await page.getByLabel('Locuteur',{exact:true}).selectOption({label:'Ahmed'})
  assert.equal(writes.length,0)
  await button('Ajouter').click()
  await page.getByText('2 non confirmée(s)',{exact:true}).waitFor()
  assert.equal(writes.length,1)
  assert.equal(writes[0].text,text)
  assert.equal(writes[0].speaker,'Ahmed')
  assert.equal(await page.locator('.nodes button').last().locator('b').textContent(),'0')
  await start.click()
  await page.evaluate(()=>window.mic.onaudiostart())
  await button('Pause').click()
  await button('Reprendre').waitFor()
  assert(await page.evaluate(()=>window.mic.aborted))
  await button('Reprendre').click()
  await start.waitFor()
  assert(await start.isDisabled())
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1))
  await page.evaluate(()=>{sessionStorage.pack='available'})
  await page.reload()
  await page.locator('.dictation select').waitFor()
  await consent.check()
  await start.click()
  assert(await page.evaluate(()=>window.mic.processLocally))
  await button('Annuler la dictée').click()
  await page.locator('.dictation select').selectOption('browser')
  assert(await start.isDisabled())
  await page.evaluate(()=>{sessionStorage.unsupported='yes'})
  await page.reload()
  await page.getByText(/Reconnaissance vocale indisponible/).waitFor()
  await draft.fill('Saisie de secours')
  assert(await button('Ajouter').isEnabled())
  await button('Arrêter la réunion').click()
  await button('Rouvrir la réunion').waitFor()
  assert.deepEqual(errors,[])
  console.log('PASS consent, errors, timing, interim, revoke, deduplication, review, FastAPI, 2 pending proposals, 0 tasks, pause, manual fallback, console')
} finally {await browser.close()}
