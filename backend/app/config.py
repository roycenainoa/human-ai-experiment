"""Load and validate config.yml."""
import os
from dataclasses import dataclass
from pathlib import Path

import yaml

PARTICIPANT_TYPES = ("human", "ai")
PLAYER_COUNT = 3
MIN_PHASE_SECONDS = 5  # shortest chat or vote phase; shorter ones leave the AI no time to act

# Docker sets CONFIG_PATH; locally the file sits in the project root.
DEFAULT_PATH = os.environ.get("CONFIG_PATH", Path(__file__).resolve().parents[2] / "config.yml")


class ConfigError(ValueError):
    """config.yml is missing a field or has an invalid value."""


@dataclass(frozen=True)
class Config:
    rounds: int
    chat_seconds: int
    vote_seconds: int
    participants: tuple[str, ...]


def _positive_int(data, key, minimum=1):
    value = data.get(key)
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ConfigError(f"'{key}' must be an integer of at least {minimum}, got {value!r}")
    return value


def load_config(path=DEFAULT_PATH):
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not isinstance(data, dict):
        raise ConfigError("config.yml must be a mapping of settings")

    participants = data.get("participants")
    if not isinstance(participants, list) or len(participants) != PLAYER_COUNT:
        raise ConfigError(f"'participants' must list exactly {PLAYER_COUNT} entries, got {participants!r}")
    unknown = [p for p in participants if p not in PARTICIPANT_TYPES]
    if unknown:
        raise ConfigError(f"unknown participant type(s) {unknown}; use 'human' or 'ai'")
    if "human" not in participants:
        raise ConfigError("at least one participant must be 'human'")

    return Config(
        rounds=_positive_int(data, "rounds"),
        chat_seconds=_positive_int(data, "chat_seconds", MIN_PHASE_SECONDS),
        vote_seconds=_positive_int(data, "vote_seconds", MIN_PHASE_SECONDS),
        participants=tuple(participants),
    )
