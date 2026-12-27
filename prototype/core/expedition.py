"""Expedition loop: route, unconfirmed loot, return decisions.

Level 1/2 decisions implemented here (2026-12-28):
- 1 floor = 6 places, at most 3 floors, branching route fully visible.
- Currency, materials, experience and items are all unconfirmed loot:
  confirmed on return, lost on wipe, halved on emergency return
  (fractions rounded down; items keep ceil(half) of the count).
- At each floor boundary the player sees party HP, unconfirmed loot,
  and the next floor's danger/reward tendency before deciding.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

PLACE_KINDS = {
    "battle": ("戦闘", "中", "装備と経験値"),
    "elite": ("強敵", "高", "装飾と盤アイテム"),
    "event": ("イベント", "中", "編成で変わる選択肢"),
    "rest": ("休息", "低", "HP回復、報酬なし"),
    "treasure": ("宝", "中", "装備や通貨、罠の可能性"),
    "unknown": ("未知", "不明", "不明"),
}


@dataclass
class Place:
    kind: str
    danger: str
    reward_tendency: str
    cleared: bool = False
    next_indices: list[int] = field(default_factory=list)  # into next step

    @property
    def label(self) -> str:
        return PLACE_KINDS[self.kind][0]


@dataclass
class Loot:
    currency: int = 0
    materials: int = 0
    experience: int = 0
    items: int = 0

    def add(self, other: "Loot") -> None:
        self.currency += other.currency
        self.materials += other.materials
        self.experience += other.experience
        self.items += other.items

    def halved(self) -> "Loot":
        return Loot(
            currency=self.currency // 2,
            materials=self.materials // 2,
            experience=self.experience // 2,
            items=math.ceil(self.items / 2),
        )


@dataclass
class Expedition:
    seed: int = 20261228
    floors: list[list[list[Place]]] = field(default_factory=list)
    floor_index: int = 0
    step_index: int = 0
    unconfirmed: Loot = field(default_factory=Loot)
    confirmed: Loot = field(default_factory=Loot)
    finished: str | None = None  # returned / emergency / wiped
    history: list[Place] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.floors:
            self.floors = self._generate_route()

    def _generate_route(self) -> list[list[list[Place]]]:
        """3 floors x 6 steps; each step offers 2-3 branching places."""
        rng = random.Random(self.seed)
        floors = []
        for floor in range(3):
            steps = []
            for step in range(6):
                choices = []
                for _ in range(rng.choice([2, 2, 3])):
                    # Deeper floors skew toward elite/battle.
                    weights = [30, 8 + floor * 8, 20, 10, 14, 18]
                    kind = rng.choices(list(PLACE_KINDS), weights=weights)[0]
                    _, danger, reward = PLACE_KINDS[kind]
                    choices.append(Place(kind, danger, reward))
                steps.append(choices)
            # Connect each place to a subset of the next step (branch/merge).
            for step, next_step in zip(steps, steps[1:]):
                for place in step:
                    count = rng.choice([1, 2, 2, len(next_step)])
                    place.next_indices = sorted(
                        rng.sample(range(len(next_step)), min(count, len(next_step)))
                    )
                # Guarantee every next place is reachable from somewhere.
                reachable = {i for place in step for i in place.next_indices}
                for i in range(len(next_step)):
                    if i not in reachable:
                        rng.choice(step).next_indices.append(i)
            floors.append(steps)
        return floors

    @property
    def current_choices(self) -> list[Place]:
        if self.finished or self.floor_index >= len(self.floors):
            return []
        step = self.floors[self.floor_index][self.step_index]
        if self.step_index > 0 and self.history:
            allowed = self.history[-1].next_indices
            return [step[i] for i in allowed]
        return step

    @property
    def at_boundary(self) -> bool:
        return self.step_index == 0 and self.floor_index > 0

    def choose(self, index: int, loot: Loot) -> Place:
        if self.finished:
            raise ValueError("expedition already finished")
        choices = self.current_choices
        if not 0 <= index < len(choices):
            raise ValueError(f"invalid choice index: {index}")
        place = choices[index]
        place.cleared = True
        self.history.append(place)
        self.unconfirmed.add(loot)
        self.step_index += 1
        if self.step_index >= 6:
            self.step_index = 0
            self.floor_index += 1
        return place

    def boundary_info(self, party_hp_ratio: float) -> dict:
        """Information shown before the return/continue decision."""
        next_floor = None
        if self.floor_index < len(self.floors):
            kinds = [
                place.kind
                for step in self.floors[self.floor_index]
                for place in step
            ]
            next_floor = {
                "elite_count": kinds.count("elite"),
                "rest_count": kinds.count("rest"),
                "reward_tendency": "装飾と盤アイテム"
                if kinds.count("elite") >= 3
                else "装備と経験値",
            }
        return {
            "party_hp_ratio": party_hp_ratio,
            "unconfirmed": self.unconfirmed,
            "next_floor": next_floor,
            "floors_cleared": self.floor_index,
        }

    def return_home(self) -> Loot:
        """Free return at a floor boundary: everything is confirmed."""
        if self.step_index != 0:
            raise ValueError("free return is only possible at a floor boundary")
        self.confirmed.add(self.unconfirmed)
        self.unconfirmed = Loot()
        self.finished = "returned"
        return self.confirmed

    def emergency_return(self) -> Loot:
        """Mid-floor return: half of unconfirmed loot is lost."""
        if self.step_index == 0:
            raise ValueError("at a boundary, use the free return instead")
        kept = self.unconfirmed.halved()
        self.confirmed.add(kept)
        self.unconfirmed = Loot()
        self.finished = "emergency"
        return kept

    def wipe(self) -> None:
        """Party wipe: all unconfirmed loot and experience are lost."""
        self.unconfirmed = Loot()
        self.finished = "wiped"
