import { useState, useEffect, createContext, useContext, ReactNode } from 'react'

interface MockModeContextType {
  isMockMode: boolean
  toggleMockMode: () => void
}

const MockModeContext = createContext<MockModeContextType | undefined>(undefined)

export function MockModeProvider({ children }: { children: ReactNode }) {
  const [isMockMode, setIsMockMode] = useState(() => {
    if (import.meta.env.PROD) return false
    const stored = localStorage.getItem('mockMode')
    if (stored !== null) return stored === 'true'
    return import.meta.env.VITE_USE_MOCK === 'true'
  })

  useEffect(() => {
    localStorage.setItem('mockMode', String(isMockMode))
  }, [isMockMode])

  const toggleMockMode = () => setIsMockMode(prev => !prev)

  return (
    <MockModeContext.Provider value={{ isMockMode, toggleMockMode }}>
      {children}
    </MockModeContext.Provider>
  )
}

export function useMockMode() {
  const context = useContext(MockModeContext)
  if (!context) {
    throw new Error('useMockMode must be used within a MockModeProvider')
  }
  return context
}
