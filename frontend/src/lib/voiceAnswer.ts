function normalize(text: string) {
  return text.toLowerCase().normalize('NFD').replace(/\p{M}/gu, '')
    .replace(/’/g, "'").replace(/[.,!]+$/g, '').trim().replace(/\s+/g, ' ')
}

// Only accept an explicit, unambiguous response to the spoken owner question.
export function spokenOwner(text: string, participants: string[]): string | undefined {
  const reply = normalize(text).replace(/^(?:c'est |ce sera |le responsable est |la responsable est )/, '')
    .replace(/ (?:s'en occupe|qui s'en occupe|est responsable)$/, '')
  const names = participants.filter(name => reply && normalize(name) === reply)
  return names.length === 1 ? names[0] : undefined
}
