import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useMockMode } from '../hooks/useMockMode'
export function Settings(){
  const {isMockMode,toggleMockMode}=useMockMode()
  const [off,setOff]=useState(document.documentElement.dataset.motion==='off')
  return <div>
    <div className="page-header"><h1 className="page-title">Préférences</h1></div>
    <section className="card"><div className="card-header"><h2 className="card-title">Affichage et accessibilité</h2></div>
      <div className="card-content">
        <label className="consent-line"><input type="checkbox" checked={off} onChange={()=> {
          const value=off?'auto':'off'
          localStorage.setItem('m2a.motion',value)
          document.documentElement.dataset.motion=value
          setOff(!off)
        }}/>Immobiliser les animations</label>
        <p className="form-hint">Le réglage de mouvement réduit de votre appareil est toujours respecté.</p>
      </div>
    </section>
    <section className="card"><div className="card-header"><h2 className="card-title">Votre espace de démonstration</h2></div>
      <div className="card-content">
        <p>Utilisez des données fictives. En ligne, cet espace dépend de ce navigateur. Les rôles de démonstration ne protègent pas les données confidentielles.</p>
        <p>Le micro nécessite le consentement des participants. Le moteur utilisé est indiqué pour chaque proposition en direct.</p>
        {!import.meta.env.PROD&&<button className="btn btn-secondary" aria-pressed={isMockMode} onClick={()=>{toggleMockMode();localStorage.setItem('mockMode',String(!isMockMode));location.reload()}}>{isMockMode?'Revenir à l’API':'Activer le mode Mock'}</button>}
        <Link className="btn btn-ghost" to="/">Découvrir le parcours</Link>
      </div></section>
  </div>
}
