"""Experience, levels and trait choices (hero only, cap 25)."""
from __future__ import annotations

import random

LEVEL_CAP = 25
TRAITS = [
    {"id": "trait_base", "name": "重さの心得", "description": "基礎威力+10"},
    {"id": "trait_element", "name": "彩りの心得", "description": "属性+10"},
    {"id": "trait_reaction", "name": "干渉の心得", "description": "反応+10"},
    {"id": "trait_hp", "name": "頑健", "description": "主人公の最大HP+20"},
    {"id": "trait_speed", "name": "俊足", "description": "主人公の速度+1"},
    {"id": "trait_buildup", "name": "蓄積の心得", "description": "状態の蓄積が増える"},
]


def exp_needed(level: int) -> int:
    return 100 + (level - 1) * 60


def gain_experience(game, amount: int) -> int:
    """Add confirmed experience; returns levels gained."""
    game.experience += amount
    gained = 0
    while game.level < LEVEL_CAP and game.experience >= exp_needed(game.level):
        game.experience -= exp_needed(game.level)
        game.level += 1
        gained += 1
        game.pending_traits += 1
    return gained


def trait_choices(game, seed: int) -> list[dict]:
    return random.Random((seed, game.level).__repr__()).sample(TRAITS, 3)


def apply_trait(game, trait_id: str) -> None:
    game.traits.append(trait_id)
    if game.pending_traits:
        game.pending_traits -= 1
    hero = game.party[0]
    if trait_id == "trait_hp":
        hero.max_hp += 20
        hero.hp += 20
    elif trait_id == "trait_speed":
        hero.speed += 1
