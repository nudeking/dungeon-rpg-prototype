"""Sample content for the prototype battle.

Names and numbers are placeholders for the feel test; the structure
(job, mercenary patterns, status build-up, reactions) follows the design.
"""
from __future__ import annotations

from .battle import Combatant, Skill, Status


def sample_party() -> list[Combatant]:
    hero = Combatant(
        id="hero", name="主人公（銃士）", side="party", row="back",
        max_hp=120, attack=26, speed=12, kind="gunner",
        element="fire", tags=("shot",),
        basic_buildup={Status.BURN: 60},
        skills=[
            Skill("frost_bullet", "凍結弾", power=20, tags=("shot",),
                  element="ice", buildup={Status.FREEZE: 100}, cooldown=2,
                  description="凍結を確定で付ける。粉砕の準備"),
            Skill("venom_bullet", "毒弾", power=20, tags=("shot",),
                  element="poison", buildup={Status.POISON: 100}, cooldown=2,
                  description="毒を付ける。炎上中なら爆発"),
        ],
    )
    crusher = Combatant(
        id="crusher", name="傭兵・粉砕役", pattern_id="粉砕役", side="party", row="front",
        max_hp=170, attack=30, speed=9, kind="hammer",
        tags=("blunt",),
        skills=[
            Skill("smash", "粉砕撃", power=34, tags=("blunt",), cooldown=1,
                  description="打撃。凍結中の敵に粉砕"),
            Skill("sweep", "薙ぎ払い", power=22, tags=("blunt",), cooldown=2,
                  description="打撃（試作では単体）"),
        ],
    )
    applier = Combatant(
        id="applier", name="傭兵・付与役", pattern_id="付与役", side="party", row="back",
        max_hp=110, attack=22, speed=11, kind="mage",
        element="ice", tags=(),
        basic_buildup={Status.FREEZE: 70},
        skills=[
            Skill("frost", "氷結の術", power=24, element="ice",
                  buildup={Status.FREEZE: 100}, cooldown=2,
                  description="凍結を確定で付ける。詠唱は試作では省略"),
            Skill("spark", "雷撃", power=24, element="lightning", cooldown=1,
                  description="雷。出血中の敵に連鎖"),
        ],
    )
    healer = Combatant(
        id="healer", name="傭兵・回復役", pattern_id="回復役", side="party", row="back",
        max_hp=115, attack=18, speed=12, kind="priest",
        tags=("blunt",),
        skills=[
            Skill("heal", "回復", heal=55, scope="ally", cooldown=1,
                  description="味方1人を回復"),
            Skill("rend", "裂傷", power=18, tags=("slash",),
                  buildup={Status.BLEED: 100}, cooldown=2,
                  description="出血を付ける。雷で連鎖"),
        ],
    )
    return [hero, crusher, applier, healer]


def sample_enemies() -> list[Combatant]:
    skeleton = Combatant(
        id="skeleton", name="骸骨剣士", side="enemy", row="front",
        max_hp=230, attack=20, speed=8, kind="skeleton",
        tags=("slash",), basic_buildup={Status.BLEED: 40},
    )
    spider = Combatant(
        id="spider", name="毒蜘蛛", side="enemy", row="front",
        max_hp=150, attack=16, speed=13, kind="spider",
        element="poison", tags=(), basic_buildup={Status.POISON: 60},
    )
    cultist = Combatant(
        id="cultist", name="呪術師", side="enemy", row="back",
        max_hp=140, attack=24, speed=10, kind="cultist",
        element="fire", tags=(), basic_buildup={Status.BURN: 60},
        skills=[
            Skill("fireball", "火球", power=30, element="fire",
                  buildup={Status.BURN: 80}, cooldown=2),
        ],
    )
    return [skeleton, spider, cultist]


def mercenary(pattern: str) -> Combatant:
    """Mercenary patterns for sideways evaluation (same skill budget)."""
    if pattern == "爆発役":
        return Combatant(
            id="bomber", name="傭兵・爆発役", pattern_id="爆発役", side="party", row="back",
            max_hp=115, attack=24, speed=10, kind="mage",
            element="fire", tags=(), basic_buildup={Status.BURN: 70},
            skills=[
                Skill("ignite", "点火", power=22, element="fire",
                      buildup={Status.BURN: 100}, cooldown=2,
                      description="炎上を確定で付ける。毒で爆発"),
                Skill("venom_mist", "毒霧", power=18, element="poison",
                      buildup={Status.POISON: 100}, cooldown=2,
                      description="毒を付ける。炎上中なら爆発"),
            ],
        )
    if pattern == "連鎖役":
        return Combatant(
            id="chainer", name="傭兵・連鎖役", pattern_id="連鎖役", side="party", row="back",
            max_hp=110, attack=23, speed=13, kind="gunner",
            element="lightning", tags=("shot",),
            basic_buildup={Status.BLEED: 60},
            skills=[
                Skill("rend_shot", "裂傷弾", power=20, tags=("shot",),
                      buildup={Status.BLEED: 100}, cooldown=2,
                      description="出血を確定で付ける"),
                Skill("arc", "放電", power=24, element="lightning",
                      cooldown=1, description="雷。出血中の敵に連鎖"),
            ],
        )
    if pattern == "守護役":
        return Combatant(
            id="guardian", name="傭兵・守護役", pattern_id="守護役", side="party", row="front",
            max_hp=200, attack=24, speed=8, kind="hammer",
            tags=("blunt",),
            skills=[
                Skill("shield_bash", "盾撃", power=26, tags=("blunt",),
                      cooldown=1, description="打撃。凍結中の敵に粉砕"),
                Skill("mend", "応急手当", heal=40, scope="ally", cooldown=2,
                      description="味方1人を少し回復"),
            ],
        )
    if pattern == "変換役":
        return Combatant(
            id="converter", name="傭兵・変換役", pattern_id="変換役", side="party", row="back",
            max_hp=112, attack=22, speed=11, kind="mage",
            element="ice", tags=(), basic_buildup={Status.FREEZE: 60},
            skills=[
                Skill("transmute", "転化", power=20, element="fire",
                      buildup={Status.BURN: 100}, cooldown=2,
                      description="炎上を付ける。凍結中なら融解"),
                Skill("chill", "冷却", power=20, element="ice",
                      buildup={Status.FREEZE: 100}, cooldown=2,
                      description="凍結を付ける。炎上中なら蒸発"),
            ],
        )
    if pattern == "増幅役":
        return Combatant(
            id="amplifier", name="傭兵・増幅役", pattern_id="増幅役", side="party", row="back",
            max_hp=108, attack=21, speed=10, kind="gunner",
            element="lightning", tags=("shot",),
            basic_buildup={Status.BLEED: 50},
            skills=[
                Skill("overcharge", "過充電", power=34, element="lightning",
                      cooldown=3, description="高威力の雷。出血中で連鎖"),
                Skill("heavy_shot", "重撃弾", power=32, tags=("blunt",),
                      cooldown=3, description="高威力の打撃。凍結中で粉砕"),
            ],
        )
    if pattern == "鼓舞役":
        return Combatant(
            id="inspirer", name="傭兵・鼓舞役", pattern_id="鼓舞役", side="party", row="back",
            max_hp=118, attack=21, speed=12, kind="priest",
            element="fire", tags=(), basic_buildup={Status.BURN: 50},
            skills=[
                Skill("rally", "鼓舞", heal=55, scope="ally", cooldown=2,
                      description="味方1人を回復"),
                Skill("ember", "火種", power=22, element="fire",
                      buildup={Status.BURN: 80}, cooldown=1,
                      description="炎上を付ける"),
            ],
        )
    if pattern in ("粉砕役", "付与役", "回復役"):
        return {"粉砕役": sample_party()[1], "付与役": sample_party()[2],
                "回復役": sample_party()[3]}[pattern]
    if pattern == "切り札役":
        return Combatant(
            id="trump", name="傭兵・切り札役", pattern_id="切り札役", side="party", row="back",
            max_hp=100, attack=20, speed=9, kind="mage",
            element="fire", tags=(), basic_buildup={Status.BURN: 40},
            skills=[
                Skill("cataclysm", "大火砲", power=60, element="fire",
                      buildup={Status.BURN: 100}, cooldown=4,
                      description="切り札。高威力だが再使用は長い"),
                Skill("ember2", "火種", power=18, element="fire",
                      buildup={Status.BURN: 60}, cooldown=1,
                      description="炎上を付ける"),
            ],
        )
    raise ValueError(pattern)

def enemy_group(condition: str) -> list[Combatant]:
    def make(**kw) -> Combatant:
        base = dict(side="enemy", row="front", kind="skeleton")
        base.update(kw)
        # First simulation showed 2-3 turn stomps; scale enemies up so
        # build differences and return decisions have room to appear.
        base["max_hp"] = round(base["max_hp"] * 1.9)
        base["attack"] = round(base["attack"] * 1.35)
        return Combatant(**base)

    if condition == "雑魚集団":
        return [
            make(id=f"mob{i}", name=f"小鬼{i}", max_hp=90, attack=14,
                 speed=8 + i, tags=("slash",))
            for i in range(4)
        ]
    if condition == "硬い単体":
        return [make(id="brute", name="重装の巨漢", max_hp=520, attack=26,
                     speed=7, tags=("blunt",))]
    if condition == "状態耐性":
        group = [
            make(id="ward1", name="結界の騎士", max_hp=240, attack=20,
                 speed=9, tags=("slash",)),
            make(id="ward2", name="結界の術師", row="back", max_hp=170,
                 attack=24, speed=10, element="fire", tags=(),
                 basic_buildup={Status.BURN: 50}),
        ]
        for enemy in group:
            enemy.buildup_resist = 0.6
        return group
    # 状態異常を使ってくる敵
    return [
        make(id="spider", name="毒蜘蛛", max_hp=150, attack=16, speed=13,
             element="poison", tags=(), basic_buildup={Status.POISON: 60}),
        make(id="cultist", name="呪術師", row="back", max_hp=140, attack=24,
             speed=10, element="fire", tags=(),
             basic_buildup={Status.BURN: 60}),
        make(id="skeleton", name="骸骨剣士", max_hp=230, attack=20, speed=8,
             tags=("slash",), basic_buildup={Status.BLEED: 40}),
    ]

