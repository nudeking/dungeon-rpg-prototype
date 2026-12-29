"""Hero jobs (4 kinds, decision 2026-12-23). Job change is free in town."""
from __future__ import annotations

from .battle import Combatant, Skill, Status

JOBS = {
    "銃士": {"weapons": ["銃", "弓", "短剣", "剣"], "row": "back",
             "description": "弾を切り替えて状態を付ける速い攻撃役"},
    "術士": {"weapons": ["杖", "短剣", "槍", "錬金具"], "row": "back",
             "description": "詠唱は長いが属性と範囲が強い"},
    "武人": {"weapons": ["剣", "斧", "槌", "槍"], "row": "front",
             "description": "近接の斬撃・打撃で反応を起こす側"},
    "錬金術師": {"weapons": ["錬金具", "短剣", "槌", "銃"], "row": "back",
                 "description": "薬品と道具で補助・弱体・状態の変換"},
}


def make_hero(job: str) -> Combatant:
    if job == "銃士":
        return Combatant(
            id="hero", name="主人公（銃士）", side="party", row="back",
            max_hp=120, attack=26, speed=12, kind="gunner",
            element="fire", tags=("shot",), basic_buildup={Status.BURN: 60},
            skills=[
                Skill("frost_bullet", "凍結弾", power=20, tags=("shot",),
                      element="ice", buildup={Status.FREEZE: 100}, cooldown=2,
                      description="凍結を確定で付ける。粉砕の準備"),
                Skill("venom_bullet", "毒弾", power=20, tags=("shot",),
                      element="poison", buildup={Status.POISON: 100}, cooldown=2,
                      description="毒を付ける。炎上中なら爆発"),
            ])
    if job == "術士":
        return Combatant(
            id="hero", name="主人公（術士）", side="party", row="back",
            max_hp=105, attack=24, speed=9, kind="mage",
            element="ice", tags=(), basic_buildup={Status.FREEZE: 70},
            skills=[
                Skill("blizzard", "吹雪", power=30, element="ice",
                      buildup={Status.FREEZE: 100}, cooldown=3,
                      description="凍結を確定で付ける大魔法"),
                Skill("thunder", "落雷", power=30, element="lightning",
                      cooldown=2, description="雷。出血中の敵に連鎖"),
            ])
    if job == "武人":
        return Combatant(
            id="hero", name="主人公（武人）", side="party", row="front",
            max_hp=160, attack=30, speed=10, kind="hammer",
            tags=("blunt",), basic_buildup={Status.BLEED: 40},
            skills=[
                Skill("crush", "粉砕打", power=36, tags=("blunt",), cooldown=1,
                      description="打撃。凍結中の敵に粉砕"),
                Skill("rend_slash", "裂傷斬", power=28, tags=("slash",),
                      buildup={Status.BLEED: 100}, cooldown=2,
                      description="出血を確定で付ける"),
            ])
    if job == "錬金術師":
        return Combatant(
            id="hero", name="主人公（錬金術師）", side="party", row="back",
            max_hp=115, attack=22, speed=11, kind="priest",
            element="poison", tags=(), basic_buildup={Status.POISON: 60},
            skills=[
                Skill("transmute_flask", "転化薬", power=22, element="fire",
                      buildup={Status.BURN: 100}, cooldown=2,
                      description="炎上を付ける。凍結中なら融解"),
                Skill("elixir", "回復薬", heal=60, scope="ally", cooldown=2,
                      description="味方1人を回復"),
            ])
    raise ValueError(job)
