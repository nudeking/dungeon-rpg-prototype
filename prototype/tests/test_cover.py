"""Guardian cover tests, written before implementation (TDD)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.battle import Battle
from core.content import mercenary, sample_enemies, sample_party


class TestCover(unittest.TestCase):
    def test_guardian_covers_single_target_attack(self):
        party = sample_party()
        party[3] = mercenary("守護役")
        enemies = sample_enemies()
        battle = Battle(party, enemies)
        hero_hp, guardian_hp = party[0].hp, party[3].hp
        battle.act(enemies[0], enemies[0].basic_skill(), party[0])
        self.assertEqual(party[0].hp, hero_hp)       # hero untouched
        self.assertLess(party[3].hp, guardian_hp)    # guardian took it

    def test_cover_reduces_damage(self):
        party = sample_party()
        party[3] = mercenary("守護役")
        enemies = sample_enemies()
        battle = Battle(party, enemies)
        before = party[3].hp
        battle.act(enemies[0], enemies[0].basic_skill(), party[0])
        dealt = before - party[3].hp
        normal, _ = battle.predict(enemies[0], enemies[0].basic_skill())
        self.assertLess(dealt, normal)  # reduced by cover

    def test_no_guardian_no_cover(self):
        party, enemies = sample_party(), sample_enemies()
        battle = Battle(party, enemies)
        before = party[0].hp
        battle.act(enemies[0], enemies[0].basic_skill(), party[0])
        self.assertLess(party[0].hp, before)


if __name__ == "__main__":
    unittest.main()
