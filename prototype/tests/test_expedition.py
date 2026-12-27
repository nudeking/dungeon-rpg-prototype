import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.expedition import Expedition, Loot


class TestExpedition(unittest.TestCase):
    def test_route_shape_and_seed_reproducibility(self):
        a, b = Expedition(seed=42), Expedition(seed=42)
        self.assertEqual(len(a.floors), 3)
        for floor in a.floors:
            self.assertEqual(len(floor), 6)
            for step in floor:
                self.assertIn(len(step), (2, 3))
        kinds_a = [p.kind for f in a.floors for s in f for p in s]
        kinds_b = [p.kind for f in b.floors for s in f for p in s]
        self.assertEqual(kinds_a, kinds_b)

    def test_return_confirms_everything(self):
        exp = Expedition(seed=1)
        for _ in range(6):
            exp.choose(0, Loot(currency=10, materials=2, experience=30, items=1))
        self.assertEqual(exp.floor_index, 1)
        info = exp.boundary_info(party_hp_ratio=0.6)
        self.assertEqual(info["unconfirmed"].currency, 60)
        self.assertIsNotNone(info["next_floor"])
        confirmed = exp.return_home()
        self.assertEqual(confirmed.currency, 60)
        self.assertEqual(confirmed.items, 6)

    def test_emergency_return_halves(self):
        exp = Expedition(seed=1)
        exp.choose(0, Loot(currency=15, materials=3, experience=31, items=3))
        kept = exp.emergency_return()
        self.assertEqual((kept.currency, kept.materials, kept.experience), (7, 1, 15))
        self.assertEqual(kept.items, 2)  # items keep ceil(half)

    def test_wipe_loses_unconfirmed(self):
        exp = Expedition(seed=1)
        exp.choose(0, Loot(currency=100, experience=100))
        exp.wipe()
        self.assertEqual(exp.unconfirmed.currency, 0)
        self.assertEqual(exp.confirmed.currency, 0)


if __name__ == "__main__":
    unittest.main()


class TestExpeditionRules(unittest.TestCase):
    def test_return_home_only_at_boundary(self):
        exp = Expedition(seed=1)
        exp.choose(0, Loot(currency=10))
        with self.assertRaises(ValueError):
            exp.return_home()

    def test_emergency_only_mid_floor(self):
        exp = Expedition(seed=1)
        with self.assertRaises(ValueError):
            exp.emergency_return()

    def test_choose_validates_index_and_finished(self):
        exp = Expedition(seed=1)
        with self.assertRaises(ValueError):
            exp.choose(99, Loot())
        exp.choose(0, Loot())
        exp.emergency_return()
        with self.assertRaises(ValueError):
            exp.choose(0, Loot())

    def test_history_is_recorded(self):
        exp = Expedition(seed=1)
        place = exp.choose(0, Loot(currency=5))
        self.assertEqual(exp.history, [place])

    def test_route_is_connected_graph(self):
        exp = Expedition(seed=1)
        for floor in exp.floors:
            for step in floor[:-1]:
                for place in step:
                    self.assertTrue(place.next_indices)
