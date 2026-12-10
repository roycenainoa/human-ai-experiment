export default function VotePanel({ you, players, yourVote, onVote }) {
  if (yourVote) {
    return (
      <p>
        You voted for <strong>Player {yourVote}</strong>. Waiting for the vote to close…
      </p>
    )
  }
  return (
    <section>
      <p>Who should be the Decision Maker?</p>
      <div style={{ display: 'flex', gap: '0.5rem' }}>
        {players.map((label) => (
          <button key={label} onClick={() => onVote(label)}>
            Player {label}
            {label === you ? ' (you)' : ''}
          </button>
        ))}
      </div>
    </section>
  )
}
