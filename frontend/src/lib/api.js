const API = import.meta.env.VITE_API_URL || 'http://localhost:8000'

async function readError(res) {
  const text = await res.text()
  if (!text) return `HTTP ${res.status}`
  try {
    const json = JSON.parse(text)
    return json.detail || json.error || text
  } catch {
    return text
  }
}

export async function sendChat(message, history, retrievalMode = 'hybrid') {
  const res = await fetch(`${API}/api/chat`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, history, retrieval_mode: retrievalMode }),
  })
  if (!res.ok) throw new Error(await readError(res))
  return res.json()
}

export async function tts(text) {
  const res = await fetch(`${API}/api/tts`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text }),
  })
  if (!res.ok) throw new Error(await readError(res))
  return res.blob()
}

export async function ingestKnowledge() {
  const res = await fetch(`${API}/api/knowledge/ingest`, { method: 'POST' })
  if (!res.ok) throw new Error(await readError(res))
  return res.json()
}

export async function runAgentAction(action, payload = {}) {
  const res = await fetch(`${API}/api/agent/action`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ action, payload }),
  })
  if (!res.ok) throw new Error(await readError(res))
  return res.json()
}

export async function getConfigSanity() {
  const res = await fetch(`${API}/api/config-sanity`)
  if (!res.ok) throw new Error(await readError(res))
  return res.json()
}

export async function getPortraitProfile() {
  const res = await fetch(`${API}/api/avatar/profile`)
  if (!res.ok) throw new Error(await readError(res))
  return res.json()
}

export async function createPortraitJob(sourceImageUrl, prompt = '', style = '') {
  const res = await fetch(`${API}/api/avatar/jobs`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ source_image_url: sourceImageUrl, prompt, style }),
  })
  if (!res.ok) throw new Error(await readError(res))
  return res.json()
}

export async function listPortraitJobs() {
  const res = await fetch(`${API}/api/avatar/jobs`)
  if (!res.ok) throw new Error(await readError(res))
  return res.json()
}
