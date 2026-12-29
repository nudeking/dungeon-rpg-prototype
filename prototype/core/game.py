"""Full loop: route -> battle/event -> loot -> return decision -> town.

Connects expedition, battle, board and equipment into one playable
vertical slice (level 1 priority from the 3rd ChatGPT review round).
Party HP carries between battles; loot is unconfirmed until return.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

from .battle import Battle
from .board import Board, generate_board_item
from .content import sample_party
from .enemies import make_boss, make_enemy_group
from .equipment import generate_equipment
from .expedition import Expedition, Loot
from .guardians import (GUARDIANS, GUARDIAN_USES_PER_EXPEDITION,
                        migrate_guardian_id)
from .jobs import make_hero
from .omen import omen_for_seed
from .progression import gain_experience
from .records import Records
from .simulate import choose_action, enemy_group
from .tavern import epithet_for, tavern_candidates

CONDITIONS = ["雑魚集団", "状態異常敵", "硬い単体", "状態耐性"]


@dataclass
class Game:
    seed: int = 20261228
    town: Loot = field(default_factory=Loot)
    inventory: list = field(default_factory=list)

    def __post_init__(self) -> None:
        self.party = sample_party()
        # Board: six filled slots from the start (no empty slots),
        # changed only in town; spares live in board_inventory.
        self.board = Board(
            slots=[generate_board_item(self.seed + i) for i in range(6)]
        )
        self.board_inventory = [generate_board_item(self.seed + 100 + i)
                                for i in range(4)]
        self.pending_board_items: list = []
        self.rng = random.Random(self.seed)
        self.pending_items: list = []  # unconfirmed until return
        self.last_battle_result = None
        # Systems added 2026-12-29 (previously unimplemented list).
        self.job = "銃士"
        self.guardian_id = GUARDIANS[0]["id"]
        self.unlocked_guardians = [GUARDIANS[0]["id"]]
        self.guardian_uses_left = GUARDIAN_USES_PER_EXPEDITION
        self.relic_ids: list = []
        self.omen = omen_for_seed(self.seed)
        self.depth_band = 1
        self.danger_rank = 0
        self.level = 1
        self.experience = 0
        self.traits: list = []
        self.pending_traits = 0
        self.formations: list = []
        self.exchange_candidates: list = []
        self.records = Records()
        self.merc_records: dict = {}
        self.tavern = tavern_candidates(self.seed)
        self.total_reactions = 0
        self.held_mercenaries = [p.pattern_id for p in self.party[1:]
                                 if p.pattern_id]
        self.records.see_omen(self.omen["name"])

    def change_job(self, job: str) -> None:
        """Free job change in town; level is shared (decision)."""
        old = self.party[0]
        hero = make_hero(job)
        hero.equipped = old.equipped
        hero.suffixes = old.suffixes
        if "trait_hp" in self.traits:
            hero.max_hp += 20 * self.traits.count("trait_hp")
        if "trait_speed" in self.traits:
            hero.speed += self.traits.count("trait_speed")
        hero.hp = hero.max_hp
        self.party[0] = hero
        self.job = job

    def record_mercenary(self, pattern: str, **delta) -> dict:
        record = self.merc_records.setdefault(
            pattern, {"expeditions": 0, "reactions": 0, "covers": 0,
                      "boss_kills": 0})
        for key, value in delta.items():
            record[key] = record.get(key, 0) + value
        record["epithet"] = epithet_for(record)
        return record

    def confirm_experience(self, amount: int) -> int:
        return gain_experience(self, amount)

    def swap_board_item(self, slot: int, inventory_index: int) -> None:
        """Swap a board slot with a spare (town only by UI flow)."""
        incoming = self.board_inventory.pop(inventory_index)
        outgoing = self.board.slots[slot]
        self.board.slots[slot] = incoming
        if outgoing is not None:
            self.board_inventory.append(outgoing)

    def unlock_next_guardian(self) -> str | None:
        for guardian in GUARDIANS:
            if guardian["id"] not in self.unlocked_guardians:
                self.unlocked_guardians.append(guardian["id"])
                return guardian["id"]
        return None

    def return_to_town(self) -> None:
        """Free full recovery on return; guardian uses also restore."""
        self.guardian_uses_left = GUARDIAN_USES_PER_EXPEDITION
        for member in self.party:
            member.hp = member.max_hp
            member.active_status.clear()
            member.buildup.clear()

    @property
    def party_hp_ratio(self) -> float:
        return sum(p.hp for p in self.party) / sum(p.max_hp for p in self.party)

    def _reset_for_battle(self) -> None:
        for member in self.party:
            member.cooldowns.clear()
            member.active_status.clear()
            member.buildup.clear()
            member.defending = False

    def _fight(self, floor: int, enemy_scale: float) -> bool:
        self._reset_for_battle()
        condition = CONDITIONS[self.rng.randrange(len(CONDITIONS))]
        enemies = enemy_group(condition)
        # Simulation enemies are tuned for a single battle; an expedition
        # is attrition across up to 18 places, so scale them down here.
        # Auto-play check: scale 1.0 wiped 80%, 0.45 is the working point.
        scale = enemy_scale * 0.45
        for enemy in enemies:
            enemy.max_hp = round(enemy.max_hp * (1 + floor * 0.35) * scale)
            enemy.hp = enemy.max_hp
            enemy.attack = round(enemy.attack * (1 + floor * 0.2) * scale)
        battle = Battle(self.party, enemies, frames=self.board.frames(),
                        seed=self.rng.randrange(10**6))
        from .guardians import apply_guardian, apply_relics
        apply_guardian(battle, self.guardian_id, uses=self.guardian_uses_left)
        apply_relics(battle, self.relic_ids)
        for enemy in enemies:
            self.records.see_enemy(enemy.name)
        guard = 0
        while not battle.finished and battle.turn <= 30 and guard < 500:
            actor = battle.current
            if actor is None:
                break
            if actor.side == "enemy":
                battle.enemy_act(actor)
            else:
                skill, target = choose_action(battle, actor, "reaction", "A_粉砕")
                battle.act(actor, skill, target)
            guard += 1
        self.guardian_uses_left = battle.guardian_uses
        self.total_reactions += battle.stats.get("reactions", 0)
        if battle.finished == "victory":
            self.last_battle_result = "victory"
            for member in self.party:
                if not member.alive:
                    member.hp = round(member.max_hp * 0.25)  # revive after victory
            return True
        self.last_battle_result = "wipe" if all(
            not p.alive for p in self.party) else "timeout"
        return False

    def _loot_for(self, kind: str, floor: int) -> Loot:
        base = 1 + floor * 2  # deeper floors must pay for the risk
        if kind == "elite":
            return Loot(currency=40 * base, materials=3 * base,
                        experience=60 * base, items=1)
        if kind == "treasure":
            return Loot(currency=50 * base, materials=2 * base, items=1)
        if kind == "event":
            return Loot(currency=15 * base, experience=20 * base)
        return Loot(currency=20 * base, materials=1 * base,
                    experience=40 * base, items=1 if self.rng.random() < 0.4 else 0)

    def run_auto_expedition(
        self, return_hp_threshold: float = 0.35, enemy_scale: float = 1.0
    ) -> dict:
        expedition = Expedition(seed=self.rng.randrange(10**6))
        places_visited = 0
        outcome = None
        while outcome is None:
            if expedition.floor_index >= 3:
                expedition.return_home()
                outcome = "returned"
                break
            if expedition.step_index == 0 and expedition.floor_index > 0:
                if self.party_hp_ratio < return_hp_threshold:
                    expedition.return_home()
                    outcome = "returned"
                    break
            choices = expedition.current_choices
            # Prefer reward when healthy, safety when hurt.
            if self.party_hp_ratio < 0.45:
                order = ["rest", "event", "treasure", "battle", "unknown", "elite"]
            else:
                order = ["elite", "treasure", "battle", "unknown", "event", "rest"]
            index = min(range(len(choices)),
                        key=lambda i: order.index(choices[i].kind))
            place = choices[index]
            floor = expedition.floor_index
            places_visited += 1
            if place.kind in {"battle", "elite", "unknown"}:
                if not self._fight(floor, enemy_scale):
                    if all(not p.alive for p in self.party):
                        expedition.wipe()
                        outcome = "wiped"
                        break
                    expedition.choose(index, Loot())
                    continue
                loot = self._loot_for(place.kind, floor)
            elif place.kind == "rest":
                for member in self.party:
                    if member.alive:
                        member.hp = min(member.max_hp,
                                        member.hp + round(member.max_hp * 0.3))
                loot = Loot()
            else:
                loot = self._loot_for(place.kind, floor)
            if place.kind in {"elite", "treasure"}:
                self.pending_board_items.append(
                    generate_board_item(self.rng.randrange(10**6)))
            if loot.items:
                self.pending_items.append(
                    generate_equipment(self.rng.randrange(10**6),
                                       "weapon", floor + 1)
                )
            expedition.choose(index, loot)
            if (expedition.step_index != 0
                    and self.party_hp_ratio < 0.15
                    and return_hp_threshold > 0):
                expedition.emergency_return()
                outcome = "emergency"
        # Items confirm only on return; emergency keeps ceil(half).
        if outcome == "returned":
            self.inventory.extend(self.pending_items)
            self.board_inventory.extend(self.pending_board_items)
            self.unlock_next_guardian()
        elif outcome == "emergency":
            keep = -(-len(self.pending_items) // 2)
            self.inventory.extend(self.pending_items[:keep])
        self.pending_items = []
        self.pending_board_items = []
        self.town.add(expedition.confirmed)
        return {
            "outcome": outcome,
            "places_visited": places_visited,
            "party_hp_ratio": self.party_hp_ratio,
            "confirmed": expedition.confirmed,
        }
