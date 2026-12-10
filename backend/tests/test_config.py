"""Tests for loading and validating config.yml (FR-01, FR-10, FR-11).

Expected interface of app/config.py (not implemented yet):
    load_config(path) -> object with .rounds, .chat_seconds, .vote_seconds, .participants
    ConfigError        raised for an invalid config

Run from backend/:  python -m pytest
"""
import textwrap

import pytest


def load(tmp_path, participants, rounds=2, chat_seconds=60, vote_seconds=20):
    """Write a config.yml into tmp_path and load it with app.config.load_config."""
    from app.config import load_config  # imported here so each test fails on its own

    path = tmp_path / "config.yml"
    path.write_text(
        textwrap.dedent(
            f"""\
            rounds: {rounds}
            chat_seconds: {chat_seconds}
            vote_seconds: {vote_seconds}
            participants: [{", ".join(participants)}]
            """
        ),
        encoding="utf-8",
    )
    return load_config(path)


def config_error():
    from app.config import ConfigError

    return ConfigError


def test_loads_all_fields(tmp_path):
    config = load(tmp_path, ["human", "human", "ai"], rounds=2, chat_seconds=60, vote_seconds=20)

    assert config.rounds == 2
    assert config.chat_seconds == 60
    assert config.vote_seconds == 20
    assert list(config.participants) == ["human", "human", "ai"]


@pytest.mark.parametrize(
    "participants",
    [
        ["human", "human", "human"],  # 3 humans
        ["human", "human", "ai"],     # 2 humans + 1 AI
        ["human", "ai", "ai"],        # 1 human + 2 AI
    ],
    ids=["3_humans", "2_humans_1_ai", "1_human_2_ai"],
)
def test_all_three_conditions_are_valid(tmp_path, participants):
    config = load(tmp_path, participants)

    assert list(config.participants) == participants


@pytest.mark.parametrize(
    "participants",
    [
        ["human", "ai"],                    # too few
        ["human", "human", "ai", "ai"],     # too many
    ],
    ids=["2_participants", "4_participants"],
)
def test_rejects_not_exactly_three_participants(tmp_path, participants):
    with pytest.raises(config_error()):
        load(tmp_path, participants)


def test_rejects_unknown_participant_type(tmp_path):
    with pytest.raises(config_error()):
        load(tmp_path, ["human", "bot", "ai"])


def test_rejects_zero_humans(tmp_path):
    with pytest.raises(config_error()):
        load(tmp_path, ["ai", "ai", "ai"])


@pytest.mark.parametrize("field", ["chat_seconds", "vote_seconds"])
def test_rejects_phase_shorter_than_5_seconds(tmp_path, field):
    with pytest.raises(config_error()):
        load(tmp_path, ["human", "human", "ai"], **{field: 4})


@pytest.mark.parametrize("field", ["chat_seconds", "vote_seconds"])
def test_accepts_phase_of_5_seconds(tmp_path, field):
    config = load(tmp_path, ["human", "human", "ai"], **{field: 5})

    assert getattr(config, field) == 5
