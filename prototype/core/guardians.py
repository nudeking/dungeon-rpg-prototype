"""Guardian beings (守護存在) and relics (レリック): minimal versions.

Guardian = one shared trump card per battle (party-wide uses).
Relics = small rule/frame modifiers; the same rule is never written
by both a guardian and a relic (decision 2026-12-23).
"""
from __future__ import annotations

GUARDIANS = [
    {"id": "flame_wish", "name": "炎の願い", "uses": 1,
     "description": "敵全体に炎上蓄積100と炎ダメージ"},
    {"id": "frost_wish", "name": "氷の願い", "uses": 1,
     "description": "敵全体に凍結蓄積100"},
    {"id": "mend_wish", "name": "癒しの願い", "uses": 2,
     "description": "味方全体を回復"},
]
RELICS = [
    {"id": "relic_base", "name": "重さの遺物", "frame": "base", "bonus": 20,
     "description": "基礎威力+20"},
    {"id": "relic_element", "name": "彩りの遺物", "frame": "element", "bonus": 20,
     "description": "属性+20"},
    {"id": "relic_reaction", "name": "干渉の遺物", "frame": "reaction", "bonus": 20,
     "description": "反応+20"},
]


def apply_guardian(battle, guardian_id: str) -> None:
    guardian = next(g for g in GUARDIANS if g["id"] == guardian_id)
    battle.guardian_id = guardian_id
    battle.guardian_uses = guardian["uses"]


def apply_relics(battle, relic_ids) -> None:
    for relic_id in relic_ids:
        relic = next(r for r in RELICS if r["id"] == relic_id)
        setattr(battle.frames, relic["frame"],
                getattr(battle.frames, relic["frame"]) + relic["bonus"])
