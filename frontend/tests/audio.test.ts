import test from 'node:test'
import assert from 'node:assert/strict'
import { TARGET_RATE, describeMicError, downsample, encodeWav, rms } from '../src/lib/audio.ts'

test('downsample 48 kHz -> 16 kHz keeps one third of the samples and averages', () => {
  const input = new Float32Array(480).fill(0.5)
  const out = downsample(input, 48000)
  assert.equal(out.length, 160)
  assert.ok(out.every(v => Math.abs(v - 0.5) < 1e-6))
})

test('downsample is a no-op at 16 kHz', () => {
  const input = new Float32Array([0.1, 0.2])
  assert.equal(downsample(input, TARGET_RATE), input)
})

test('rms of silence is 0 and of a constant is its magnitude', () => {
  assert.equal(rms(new Float32Array(100)), 0)
  assert.ok(Math.abs(rms(new Float32Array(100).fill(-0.25)) - 0.25) < 1e-6)
  assert.equal(rms(new Float32Array(0)), 0)
})

test('encodeWav writes a valid PCM16 mono 16 kHz header and clamps samples', async () => {
  const blob = encodeWav(new Float32Array([0, 1, -1, 2, -2]))
  const view = new DataView(await blob.arrayBuffer())
  const text = (o: number, n: number) => String.fromCharCode(...Array.from({ length: n }, (_, i) => view.getUint8(o + i)))
  assert.equal(text(0, 4), 'RIFF')
  assert.equal(text(8, 4), 'WAVE')
  assert.equal(view.getUint16(20, true), 1)
  assert.equal(view.getUint16(22, true), 1)
  assert.equal(view.getUint32(24, true), 16000)
  assert.equal(view.getUint16(34, true), 16)
  assert.equal(view.getUint32(40, true), 10)
  assert.equal(blob.size, 44 + 10)
  assert.equal(view.getInt16(46, true), 32767)
  assert.equal(view.getInt16(48, true), -32768)
  assert.equal(view.getInt16(50, true), 32767) // 2 -> clamped
  assert.equal(view.getInt16(52, true), -32768)
})

test('describeMicError gives actionable French messages', () => {
  assert.match(describeMicError(new DOMException('x', 'NotAllowedError')), /refusé/)
  assert.match(describeMicError(new DOMException('x', 'NotFoundError')), /Aucun micro/)
  assert.match(describeMicError(new DOMException('x', 'NotReadableError')), /autre application/)
})
