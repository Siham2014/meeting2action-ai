import { Menu, Mic, ChevronRight, House, FileInput, Settings2 } from 'lucide-react'
import { Link, useLocation } from 'react-router-dom'
import { useMockMode } from '../hooks/useMockMode'

const titles:Record<string,string>={dashboard:'Vue d’ensemble',live:'Direct',import:'Import',actions:'Actions',validation:'Validation',history:'Historique',settings:'Préférences',proposals:'Propositions',review:'Revue finale'}

export function Header({onMenuClick}:{onMenuClick:()=>void}){
  const {pathname}=useLocation()
  const {isMockMode}=useMockMode()
  const title=titles[pathname.split('/').pop()!]||'Réunion'
  return <header className="header">
    <div className="crumb">
      <button className="mobile-trigger" onClick={onMenuClick} aria-label="Ouvrir le menu" aria-controls="drawer"><Menu/></button>
      <Link to="/dashboard" aria-label="Retour au tableau de bord"><House size={17}/></Link>
      <ChevronRight size={14}/><span>{title}</span>
    </div>
    <div className="header-actions">
      <small>{isMockMode?'Mode fictif':'Démo · Données fictives uniquement'}</small>
      <Link to="/settings" className="tiny" aria-label="Préférences"><Settings2 size={19}/></Link>
      <Link to="/meetings/import" className="tiny" aria-label="Importer un texte"><FileInput size={19}/></Link>
      <Link to="/meetings/live" className="btn btn-primary btn-sm"><Mic size={16}/>Réunion</Link>
    </div>
  </header>
}
