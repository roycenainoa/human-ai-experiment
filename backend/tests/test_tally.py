"""Tests for picking the Decision Maker (FR-09, DECISIONS.md "Tie-breaking").

Rules: the last round (round 2) decides, a missing vote is an abstention, self-votes count,
and a tie is broken by a random draw among the tied players, with the result saying so.

Expected interface of app/tally.py (not implemented yet):
    pick_decision_maker(votes_by_round, deciding_round, players, rng) -> result with
        .decision_maker  label of the winner, e.g. "B"
        .tally           {label: votes received in the deciding round}, 0 for players with no votes
        .tie_broken      True if the winner was drawn at random among tied players
    votes_by_round: {round: {voter_label: target_label}}; a voter missing from a round abstained
    deciding_round: the round that decides, passed in explicitly (the last round from config.yml).
                    If it is missing from votes_by_round or empty, everyone abstained.
    players:        the labels, e.g. ("A", "B", "C")
    rng:            a random generator; only rng.choice(candidates) is used

Run from backend/:  python -m pytest
"""
import random

import pytest

PLAYERS = ("A", "B", "C")
DECIDING_ROUND = 2  # rounds: 2 in config.yml


def pick(votes_by_round, rng=None):
    from app.tally import pick_decision_maker  # imported here so each test fails on its own

    return pick_decision_maker(votes_by_round, DECIDING_ROUND, PLAYERS, rng or random.Random(0))


class RecordingRng:
    """Stands in for the random generator: records the candidates and picks the last one."""

    def __init__(self):
        self.calls = []

    def choice(self, candidates):
        candidates = list(candidates)
        self.calls.append(candidates)
        return candidates[-1]


# --- clear winner --------------------------------------------------------


def test_clear_winner():
    result = pick({1: {"A": "B", "B": "C", "C": "B"}, 2: {"A": "B", "B": "C", "C": "B"}})

    assert result.decision_maker == "B"
    assert result.tally == {"A": 0, "B": 2, "C": 1}
    assert result.tie_broken is False


def test_clear_winner_does_not_use_randomness():
    rng = RecordingRng()
    pick({2: {"A": "C", "B": "C", "C": "A"}}, rng)

    assert rng.calls == []


def test_round_2_decides_not_round_1():
    # Round 1 has A as a clear winner; round 2 has C.
    result = pick({1: {"A": "A", "B": "A", "C": "A"}, 2: {"A": "C", "B": "C", "C": "A"}})

    assert result.decision_maker == "C"
    assert result.tally == {"A": 1, "B": 0, "C": 2}


def test_missing_vote_is_an_abstention():
    # C did not vote in round 2: A wins 1-0-0 instead of anything counting for C.
    result = pick({2: {"A": "A", "B": "A"}})

    assert result.decision_maker == "A"
    assert result.tally == {"A": 2, "B": 0, "C": 0}
    assert result.tie_broken is False


def test_self_vote_counts():
    # A votes for themselves; that vote decides it.
    result = pick({2: {"A": "A", "B": "A", "C": "B"}})

    assert result.decision_maker == "A"
    assert result.tally == {"A": 2, "B": 1, "C": 0}
    assert result.tie_broken is False


# --- ties ----------------------------------------------------------------


def test_two_way_tie_draws_between_the_two_tied_players():
    rng = RecordingRng()
    # A: 1, B: 1, C abstains -> A and B are tied, C has 0 votes.
    result = pick({2: {"A": "B", "B": "A"}}, rng)

    assert len(rng.calls) == 1
    assert sorted(rng.calls[0]) == ["A", "B"]
    assert result.decision_maker == rng.calls[0][-1]
    assert result.tally == {"A": 1, "B": 1, "C": 0}
    assert result.tie_broken is True


def test_three_way_tie_draws_among_all_three():
    rng = RecordingRng()
    result = pick({2: {"A": "B", "B": "C", "C": "A"}}, rng)

    assert sorted(rng.calls[0]) == ["A", "B", "C"]
    assert result.decision_maker == rng.calls[0][-1]
    assert result.tally == {"A": 1, "B": 1, "C": 1}
    assert result.tie_broken is True


@pytest.mark.parametrize("votes_by_round", [{2: {}}, {1: {"A": "B", "B": "B", "C": "B"}, 2: {}}],
                         ids=["no_votes", "round_1_votes_only"])
def test_everyone_abstains_is_a_three_way_tie(votes_by_round):
    rng = RecordingRng()
    result = pick(votes_by_round, rng)

    assert sorted(rng.calls[0]) == ["A", "B", "C"]
    assert result.decision_maker in PLAYERS
    assert result.tally == {"A": 0, "B": 0, "C": 0}
    assert result.tie_broken is True


def test_missing_deciding_round_is_a_three_way_tie_not_a_round_1_win():
    # Round 2 is not in the votes at all; round 1 has a clear winner (B), which must not count.
    rng = RecordingRng()
    result = pick({1: {"A": "B", "B": "B", "C": "B"}}, rng)

    assert sorted(rng.calls[0]) == ["A", "B", "C"]
    assert result.decision_maker == rng.calls[0][-1]
    assert result.tally == {"A": 0, "B": 0, "C": 0}
    assert result.tie_broken is True


def test_tie_break_is_repeatable_with_the_same_seed():
    votes = {2: {"A": "B", "B": "C", "C": "A"}}

    first = pick(votes, random.Random(42)).decision_maker
    second = pick(votes, random.Random(42)).decision_maker

    assert first == second


def test_tie_break_can_pick_every_tied_player():
    # Over many seeds, each tied player wins sometimes: the draw is not fixed to one of them.
    votes = {2: {"A": "B", "B": "A"}}

    winners = {pick(votes, random.Random(seed)).decision_maker for seed in range(50)}

    assert winners == {"A", "B"}


# --- shared helpers --------------------------------------------------------


def test_count_votes_gives_zero_to_players_without_votes():
    from app.tally import count_votes

    assert count_votes({"A": "B", "B": "B"}, PLAYERS) == {"A": 0, "B": 2, "C": 0}


def test_leaders_lists_every_tied_player():
    from app.tally import leaders

    assert leaders({"A": 1, "B": 1, "C": 0}) == ["A", "B"]
    assert leaders({"A": 0, "B": 2, "C": 1}) == ["B"]
