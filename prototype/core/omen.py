"""Omens (兆し): the dungeon's bias, shown before the expedition."""
from __future__ import annotations

import random

OMENS = [
    {"id": "flame", "name": "炎の兆し", "element": "fire",
     "description": "炎上が付きやすい。炎の編成が得をする"},
    {"id": "frost", "name": "氷の兆し", "element": "ice",
     "description": "凍結が付きやすい。粉砕の編成が得をする"},
    {"id": "storm", "name": "雷の兆し", "element": "lightning",
     "description": "出血と雷の連鎖が起きやすい"},
    {"id": "venom", "name": "毒の兆し", "element": "poison",
     "description": "毒と炎上の爆発が起きやすい"},
    {"id": "calm", "name": "凪の兆し", "element": None,
     "description": "偏りなし。通常どおり進める"},
]


def omen_for_seed(seed: int) -> dict:
    return random.Random(seed).choice(OMENS)
