"""Formation sets: job, mercenary patterns, rows, guardian (5 slots)."""
from __future__ import annotations

from .content import mercenary
from .jobs import make_hero

MAX_SETS = 5


def save_formation(game, slot: int) -> None:
    if not 0 <= slot < MAX_SETS:
        raise ValueError(slot)
    while len(game.formations) <= slot:
        game.formations.append(None)
    game.formations[slot] = {
        "job": game.job,
        "patterns": [p.pattern_id for p in game.party],
        "rows": [p.row for p in game.party],
        "guardian_id": game.guardian_id,
        "relic_ids": list(game.relic_ids),
    }


def apply_formation(game, slot: int) -> None:
    data = game.formations[slot]
    if data is None:
        raise ValueError("empty formation slot")
    game.change_job(data["job"])
    for index, pattern in enumerate(data["patterns"]):
        if index >= 1 and pattern:
            game.party[index] = mercenary(pattern)
    for member, row in zip(game.party, data["rows"]):
        member.row = row
    game.guardian_id = data["guardian_id"]
    game.relic_ids = list(data["relic_ids"])
    game.return_to_town()
