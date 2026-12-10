export default function Results({ you, results }) {
  const { decision_maker: winner, final_tally: tally, tie_broken: tieBroken } = results
  const counts = Object.entries(tally)
    .map(([label, n]) => `Player ${label}: ${n}`)
    .join(' · ')
  return (
    <section>
      <h2>Results</h2>
      <p>
        The Decision Maker is <strong>Player {winner}</strong>
        {winner === you ? ' (you)' : ''}. Final votes: {counts}.
        {tieBroken && ' Tie broken by random draw.'}
      </p>
    </section>
  )
}
