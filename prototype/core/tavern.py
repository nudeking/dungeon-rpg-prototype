"""Tavern candidates, mercenary records and epithets (二つ名)."""
from __future__ import annotations

import random
from collections import Counter

PATTERNS = ["粉砕役", "爆発役", "連鎖役", "変換役", "付与役",
            "増幅役", "守護役", "回復役", "鼓舞役", "切り札役"]


def tavern_candidates(seed: int, count: int = 6) -> list[dict]:
    """6 candidates, same pattern at most twice (decision 2026-12-23)."""
    rng = random.Random(seed)
    candidates: list[dict] = []
    counts: Counter = Counter()
    while len(candidates) < count:
        pattern = rng.choice(PATTERNS)
        if counts[pattern] >= 2:
            continue
        counts[pattern] += 1
        candidates.append({"pattern": pattern, "cost": 0})  # contract once, free after
    return candidates


def epithet_for(record: dict) -> str:
    if record.get("boss_kills", 0) >= 1:
        return "願いの主を退けた者"
    if record.get("covers", 0) >= 20:
        return "盾となりし者"
    if record.get("reactions", 0) >= 30:
        return "干渉の担い手"
    if record.get("expeditions", 0) >= 10:
        return "深淵帰り"
    if record.get("expeditions", 0) >= 3:
        return "迷宮慣れ"
    return ""


MAX_HELD = 6  # holding cap; party is 4 (hero + 3 mercenaries)


def hire(game, pattern: str) -> None:
    if pattern in game.held_mercenaries:
        return
    if len(game.held_mercenaries) >= MAX_HELD:
        raise ValueError("mercenary holding cap reached")
    game.held_mercenaries.append(pattern)


def dismiss(game, pattern: str) -> None:
    """Dismissal keeps records; equipment auto-returns; re-hire allowed."""
    if pattern in game.held_mercenaries:
        game.held_mercenaries.remove(pattern)
    for member in game.party[1:]:
        if member.pattern_id == pattern:
            for item in list(member.equipped.values()):
                game.inventory.append(item)
            member.equipped = {}
            member.suffixes = []
