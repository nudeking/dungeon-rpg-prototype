"""Core logic tests. Run: python -m unittest discover -s tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.battle import Battle, Combatant, Frames, Skill, Status
from core.content import sample_enemies, sample_party


def make_battle(seed=1):
    return Battle(sample_party(), sample_enemies(), seed=seed)


class TestFrames(unittest.TestCase):
    def test_diminishing_returns(self):
        concentrated = Frames(base=150, element=0, reaction=0)
        spread = Frames(base=50, element=50, reaction=50)
        # Spreading across frames beats concentrating once reactions land.
        self.assertGreater(
            spread.base_mult() * spread.element_mult() * spread.reaction_mult(),
            concentrated.base_mult(),
        )

    def test_reaction_frame_diminishes_harder(self):
        f = Frames(base=200, element=200, reaction=200)
        self.assertLess(f.reaction_mult(), f.base_mult())


class TestReactions(unittest.TestCase):
    def test_shatter_consumes_freeze(self):
        battle = make_battle()
        hero, crusher = battle.party[0], battle.party[1]
        target = battle.enemies[0]
        target.active_status[Status.FREEZE] = 3
        hp_before = target.hp
        battle.act(crusher, crusher.skills[0], target)  # blunt vs frozen
        self.assertNotIn(Status.FREEZE, target.active_status)
        self.assertLess(target.hp, hp_before - 40)  # reaction + hit
        self.assertTrue(any("粉砕" in e.text for e in battle.log))

    def test_status_buildup_threshold(self):
        battle = make_battle()
        hero = battle.party[0]
        target = battle.enemies[0]
        battle.act(hero, hero.basic_skill(), target)  # +60 burn build-up
        self.assertNotIn(Status.BURN, target.active_status)
        battle.act(hero, hero.basic_skill(), target)  # +60 -> active
        self.assertIn(Status.BURN, target.active_status)

    def test_explosion_hits_all_enemies(self):
        battle = make_battle()
        hero = battle.party[0]
        target = battle.enemies[0]
        target.active_status[Status.BURN] = 3
        hp_before = [e.hp for e in battle.enemies]
        battle.act(hero, hero.skills[1], target)  # poison bullet on burning
        self.assertTrue(any("爆発" in e.text for e in battle.log))
        for enemy, before in zip(battle.enemies, hp_before):
            self.assertLess(enemy.hp, before)

    def test_turn_order_and_enemy_ai(self):
        battle = make_battle()
        first = battle.current
        self.assertIsNotNone(first)
        # Fastest combatant acts first.
        everyone = battle.party + battle.enemies
        self.assertEqual(first.speed, max(c.speed for c in everyone))
        # Drive a full round without errors.
        guard = 0
        while battle.turn == 1 and not battle.finished and guard < 50:
            actor = battle.current
            if actor.side == "enemy":
                battle.enemy_act(actor)
            else:
                battle.act(actor, actor.basic_skill(), battle.enemies[0])
            guard += 1
        self.assertGreaterEqual(battle.turn, 2)


class TestDefendAndRows(unittest.TestCase):
    def test_defend_persists_until_next_action(self):
        battle = make_battle()
        crusher = battle.party[1]
        battle.defend(crusher)
        self.assertTrue(crusher.defending)
        hp_before = crusher.hp
        enemy = battle.enemies[0]
        battle.act(enemy, enemy.basic_skill(), crusher)
        # Halved damage: 20 * 1.6 frame = 32, defended -> 16.
        self.assertEqual(hp_before - crusher.hp, 16)

    def test_swap_row_keeps_one_front(self):
        battle = make_battle()
        crusher = battle.party[1]  # only front member
        battle.swap_row(crusher)
        self.assertEqual(crusher.row, "front")

    def test_predict_reaction(self):
        battle = make_battle()
        crusher, target = battle.party[1], battle.enemies[0]
        self.assertIsNone(battle.predict_reaction(crusher, crusher.skills[0], target))
        target.active_status[Status.FREEZE] = 3
        name, dmg = battle.predict_reaction(crusher, crusher.skills[0], target)
        self.assertEqual(name, "粉砕")
        self.assertGreater(dmg, 0)


class TestReactionFormula(unittest.TestCase):
    def test_reaction_uses_all_three_frames(self):
        from core.battle import Frames
        low = Battle(sample_party(), sample_enemies(),
                     frames=Frames(base=0, element=0, reaction=0), seed=1)
        high = Battle(sample_party(), sample_enemies(),
                      frames=Frames(base=60, element=50, reaction=50), seed=1)
        for battle in (low, high):
            battle.enemies[0].active_status[Status.FREEZE] = 3
        _, dmg_low = low.predict_reaction(
            low.party[1], low.party[1].skills[0], low.enemies[0])
        _, dmg_high = high.predict_reaction(
            high.party[1], high.party[1].skills[0], high.enemies[0])
        self.assertGreater(dmg_high, dmg_low * 3)


class TestProcessingOrder(unittest.TestCase):
    def test_buildup_decays_on_own_turn_end(self):
        battle = make_battle()
        target = battle.enemies[0]
        target.buildup[Status.BURN] = 60.0
        # Advance until target has acted once via defend-like pass:
        # directly exercise _advance with target as current is complex,
        # so simulate by acting with target then checking decay applied
        # to the actor whose turn ended.
        actor = battle.party[0]
        actor.buildup[Status.POISON] = 50.0
        battle.act(actor, actor.basic_skill(), battle.enemies[0])
        self.assertEqual(actor.buildup[Status.POISON], 30.0)

    def test_resistance_slows_buildup(self):
        battle = make_battle()
        hero, target = battle.party[0], battle.enemies[0]
        target.buildup_resist = 0.5
        battle.act(hero, hero.skills[0], target)  # freeze 100 -> 50
        self.assertNotIn(Status.FREEZE, target.active_status)
        self.assertEqual(target.buildup[Status.FREEZE], 50.0)


if __name__ == "__main__":
    unittest.main()


class TestCooldownSemantics(unittest.TestCase):
    def test_cooldown_one_waits_one_opportunity(self):
        battle = make_battle()
        hero, target = battle.party[0], battle.enemies[0]
        skill = hero.skills[0]  # cooldown 2 in sample data
        battle.act(hero, skill, target)
        # Not decremented on the acting turn itself.
        self.assertEqual(hero.cooldowns[skill.id], skill.cooldown)
