"""Enemy catalog (24 kinds + boss), depth bands and danger ranks.

Enemies are built from role + one weakness + one resistance; no enemy
is fully immune to status (decision 2026-12-28). Depth band raises
base stats; danger rank adds a strengthening condition and rewards.
"""
from __future__ import annotations

import random

from .battle import Combatant, Skill, Status

# name, row, hp, attack, speed, element, tags, buildup status, resist
_CATALOG_ROWS = [
    ("骸骨剣士", "front", 230, 20, 8, None, ("slash",), Status.BLEED, 1.0),
    ("毒蜘蛛", "front", 150, 16, 13, "poison", (), Status.POISON, 1.0),
    ("呪術師", "back", 140, 24, 10, "fire", (), Status.BURN, 1.0),
    ("小鬼", "front", 120, 16, 11, None, ("slash",), None, 1.0),
    ("重装の巨漢", "front", 520, 26, 7, None, ("blunt",), None, 0.8),
    ("結界の騎士", "front", 240, 20, 9, None, ("slash",), None, 0.6),
    ("結界の術師", "back", 170, 24, 10, "fire", (), Status.BURN, 0.6),
    ("氷の亡霊", "back", 160, 22, 10, "ice", (), Status.FREEZE, 0.8),
    ("炎の悪魔", "front", 260, 26, 9, "fire", (), Status.BURN, 0.8),
    ("雷の精霊", "back", 150, 24, 14, "lightning", (), None, 1.0),
    ("沼の主", "front", 320, 22, 6, "poison", (), Status.POISON, 0.8),
    ("弓兵の亡霊", "back", 140, 22, 12, None, ("shot",), Status.BLEED, 1.0),
    ("鎧の騎士", "front", 300, 24, 8, None, ("slash",), None, 0.8),
    ("疫病の医師", "back", 150, 20, 10, "poison", (), Status.POISON, 1.0),
    ("火薬庫の番人", "front", 200, 28, 9, "fire", ("shot",), Status.BURN, 1.0),
    ("凍土の獣", "front", 280, 24, 10, "ice", ("slash",), Status.FREEZE, 0.8),
    ("血の信者", "back", 160, 22, 11, None, ("slash",), Status.BLEED, 1.0),
    ("石像の守護者", "front", 420, 24, 5, None, ("blunt",), None, 0.6),
    ("霧の暗殺者", "back", 130, 26, 15, None, ("slash",), Status.BLEED, 1.0),
    ("錬金術師の成れの果て", "back", 170, 24, 10, "poison", (), Status.POISON, 0.8),
    ("嵐の騎手", "front", 240, 24, 13, "lightning", ("slash",), None, 1.0),
    ("墓守", "front", 260, 22, 8, None, ("blunt",), None, 0.8),
    ("願いの残滓", "back", 180, 26, 11, "fire", (), Status.BURN, 0.6),
    ("鏡の影", "back", 200, 24, 12, "ice", (), Status.FREEZE, 0.6),
]
ENEMY_CATALOG = [
    {"id": f"enemy{i}", "name": name, "row": row, "hp": hp, "attack": atk,
     "speed": spd, "element": element, "tags": tags, "buildup": buildup,
     "resist": resist}
    for i, (name, row, hp, atk, spd, element, tags, buildup, resist)
    in enumerate(_CATALOG_ROWS)
]
BOSS = {"id": "boss_wish", "name": "願いの主", "hp": 900, "attack": 32,
        "speed": 10, "element": "fire"}


def _scale(enemy: Combatant, depth_band: int, danger_rank: int) -> Combatant:
    factor = (1 + (depth_band - 1) * 0.35) * (1 + danger_rank * 0.12)
    enemy.max_hp = round(enemy.max_hp * factor)
    enemy.hp = enemy.max_hp
    enemy.attack = round(enemy.attack * (1 + (depth_band - 1) * 0.2)
                         * (1 + danger_rank * 0.08))
    return enemy


def make_enemy(entry: dict, depth_band: int = 1, danger_rank: int = 0) -> Combatant:
    enemy = Combatant(
        id=entry["id"], name=entry["name"], side="enemy", row=entry["row"],
        max_hp=entry["hp"], attack=entry["attack"], speed=entry["speed"],
        kind="skeleton", element=entry["element"], tags=entry["tags"],
        basic_buildup={entry["buildup"]: 50} if entry["buildup"] else {},
    )
    enemy.buildup_resist = entry["resist"]
    return _scale(enemy, depth_band, danger_rank)


def make_enemy_group(seed: int, depth_band: int = 1, danger_rank: int = 0,
                     count: int = 3) -> list[Combatant]:
    rng = random.Random(seed)
    # Deeper bands draw from later (stronger) catalog entries.
    pool = ENEMY_CATALOG[: 8 + depth_band * 4]
    return [make_enemy(rng.choice(pool), depth_band, danger_rank)
            for _ in range(count)]


def make_boss(depth_band: int = 1, danger_rank: int = 0) -> list[Combatant]:
    boss = Combatant(
        id=BOSS["id"], name=BOSS["name"], side="enemy", row="front",
        max_hp=BOSS["hp"], attack=BOSS["attack"], speed=BOSS["speed"],
        kind="cultist", element=BOSS["element"], tags=(),
        basic_buildup={Status.BURN: 60},
        skills=[Skill("wish_flame", "願いの炎", power=40, element="fire",
                      buildup={Status.BURN: 100}, cooldown=3,
                      description="大技（予告対象）")],
    )
    boss.buildup_resist = 0.7
    return [_scale(boss, depth_band, danger_rank)]
