import { useEffect, useRef, useState } from 'react'

export function Signal({stage=0,level=0,paused=false}:{stage?:number;level?:number;paused?:boolean}) {
  const ref=useRef<HTMLCanvasElement>(null)
  const input=useRef({stage,level,paused})
  input.current={stage,level,paused}
  const [ready,setReady]=useState(false)
  useEffect(()=>{
    const canvas=ref.current!
    const media=matchMedia('(prefers-reduced-motion: reduce)')
    let live=true,visible=false,raf=0,clock=0,prev=0,phase=stage,px=0,py=0,x=0,y=0,amplitude=0
    let quality=Math.min(devicePixelRatio,1.65), slow=0
    let engine: ReturnType<typeof import('../lib/signal').buildSignal>
    function resize(){
      canvas.width=Math.max(1,Math.round(canvas.clientWidth*quality))
      canvas.height=Math.max(1,Math.round(canvas.clientHeight*quality))
      schedule()
    }
    function schedule(){
      if(!raf && live && visible && !document.hidden && engine)raf=requestAnimationFrame(draw)
    }
    function draw(now:number){
      raf=0
      if(!engine||!visible||!live||document.hidden)return
      const {stage,level,paused}=input.current
      const still=media.matches||paused||document.documentElement.dataset.motion==='off'
      const delta=now-prev
      if(!still&&delta<(slow>=14?62:32)){schedule();return}
      prev=now
      if(delta>72&&delta<800&&++slow===14){
        quality=Math.min(quality,.94);resize()
      }
      if(!still)clock+=Math.min(delta,60)*.00062
      phase+=(stage-phase)*(still?1:.105)
      x+=(px-x)*.08;y+=(py-y)*.08
      amplitude+=(Math.min(1,Math.max(0,level))-amplitude)*.3
      engine.draw(clock,phase,still?0:x,still?0:y,still?0:amplitude)
      if(!still)schedule()
    }
    function move(e:PointerEvent){
      const b=canvas.getBoundingClientRect()
      px=((e.clientX-b.left)/b.width-.5)*.9
      py=((e.clientY-b.top)/b.height-.5)*.52
    }
    function reset(){px=py=0}
    function lost(){engine?.dispose();engine=undefined;setReady(false)}
    const observer=new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;schedule()})
    observer.observe(canvas)
    const resizer=new ResizeObserver(resize)
    resizer.observe(canvas)
    const wake=new MutationObserver(schedule)
    wake.observe(canvas,{attributes:true,attributeFilter:['data-phase','data-pause']})
    wake.observe(document.documentElement,{attributes:true,attributeFilter:['data-motion']})
    canvas.addEventListener('pointermove',move)
    canvas.addEventListener('pointerleave',reset)
    canvas.addEventListener('webglcontextlost',lost)
    document.addEventListener('visibilitychange',schedule)
    media.addEventListener('change',schedule)
    // Let the content and fallback paint before compiling the GPU program.
    let paint=requestAnimationFrame(()=>{paint=requestAnimationFrame(()=>{
      if(!live)return
      import('../lib/signal').then(({buildSignal})=>{
        if(!live)return
        engine=buildSignal(canvas)
        if(engine){resize();setReady(true)}
      }).catch(()=>{ /* Keep the fallback if graphics are unavailable. */ })
    })})
    return ()=>{
      live=false;cancelAnimationFrame(paint);cancelAnimationFrame(raf);engine?.dispose()
      observer.disconnect();resizer.disconnect();wake.disconnect()
      canvas.removeEventListener('pointermove',move)
      canvas.removeEventListener('pointerleave',reset)
      canvas.removeEventListener('webglcontextlost',lost)
      document.removeEventListener('visibilitychange',schedule)
      media.removeEventListener('change',schedule)
    }
  },[])
  return <div aria-hidden="true" className="signal">
    {!ready&&<svg viewBox="-220 -220 440 440">
      {Array.from({length:112},(_,i)=><ellipse key={i} cx={109+13*Math.sin(i*.17)} rx={48+16*Math.sin(i*.112+stage)} ry="29"
        transform={'rotate('+i*360/112+')'} fill="none" stroke={'hsl('+(13-140*i/112+stage*24)+' 95% 71%)'} />)}
    </svg>}
    <canvas ref={ref} data-phase={stage} data-pause={paused}/>
  </div>
}
