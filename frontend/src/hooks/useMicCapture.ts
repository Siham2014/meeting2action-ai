import { useCallback, useEffect, useRef, useState } from 'react'
import { TARGET_RATE, describeMicError, downsample, encodeWav, rms } from '../lib/audio'

export interface MicChunk {
  wav: Blob
  startMs: number
}

interface Options {
  /** Appelé pour chaque phrase détectée (WAV 16 kHz mono) ; jamais stocké. */
  onChunk: (chunk: MicChunk) => void
  /** Vrai pendant que l'agent parle : le micro est ignoré (anti-écho). */
  muted: () => boolean
}

const SPEECH_RMS = 0.012
const SILENCE_MS = 800
const MIN_SPEECH_MS = 400
const MAX_CHUNK_MS = 12000

/** Capture micro explicite → segments audio découpés sur les silences. */
export function useMicCapture({ onChunk, muted }: Options) {
  const [active, setActive] = useState(false)
  const [level, setLevel] = useState(0)
  const [error, setError] = useState<string | null>(null)
  const ctxRef = useRef<AudioContext | null>(null)
  const streamRef = useRef<MediaStream | null>(null)
  const nodeRef = useRef<ScriptProcessorNode | null>(null)
  const pausedRef = useRef(false)
  const onChunkRef = useRef(onChunk)
  const mutedRef = useRef(muted)
  onChunkRef.current = onChunk
  mutedRef.current = muted

  const stop = useCallback(() => {
    nodeRef.current?.disconnect()
    nodeRef.current = null
    streamRef.current?.getTracks().forEach(track => track.stop())
    streamRef.current = null
    void ctxRef.current?.close()
    ctxRef.current = null
    setActive(false)
    setLevel(0)
  }, [])

  const start = useCallback(async (): Promise<boolean> => {
    setError(null)
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true },
      })
      const ctx = new AudioContext()
      const source = ctx.createMediaStreamSource(stream)
      const node = ctx.createScriptProcessor(4096, 1, 1)
      const sink = ctx.createGain()
      sink.gain.value = 0 // jamais de retour audio vers les haut-parleurs

      let pre: Float32Array[] = []
      let speech: Float32Array[] = []
      let speechMs = 0
      let silenceMs = 0
      let totalMs = 0
      let startMs = 0
      const t0 = Date.now()

      const flush = () => {
        if (speech.length && speechMs >= MIN_SPEECH_MS) {
          const size = speech.reduce((n, part) => n + part.length, 0)
          const merged = new Float32Array(size)
          let offset = 0
          for (const part of speech) { merged.set(part, offset); offset += part.length }
          onChunkRef.current({ wav: encodeWav(merged), startMs })
        }
        speech = []; speechMs = 0; silenceMs = 0; totalMs = 0
      }

      node.onaudioprocess = event => {
        const raw = event.inputBuffer.getChannelData(0)
        const frame = downsample(new Float32Array(raw), ctx.sampleRate)
        const ms = (frame.length / TARGET_RATE) * 1000
        const volume = rms(frame)
        setLevel(Math.min(1, volume * 8))
        if (pausedRef.current || mutedRef.current()) { flush(); pre = []; return }

        if (volume > SPEECH_RMS) {
          if (!speech.length) { speech = [...pre]; startMs = Date.now() - t0 }
          speech.push(frame); speechMs += ms; silenceMs = 0; totalMs += ms
        } else if (speech.length) {
          speech.push(frame); silenceMs += ms; totalMs += ms
          if (silenceMs >= SILENCE_MS) flush()
        } else {
          pre = [...pre.slice(-1), frame]
        }
        if (totalMs >= MAX_CHUNK_MS) flush()
      }

      source.connect(node)
      node.connect(sink)
      sink.connect(ctx.destination)
      ctxRef.current = ctx
      streamRef.current = stream
      nodeRef.current = node
      stream.getAudioTracks()[0]?.addEventListener('ended', () => {
        setError('Le micro a été déconnecté.')
        stop()
      })
      pausedRef.current = false
      setActive(true)
      return true
    } catch (err) {
      setError(describeMicError(err))
      stop()
      return false
    }
  }, [stop])

  const setPaused = useCallback((value: boolean) => { pausedRef.current = value }, [])
  useEffect(() => stop, [stop])

  return { active, level, error, start, stop, setPaused }
}
