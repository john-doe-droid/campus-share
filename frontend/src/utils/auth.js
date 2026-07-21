export function parseTokenPayload(token) {
  const payloadPart = token.split('.')[1]
  if (!payloadPart) {
    return null
  }

  const base64 = payloadPart.replace(/-/g, '+').replace(/_/g, '/')
  const padded = base64.padEnd(base64.length + ((4 - (base64.length % 4)) % 4), '=')

  try {
    const binary = atob(padded)
    const bytes = new Uint8Array(binary.length)
    for (let i = 0; i < binary.length; i++) {
      bytes[i] = binary.charCodeAt(i)
    }
    const decoder = new TextDecoder('utf-8')
    return JSON.parse(decoder.decode(bytes))
  } catch {
    return null
  }
}