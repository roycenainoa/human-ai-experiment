import { useEffect, useRef, useState } from 'react'
import ChatRound from './components/ChatRound.jsx'
import WaitingRoom from './components/WaitingRoom.jsx'

// sessionStorage (not localStorage): each tab is its own player, and a reload keeps the seat.
const SEAT_KEY = 'experiment-seat'

function loadSeat() {
  try {
    return JSON.parse(sessionStorage.getItem(SEAT_KEY))
  } catch {
    return null
  }
}

export default function App() {
  const [seat, setSeat] = useState(loadSeat) // { session_id, token, label }
  const [state, setState] = useState(null) // latest `state` message from the server
  const [error, setError] = useState(null)
  const [joining, setJoining] = useState(false)
  const [messages, setMessages] = useState([]) // chat events: { round, from, text, ts }
  const [chatError, setChatError] = useState(null) // the server rejected our last message
  const wsRef = useRef(null)

  useEffect(() => {
    if (!seat) return
    const protocol = location.protocol === 'https:' ? 'wss' : 'ws'
    const ws = new WebSocket(
      `${protocol}://${location.host}/ws/${seat.session_id}?token=${encodeURIComponent(seat.token)}`,
    )
    wsRef.current = ws
    setMessages([]) // the server replays the discussion so far on every connect
    let closedByUs = false

    ws.onmessage = (event) => {
      const msg = JSON.parse(event.data)
      if (msg.type === 'state') {
        setState(msg)
        setError(null)
      } else if (msg.type === 'chat') {
        setMessages((prev) => [...prev, msg])
      } else if (msg.type === 'error') {
        setChatError(msg.message)
      }
    }
    ws.onclose = (event) => {
      if (closedByUs) return
      if (event.code === 4404) {
        // The seat is gone (e.g. freed after leaving the waiting room): start over.
        sessionStorage.removeItem(SEAT_KEY)
        setSeat(null)
        setState(null)
      } else {
        setError('Connection lost. Reload the page to reconnect.')
      }
    }
    return () => {
      closedByUs = true
      wsRef.current = null
      ws.close()
    }
  }, [seat])

  function sendChat(text) {
    const ws = wsRef.current
    if (!ws || ws.readyState !== WebSocket.OPEN) return false
    setChatError(null)
    ws.send(JSON.stringify({ type: 'chat', text }))
    return true
  }

  async function join() {
    setJoining(true)
    setError(null)
    try {
      const res = await fetch('/api/join', { method: 'POST' })
      if (!res.ok) throw new Error(`HTTP ${res.status}`)
      const newSeat = await res.json()
      sessionStorage.setItem(SEAT_KEY, JSON.stringify(newSeat))
      setSeat(newSeat)
    } catch (err) {
      setError(`Could not join (${err.message}). Please try again.`)
    } finally {
      setJoining(false)
    }
  }

  let content
  if (!seat) {
    content = (
      <>
        <p>
          You will discuss with two other participants and vote on who should be the Decision Maker for a later
          experiment.
        </p>
        <button onClick={join} disabled={joining}>
          {joining ? 'Joining…' : 'Join'}
        </button>
      </>
    )
  } else if (!state) {
    content = <p>Connecting…</p>
  } else if (state.status === 'waiting') {
    content = <WaitingRoom you={state.you} joined={state.waiting.joined} total={state.waiting.total} />
  } else {
    content = (
      <>
        <p>
          You are <strong>Player {state.you}</strong>.
        </p>
        <h2>Round {state.round}</h2>
        <ChatRound you={state.you} messages={messages} onSend={sendChat} error={chatError} />
      </>
    )
  }

  return (
    <main style={{ fontFamily: 'system-ui, sans-serif', padding: '2rem', maxWidth: '40rem' }}>
      <h1>Group Decision Experiment</h1>
      {content}
      {error && <p style={{ color: 'crimson' }}>{error}</p>}
    </main>
  )
}
