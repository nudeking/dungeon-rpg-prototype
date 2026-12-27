"""Suffix effect and equipment swap tests, written before implementation."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.battle import Battle, Status
from core.content import sample_enemies, sample_party
from core.equipment import Equipment, equip, generate_equipment


class TestSuffixEffects(unittest.TestCase):
    def test_freeze_shot_adds_bleed_buildup(self):
        party, enemies = sample_party(), sample_enemies()
        gunner = party[0]
        gunner.suffixes = ["freeze_shot_bleed"]
        enemies[0].active_status[Status.FREEZE] = 3
        battle = Battle(party, enemies)
        battle.act(gunner, gunner.skills[0], enemies[0])  # freeze bullet (shot)
        self.assertGreater(enemies[0].buildup.get(Status.BLEED, 0), 0)

    def test_no_suffix_no_extra_buildup(self):
        party, enemies = sample_party(), sample_enemies()
        gunner = party[0]
        enemies[0].active_status[Status.FREEZE] = 3
        battle = Battle(party, enemies)
        battle.act(gunner, gunner.skills[0], enemies[0])
        self.assertEqual(enemies[0].buildup.get(Status.BLEED, 0), 0)

    def test_reaction_reduces_cooldowns(self):
        party, enemies = sample_party(), sample_enemies()
        crusher = party[1]
        crusher.suffixes = ["reaction_cd"]
        crusher.cooldowns = {"some_skill": 3}
        enemies[0].active_status[Status.FREEZE] = 3
        battle = Battle(party, enemies)
        battle.act(crusher, crusher.skills[0], enemies[0])  # shatter
        self.assertLessEqual(crusher.cooldowns.get("some_skill", 0), 1)

    def test_low_hp_power_raises_damage(self):
        party, enemies = sample_party(), sample_enemies()
        gunner = party[0]
        gunner.suffixes = ["low_hp_power"]
        gunner.hp = round(gunner.max_hp * 0.4)
        battle = Battle(party, enemies)
        normal, _ = battle.predict(gunner, gunner.basic_skill())
        plain_party, plain_enemies = sample_party(), sample_enemies()
        plain = Battle(plain_party, plain_enemies)
        plain_normal, _ = plain.predict(plain_party[0], plain_party[0].basic_skill())
        self.assertGreater(normal, plain_normal)


class TestEquip(unittest.TestCase):
    def test_equip_moves_suffix_to_combatant(self):
        party = sample_party()
        item = Equipment(slot="accessory", base_name="指輪", prefix="反応+20",
                         suffix="反応を起こすとクールダウンが1減る",
                         rarity="上質", base_power=10, suffix_id="reaction_cd")
        inventory = [item]
        equip(party[0], item, inventory)
        self.assertIn("reaction_cd", party[0].suffixes)
        self.assertEqual(inventory, [])

    def test_swap_returns_old_item_to_inventory(self):
        party = sample_party()
        first = generate_equipment(seed=1, slot="weapon", depth=1)
        second = generate_equipment(seed=2, slot="weapon", depth=1)
        inventory = [first, second]
        equip(party[0], first, inventory)
        equip(party[0], second, inventory)
        self.assertIn(first, inventory)
        self.assertNotIn(second, inventory)

    def test_generated_suffix_has_id(self):
        for seed in range(30):
            item = generate_equipment(seed=seed, slot="weapon", depth=3)
            if item.suffix:
                self.assertTrue(item.suffix_id)


if __name__ == "__main__":
    unittest.main()
