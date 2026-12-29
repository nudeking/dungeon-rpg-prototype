"""Board / guardian detail tests (TDD, decision ch.34)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.battle import Battle, Status
from core.content import sample_enemies, sample_party
from core.formation import apply_formation, save_formation
from core.game import Game
from core.guardians import GUARDIANS, apply_guardian, migrate_guardian_id
from core.save import load_game, save_game


def make_battle(guardian_id):
    party, enemies = sample_party(), sample_enemies()
    battle = Battle(party, enemies)
    apply_guardian(battle, guardian_id, uses=2)
    return battle, party, enemies


class TestGuardians(unittest.TestCase):
    def test_eight_wish_guardians_two_uses(self):
        self.assertEqual(len(GUARDIANS), 8)
        wishes = {g["wish"] for g in GUARDIANS}
        self.assertEqual(len(wishes), 8)
        battle, party, _ = make_battle(GUARDIANS[0]["id"])
        self.assertEqual(battle.guardian_uses, 2)

    def test_old_ids_migrate(self):
        for old in ("flame_wish", "frost_wish", "mend_wish"):
            self.assertIn(migrate_guardian_id(old), {g["id"] for g in GUARDIANS})

    def test_protect_sets_defence(self):
        battle, party, _ = make_battle("wish_protect")
        self.assertTrue(battle.use_guardian(party[0]))
        self.assertTrue(any(p.defending for p in party[1:]))

    def test_revenge_damages_enemies(self):
        battle, party, enemies = make_battle("wish_revenge")
        party[0].hp = 10
        before = sum(e.hp for e in enemies)
        battle.use_guardian(party[1])
        self.assertLess(sum(e.hp for e in enemies), before)

    def test_reach_amplifies_next_reaction_once(self):
        battle, party, enemies = make_battle("wish_reach")
        battle.use_guardian(party[0])
        self.assertGreater(battle.next_reaction_mult, 1.0)
        enemies[0].active_status[Status.FREEZE] = 3
        hp = enemies[0].hp
        battle.act(party[1], party[1].skills[0], enemies[0])  # smash -> shatter
        self.assertLess(enemies[0].hp, hp)
        self.assertEqual(battle.next_reaction_mult, 1.0)

    def test_dominate_delays_enemies(self):
        battle, party, enemies = make_battle("wish_dominate")
        battle.use_guardian(party[0])
        battle._start_round()
        sides = [c.side for c in battle.order]
        self.assertEqual(sides, sorted(sides, key=lambda s: s != "party"))

    def test_freedom_clears_status(self):
        battle, party, _ = make_battle("wish_freedom")
        party[1].active_status[Status.BURN] = 2
        party[1].buildup[Status.POISON] = 80
        battle.use_guardian(party[0])
        self.assertFalse(party[1].active_status)
        self.assertFalse(party[1].buildup)

    def test_connect_heals_and_cuts_cooldowns(self):
        battle, party, _ = make_battle("wish_connect")
        party[1].hp -= 50
        party[1].cooldowns["smash"] = 2
        battle.use_guardian(party[0])
        self.assertGreater(party[1].hp, party[1].max_hp - 50)
        self.assertLess(party[1].cooldowns.get("smash", 0), 2)

    def test_know_exposes_weakness(self):
        battle, party, enemies = make_battle("wish_know")
        enemies[0].buildup_resist = 0.6
        battle.use_guardian(party[0])
        self.assertGreater(enemies[0].buildup_resist, 0.6)

    def test_reclaim_revives(self):
        battle, party, _ = make_battle("wish_reclaim")
        party[2].hp = 0
        battle.use_guardian(party[0])
        self.assertGreater(party[2].hp, 0)

    def test_unlock_state_and_uses_reset_on_return(self):
        game = Game()
        self.assertEqual(game.unlocked_guardians, [GUARDIANS[0]["id"]])
        game.guardian_uses_left = 0
        game.return_to_town()
        self.assertEqual(game.guardian_uses_left, 2)
        unlocked = game.unlock_next_guardian()
        self.assertIn(unlocked, game.unlocked_guardians)


class TestBoardDetail(unittest.TestCase):
    def test_board_inventory_and_swap(self):
        game = Game()
        self.assertTrue(game.board_inventory)
        self.assertTrue(all(s is not None for s in game.board.slots))
        old = game.board.slots[0]
        incoming = game.board_inventory[0]
        game.swap_board_item(0, 0)
        self.assertIs(game.board.slots[0], incoming)
        self.assertIn(old, game.board_inventory)
        frames = game.board.frames()
        self.assertEqual(frames.base + frames.element + frames.reaction, 360)

    def test_formation_includes_board_and_guardian(self):
        game = Game()
        save_formation(game, 0)
        saved_board = [s.name for s in game.board.slots]
        game.swap_board_item(0, 0)
        game.guardian_id = GUARDIANS[0]["id"]
        apply_formation(game, 0)
        self.assertEqual([s.name for s in game.board.slots], saved_board)

    def test_save_roundtrip_board_and_guardians(self):
        game = Game()
        game.unlock_next_guardian()
        game.swap_board_item(1, 0)
        loaded = load_game(save_game(game))
        self.assertEqual(loaded.unlocked_guardians, game.unlocked_guardians)
        self.assertEqual([s.name for s in loaded.board.slots],
                         [s.name for s in game.board.slots])
        self.assertEqual(len(loaded.board_inventory), len(game.board_inventory))

    def test_old_save_guardian_id_migrates(self):
        game = Game()
        text = save_game(game).replace(game.guardian_id, "flame_wish")
        loaded = load_game(text)
        self.assertIn(loaded.guardian_id, {g["id"] for g in GUARDIANS})


if __name__ == "__main__":
    unittest.main()
