"""Town-state save/load as versioned JSON (level 1/2 decisions).

Only the town state is saved for now; mid-expedition saving comes later.
"""
from __future__ import annotations

import json
from dataclasses import asdict

from .content import mercenary, sample_party
from .equipment import Equipment
from .expedition import Loot
from .game import Game

SAVE_VERSION = 1


def save_game(game: Game) -> str:
    data = {
        "version": SAVE_VERSION,
        "town": asdict(game.town),
        "inventory": [asdict(item) for item in game.inventory],
        "party_patterns": [p.pattern_id for p in game.party],
    }
    return json.dumps(data, ensure_ascii=False)


def load_game(text: str) -> Game:
    data = json.loads(text)
    if data.get("version") != SAVE_VERSION:
        raise ValueError(f"unsupported save version: {data.get('version')}")
    game = Game()
    game.town = Loot(**data["town"])
    game.inventory = [Equipment(**item) for item in data["inventory"]]
    party = sample_party()
    for index, pattern in enumerate(data["party_patterns"]):
        if pattern and index >= 1:
            try:
                party[index] = mercenary(pattern)
            except ValueError:
                pass  # 粉砕役・付与役 are in sample_party already
    game.party = party
    game.return_to_town()
    return game
