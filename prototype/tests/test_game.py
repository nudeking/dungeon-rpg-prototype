"""Full expedition loop tests, written before implementation (TDD)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.game import Game


class TestFullLoop(unittest.TestCase):
    def test_auto_expedition_returns_and_confirms_loot(self):
        game = Game(seed=11)
        result = game.run_auto_expedition(return_hp_threshold=0.35)
        self.assertIn(result["outcome"], {"returned", "emergency", "wiped"})
        if result["outcome"] == "returned":
            self.assertGreater(game.town.currency + game.town.experience, 0)
        self.assertGreater(result["places_visited"], 0)

    def test_party_hp_carries_between_battles(self):
        game = Game(seed=3)
        result = game.run_auto_expedition(return_hp_threshold=0.0)
        # Forcing the party deep must cost HP somewhere along the way.
        self.assertLess(result["party_hp_ratio"], 1.0)

    def test_board_frames_feed_battle(self):
        game = Game(seed=5)
        frames = game.board.frames()
        self.assertGreater(frames.base + frames.element + frames.reaction, 0)

    def test_wipe_loses_unconfirmed_but_keeps_town(self):
        game = Game(seed=7)
        game.town.currency = 100
        result = game.run_auto_expedition(return_hp_threshold=0.0, enemy_scale=5.0)
        self.assertEqual(result["outcome"], "wiped")
        self.assertEqual(game.town.currency, 100)


if __name__ == "__main__":
    unittest.main()


class TestLoopIntegrity(unittest.TestCase):
    def test_items_are_unconfirmed_until_return(self):
        game = Game(seed=7)
        result = game.run_auto_expedition(return_hp_threshold=0.0, enemy_scale=5.0)
        self.assertEqual(result["outcome"], "wiped")
        self.assertEqual(game.inventory, [])

    def test_revive_after_victory_at_quarter_hp(self):
        game = Game(seed=2)
        game.party[1].hp = 0
        won = game._fight(floor=0, enemy_scale=0.2)
        self.assertTrue(won)
        self.assertGreaterEqual(game.party[1].hp, round(game.party[1].max_hp * 0.25))


class TestTownReturn(unittest.TestCase):
    def test_return_to_town_heals_party(self):
        game = Game()
        for member in game.party:
            member.hp = 1
        game.return_to_town()
        self.assertTrue(all(m.hp == m.max_hp for m in game.party))
