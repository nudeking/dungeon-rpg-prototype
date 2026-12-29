"""Economy loop: dismantle / exchange / reroll / upgrade.

Decisions (2026-12-29, delegated): exchanged equipment may be fed back
into exchange or dismantling; currency and materials stay separate.
"""
from __future__ import annotations

import random

from .equipment import SUFFIX_DEFS, generate_equipment

EXCHANGE_COUNT = 3
REROLL_COST = 80


def dismantle(game, item) -> int:
    """Break equipment into materials (1 kind only)."""
    if item in game.inventory:
        game.inventory.remove(item)
    materials = {"並": 2, "上質": 4, "逸品": 7}[item.rarity]
    if item.exchanged:
        materials = max(1, materials // 2)  # low-efficiency dismantle
    game.town.materials += materials
    return materials


def exchange(game, items, seed: int) -> list:
    """Trade 3 unwanted items for a choice of 3 candidates."""
    if len(items) != EXCHANGE_COUNT:
        raise ValueError("exchange needs exactly 3 items")
    if any(item.exchanged for item in items):
        raise ValueError("exchanged items cannot be re-exchanged")
    for item in items:
        if item in game.inventory:
            game.inventory.remove(item)
    depth = max(1, max(item.base_power for item in items) // 10)
    candidates = [generate_equipment(seed + i, items[0].slot, depth)
                  for i in range(3)]
    for candidate in candidates:
        candidate.exchanged = True
    game.exchange_candidates = candidates
    return candidates


def take_exchange(game, index: int):
    item = game.exchange_candidates[index]
    game.inventory.append(item)
    game.exchange_candidates = []
    return item


def reroll_suffix(game, item, seed: int) -> None:
    if game.town.currency < REROLL_COST:
        raise ValueError("not enough currency")
    game.town.currency -= REROLL_COST
    item.suffix_id, item.suffix = random.Random(seed).choice(SUFFIX_DEFS)
    if item.rarity == "並":
        item.rarity = "上質"


def upgrade_base(game, item, depth: int) -> int:
    """Raise base performance to the current depth, costing materials."""
    target = 10 + depth * 6
    if item.base_power >= target:
        return 0
    cost = (target - item.base_power) // 2 + 2
    if game.town.materials < cost:
        raise ValueError("not enough materials")
    game.town.materials -= cost
    item.base_power = target
    return cost
