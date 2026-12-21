import {chromium} from 'playwright'
import assert from 'node:assert/strict'
const browser=await chromium.launch({channel:'chrome'})
const page=await browser.newPage({viewport:{width:390,height:844},reducedMotion:'reduce'})
const base=process.env.STUDIO_URL||'http://127.0.0.1:3178'
try {
 await page.goto(base+'/validation',{waitUntil:'networkidle'})
 for(const width of [390,1440,390,320]){
   await page.setViewportSize({width,height:844})
   await page.waitForTimeout(550)
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'validation overflow at '+width)
   console.log('layout',await page.evaluate(()=>[innerWidth,document.documentElement.scrollWidth,
     [...document.querySelectorAll('*')].filter(e=>e.getBoundingClientRect().right>innerWidth+1).slice(0,4).map(e=>[e.tagName,e.className.toString(),Math.round(e.getBoundingClientRect().right)])]))
 }
 await page.setViewportSize({width:1360,height:850})
 await page.goto(base,{waitUntil:'networkidle'})
 await page.evaluate(()=>document.fonts.ready)
 await page.waitForTimeout(800)
 console.log('paint',await page.evaluate(()=>[performance.getEntriesByName('first-contentful-paint')[0]?.startTime,performance.getEntriesByType('navigation')[0].domContentLoadedEventEnd,document.querySelectorAll('.signal svg').length]))
 const a=await page.screenshot()
 await page.waitForTimeout(300)
 const b=await page.screenshot()
 assert(a.equals(b),'unstable reduced motion')
 await page.locator('.step-track button').last().click()
 await page.waitForTimeout(500)
 assert(!(await page.screenshot()).equals(b),'stage did not change')
 console.log('Reduced motion stable, stage changed')
 await page.addInitScript(()=>{
   const get=HTMLCanvasElement.prototype.getContext
   HTMLCanvasElement.prototype.getContext=function(k,...args){return k==='webgl2'?null:get.call(this,k,...args)}
 })
 await page.reload({waitUntil:'networkidle'})
 await page.locator('.signal svg').waitFor()
 await page.screenshot({path:'../docs/studio/fallback.jpg',quality:88})
 await page.getByRole('link',{name:'Mon espace',exact:true}).first().click()
 await page.getByRole('heading',{name:'Tableau de bord'}).waitFor()
 console.log('SVG fallback and navigation OK')
} finally {await browser.close()}