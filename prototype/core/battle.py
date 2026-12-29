"""Battle logic for the prototype: multiplier frames, status build-up, reactions.

Rules implemented here follow DECISION_LOG.md:
- Three multiplier frames (base / element / reaction), additive inside a
  frame, multiplicative across frames, with diminishing returns per frame
  (stronger diminishing on the reaction frame).
- Attacks always hit. Criticals are probabilistic and shown in prediction.
- Status effects use build-up, not probability. Active status lasts until
  the owner's turn has come around 3 times.
- Reactions: shatter, explosion, chain, vaporize, melt. Chain depth is
  capped at 3, the same reaction hits the same enemy at most once per turn,
  and shatter/explosion/vaporize consume the status they used.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from enum import Enum


class Status(Enum):
    BURN = "炎上"
    FREEZE = "凍結"
    BLEED = "出血"
    POISON = "毒"


@dataclass
class Frames:
    """Multiplier frames as percentage bonuses, e.g. base=60 means +60%."""

    base: float = 60.0
    element: float = 50.0
    reaction: float = 50.0

    @staticmethod
    def _effective(bonus_pct: float, soft_cap: float, beyond_rate: float) -> float:
        if bonus_pct <= soft_cap:
            eff = bonus_pct
        else:
            eff = soft_cap + (bonus_pct - soft_cap) * beyond_rate
        return 1.0 + eff / 100.0

    def base_mult(self) -> float:
        return self._effective(self.base, soft_cap=100.0, beyond_rate=0.5)

    def element_mult(self) -> float:
        return self._effective(self.element, soft_cap=100.0, beyond_rate=0.5)

    def reaction_mult(self) -> float:
        # Reaction frame diminishes harder (paper-test decision).
        return self._effective(self.reaction, soft_cap=60.0, beyond_rate=0.35)


@dataclass
class Skill:
    id: str
    name: str
    power: float = 0.0  # base damage before frames; 0 for pure support
    tags: tuple[str, ...] = ()  # slash / blunt / shot
    element: str | None = None  # fire / ice / lightning / poison
    buildup: dict[Status, float] = field(default_factory=dict)
    heal: float = 0.0
    cooldown: int = 0
    scope: str = "enemy"  # enemy / enemies / ally / self
    description: str = ""


@dataclass
class Combatant:
    id: str
    name: str
    side: str  # party / enemy
    row: str  # front / back
    max_hp: int
    attack: float
    speed: int
    kind: str = "human"  # silhouette kind for the placeholder art
    element: str | None = None
    tags: tuple[str, ...] = ("slash",)
    basic_buildup: dict[Status, float] = field(default_factory=dict)
    skills: list[Skill] = field(default_factory=list)
    hp: int = field(init=False)
    buildup: dict[Status, float] = field(default_factory=dict)
    active_status: dict[Status, int] = field(default_factory=dict)  # turns left
    cooldowns: dict[str, int] = field(default_factory=dict)
    defending: bool = False
    buildup_resist: float = 1.0  # <1.0 means status build-up lands slower
    suffixes: list[str] = field(default_factory=list)  # equipped suffix ids
    pattern_id: str = ""  # mercenary pattern, independent of display name
    equipped: dict = field(default_factory=dict)  # slot -> Equipment

    def __post_init__(self) -> None:
        self.hp = self.max_hp

    @property
    def alive(self) -> bool:
        return self.hp > 0

    def basic_skill(self) -> Skill:
        return Skill(
            id="basic",
            name="攻撃",
            power=self.attack,
            tags=self.tags,
            element=self.element,
            buildup=dict(self.basic_buildup),
        )


@dataclass
class Event:
    text: str
    kind: str = "info"  # info / damage / reaction / status / heal / system


# Reaction damage (adopted 2026-12-28 after ChatGPT cross-review):
#   P_reaction x base frame x element frame x reaction frame x consumption
# P_reaction is intrinsic to the reaction, independent of the triggering
# skill's power, so the three frames keep their paper-test relationship.
REACTION_POWER = {
    "shatter": 22.0,
    "vaporize": 20.0,
    "explosion": 16.0,
    "chain": 12.0,
    "melt": 10.0,
}
CONSUMPTION_FACTOR = {
    "shatter": 1.0,    # consumes freeze
    "vaporize": 1.0,   # consumes burn
    "explosion": 1.0,  # consumes burn + poison
    "chain": 0.8,      # consumes nothing
    "melt": 0.8,       # consumes nothing
}

REACTION_NAMES = {
    "shatter": "粉砕",
    "explosion": "爆発",
    "chain": "連鎖",
    "vaporize": "蒸発",
    "melt": "融解",
}


class Battle:
    def __init__(
        self,
        party: list[Combatant],
        enemies: list[Combatant],
        frames: Frames | None = None,
        seed: int = 20261228,
        disable_reactions: bool = False,
    ) -> None:
        self.party = party
        self.enemies = enemies
        self.frames = frames or Frames()
        self.disable_reactions = disable_reactions
        self.rng = random.Random(seed)
        self.log: list[Event] = []
        self.turn = 1
        self.finished: str | None = None  # victory / defeat / fled
        self._reactions_this_turn: set[tuple[str, str]] = set()
        self.stats = {"damage_to_enemies": 0, "reaction_damage": 0, "suffix_triggers": {},
                      "reactions": 0}
        self.guardian_id = ""
        self.guardian_uses = 0
        self.next_reaction_mult = 1.0  # 届いてほしい願い
        self.enemy_delay = False  # 支配したい願い
        self.order: list[Combatant] = []
        self._order_index = 0
        self._start_round()

    # ---------- turn order ----------
    def _start_round(self) -> None:
        everyone = [c for c in self.party + self.enemies if c.alive]
        if self.enemy_delay:
            self.order = sorted(everyone,
                                key=lambda c: (c.side != "party", -c.speed))
        else:
            self.order = sorted(everyone, key=lambda c: -c.speed)
        self._order_index = 0
        self._reactions_this_turn.clear()
        self.stats["covers"] = 0

    @property
    def current(self) -> Combatant | None:
        while self._order_index < len(self.order):
            actor = self.order[self._order_index]
            if actor.alive:
                return actor
            self._order_index += 1
        return None

    def _advance(self, actor: Combatant | None = None) -> None:
        """End-of-turn bookkeeping for the actor who just acted."""
        actor = actor or self.current
        if actor is not None:
            # Status duration counts the owner's own turns.
            for status in list(actor.active_status):
                actor.active_status[status] -= 1
                if actor.active_status[status] <= 0:
                    del actor.active_status[status]
                    self._say(f"{actor.name}の{status.value}が解けた", "status")
            for status in list(actor.buildup):
                actor.buildup[status] = max(0.0, actor.buildup[status] - 20.0)
            for skill_id in list(actor.cooldowns):
                actor.cooldowns[skill_id] -= 1
                if actor.cooldowns[skill_id] <= 0:
                    del actor.cooldowns[skill_id]
        if self.current is actor:
            self._order_index += 1
        if self.current is None and not self.finished:
            self.turn += 1
            self._start_round()

    def _suffix_trigger(self, suffix_id: str) -> None:
        triggers = self.stats["suffix_triggers"]
        triggers[suffix_id] = triggers.get(suffix_id, 0) + 1

    def _say(self, text: str, kind: str = "info") -> None:
        self.log.append(Event(text, kind))

    # ---------- damage ----------
    def predict(self, actor: Combatant, skill: Skill) -> tuple[int, int]:
        """(normal, critical) predicted damage before enemy defence."""
        dmg = skill.power * self.frames.base_mult()
        if "low_hp_power" in actor.suffixes and actor.hp <= actor.max_hp * 0.5:
            dmg *= 1.3
        if skill.element:
            dmg *= self.frames.element_mult()
        return round(dmg), round(dmg * 1.5)

    def predict_reaction(
        self, actor: Combatant, skill: Skill, target: Combatant
    ) -> tuple[str, int] | None:
        """Reaction that would trigger on this target, with predicted damage."""
        active = set(target.active_status)
        incoming = set(skill.buildup)
        reaction = None
        if Status.FREEZE in active and "blunt" in skill.tags:
            reaction = "shatter"
        elif (Status.BURN in active and Status.POISON in incoming) or (
            Status.POISON in active and Status.BURN in incoming
        ):
            reaction = "explosion"
        elif Status.BURN in active and skill.element == "ice":
            reaction = "vaporize"
        elif Status.BLEED in active and skill.element == "lightning":
            reaction = "chain"
        elif Status.FREEZE in active and skill.element == "fire":
            reaction = "melt"
        if reaction is None:
            return None
        return REACTION_NAMES[reaction], round(self._reaction_damage(reaction))

    def _reaction_damage(self, reaction: str) -> float:
        return (
            REACTION_POWER[reaction]
            * self.frames.base_mult()
            * self.frames.element_mult()
            * self.frames.reaction_mult()
            * CONSUMPTION_FACTOR[reaction]
        )

    def _deal_damage(self, target: Combatant, amount: float, label: str) -> int:
        if target.defending:
            amount *= 0.5
        dealt = max(1, round(amount)) if amount > 0 else 0
        target.hp = max(0, target.hp - dealt)
        if target.side == "enemy":
            self.stats["damage_to_enemies"] += dealt
            if label in REACTION_NAMES.values():
                self.stats["reaction_damage"] += dealt
        if dealt:
            self._say(f"{target.name}に{dealt}ダメージ（{label}）", "damage")
        if not target.alive:
            self._say(f"{target.name}は倒れた", "system")
        return dealt

    def _apply_buildup(self, target: Combatant, buildup: dict[Status, float]) -> None:
        for status, amount in buildup.items():
            if status in target.active_status:
                continue
            target.buildup[status] = target.buildup.get(status, 0.0) + amount * target.buildup_resist
            if target.buildup[status] >= 100.0:
                target.buildup[status] = 0.0
                target.active_status[status] = 3
                self._say(f"{target.name}は{status.value}状態になった", "status")

    # ---------- reactions ----------
    def _check_reactions(
        self,
        actor: Combatant,
        skill: Skill,
        target: Combatant,
        depth: int = 0,
    ) -> None:
        if depth >= 3 or not target.alive:
            return
        active = set(target.active_status)
        incoming_status = set(skill.buildup)
        reaction: str | None = None
        consume: list[Status] = []

        if Status.FREEZE in active and "blunt" in skill.tags:
            reaction, consume = "shatter", [Status.FREEZE]
        elif (Status.BURN in active and Status.POISON in incoming_status) or (
            Status.POISON in active and Status.BURN in incoming_status
        ):
            reaction, consume = "explosion", [Status.BURN, Status.POISON]
        elif Status.BURN in active and skill.element == "ice":
            reaction, consume = "vaporize", [Status.BURN]
        elif Status.BLEED in active and skill.element == "lightning":
            reaction, consume = "chain", []
        elif Status.FREEZE in active and skill.element == "fire":
            reaction, consume = "melt", []

        if reaction is None:
            return
        key = (target.id, reaction)
        if key in self._reactions_this_turn:
            return
        self._reactions_this_turn.add(key)
        for status in consume:
            target.active_status.pop(status, None)

        name = REACTION_NAMES[reaction]
        base = self._reaction_damage(reaction) * self.next_reaction_mult
        self.next_reaction_mult = 1.0
        if reaction == "chain" and "bleed_lightning_chain" in actor.suffixes:
            base *= 1.5
        if "reaction_cd" in actor.suffixes:
            # Cap: at most one cooldown reduction per actor per turn.
            key = ("cd", actor.id)
            if key not in self._reactions_this_turn:
                self._reactions_this_turn.add(key)
                self._suffix_trigger("reaction_cd")
                for skill_id in list(actor.cooldowns):
                    actor.cooldowns[skill_id] = max(0, actor.cooldowns[skill_id] - 1)
        self.stats["reactions"] += 1
        self._say(f"反応「{name}」！", "reaction")
        if reaction == "explosion":
            group = self.enemies if target.side == "enemy" else self.party
            for enemy in group:
                if enemy.alive:
                    self._deal_damage(enemy, base, name)
            # Explosion never triggers another explosion; targets are
            # fixed at the moment it occurs (cross-review 2026-12-29).
        elif reaction == "chain":
            others = [
                c
                for c in (self.enemies if target.side == "enemy" else self.party)
                if c.alive and c is not target
            ]
            self._deal_damage(target, base, name)
            for other in others[:2]:
                self._deal_damage(other, base * 0.6, name)
            # Cascade: bleeding neighbours struck by chain arc again,
            # capped by depth (3) and once-per-enemy-per-turn.
            for other in others[:2]:
                if other.alive and Status.BLEED in other.active_status:
                    self._check_reactions(
                        actor,
                        Skill("cascade", "連鎖の連鎖", element="lightning"),
                        other, depth + 1)
        elif reaction == "melt":
            # Melt does not consume freeze; it extends it and hits moderately.
            target.active_status[Status.FREEZE] = max(
                target.active_status.get(Status.FREEZE, 0), 3
            )
            self._deal_damage(target, base, name)
        else:  # shatter / vaporize: single target, high damage
            self._deal_damage(target, base, name)

    # ---------- actions ----------
    def act(self, actor: Combatant, skill: Skill, target: Combatant) -> None:
        if self.finished:
            return
        actor.defending = False  # defence lasts until the actor's next action
        if skill.id != "basic" and actor.cooldowns.get(skill.id, 0) > 0:
            self._say(f"{skill.name}はまだ使えない", "system")
            return
        pending_cooldown = (skill.id, skill.cooldown) if skill.cooldown else None

        if skill.heal:
            healed = min(target.max_hp - target.hp, round(skill.heal))
            target.hp += healed
            self._say(f"{actor.name}の{skill.name}：{target.name}が{healed}回復", "heal")
        elif skill.power > 0:
            # Guardian cover: single-target attacks on allies are taken by
            # a front-row guardian (max 1 per turn, damage reduced 15%).
            cover_factor = 1.0
            if actor.side == "enemy" and target.side == "party":
                guardian = next(
                    (c for c in self.party
                     if c.alive and c is not target
                     and c.pattern_id == "守護役" and c.row == "front"),
                    None)
                if guardian is not None and self.stats.get("covers", 0) < 1:
                    self.stats["covers"] = self.stats.get("covers", 0) + 1
                    self._say(f"{guardian.name}が{target.name}を庇った", "system")
                    target = guardian
                    cover_factor = 0.85
            crit = self.rng.random() < 0.10
            normal, critical = self.predict(actor, skill)
            self._say(
                f"{actor.name}の{skill.name}！" + (" クリティカル！" if crit else ""),
                "info",
            )
            # Reaction checks the state before this hit's build-up lands,
            # except explosion which keys off the incoming status.
            if not self.disable_reactions:
                self._check_reactions(actor, skill, target)
            if target.alive:
                self._deal_damage(target, (critical if crit else normal) * cover_factor, skill.name)
                buildup = dict(skill.buildup)
                # Suffix effects that connect statuses (direction changers).
                if ("freeze_shot_bleed" in actor.suffixes
                        and Status.FREEZE in target.active_status
                        and "shot" in skill.tags):
                    buildup[Status.BLEED] = buildup.get(Status.BLEED, 0) + 60
                    self._suffix_trigger("freeze_shot_bleed")
                if ("burn_blunt_poison" in actor.suffixes
                        and Status.BURN in target.active_status
                        and "blunt" in skill.tags):
                    buildup[Status.POISON] = buildup.get(Status.POISON, 0) + 60
                    self._suffix_trigger("burn_blunt_poison")
                if "status_buildup_bonus" in actor.suffixes and target.active_status:
                    self._suffix_trigger("status_buildup_bonus")
                    for status in list(buildup):
                        buildup[status] += 30
                self._apply_buildup(target, buildup)
        else:
            self._say(f"{actor.name}の{skill.name}", "info")
            self._apply_buildup(target, skill.buildup)

        self._check_end()
        if not self.finished:
            self._advance(actor)
            if pending_cooldown:
                actor.cooldowns[pending_cooldown[0]] = pending_cooldown[1]

    def defend(self, actor: Combatant) -> None:
        actor.defending = True
        # Defending also sheds status build-up.
        for status in list(actor.buildup):
            actor.buildup[status] = max(0.0, actor.buildup[status] - 50.0)
        self._say(f"{actor.name}は防御している", "info")
        self._advance(actor)

    def swap_row(self, actor: Combatant) -> None:
        actor.defending = False
        if actor.row == "front":
            front = [c for c in self.party if c.alive and c.row == "front"]
            if actor.side == "party" and len(front) <= 1:
                self._say("前衛は最低1人必要", "system")
                return
        actor.row = "back" if actor.row == "front" else "front"
        self._say(
            f"{actor.name}は{'前衛' if actor.row == 'front' else '後衛'}へ移動した",
            "info",
        )
        self._advance(actor)

    def use_guardian(self, actor: Combatant) -> bool:
        """Guardian intervention: twice per expedition, no extra cost.

        Effects are battlefield interventions only; rule-changing is
        the relics' job (decision ch.34).
        """
        if not self.guardian_id or self.guardian_uses <= 0 or self.finished:
            return False
        self.guardian_uses -= 1
        gid = self.guardian_id
        if gid == "wish_protect":
            self._say("守護「守りたい願い」！", "system")
            for member in self.party:
                if member.alive:
                    member.defending = True
        elif gid == "wish_revenge":
            self._say("守護「許せない願い」！", "reaction")
            missing = sum(m.max_hp - m.hp for m in self.party)
            damage = (20 + missing * 0.25) * self.frames.base_mult()
            for enemy in self.enemies:
                if enemy.alive:
                    self._deal_damage(enemy, damage, "報復")
        elif gid == "wish_reach":
            self._say("守護「届いてほしい願い」！次の反応が強くなる", "reaction")
            self.next_reaction_mult = 2.0
        elif gid == "wish_dominate":
            self._say("守護「支配したい願い」！敵の動きが鈍る", "system")
            self.enemy_delay = True
            remaining = self.order[self._order_index + 1:]
            self.order = (self.order[:self._order_index + 1]
                          + sorted(remaining,
                                   key=lambda c: (c.side != "party", -c.speed)))
        elif gid == "wish_freedom":
            self._say("守護「自由になりたい願い」！", "heal")
            for member in self.party:
                member.active_status.clear()
                member.buildup.clear()
        elif gid == "wish_connect":
            self._say("守護「つながりたい願い」！", "heal")
            for member in self.party:
                if member.alive:
                    member.hp = min(member.max_hp, member.hp + 35)
                    for skill_id in list(member.cooldowns):
                        member.cooldowns[skill_id] = max(
                            0, member.cooldowns[skill_id] - 1)
        elif gid == "wish_know":
            self._say("守護「知りたい願い」！敵の弱点が見えた", "system")
            for enemy in self.enemies:
                if enemy.alive:
                    enemy.buildup_resist = max(enemy.buildup_resist, 1.3)
        elif gid == "wish_reclaim":
            self._say("守護「取り戻したい願い」！", "heal")
            fallen = [m for m in self.party if not m.alive]
            if fallen:
                fallen[0].hp = round(fallen[0].max_hp * 0.5)
                self._say(f"{fallen[0].name}が復帰した", "heal")
            else:
                for member in self.party:
                    member.hp = min(member.max_hp, member.hp + 40)
        self._check_end()
        if not self.finished:
            self._advance(actor)
        return True

    def flee(self) -> None:
        self.finished = "fled"
        self._say("戦闘から離脱した", "system")

    def _check_end(self) -> None:
        if all(not e.alive for e in self.enemies):
            self.finished = "victory"
            self._say("敵を全て倒した！", "system")
        elif all(not p.alive for p in self.party):
            self.finished = "defeat"
            self._say("パーティは全滅した…", "system")

    # ---------- enemy AI ----------
    def enemy_act(self, actor: Combatant) -> None:
        targets = [p for p in self.party if p.alive]
        if not targets:
            return
        front = [p for p in targets if p.row == "front"]
        # Melee enemies hit the front row; ranged/caster enemies can snipe.
        pool = targets if actor.element or "shot" in actor.tags else (front or targets)
        target = self.rng.choice(pool)
        usable = [
            s for s in actor.skills if actor.cooldowns.get(s.id, 0) == 0
        ]
        skill = usable[0] if usable and self.rng.random() < 0.5 else actor.basic_skill()
        self.act(actor, skill, target)
