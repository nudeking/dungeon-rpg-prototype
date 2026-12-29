"""Board (盤): six party-wide slots that distribute multiplier frames.

Level 1/2 decisions: board items are sideways (no vertical strength).
Every item spends the same total bonus budget (60) across the three
frames; only the distribution and the suffix connection differ.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

from .battle import Frames

BUDGET = 60

# (prefix name, base, element, reaction) -- every row sums to BUDGET.
PREFIXES = [
    ("炎の刻印", 10, 40, 10),
    ("氷の刻印", 10, 30, 20),
    ("砕の刻印", 20, 0, 40),
    ("裂の刻印", 30, 10, 20),
    ("毒の刻印", 0, 40, 20),
    ("雷の刻印", 20, 20, 20),
    ("重の刻印", 50, 0, 10),
    ("願の刻印", 20, 20, 20),
]

# Suffixes connect a status/reaction pair (direction-changing effects).
SUFFIXES = [
    ("凍結中の敵への射撃で出血も付ける", "連鎖"),
    ("炎上中の敵への打撃で毒も付ける", "爆発"),
    ("出血中の敵への氷で凍結も付ける", "粉砕"),
    ("凍結中の敵への炎で融解が強くなる", "融解"),
    ("炎上中の敵への氷で蒸発が強くなる", "蒸発"),
    ("状態異常の敵への攻撃で蓄積が増える", None),
]


@dataclass
class BoardItem:
    name: str
    base: float = 0.0
    element: float = 0.0
    reaction: float = 0.0
    suffix: str = ""
    suffix_reaction: str | None = None
    exchanged: bool = False  # exchanged items cannot be re-exchanged

    def to_dict(self) -> dict:
        return {"name": self.name, "base": self.base,
                "element": self.element, "reaction": self.reaction,
                "suffix": self.suffix,
                "suffix_reaction": self.suffix_reaction,
                "exchanged": self.exchanged}

    @classmethod
    def from_dict(cls, data: dict) -> "BoardItem":
        return cls(**data)


@dataclass
class Board:
    slots: list[BoardItem | None] = field(default_factory=lambda: [None] * 6)

    def frames(self) -> Frames:
        return Frames(
            base=sum(i.base for i in self.slots if i),
            element=sum(i.element for i in self.slots if i),
            reaction=sum(i.reaction for i in self.slots if i),
        )


def generate_board_item(seed: int) -> BoardItem:
    rng = random.Random(seed)
    name, base, element, reaction = rng.choice(PREFIXES)
    suffix, suffix_reaction = rng.choice(SUFFIXES)
    return BoardItem(
        name=name, base=base, element=element, reaction=reaction,
        suffix=suffix, suffix_reaction=suffix_reaction,
    )
