import { useEffect, useState } from 'react'

// Counts down from the seconds the server sent with the latest state message.
export default function Countdown({ seconds }) {
  const [left, setLeft] = useState(Math.ceil(seconds ?? 0))

  useEffect(() => {
    const endsAt = Date.now() + (seconds ?? 0) * 1000
    const tick = () => setLeft(Math.max(0, Math.ceil((endsAt - Date.now()) / 1000)))
    tick()
    const id = setInterval(tick, 250)
    return () => clearInterval(id)
  }, [seconds])

  const mm = Math.floor(left / 60)
  const ss = String(left % 60).padStart(2, '0')
  return (
    <p>
      Time left: <strong>{mm}:{ss}</strong>
    </p>
  )
}
