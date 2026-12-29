"""Mercenary pattern tests, written before implementation (TDD)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.content import mercenary


class TestMercenaryPatterns(unittest.TestCase):
    def test_three_patterns_exist_with_core_skills(self):
        for pattern in ["爆発役", "連鎖役", "守護役", "変換役", "増幅役", "鼓舞役"]:
            member = mercenary(pattern)
            self.assertIn(pattern, member.name)
            self.assertGreaterEqual(len(member.skills), 2)

    def test_patterns_have_same_skill_budget(self):
        counts = {len(mercenary(p).skills) for p in ["爆発役", "連鎖役", "守護役", "変換役", "増幅役", "鼓舞役"]}
        self.assertEqual(len(counts), 1)


if __name__ == "__main__":
    unittest.main()
