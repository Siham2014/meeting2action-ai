// Run from frontend with the isolated local QA API. No production writes.
import { chromium } from 'playwright'
import { AxeBuilder } from '@axe-core/playwright'
import assert from 'node:assert/strict'
import fs from 'node:fs/promises'
const base=process.env.STUDIO_URL || 'http://127.0.0.1:3178'
const local=new URL(base).hostname==='127.0.0.1'
const browser=await chromium.launch({channel:'chrome',headless:true})
const ctx=await browser.newContext({viewport:{width:1440,height:900},reducedMotion:'reduce'})
const page=await ctx.newPage()
page.setDefaultTimeout(45000)
const errors=[]
page.on('pageerror',err=>errors.push(err.message))
page.on('console',msg=>{if(msg.type()==='error')errors.push(msg.text().slice(0,100))})
const out='../docs/studio/'
await fs.mkdir(out,{recursive:true})
const audit=async(name,path,w=1440,h=900)=>{
 await page.setViewportSize({width:w,height:h})
 if(path) await page.goto(base+path,{waitUntil:'networkidle',timeout:60000})
 await page.evaluate(()=>document.fonts.ready)
 await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done))))
 await page.waitForTimeout(650)
 const metrics=await page.evaluate(()=>({
   overflow:document.documentElement.scrollWidth-innerWidth,
   graphics:document.querySelector('.signal')?.querySelector('svg')?'svg':document.querySelector('canvas')?'webgl':'none',
   fcp:Math.round(performance.getEntriesByName('first-contentful-paint')[0]?.startTime||0),
   apiError:/Failed to fetch|Erreur de chargement/.test(document.body.innerText)
 }))
 await page.screenshot({path:out+name+'.jpg',quality:88,animations:'disabled'})
 const issues=process.env.FAST?[]:(await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21a','wcag21aa']).analyze()).violations
 console.log(name,JSON.stringify(metrics),issues.map(i=>[i.id,i.nodes.length,i.nodes[0].target[0]]))
 if(issues.length)errors.push(name+' accessibility')
 if(metrics.overflow>1)console.log(await page.evaluate(()=>[...document.querySelectorAll('body *')].filter(el=>el.getBoundingClientRect().right>innerWidth+1).slice(0,4).map(el=>[el.tagName,String(el.className)])))
 if(metrics.overflow>1||metrics.apiError)errors.push(name+' layout/API')
}
try {
 await audit('hero','/')
 if(process.env.ONLY_HERO) {
   await audit('mobile','/',390,844)
 }else {
   await page.locator('.step-track button').nth(2).click()
   assert.equal(await page.locator('canvas').getAttribute('data-phase'),'2')
   await audit('mobile','/',390,844)
   for(const [name,path] of Object.entries({dashboard:'/dashboard',setup:'/meetings/live',import:'/meetings/import',actions:'/actions',validation:'/validation',history:'/history'})){
     await audit(name,path)
     await audit(name+'-mobile',null,390,844)
   }
   await audit('tablet','/dashboard',820,1080)
   if(local&&process.env.LIVE){
     await page.goto(base+'/meetings/live')
     await page.locator('#live-title').fill('Atelier produit · Assistant IA')
     await page.getByLabel('Nom 1',{exact:true}).fill('Ahmed')
     await page.getByText('Créer et ouvrir la salle').click()
     await page.getByText('Démarrer la réunion').click()
     await page.getByLabel('Saisie manuelle').fill('Ahmed prend en charge la partie IA. Nous avons décidé de choisir Azure. Il faudra vérifier le prototype RAG pour le 10 janvier 2027.')
     await page.getByText('Ajouter',{exact:true}).click()
     await page.getByText('2 non confirmée(s)',{exact:true}).waitFor()
     await audit('live',null)
     await audit('live-mobile',null,390,844)
     await page.locator('.nodes button').nth(2).click()
     await page.locator('.browse button').first().click()
     await page.locator('.last-line').getByText('1 / 2',{exact:true}).waitFor()
     await page.locator('.browse button').nth(1).click()
     await page.locator('.last-line').getByText('2 / 2',{exact:true}).waitFor()
     await page.getByText('Reprendre le suivi automatique').click()
     await page.locator('.browse').waitFor({state:'detached'})
     await page.getByText('Arrêter la réunion',{exact:true}).click()
     await page.getByText('Rouvrir la réunion').waitFor()
   }
 }
 console.log('errors',errors)
 assert.deepEqual(errors,[])
}finally{await browser.close()}
