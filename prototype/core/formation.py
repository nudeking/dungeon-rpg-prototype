"""Formation sets: job, mercenary patterns, rows, guardian (5 slots)."""
from __future__ import annotations

from .board import BoardItem
from .content import mercenary
from .guardians import migrate_guardian_id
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
        "board": [item.to_dict() if item else None
                  for item in game.board.slots],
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
    game.guardian_id = migrate_guardian_id(data["guardian_id"])
    if data.get("board"):
        # Restore the saved board; displaced items return to spares.
        wanted = [BoardItem.from_dict(d) if d else None for d in data["board"]]
        pool = [i for i in game.board.slots if i] + list(game.board_inventory)
        game.board.slots = wanted
        for item in wanted:
            match = next((p for p in pool if p is not None
                          and p.to_dict() == item.to_dict()), None)
            if match is not None:
                pool.remove(match)
        game.board_inventory = pool
    game.relic_ids = list(data["relic_ids"])
    game.return_to_town()
