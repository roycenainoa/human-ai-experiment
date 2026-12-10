// Banner at the top of a later round: the previous round's anonymous vote counts (DECISIONS.md, "Round feedback").
export default function RoundFeedback({ round, tally }) {
  return (
    <section className="feedback-banner" aria-label={`Round ${round} votes`}>
      <p className="feedback-banner__title">Round {round} votes</p>
      <ul className="feedback-banner__counts">
        {Object.entries(tally).map(([label, n]) => (
          <li key={label} className="feedback-banner__count">
            Player {label} <strong>{n}</strong>
          </li>
        ))}
      </ul>
    </section>
  )
}
