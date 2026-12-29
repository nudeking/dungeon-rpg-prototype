"""Guardian beings (守護存在) and relics (レリック).

Guardians are eight wish-born beings (decision ch.34): each is a
battlefield intervention, usable twice per expedition, restored on
return to town. Rule-changing stays with relics; guardians never
rewrite rules and have no upgrade path. The first is available from
the start; the rest unlock through exploration / elite fights.
"""
from __future__ import annotations

GUARDIAN_USES_PER_EXPEDITION = 2

GUARDIANS = [
    {"id": "wish_protect", "name": "守りたい願い", "wish": "守りたい",
     "description": "味方全体が防御態勢になる"},
    {"id": "wish_revenge", "name": "許せない願い", "wish": "許せない",
     "description": "受けた傷に応じて敵全体へ報復する"},
    {"id": "wish_reach", "name": "届いてほしい願い", "wish": "届いてほしい",
     "description": "次の反応ダメージが2倍になる"},
    {"id": "wish_dominate", "name": "支配したい願い", "wish": "支配したい",
     "description": "敵の行動順を後ろへ遅らせる"},
    {"id": "wish_freedom", "name": "自由になりたい願い", "wish": "自由になりたい",
     "description": "味方全体の状態異常と蓄積を解除する"},
    {"id": "wish_connect", "name": "つながりたい願い", "wish": "つながりたい",
     "description": "味方全体を回復しクールダウンを1減らす"},
    {"id": "wish_know", "name": "知りたい願い", "wish": "知りたい",
     "description": "敵の弱点を見抜き状態異常が入りやすくなる"},
    {"id": "wish_reclaim", "name": "取り戻したい願い", "wish": "取り戻したい",
     "description": "戦闘不能の味方1人をHP半分で復帰させる"},
]

# Pre-ch.34 saves used three elemental wishes; read them as new ids.
LEGACY_GUARDIAN_IDS = {
    "flame_wish": "wish_revenge",
    "frost_wish": "wish_dominate",
    "mend_wish": "wish_protect",
}

RELICS = [
    {"id": "relic_base", "name": "重さの遺物", "frame": "base", "bonus": 20,
     "description": "基礎威力+20"},
    {"id": "relic_element", "name": "彩りの遺物", "frame": "element", "bonus": 20,
     "description": "属性+20"},
    {"id": "relic_reaction", "name": "干渉の遺物", "frame": "reaction", "bonus": 20,
     "description": "反応+20"},
]


def migrate_guardian_id(guardian_id: str) -> str:
    if guardian_id in {g["id"] for g in GUARDIANS}:
        return guardian_id
    return LEGACY_GUARDIAN_IDS.get(guardian_id, GUARDIANS[0]["id"])


def guardian_by_id(guardian_id: str) -> dict:
    guardian_id = migrate_guardian_id(guardian_id)
    return next(g for g in GUARDIANS if g["id"] == guardian_id)


def apply_guardian(battle, guardian_id: str,
                   uses: int = GUARDIAN_USES_PER_EXPEDITION) -> None:
    battle.guardian_id = migrate_guardian_id(guardian_id)
    battle.guardian_uses = uses


def apply_relics(battle, relic_ids) -> None:
    for relic_id in relic_ids:
        relic = next(r for r in RELICS if r["id"] == relic_id)
        setattr(battle.frames, relic["frame"],
                getattr(battle.frames, relic["frame"]) + relic["bonus"])
