"""Pick the Decision Maker from the votes (rules in DECISIONS.md, "Tie-breaking")."""
import random
from typing import NamedTuple, Sequence


class TallyResult(NamedTuple):
    decision_maker: str  # winner's label
    tally: dict[str, int]  # {label: votes in the deciding round}
    tie_broken: bool  # True if the winner was drawn at random among tied players


def pick_decision_maker(
    votes_by_round: dict[int, dict [str, str]], 
    deciding_round: int, 
    players: Sequence[str], 
    rng: random.Random,
) -> TallyResult:
    """Only `deciding_round` counts; a missing vote (or missing round) is an abstention.

    Self-votes count. A tie, including everyone abstaining, is broken by rng.choice among the tied players.
    """
    tally = {label: 0 for label in players}
    for target in votes_by_round.get(deciding_round, {}).values():
        if target in tally:
            tally[target] += 1
    top = max(tally.values())
    leaders = [label for label in players if tally[label] == top]
    if len(leaders) == 1:
        return TallyResult(leaders[0], tally, False)
    return TallyResult(rng.choice(leaders), tally, True)
