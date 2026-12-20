import { useMockMode } from '../hooks/useMockMode'
import { useToast } from './ToastContainer'

interface HeaderProps {
  onMenuClick: () => void
}

export function Header({ onMenuClick }: HeaderProps) {
  const { isMockMode, toggleMockMode } = useMockMode()
  const { showToast } = useToast()

  const handleMockToggle = () => {
    toggleMockMode()
    showToast({
      type: 'info',
      title: isMockMode ? 'Mode API réel activé' : 'Mode Mock activé',
      message: isMockMode ? 'L\'application utilise maintenant le backend réel' : 'Données fictives pour la démonstration',
    })
  }

  return (
    <header className="header" role="banner">
      <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
        <button
          className="btn btn-ghost btn-icon"
          onClick={onMenuClick}
          aria-label="Ouvrir le menu"
          style={{ display: 'none' }}
        >
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <line x1="3" y1="12" x2="21" y2="12" />
            <line x1="3" y1="6" x2="21" y2="6" />
            <line x1="3" y1="18" x2="21" y2="18" />
          </svg>
        </button>
        <h1 className="header-title">MEETING2ACTION AI</h1>
      </div>
      <div className="header-actions">
        {import.meta.env.PROD ? <small>Démo · Utilisez des données fictives</small> :
        <button
          className={`btn btn-sm ${isMockMode ? 'btn-warning' : 'btn-secondary'}`}
          onClick={handleMockToggle}
          aria-pressed={isMockMode}
        >
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ marginRight: '6px' }}>
            <rect x="2" y="3" width="20" height="14" rx="2" />
            <path d="M8 21h8" />
            <path d="M12 17v4" />
          </svg>
          {isMockMode ? 'Mock' : 'API'}
        </button>}
      </div>
    </header>
  )
}
