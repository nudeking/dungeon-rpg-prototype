"""Equipment generation tests, written before implementation (TDD)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.equipment import generate_equipment


class TestEquipment(unittest.TestCase):
    def test_base_plus_prefix_plus_suffix(self):
        item = generate_equipment(seed=1, slot="weapon", depth=1)
        self.assertTrue(item.base_name)
        self.assertTrue(item.prefix)
        self.assertIn(item.rarity, {"並", "上質", "逸品"})
        if item.rarity == "並":
            self.assertEqual(item.suffix, "")
        else:
            self.assertTrue(item.suffix)

    def test_rarity_is_complexity_not_power(self):
        # Same depth: total numeric budget is equal across rarities.
        budgets = set()
        for seed in range(60):
            item = generate_equipment(seed=seed, slot="weapon", depth=2)
            budgets.add(item.budget)
        self.assertEqual(len(budgets), 1)

    def test_depth_raises_base_performance(self):
        shallow = generate_equipment(seed=4, slot="weapon", depth=1)
        deep = generate_equipment(seed=4, slot="weapon", depth=5)
        self.assertGreater(deep.base_power, shallow.base_power)

    def test_seeded_reproducible(self):
        self.assertEqual(
            generate_equipment(seed=9, slot="armor", depth=3),
            generate_equipment(seed=9, slot="armor", depth=3),
        )


if __name__ == "__main__":
    unittest.main()
