export default function Results({ you, results }) {
  const { decision_maker: winner, final_tally: tally, tie_broken: tieBroken, round_tallies: rounds } = results
  const decidingRound = rounds?.length ? rounds[rounds.length - 1].round : null
  const most = Math.max(1, ...Object.values(tally))

  return (
    <section className="results" aria-label="Results">
      <p className="results__label">Decision Maker</p>
      <p className="results__winner">
        Player {winner}
        {winner === you && <span className="results__you">That's you</span>}
      </p>
      {tieBroken && <p className="results__tie">Tie broken by random draw</p>}

      <div className="results__votes">
        <h3>{decidingRound ? `Round ${decidingRound} votes` : 'Votes'}</h3>
        {Object.entries(tally).map(([label, n]) => (
          <div key={label} className={`vote-row${label === winner ? ' vote-row--winner' : ''}`}>
            <span>
              Player {label}
              {label === you ? ' (you)' : ''}
            </span>
            <span className="vote-row__bar" aria-hidden="true">
              <span className="vote-row__fill" style={{ width: `${(n / most) * 100}%` }} />
            </span>
            <span className="vote-row__count">{n}</span>
          </div>
        ))}
      </div>
    </section>
  )
}
