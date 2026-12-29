"""Save/load as versioned JSON, incl. mid-expedition and export/import.

Version 1 town saves still load (migration: missing fields default).
Export/import is the same JSON text, so a save can move between
browsers by copy-paste or file.
"""
from __future__ import annotations

import json
from dataclasses import asdict

from .content import mercenary, sample_party
from .equipment import Equipment
from .expedition import Expedition, Loot, Place
from .board import BoardItem
from .game import Game
from .guardians import migrate_guardian_id
from .records import Records

SAVE_VERSION = 1


def _expedition_to_dict(expedition: Expedition) -> dict:
    return {
        "seed": expedition.seed,
        "floor_index": expedition.floor_index,
        "step_index": expedition.step_index,
        "unconfirmed": asdict(expedition.unconfirmed),
        "confirmed": asdict(expedition.confirmed),
        "finished": expedition.finished,
        "floors": [[[asdict(place) for place in step] for step in floor]
                   for floor in expedition.floors],
        "history_kinds": [place.kind for place in expedition.history],
    }


def _expedition_from_dict(data: dict) -> Expedition:
    expedition = Expedition(seed=data["seed"])
    expedition.floors = [[[Place(**place) for place in step]
                          for step in floor] for floor in data["floors"]]
    expedition.floor_index = data["floor_index"]
    expedition.step_index = data["step_index"]
    expedition.unconfirmed = Loot(**data["unconfirmed"])
    expedition.confirmed = Loot(**data["confirmed"])
    expedition.finished = data["finished"]
    # Rebuild history references so current_choices keeps working:
    # cleared places in order are the visited ones.
    expedition.history = [place for floor in expedition.floors
                          for step in floor for place in step if place.cleared]
    return expedition


def save_game(game: Game, expedition: Expedition | None = None) -> str:
    data = {
        "version": SAVE_VERSION,
        "town": asdict(game.town),
        "inventory": [asdict(item) for item in game.inventory],
        "party_patterns": [p.pattern_id for p in game.party],
        "job": game.job,
        "guardian_id": game.guardian_id,
        "unlocked_guardians": game.unlocked_guardians,
        "guardian_uses_left": game.guardian_uses_left,
        "board": [i.to_dict() if i else None for i in game.board.slots],
        "board_inventory": [i.to_dict() for i in game.board_inventory],
        "relic_ids": game.relic_ids,
        "depth_band": game.depth_band,
        "danger_rank": game.danger_rank,
        "level": game.level,
        "experience": game.experience,
        "traits": game.traits,
        "pending_traits": game.pending_traits,
        "formations": game.formations,
        "records": game.records.to_dict(),
        "merc_records": game.merc_records,
        "party_hp": [p.hp for p in game.party],
        "expedition": _expedition_to_dict(expedition) if expedition else None,
    }
    return json.dumps(data, ensure_ascii=False)


def load_game(text: str) -> Game:
    game, _ = import_save(text)
    return game


def export_save(game: Game, expedition: Expedition | None = None) -> str:
    return save_game(game, expedition)


def import_save(text: str):
    data = json.loads(text)
    if data.get("version") not in (1, 2):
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
                pass
    game.party = party
    if data.get("job"):
        game.change_job(data["job"])
    game.guardian_id = migrate_guardian_id(
        data.get("guardian_id", game.guardian_id))
    if data.get("unlocked_guardians"):
        game.unlocked_guardians = [migrate_guardian_id(g)
                                   for g in data["unlocked_guardians"]]
    if game.guardian_id not in game.unlocked_guardians:
        game.unlocked_guardians.append(game.guardian_id)
    game.guardian_uses_left = data.get("guardian_uses_left",
                                       game.guardian_uses_left)
    if data.get("board"):
        game.board.slots = [BoardItem.from_dict(d) if d else None
                            for d in data["board"]]
    if data.get("board_inventory") is not None:
        game.board_inventory = [BoardItem.from_dict(d)
                                for d in data["board_inventory"]]
    game.relic_ids = data.get("relic_ids", [])
    game.depth_band = data.get("depth_band", 1)
    game.danger_rank = data.get("danger_rank", 0)
    game.level = data.get("level", 1)
    game.experience = data.get("experience", 0)
    game.traits = data.get("traits", [])
    game.pending_traits = data.get("pending_traits", 0)
    game.formations = data.get("formations", [])
    if data.get("records"):
        game.records = Records.from_dict(data["records"])
    game.merc_records = data.get("merc_records", {})
    expedition = None
    if data.get("expedition"):
        expedition = _expedition_from_dict(data["expedition"])
        for member, hp in zip(game.party, data.get("party_hp", [])):
            member.hp = hp
    else:
        game.return_to_town()
    return game, expedition
