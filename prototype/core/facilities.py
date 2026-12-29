"""Facility unlocks: functions, not numeric boosts (cross-review).

Unlock order: tavern -> workshop -> dismantle/exchange -> records ->
operations info. Currency pays for facilities/exchange/reroll;
materials pay for upgrades.
"""
from __future__ import annotations

TITLE_CANDIDATE = "REACTION DEPTH"  # provisional; check duplicates pre-release
FACILITY_ORDER = ["酒場", "工房", "分解交換", "記録庫", "作戦情報"]
FACILITIES = {
    "酒場": "傭兵候補の提示と契約",
    "工房": "装備変更と基礎性能の強化",
    "分解交換": "不要装備の分解と交換",
    "記録庫": "図鑑と戦績の閲覧",
    "作戦情報": "兆しと敵傾向の詳細表示",
}


def unlocked_facilities(cleared_bands: int) -> list[str]:
    """One facility per cleared depth band, in order."""
    return FACILITY_ORDER[: max(1, min(len(FACILITY_ORDER), cleared_bands + 1))]
