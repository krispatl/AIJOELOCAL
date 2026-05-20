import React, { useEffect, useMemo, useRef, useState } from 'react'
import AvatarScene from './components/AvatarScene'
import PortraitStage from './components/PortraitStage'
import {
  createPortraitJob,
  getConfigSanity,
  getPortraitProfile,
  ingestKnowledge,
  listPortraitJobs,
  sendChat,
  tts,
} from './lib/api'

export default function App() {
  const [history, setHistory] = useState([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [voiceOn, setVoiceOn] = useState(true)
  const [listening, setListening] = useState(false)
  const [speaking, setSpeaking] = useState(false)
  const [status, setStatus] = useState({ type: 'info', text: 'Ready' })
  const [config, setConfig] = useState(null)
  const [retrievalMode, setRetrievalMode] = useState('hybrid')
  const [animationNames, setAnimationNames] = useState([])
  const [clipOverrides, setClipOverrides] = useState({ idle: '', talk: '', listen: '' })
  const [avatarReloadToken, setAvatarReloadToken] = useState(Date.now())
  const [viewMode, setViewMode] = useState('avatar') // avatar | portrait

  const [portraitEnabled, setPortraitEnabled] = useState(false)
  const [portraitImageUrl, setPortraitImageUrl] = useState('')
  const [portraitPrompt, setPortraitPrompt] = useState('')
  const [portraitLoading, setPortraitLoading] = useState(false)
  const [portraitJob, setPortraitJob] = useState(null)

  const recognitionRef = useRef(null)
  const chatRef = useRef(null)

  useEffect(() => {
    async function loadSanity() {
      try {
        const res = await getConfigSanity()
        setConfig(res)
        if (res?.retrieval?.mode_default) setRetrievalMode(res.retrieval.mode_default)
        setPortraitEnabled(!!res?.features?.experimental_portrait_mvp_enabled)
        if (res?.features?.experimental_portrait_mvp_enabled) {
          try {
            const profile = await getPortraitProfile()
            setStatus({ type: 'ok', text: `Connected • Portrait ${profile.enabled ? 'enabled' : 'disabled'}` })
          } catch {
            setStatus({ type: 'warn', text: 'Connected • Portrait endpoints unavailable' })
          }
        } else {
          setStatus({ type: res.ok ? 'ok' : 'warn', text: res.ok ? 'Connected' : 'Config incomplete' })
        }
      } catch (e) {
        setStatus({ type: 'error', text: `Backend not reachable: ${e.message}` })
      }
    }
    loadSanity()
  }, [])

  useEffect(() => {
    if (!chatRef.current) return
    chatRef.current.scrollTop = chatRef.current.scrollHeight
  }, [history, loading])

  const transcript = useMemo(() => {
    if (!history.length && !loading) {
      return <div className="empty">Start chatting with Joe.</div>
    }

    const rows = history.map((m, i) => (
      <div key={i} className={`msg ${m.role}`}>{m.content}</div>
    ))

    if (loading) rows.push(<div key="pending" className="msg assistant pending">Thinking…</div>)
    return rows
  }, [history, loading])

  async function onSend(textOverride = null) {
    const text = (textOverride ?? input).trim()
    if (!text || loading) return

    const userMsg = { role: 'user', content: text }
    setHistory((h) => [...h, userMsg])
    setInput('')
    setLoading(true)
    setStatus({ type: 'info', text: 'Thinking…' })

    try {
      const data = await sendChat(text, history, retrievalMode)
      setHistory((h) => [...h, { role: 'assistant', content: data.reply }])
      setStatus({ type: 'ok', text: 'Response received' })

      if (voiceOn) {
        try {
          const audioBlob = await tts(data.reply)
          const url = URL.createObjectURL(audioBlob)
          const audio = new Audio(url)
          audio.onended = () => { setSpeaking(false); URL.revokeObjectURL(url) }
          audio.onerror = () => { setSpeaking(false); URL.revokeObjectURL(url) }
          setSpeaking(true)
          await audio.play()
        } catch (e) {
          setSpeaking(false)
          setStatus({ type: 'warn', text: `Text ok, voice failed: ${e.message}` })
        }
      }
    } catch (e) {
      setHistory((h) => [...h, { role: 'assistant', content: `Error: ${e.message}` }])
      setStatus({ type: 'error', text: `Chat failed: ${e.message}` })
    } finally {
      setLoading(false)
    }
  }

  async function onIngest() {
    setStatus({ type: 'info', text: 'Ingesting knowledge…' })
    try {
      const r = await ingestKnowledge()
      setStatus({ type: 'ok', text: `Ingested ${r.ingested_files.length} file(s), ${r.chunks} chunks` })
    } catch (e) {
      setStatus({ type: 'error', text: `Ingest failed: ${e.message}` })
    }
  }

  async function onCreatePortraitJob() {
    if (!portraitImageUrl.trim()) {
      setStatus({ type: 'warn', text: 'Set portrait image URL first' })
      return
    }
    setPortraitLoading(true)
    try {
      const job = await createPortraitJob(portraitImageUrl.trim(), portraitPrompt.trim(), 'cinematic')
      setPortraitJob(job)
      setStatus({ type: 'ok', text: `Portrait job queued: ${job.id}` })
      const list = await listPortraitJobs()
      if (list?.jobs?.length) setPortraitJob(list.jobs[0])
    } catch (e) {
      setStatus({ type: 'error', text: `Portrait job failed: ${e.message}` })
    } finally {
      setPortraitLoading(false)
    }
  }

  function onMic() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition
    if (!SpeechRecognition) {
      setStatus({ type: 'error', text: 'Speech recognition not supported in this browser' })
      return
    }

    if (listening && recognitionRef.current) {
      recognitionRef.current.stop()
      return
    }

    const rec = new SpeechRecognition()
    recognitionRef.current = rec
    rec.lang = 'en-US'
    rec.interimResults = false
    rec.maxAlternatives = 1

    rec.onstart = () => { setListening(true); setStatus({ type: 'info', text: 'Listening…' }) }
    rec.onresult = (event) => {
      const text = event.results?.[0]?.[0]?.transcript || ''
      setInput(text)
      setStatus({ type: 'ok', text: 'Voice captured' })
    }
    rec.onerror = (event) => {
      setStatus({ type: 'error', text: `Mic error: ${event.error || 'unknown'}` })
      setListening(false)
    }
    rec.onend = () => setListening(false)
    rec.start()
  }

  function setClip(kind, value) {
    setClipOverrides((prev) => ({ ...prev, [kind]: value }))
  }

  return (
    <div className="app">
      <section className="left">
        {viewMode === 'portrait' ? (
          <PortraitStage sourceImageUrl={portraitImageUrl} job={portraitJob} loading={portraitLoading} />
        ) : (
          <AvatarScene
            listening={listening}
            speaking={speaking}
            statusType={status.type}
            clipOverrides={clipOverrides}
            onAnimationList={setAnimationNames}
            reloadToken={avatarReloadToken}
          />
        )}
      </section>

      <section className="right">
        <header className="topbar">
          <div>
            <div className="title">AI Joe</div>
            <div className="subtitle">Digital Twin Console</div>
          </div>

          <div className="topbar-actions">
            <select value={viewMode} onChange={(e)=>setViewMode(e.target.value)} title="View mode">
              <option value="avatar">Avatar 3D</option>
              <option value="portrait" disabled={!portraitEnabled}>Portrait (Experimental)</option>
            </select>
            <select
              value={retrievalMode}
              onChange={(e)=>setRetrievalMode(e.target.value)}
              title="Knowledge retrieval mode"
            >
              <option value="hybrid">Hybrid</option>
              <option value="local">Local only</option>
              <option value="remote">Remote only</option>
            </select>
            <button className="secondary" onClick={() => setAvatarReloadToken(Date.now())} disabled={loading}>Reload Avatar</button>
            <button className="secondary" onClick={onIngest} disabled={loading}>Ingest</button>
            <label className="toggle">
              <input type="checkbox" checked={voiceOn} onChange={(e)=>setVoiceOn(e.target.checked)} />
              Voice
            </label>
          </div>
        </header>

        <div className={`status ${status.type}`}>{status.text}</div>

        {viewMode === 'portrait' && (
          <div className="portrait-controls">
            <input
              value={portraitImageUrl}
              onChange={(e)=>setPortraitImageUrl(e.target.value)}
              placeholder="Portrait image URL (https://.../joe.jpg)"
            />
            <input
              value={portraitPrompt}
              onChange={(e)=>setPortraitPrompt(e.target.value)}
              placeholder="Optional motion/style prompt"
            />
            <button onClick={onCreatePortraitJob} disabled={portraitLoading || !portraitEnabled}>
              {portraitLoading ? 'Queueing…' : 'Generate Portrait Job'}
            </button>
          </div>
        )}

        <details className="anim-debug">
          <summary className="anim-debug-title">Animation Debug</summary>
          <div className="anim-debug-list">{animationNames.length ? animationNames.join(', ') : 'No animation clips detected yet'}</div>
          <div className="anim-debug-controls">
            <label>Idle
              <select value={clipOverrides.idle} onChange={(e)=>setClip('idle', e.target.value)}>
                <option value="">Auto</option>
                {animationNames.map((n) => <option key={`idle-${n}`} value={n}>{n}</option>)}
              </select>
            </label>
            <label>Talk
              <select value={clipOverrides.talk} onChange={(e)=>setClip('talk', e.target.value)}>
                <option value="">Auto</option>
                {animationNames.map((n) => <option key={`talk-${n}`} value={n}>{n}</option>)}
              </select>
            </label>
            <label>Listen
              <select value={clipOverrides.listen} onChange={(e)=>setClip('listen', e.target.value)}>
                <option value="">Auto</option>
                {animationNames.map((n) => <option key={`listen-${n}`} value={n}>{n}</option>)}
              </select>
            </label>
          </div>
        </details>

        <div className="chat" ref={chatRef}>{transcript}</div>

        <div className="composer">
          <button className={listening ? 'mic active' : 'mic'} onClick={onMic} title="Start/stop microphone">
            {listening ? '🛑' : '🎙️'}
          </button>
          <input
            value={input}
            onChange={(e)=>setInput(e.target.value)}
            placeholder="Message Joe…"
            onKeyDown={(e)=> e.key === 'Enter' ? onSend() : null}
            disabled={loading}
          />
          <button onClick={() => onSend()} disabled={loading || !input.trim()}>{loading ? 'Sending…' : 'Send'}</button>
        </div>
      </section>
    </div>
  )
}
