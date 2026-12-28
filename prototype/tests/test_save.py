"""Save/load tests, written before implementation (TDD)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.equipment import generate_equipment
from core.expedition import Loot
from core.game import Game
from core.save import load_game, save_game


class TestSave(unittest.TestCase):
    def test_round_trip_town_state(self):
        game = Game()
        game.town = Loot(currency=500, materials=12, experience=300, items=0)
        game.inventory = [generate_equipment(1, "weapon", 2)]
        data = save_game(game)
        restored = load_game(data)
        self.assertEqual(restored.town.currency, 500)
        self.assertEqual(restored.town.materials, 12)
        self.assertEqual(len(restored.inventory), 1)
        self.assertEqual(restored.inventory[0].base_name,
                         game.inventory[0].base_name)
        self.assertEqual([p.name for p in restored.party],
                         [p.name for p in game.party])

    def test_save_has_version(self):
        import json
        data = json.loads(save_game(Game()))
        self.assertEqual(data["version"], 1)


if __name__ == "__main__":
    unittest.main()
