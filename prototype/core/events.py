"""Exploration events: short text, choices shaped by party and situation.

Aptitude (job / mercenary pattern) reduces the cost of a choice; it does
not decide success or failure (level 1 decision from review round 2).
"""
from __future__ import annotations

from dataclasses import dataclass

from .expedition import Loot


@dataclass
class Choice:
    id: str
    label: str
    hp_cost: int = 0          # party-wide HP cost (each member)
    currency_cost: int = 0
    heal_ratio: float = 0.0   # fraction of max HP restored to each member
    loot: Loot | None = None


@dataclass
class Event:
    id: str
    category: str
    title: str
    text: str


EVENTS = [
    Event("collapsed", "障害", "崩れた通路",
          "瓦礫が通路を塞いでいる。奥に何か光るものが見える。"),
    Event("trader", "取引", "行商人",
          "迷宮の中で行商人が荷を広げている。薬と引き換えに通貨を欲しがっている。"),
    Event("altar", "祭壇", "古い祭壇",
          "願いの偏りが集まる祭壇。捧げれば何かが返ってくるかもしれない。"),
]


def _has_pattern(party, pattern: str) -> bool:
    return any(getattr(member, "pattern_id", "") == pattern
               or pattern in member.name for member in party)


def choices_for(event: Event, party, loot: Loot) -> list[Choice]:
    choices: list[Choice] = []
    if event.id == "collapsed":
        cost = 5 if _has_pattern(party, "粉砕役") else 15
        choices.append(Choice(
            "push", f"瓦礫を押し通る（全員HP-{cost}、宝を得る）",
            hp_cost=cost, loot=Loot(currency=60, materials=2, items=1)))
        choices.append(Choice("detour", "迂回する（何も得ない）"))
    elif event.id == "trader":
        if loot.currency >= 40:
            choices.append(Choice(
                "buy_heal", "薬を買う（通貨-40、全員HP30%回復）",
                currency_cost=40, heal_ratio=0.3))
        if loot.materials >= 2:
            choices.append(Choice(
                "sell", "素材を売る（素材-2、通貨+50）",
                loot=Loot(currency=50, materials=-2)))
        choices.append(Choice("talk", "話を聞く（経験値+20）",
                              loot=Loot(experience=20)))
        choices.append(Choice("leave", "立ち去る"))
    elif event.id == "altar":
        cost = 5 if _has_pattern(party, "回復役") else 12
        choices.append(Choice(
            "pray", f"祈る（全員HP-{cost}、経験値を得る）",
            hp_cost=cost, loot=Loot(experience=80)))
        if loot.materials >= 3:
            choices.append(Choice(
                "offer", "素材を捧げる（素材-3、全員HP40%回復）",
                heal_ratio=0.4, loot=Loot(materials=-3)))
        choices.append(Choice("ignore", "無視して進む"))
    return choices


def apply_choice(event: Event, choice: Choice, party, loot: Loot):
    """Apply cost and gain. Returns (new unconfirmed loot, message)."""
    for member in party:
        if member.alive:
            if choice.hp_cost:
                member.hp = max(1, member.hp - choice.hp_cost)
            if choice.heal_ratio:
                member.hp = min(member.max_hp,
                                member.hp + round(member.max_hp * choice.heal_ratio))
    result = Loot(currency=loot.currency - choice.currency_cost,
                  materials=loot.materials,
                  experience=loot.experience, items=loot.items)
    if choice.loot:
        result.add(choice.loot)
        result.materials = max(0, result.materials)
    return result, f"{event.title}：{choice.label.split('（')[0]}"
