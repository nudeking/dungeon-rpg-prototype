"""Automatic battle simulation for balance screening (level 3 design).

Compares 4 builds x 4 enemy conditions x 3 action policies x N seeds.
The point is not to prove fun; it is to detect a build that dominates
every condition, and reaction damage share that is extreme.

Run: python -m core.simulate [seeds]
"""
from __future__ import annotations

try:
    import statistics
except ModuleNotFoundError:  # pygbag runtime lacks statistics
    class statistics:  # noqa: N801 - drop-in for mean only
        @staticmethod
        def mean(values):
            values = list(values)
            return sum(values) / len(values) if values else 0.0
import sys
from collections import defaultdict

from .battle import Battle, Combatant, Frames, Skill, Status
from .content import sample_party

BUILDS = {
    "A_粉砕": Frames(base=40, element=40, reaction=80),
    "B_爆発": Frames(base=40, element=80, reaction=60),
    "C_連鎖": Frames(base=60, element=60, reaction=60),
    "D_基礎威力": Frames(base=150, element=0, reaction=0),
}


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


def choose_action(
    battle: Battle, actor: Combatant, policy: str, build: str
) -> tuple[Skill, Combatant]:
    enemies = [e for e in battle.enemies if e.alive]
    allies = [p for p in battle.party if p.alive]
    skills = [actor.basic_skill()] + [
        s for s in actor.skills if actor.cooldowns.get(s.id, 0) == 0
    ]

    # Heal when someone is in danger (survival policy heals earlier).
    threshold = 0.55 if policy == "survival" else 0.35
    heal_skills = [s for s in skills if s.heal]
    hurt = [a for a in allies if a.hp / a.max_hp < threshold]
    if heal_skills and hurt:
        return heal_skills[0], min(hurt, key=lambda a: a.hp / a.max_hp)

    best: tuple[float, Skill, Combatant] | None = None
    for skill in skills:
        if skill.heal:
            continue
        for target in enemies:
            normal, _ = battle.predict(actor, skill)
            score = float(normal)
            reaction = battle.predict_reaction(actor, skill, target)
            if reaction:
                score += reaction[1] * (2.0 if policy == "reaction" else 1.0)
            buildup_value = sum(skill.buildup.values())
            if policy == "reaction":
                score += buildup_value * 0.5
            elif policy == "damage":
                score += buildup_value * 0.1
            # Prefer finishing wounded enemies under damage policy.
            if policy == "damage" and target.hp <= normal:
                score += 30
            if best is None or score > best[0]:
                best = (score, skill, target)
    assert best is not None
    return best[1], best[2]


def run_battle(build: str, condition: str, policy: str, seed: int,
               disable_reactions: bool = False,
               party_suffixes: list[str] | None = None) -> dict:
    party = sample_party()
    for member, suffix_id in zip(party, party_suffixes or []):
        if suffix_id:
            member.suffixes.append(suffix_id)
    battle = Battle(
        party, enemy_group(condition),
        frames=BUILDS[build], seed=seed, disable_reactions=disable_reactions,
    )
    guard = 0
    while not battle.finished and battle.turn <= 30 and guard < 500:
        actor = battle.current
        if actor is None:
            break
        if actor.side == "enemy":
            battle.enemy_act(actor)
        else:
            skill, target = choose_action(battle, actor, policy, build)
            battle.act(actor, skill, target)
        guard += 1
    total = battle.stats["damage_to_enemies"]
    return {
        "win": battle.finished == "victory",
        "turns": battle.turn,
        "hp_ratio": sum(p.hp for p in battle.party)
        / sum(p.max_hp for p in battle.party),
        "reaction_share": battle.stats["reaction_damage"] / total if total else 0.0,
    }


def main(seeds: int = 30) -> None:
    results: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for build in BUILDS:
        for condition in ["雑魚集団", "硬い単体", "状態耐性", "状態異常敵"]:
            for policy in ["reaction", "damage", "survival"]:
                for seed in range(seeds):
                    results[(build, condition)].append(
                        run_battle(build, condition, policy, seed)
                    )
    print(f"# シミュレーション結果（各条件 {seeds * 3}戦、行動方針3種込み）")
    print()
    print("## 反応あり／なし対照実験（A_粉砕、反応方針）")
    print()
    print("| 敵条件 | 反応あり勝率 | 反応なし勝率 | 反応ありターン | 反応なしターン |")
    print("|---|---|---|---|---|")
    for condition in ["雑魚集団", "硬い単体", "状態耐性", "状態異常敵"]:
        on = [run_battle("A_粉砕", condition, "reaction", seed) for seed in range(seeds)]
        off = [run_battle("A_粉砕", condition, "reaction", seed, disable_reactions=True) for seed in range(seeds)]
        print(f"| {condition} | {statistics.mean(r['win'] for r in on):.0%} | "
              f"{statistics.mean(r['win'] for r in off):.0%} | "
              f"{statistics.mean(r['turns'] for r in on):.1f} | "
              f"{statistics.mean(r['turns'] for r in off):.1f} |")
    print()
    print("| 編成 | 敵条件 | 勝率 | 平均ターン | 残HP率 | 反応ダメージ比率 |")
    print("|---|---|---|---|---|---|")
    for (build, condition), rows in results.items():
        print(
            f"| {build} | {condition} | "
            f"{statistics.mean(r['win'] for r in rows):.0%} | "
            f"{statistics.mean(r['turns'] for r in rows):.1f} | "
            f"{statistics.mean(r['hp_ratio'] for r in rows):.0%} | "
            f"{statistics.mean(r['reaction_share'] for r in rows):.0%} |"
        )


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 30)
