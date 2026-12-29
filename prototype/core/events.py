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


# 30 event types in 6 categories (decision 2026-12-28). The first three
# keep their hand-written choices; the rest use the generic template
# below, where aptitude still only reduces cost.
_EVENT_ROWS = [
    ("collapsed", "障害", "崩れた通路", "瓦礫が通路を塞いでいる。奥に何か光るものが見える。"),
    ("trader", "取引", "行商人", "迷宮の中で行商人が荷を広げている。"),
    ("altar", "祭壇", "古い祭壇", "願いの偏りが集まる祭壇。"),
    ("flooded", "障害", "水没した階段", "冷たい水が階段を覆っている。"),
    ("locked_gate", "障害", "錆びた門", "門は固く閉ざされている。"),
    ("gas", "障害", "毒の霧", "甘い匂いの霧が漂っている。"),
    ("pitfall", "障害", "落とし穴", "床の一部が不自然に新しい。"),
    ("barricade", "障害", "バリケード", "誰かが通路を塞いでいる。"),
    ("smuggler", "取引", "密売人", "影の中で男が手招きしている。"),
    ("wandering_smith", "取引", "放浪の鍛冶屋", "簡素な炉の前で鍛冶屋が座っている。"),
    ("gambler", "取引", "賭博師", "賽子を転がす音がする。"),
    ("collector", "取引", "収集家", "装備を買い取りたいと言う。"),
    ("herbalist", "取引", "薬草売り", "薬草の束を抱えた老婆がいる。"),
    ("wish_altar", "祭壇", "願いの祭壇", "願いが偏って集まっている。"),
    ("blood_altar", "祭壇", "血の祭壇", "赤い染みが残っている。"),
    ("mirror_altar", "祭壇", "鏡の祭壇", "鏡面に自分の姿が映らない。"),
    ("flame_altar", "祭壇", "炎の祭壇", "消えない炎が揺れている。"),
    ("frost_altar", "祭壇", "氷の祭壇", "冷気が足元を這う。"),
    ("lost_mercenary", "遭遇", "迷子の傭兵", "傷ついた傭兵が座り込んでいる。"),
    ("rival_party", "遭遇", "同業者の一行", "別の探索者たちと鉢合わせた。"),
    ("ghost", "遭遇", "亡霊", "何かを訴えるように佇んでいる。"),
    ("beast", "遭遇", "傷ついた獣", "獣がこちらを見ている。"),
    ("child_voice", "遭遇", "子供の声", "奥から声が聞こえる。"),
    ("treasure_room", "発見", "隠し部屋", "壁の向こうに空間がある。"),
    ("old_map", "発見", "古い地図", "壁に地図が刻まれている。"),
    ("spring", "発見", "清らかな泉", "水面が静かに光っている。"),
    ("library", "発見", "崩れた書庫", "焼けた本が散らばっている。"),
    ("armory", "発見", "武器庫の残骸", "錆びた武器が並んでいる。"),
    ("campfire", "休息", "焚き火の跡", "まだ温かい灰が残っている。"),
    ("safe_room", "休息", "安全な小部屋", "扉がしっかり閉まる部屋だ。"),
]
EVENT_TYPES = [Event(*row) for row in _EVENT_ROWS]
_APTITUDE = {"障害": "粉砕役", "祭壇": "回復役", "遭遇": "鼓舞役",
             "発見": "付与役", "取引": "変換役", "休息": "守護役"}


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
    else:
        aptitude = _APTITUDE.get(event.category, "")
        cost = 5 if _has_pattern(party, aptitude) else 12
        choices.append(Choice(
            "engage", f"踏み込む（全員HP-{cost}、戦利品を得る）",
            hp_cost=cost, loot=Loot(currency=50, materials=2, experience=30)))
        if loot.currency >= 30:
            choices.append(Choice(
                "pay", "通貨で解決する（通貨-30、経験値を得る）",
                currency_cost=30, loot=Loot(experience=40)))
        choices.append(Choice("pass", "やり過ごす（何も得ない）"))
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
