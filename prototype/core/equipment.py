"""Equipment generation: base + prefix + suffix (level 1/2 decisions).

Rarity (並/上質/逸品) is complexity, not power: the numeric budget is
the same at a given depth. Depth raises only base performance of
weapons and armor; board items and accessories stay sideways.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

BASES = {
    "weapon": ["剣", "斧", "槌", "槍", "短剣", "弓", "銃", "杖", "錬金具"],
    "armor": ["革鎧", "鎖帷子", "板金鎧", "外套", "法衣"],
    "accessory": ["指輪", "首飾り", "腕輪", "耳飾り"],
}
PREFIXES = [
    "基礎威力+20", "属性+20", "反応+20", "蓄積+15",
    "クリティカル率+5%", "状態耐性+10", "速度+2", "HP+30",
]
SUFFIX_DEFS = [
    ("freeze_shot_bleed", "凍結中の敵への射撃で出血も付ける"),
    ("burn_blunt_poison", "炎上中の敵への打撃で毒も付ける"),
    ("bleed_lightning_chain", "出血中の敵への雷で連鎖が強くなる"),
    ("status_buildup_bonus", "状態異常の敵への攻撃で蓄積が増える"),
    ("reaction_cd", "反応を起こすとクールダウンが1減る"),
    ("low_hp_power", "HP半分以下で基礎威力が上がる"),
]
SUFFIXES = [text for _id, text in SUFFIX_DEFS]
BUDGET = 60


@dataclass
class Equipment:
    slot: str
    base_name: str
    prefix: str
    suffix: str
    rarity: str
    base_power: int
    budget: int = BUDGET
    suffix_id: str = ""
    item_id: str = ""
    exchanged: bool = False  # exchanged items cannot be re-exchanged


def generate_equipment(seed: int, slot: str, depth: int) -> Equipment:
    rng = random.Random((seed, slot, depth).__repr__())
    base_name = rng.choice(BASES[slot])
    prefix = rng.choice(PREFIXES)
    # Deeper floors skew toward complex rarities.
    rarity = rng.choices(
        ["並", "上質", "逸品"],
        weights=[max(10, 60 - depth * 10), 30, 10 + depth * 8],
    )[0]
    suffix_id, suffix = ("", "") if rarity == "並" else rng.choice(SUFFIX_DEFS)
    base_power = 10 + depth * 6 if slot in {"weapon", "armor"} else 10
    item_id = f"{slot}-{seed}-{depth}-{base_name}"
    return Equipment(slot, base_name, prefix, suffix, rarity, base_power,
                     suffix_id=suffix_id, item_id=item_id)


def equip(combatant, item: Equipment, inventory: list) -> None:
    """Equip item into its slot; the previous item returns to inventory."""
    old = combatant.equipped.get(item.slot)
    if old is not None:
        if old.suffix_id in combatant.suffixes:
            combatant.suffixes.remove(old.suffix_id)
        inventory.append(old)
    if item in inventory:
        inventory.remove(item)
    combatant.equipped[item.slot] = item
    if item.suffix_id:
        combatant.suffixes.append(item.suffix_id)
