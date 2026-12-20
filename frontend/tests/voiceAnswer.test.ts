import test from 'node:test'
import assert from 'node:assert/strict'
import { spokenOwner } from '../src/lib/voiceAnswer.ts'

test('accepte une attribution directe et conserve le nom inscrit', () => {
  for (const reply of ['Amin.', 'C’est Amin qui s’en occupe.', 'Le responsable est AMIN']) {
    assert.equal(spokenOwner(reply, ['Amin', 'Sara']), 'Amin')
  }
})

test('ne confond pas la réunion avec une réponse', () => {
  for (const reply of ['Amin ?', 'Amin ou Sara', 'Pas Amin.', 'Amin présente le RAG.', 'Bonjour', 'Nora']) {
    assert.equal(spokenOwner(reply, ['Amin', 'Sara']), undefined)
  }
  assert.equal(spokenOwner('Amin', ['Amin', 'AMIN']), undefined)
})
