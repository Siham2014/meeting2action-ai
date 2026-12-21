import { NavLink } from 'react-router-dom'
import { LayoutDashboard, Radio, FileInput, ListChecks, BadgeCheck, History, X, SlidersHorizontal, ArrowUpRight } from 'lucide-react'
import { Brand } from '../pages/Landing'

const links=[
  ['/dashboard','Vue d’ensemble',LayoutDashboard],
  ['/meetings/live','Réunion en direct',Radio],
  ['/meetings/import','Importer un texte',FileInput],
  ['/actions','Mes actions',ListChecks],
  ['/validation','Validation',BadgeCheck],
  ['/history','Historique',History],
] as const

export function Sidebar({isOpen,onClose}:{isOpen:boolean;onClose:()=>void}) {
  return <>
    {isOpen&&<div className="shade" onClick={onClose}/>}
    <aside id="drawer" className={'sidebar '+(isOpen?'open':'')} aria-label="Espace de travail">
      <div className="sidebar-header"><Brand/><button aria-label="Fermer le menu" className="mobile-trigger" onClick={onClose}><X/></button></div>
      <nav className="sidebar-nav" aria-label="Navigation principale">
        {links.map(([url,title,Icon],i)=><div key={url}>
          {(i===0||i===1||i===3)&&<div className="nav-section-title">{i===0?'Espace':i===1?'Réunions':'Suivi'}</div>}
          <NavLink className="nav-item" to={url} onClick={onClose}><Icon/>{title}</NavLink>
        </div>)}
      </nav>
      <div className="sidebar-footer">
        <NavLink className="nav-item" to="/settings" onClick={onClose}><SlidersHorizontal/>Préférences</NavLink>
        <NavLink className="nav-item" to="/" onClick={onClose}><ArrowUpRight/>Découvrir le parcours</NavLink>
      </div>
    </aside>
  </>
}
