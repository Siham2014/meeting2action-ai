// Real browser recognition with synthetic French speech. Physical access denied.
// Run only against the isolated QA server with an artificial WAV.
import {chromium} from 'playwright'
import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
const wav=readFileSync(process.argv[2]).toString('base64')
const browser=await chromium.launch({channel:'chrome'})
try {
  const page=await browser.newPage({permissions:[],reducedMotion:'reduce'})
  const errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,100))})
  await page.goto('http://127.0.0.1:3178/meetings/live')
  await page.locator('#live-title').fill('QA français · piste synthétique')
  await page.getByLabel('Nom 1',{exact:true}).fill('Ahmed')
  await page.getByText('Créer et ouvrir la salle').click()
  await page.getByText('Démarrer la réunion').click()
  const consent=page.locator('.dictation input')
  await consent.waitFor()
  await page.evaluate(async audio=>{
    const S=window.SpeechRecognition||window.webkitSpeechRecognition
    const ctx=new AudioContext()
    const buffer=await ctx.decodeAudioData(Uint8Array.from(atob(audio),c=>c.charCodeAt(0)).buffer)
    const output=ctx.createMediaStreamDestination()
    const input=ctx.createBufferSource()
    input.buffer=buffer
    input.connect(output)
    await ctx.resume()
    const [track]=output.stream.getAudioTracks()
    if((await navigator.permissions.query({name:'microphone'})).state!=='denied') throw Error('Hardware must be denied')
    const nativeStart=S.prototype.start
    // Replace only the audio source. No simulated recognition events or transcripts.
    S.prototype.start=function(){
      this.addEventListener('audiostart',()=>input.start(ctx.currentTime+.5))
      this.addEventListener('end',()=>{track.stop();void ctx.close()})
      input.onended=()=>setTimeout(()=>this.stop(),1500)
      nativeStart.call(this,track)
    }
  },wav)
  const mode=page.locator('.dictation select')
  if(await mode.count()) await mode.selectOption('browser')
  await consent.check()
  await page.getByText('Activer le micro',{exact:true}).click()
  await page.locator('.rec-on').waitFor()
  await page.getByText('Activer le micro',{exact:true}).waitFor()
  const draft=page.getByLabel('Saisie manuelle')
  const text=await draft.inputValue()
  console.log('Recognition',text.slice(0,200),await page.locator('.dictation [role=alert]').allTextContents())
  assert.match(text,/rapport.*vendredi/i)
  await draft.fill('Ahmed doit préparer le rapport pour vendredi. Nous avons décidé de choisir Azure.')
  await page.getByLabel('Locuteur',{exact:true}).selectOption({label:'Ahmed'})
  await page.getByText('Ajouter',{exact:true}).click()
  await page.locator('.segment-text').first().waitFor()
  await page.locator('.nodes button').nth(2).locator('b').filter({hasText:/[1-9]/}).waitFor()
  console.log('Room counts',await page.locator('.nodes button b').allTextContents())
  assert.equal(await page.locator('.nodes button').last().locator('b').textContent(),'0')
  await page.getByText('Arrêter la réunion',{exact:true}).click()
  await page.getByText('Rouvrir la réunion').waitFor()
  assert.deepEqual(errors,[])
}finally{await browser.close()}
