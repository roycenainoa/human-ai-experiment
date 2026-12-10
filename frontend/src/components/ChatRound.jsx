import { useEffect, useRef, useState } from 'react'

const MAX_LENGTH = 300 // the server enforces the same limit

export default function ChatRound({ you, messages, onSend, error }) {
  const [draft, setDraft] = useState('')
  const listRef = useRef(null)
  const trimmed = draft.trim()

  // Keep the newest message in view.
  useEffect(() => {
    if (listRef.current) listRef.current.scrollTop = listRef.current.scrollHeight
  }, [messages])

  function submit(event) {
    event.preventDefault()
    if (!trimmed) return
    if (onSend(trimmed)) setDraft('')
  }

  return (
    <section>
      <div
        ref={listRef}
        style={{ border: '1px solid #ccc', borderRadius: 6, padding: '0.5rem', height: '18rem', overflowY: 'auto' }}
      >
        {messages.length === 0 && <p style={{ color: '#777' }}>No messages yet. Say hello!</p>}
        {messages.map((m, i) => (
          <p key={i} style={{ margin: '0.25rem 0' }}>
            <strong>{m.from === you ? `Player ${m.from} (you)` : `Player ${m.from}`}:</strong> {m.text}
          </p>
        ))}
      </div>
      <form onSubmit={submit} style={{ display: 'flex', gap: '0.5rem', marginTop: '0.5rem' }}>
        <input
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          maxLength={MAX_LENGTH}
          placeholder="Type a message…"
          aria-label="Chat message"
          style={{ flex: 1 }}
        />
        <button type="submit" disabled={!trimmed}>
          Send
        </button>
      </form>
      <small style={{ color: '#777' }}>
        {draft.length}/{MAX_LENGTH}
      </small>
      {error && <p style={{ color: 'crimson' }}>{error}</p>}
    </section>
  )
}
