import { useCallback, useMemo, useRef, useState } from 'react'

/** Synthèse vocale locale du navigateur (voix du système, gratuite, hors ligne selon l'OS). */
export function useAgentVoice() {
  const [speaking, setSpeaking] = useState(false)
  const speakingRef = useRef(false)
  const tailTimer = useRef<number | undefined>(undefined)
  const supported = typeof window !== 'undefined' && 'speechSynthesis' in window

  const speak = useCallback((text: string, onDone?: () => void) => {
    if (!supported) { onDone?.(); return }
    window.speechSynthesis.cancel()
    const utterance = new SpeechSynthesisUtterance(text)
    utterance.lang = 'fr-FR'
    const voice = window.speechSynthesis.getVoices().find(v => v.lang.toLowerCase().startsWith('fr'))
    if (voice) utterance.voice = voice
    const finish = () => {
      // Courte garde après la fin : évite de capter la queue de la voix de l'agent.
      window.clearTimeout(tailTimer.current)
      tailTimer.current = window.setTimeout(() => {
        speakingRef.current = false
        setSpeaking(false)
        onDone?.()
      }, 700)
    }
    utterance.onend = finish
    utterance.onerror = finish
    speakingRef.current = true
    setSpeaking(true)
    window.speechSynthesis.speak(utterance)
  }, [supported])

  const cancel = useCallback(() => {
    if (supported) window.speechSynthesis.cancel()
    window.clearTimeout(tailTimer.current)
    speakingRef.current = false
    setSpeaking(false)
  }, [supported])

  const isSpeaking = useCallback(() => speakingRef.current, [])

  // Identité stable tant que l'état ne change pas : sans cela, chaque rendu du
  // composant parent recrée l'objet et relance les effets qui en dépendent
  // (dont le nettoyage qui annulerait la synthèse en cours).
  return useMemo(
    () => ({ supported, speaking, speak, cancel, isSpeaking }),
    [supported, speaking, speak, cancel, isSpeaking],
  )
}
