export default function WaitingRoom({ you, joined, total }) {
  return (
    <section>
      <p>
        You are <strong>Player {you}</strong>.
      </p>
      <h2>Waiting room</h2>
      <p>
        Joined <strong>{joined}</strong> of {total} players.
      </p>
      <p>The discussion starts automatically when everyone has joined.</p>
    </section>
  )
}
