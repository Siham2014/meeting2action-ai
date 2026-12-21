import { useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowUpRight, Radio, AudioLines, CheckCheck, ScanText, Fingerprint, Pause, Play } from 'lucide-react'
import type { LiveState } from '../types/live'
import type { DashboardMetrics } from '../types'
import { Signal } from './Signal'

function Dial({stage,level=0,still=false}:{stage:number;level?:number;still?:boolean}){
  const [pause,setPause]=useState(false)
  return <div className="dial">
    <Signal stage={stage} level={level} paused={still||pause}/>
    {!still&&<button type="button" className="pause" aria-label={pause?'Animer le signal':'Suspendre le signal'} onClick={()=>setPause(!pause)}>{pause?<Play/>:<Pause/>}</button>}
  </div>
}

export function Overview({data}:{data:DashboardMetrics|null}){
  const {total_actions:total=0,approved=0,in_review:review=0,blocked=0}=data||{}
  const ratio=total?approved/total:0
  return <section className="studio-dark overview" aria-label="Progression des actions">
    <div>
      <div className="kicker"><CheckCheck size={17}/>Résultats validés</div>
      <h2>{total?<><em>{Math.round(100*ratio)} %</em> <span>{approved} sur {total} actions</span></>:<>Votre première réunion</>}</h2>
      <div className="meter" aria-hidden="true"><i style={{width:ratio*100+'%'}}/></div>
      <Link to={review?'/validation':total?'/actions':'/meetings/import'}>
        {review?review+' à vérifier':blocked?blocked+' en blocage':total?'Consulter les actions':'Importer une transcription'} <ArrowUpRight size={18}/>
      </Link>
    </div>
    <Dial stage={ratio*3}/>
  </section>
}

export function RoomSignal({state,level}:{state:LiveState;level:number}){
  const [selection,select]=useState<number|null>(null)
  const approved=state.proposals.filter(p=>p.status==='APPROVED')
  const candidates=state.proposals.filter(p=>p.status==='PROPOSED')
  const decisions=state.insights.filter(i=>i.kind==='decision')
  const nodes=[
    {label:'Interventions',icon:AudioLines,lines:state.segments.map(s=>s.text)},
    {label:'Décisions repérées',icon:Radio,lines:decisions.map(i=>i.text)},
    {label:'À vérifier',icon:ScanText,lines:candidates.map(p=>p.text)},
    {label:'Tâches créées',icon:Fingerprint,lines:approved.map(p=>p.text)}
  ]
  const current=selection??(candidates.length?2:approved.length?3:decisions.length?1:0)
  const lines=nodes[current].lines
  const [index,pick]=useState<number|null>(null)
  const cursor=index===null?lines.length-1:Math.min(index,lines.length-1)
  const engine=state.proposals[state.proposals.length-1]?.engine
  return <section className="studio-dark room-map" aria-label="Parcours des décisions">
    <Dial stage={current} level={level} still={state.session?.status!=='active'}/>
    <div className="room-info">
      <div className="room-meta">
        <div className="kicker">{engine==='llm'?'LLM et contrôles':engine?'Analyse par règles':'Suivi de séance'}</div>
        <div className="roster" aria-label="Participants inscrits">
          {state.participants.slice(0,6).map(n=><span key={n} title={n} aria-label={n}>{n.slice(0,2).toUpperCase()}</span>)}
          {state.participants.length>6&&<small>+{state.participants.length-6}</small>}
        </div>
      </div>
      <div className="nodes">
        {nodes.map(({icon:Icon,label,lines},i)=><button type="button" key={label} aria-pressed={i===current} onClick={()=>{pick(null);select(i===selection?null:i)}}>
          <Icon size={18}/><b>{lines.length}</b><span>{label}</span>
        </button>)}
      </div>
      <div className="last-line" key={current}>
        {lines.length? <><span>{index===null?'Dernier élément':(cursor+1)+' / '+lines.length}</span> {lines[cursor]}</>:['Ajoutez la première intervention dans la transcription.','Les décisions détectées resteront à vérifier.','Les propositions attendent votre accord.','L’approbation d’une proposition crée une tâche.'][current]}
      </div>
      {selection!==null&&<div className="browse">
        {lines.length>1&&<>
          <button type="button" disabled={cursor<1} onClick={()=>pick(cursor-1)}>← Précédent</button>
          <button type="button" disabled={cursor>=lines.length-1} onClick={()=>pick(cursor+1)}>Suivant →</button>
        </>}
        <button type="button" onClick={()=>{pick(null);select(null)}}>Reprendre le suivi automatique</button>
      </div>}
    </div>
  </section>
}

export function Preparation({title,names,text}:{title:string;names:string[];text?:string}){
  const fields=[['Titre de la réunion',!!title.trim()],['Participants',names.some(n=>n.trim())]] as const
  const steps:readonly (readonly [string,boolean])[]=text===undefined?fields:[...fields,['Transcription',!!text.trim()]]
  const done=steps.filter(([,ok])=>ok).length
  return <aside className="prep studio-dark" aria-label="Préparation">
    <div className="kicker">Préparation · {done} / {steps.length}</div>
    <Dial stage={done*3/steps.length} still/>
    <h2>{done===steps.length?'Prêt à poursuivre':'Avant de commencer'}</h2>
    {steps.map(([name,ok])=><div className="check-line" key={name}>
      <span>{name}</span><span>{ok?'Renseigné':'À compléter'}</span>
    </div>)}
    <p>{text===undefined?'Ouvrir une salle ne démarre pas le micro. Recueillez l’accord de chaque participant.':'Après l’import, lancez l’extraction. Vous pourrez relire chaque proposition avant de l’accepter.'}</p>
  </aside>
}
