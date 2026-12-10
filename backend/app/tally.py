"""Count votes and pick the Decision Maker (rules in DECISIONS.md, "Tie-breaking")."""
import random
from typing import NamedTuple, Sequence


class TallyResult(NamedTuple):
    decision_maker: str  # winner's label
    tally: dict[str, int]  # {label: votes in the deciding round}
    tie_broken: bool  # True if the winner was drawn at random among tied players


def count_votes(round_votes: dict[str, str], players: Sequence[str]) -> dict[str, int]:
    """{label: votes received} for one round's {voter: target}, 0 for players with no votes."""
    tally = {label: 0 for label in players}
    for target in round_votes.values():
        if target in tally:
            tally[target] += 1
    return tally


def leaders(tally: dict[str, int]) -> list[str]:
    """The labels with the most votes, in the tally's order (more than one if tied)."""
    top = max(tally.values())
    return [label for label, n in tally.items() if n == top]


def pick_decision_maker(
    votes_by_round: dict[int, dict[str, str]],
    deciding_round: int,
    players: Sequence[str],
    rng: random.Random,
) -> TallyResult:
    """Only `deciding_round` counts; a missing vote (or missing round) is an abstention.

    Self-votes count. A tie, including everyone abstaining, is broken by rng.choice among the tied players.
    """
    tally = count_votes(votes_by_round.get(deciding_round, {}), players)
    top = leaders(tally)
    if len(top) == 1:
        return TallyResult(top[0], tally, False)
    return TallyResult(rng.choice(top), tally, True)
