import { useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowUpRight, ArrowRight, AudioLines, CheckCheck, ScanText, Fingerprint, Pause, Play, ChevronDown, FileInput, Mic } from 'lucide-react'
import { Signal } from '../components/Signal'

export function Brand(){
  return <Link to="/" className="wordmark" title="Accueil">
    <img width="38" height="38" alt="" src="/favicon.svg"/>
    <span>Meeting2Action</span><sup>AI</sup>
  </Link>
}

const steps=[
  {icon:AudioLines,name:'Conversation',copy:'Dictez ou importez vos échanges. Chaque phrase reste accessible pour vérifier le contexte.'},
  {icon:ScanText,name:'Décision',copy:'Relisez les engagements détectés, leur source et les informations qui restent à préciser.'},
  {icon:Fingerprint,name:'Validation',copy:'Corrigez le responsable ou la date. Seule votre approbation crée une tâche.'},
  {icon:CheckCheck,name:'Résultat',copy:'Suivez les blocages et les preuves de livraison, puis validez le travail réalisé.'}
]
const faqs=[
  ['Comment démarrer sans micro ?', 'Importez une transcription ou ouvrez une salle et saisissez chaque intervention. Les participants peuvent être ajoutés dès la préparation.'],
  ['Qui décide de créer une tâche ?', 'Vous gardez la main. Une proposition reste modifiable et peut être rejetée. Après approbation, elle rejoint le suivi des actions.'],
  ['Que fait l’IA dans la démo ?', 'Sur Vercel, des règles analysent le texte. Les modèles Qwen et Whisper nécessitent une installation locale. La dictée sur l’appareil dépend de votre navigateur.'],
  ['Où sont conservées mes réunions ?', 'Sur la démo en ligne, un identifiant dans ce navigateur donne accès à votre espace de test. Les rôles sont simulés. Utilisez uniquement des données fictives.']
]
export function Landing(){
  const [stage,setStage]=useState(0)
  const [pause,setPause]=useState(false)
  const [started,setStarted]=useState(false)
  function select(i:number){setStage(i);setStarted(true)}
  return <div className="landing">
    <header className="studio-nav">
      <Brand/>
      <nav aria-label="Découvrir"><a href="#parcours">Fonctionnement</a><a href="#questions">Questions</a></nav>
      <Link className="enter" to="/dashboard">Mon espace <ArrowUpRight size={18}/></Link>
    </header>
    <main id="contenu">
      <div className="hero">
        <div className="intro">
          <div className="eyebrow"><AudioLines size={19}/> Assistant de réunion</div>
          <h1>De la parole <br/>à <em>l’action.</em></h1>
          <p>Transformez vos réunions en tâches concrètes. Vous validez chaque engagement et suivez sa réalisation.</p>
          <div className="hero-actions">
            <Link className="enter bright" to="/meetings/live"><Mic size={19}/> Nouvelle réunion <ArrowUpRight size={19}/></Link>
            <Link className="text-link" to="/meetings/import"><FileInput size={18}/> Importer un texte</Link>
          </div>
        </div>
        <div className="sculpture">
          <Signal stage={stage} paused={pause}/>
          <div className="signal-label"><span className="pulse-mark"/> 0{stage+1} &nbsp;/&nbsp; {steps[stage].name}</div>
          <button className="pause" aria-label={pause?'Animer le signal':'Suspendre l’animation'} onClick={()=>setPause(!pause)}>{pause?<Play/>:<Pause/>}</button>
        </div>
      </div>
      <section id="parcours" aria-label="Explorer les quatre étapes">
        <div className="step-track">
          {steps.map(({icon:Icon,name},i)=><button key={name} aria-pressed={stage===i} onClick={()=>select(i)}>
            <small>0{i+1}</small><Icon size={22}/>{name}
          </button>)}
        </div>
        <div className="step-body" aria-live="polite">
          <p key={stage}>{steps[stage].copy}</p>
          {stage===3?<Link to="/dashboard" className="text-link">Mon espace <ArrowRight/></Link>:
            <button className="text-link" onClick={()=>select(stage+1)}>{started?'Étape suivante':'Explorer le parcours'} <ArrowRight size={19}/></button>}
        </div>
      </section>
      <section id="questions">
        <h2>Avant de <em>commencer.</em></h2>
        <div>{faqs.map(([q,a])=><details key={q}><summary>{q}<ChevronDown size={20}/></summary><p>{a}</p></details>)}</div>
      </section>
    </main>
    <footer><Brand/><Link to="/dashboard" className="text-link">Ouvrir mon espace <ArrowUpRight/></Link></footer>
  </div>
}
