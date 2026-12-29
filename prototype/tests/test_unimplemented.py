"""Tests for the previously-unimplemented systems (written first, TDD)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.battle import Battle, Skill, Status
from core.content import mercenary, sample_enemies, sample_party
from core.economy import dismantle, exchange, reroll_suffix, upgrade_base
from core.enemies import BOSS, ENEMY_CATALOG, make_boss, make_enemy_group
from core.equipment import generate_equipment
from core.events import EVENT_TYPES, choices_for
from core.expedition import Expedition, Loot
from core.formation import apply_formation, save_formation
from core.game import Game
from core.guardians import GUARDIANS, RELICS, apply_guardian, apply_relics
from core.jobs import JOBS, make_hero
from core.omen import OMENS, omen_for_seed
from core.progression import gain_experience, trait_choices
from core.records import Records
from core.save import export_save, import_save, load_game, save_game
from core.tavern import epithet_for, tavern_candidates


class TestJobs(unittest.TestCase):
    def test_four_jobs_with_weapons(self):
        self.assertEqual(set(JOBS), {"銃士", "術士", "武人", "錬金術師"})
        for job in JOBS:
            hero = make_hero(job)
            self.assertIn(job, hero.name)
            self.assertGreaterEqual(len(hero.skills), 2)
            self.assertGreaterEqual(len(JOBS[job]["weapons"]), 3)


class TestGuardiansRelics(unittest.TestCase):
    def test_guardian_and_relic_apply(self):
        self.assertGreaterEqual(len(GUARDIANS), 3)
        self.assertGreaterEqual(len(RELICS), 3)
        battle = Battle(sample_party(), sample_enemies())
        apply_guardian(battle, GUARDIANS[0]["id"])
        self.assertTrue(battle.guardian_uses >= 1)
        frames_before = battle.frames.base
        apply_relics(battle, [RELICS[0]["id"]])
        self.assertNotEqual(battle.frames.base, frames_before)


class TestOmen(unittest.TestCase):
    def test_omen_deterministic_and_described(self):
        self.assertGreaterEqual(len(OMENS), 4)
        omen = omen_for_seed(42)
        self.assertEqual(omen, omen_for_seed(42))
        self.assertTrue(omen["name"] and omen["description"])


class TestEnemies(unittest.TestCase):
    def test_catalog_24_and_boss_and_scaling(self):
        self.assertEqual(len(ENEMY_CATALOG), 24)
        boss = make_boss(depth_band=1, danger_rank=0)
        self.assertIn(BOSS["name"], boss[0].name)
        weak = make_enemy_group(seed=1, depth_band=1, danger_rank=0)
        strong = make_enemy_group(seed=1, depth_band=5, danger_rank=3)
        self.assertGreater(sum(e.max_hp for e in strong),
                           sum(e.max_hp for e in weak))


class TestEventTypes(unittest.TestCase):
    def test_30_types_six_categories_all_have_choices(self):
        self.assertEqual(len(EVENT_TYPES), 30)
        self.assertEqual(len({e.category for e in EVENT_TYPES}), 6)
        party = sample_party()
        for event in EVENT_TYPES:
            self.assertGreaterEqual(
                len(choices_for(event, party, Loot(currency=100, materials=10))), 2)


class TestProgression(unittest.TestCase):
    def test_level_up_three_choices(self):
        game = Game()
        gained = gain_experience(game, 1000)
        self.assertGreaterEqual(gained, 1)
        self.assertGreater(game.level, 1)
        self.assertEqual(len(trait_choices(game, seed=1)), 3)


class TestEconomy(unittest.TestCase):
    def test_dismantle_exchange_reroll_upgrade(self):
        game = Game()
        game.inventory = [generate_equipment(i, "weapon", 1) for i in range(3)]
        materials = dismantle(game, game.inventory[0])
        self.assertGreater(materials, 0)
        game.inventory = [generate_equipment(i, "weapon", 1) for i in range(3)]
        candidates = exchange(game, list(game.inventory), seed=7)
        self.assertEqual(len(candidates), 3)
        game.town.currency = 500
        item = candidates[0]
        old_suffix = item.suffix_id
        reroll_suffix(game, item, seed=99)
        self.assertLess(game.town.currency, 500)
        game.town.materials = 50
        before = item.base_power
        upgrade_base(game, item, depth=3)
        self.assertGreater(item.base_power, before)


class TestFormation(unittest.TestCase):
    def test_save_and_apply_formation(self):
        game = Game()
        game.party[3] = mercenary("爆発役")
        save_formation(game, 0)
        game.party[3] = mercenary("守護役")
        apply_formation(game, 0)
        self.assertEqual(game.party[3].pattern_id, "爆発役")


class TestTavernRecords(unittest.TestCase):
    def test_candidates_records_epithet(self):
        candidates = tavern_candidates(seed=3)
        self.assertEqual(len(candidates), 6)
        patterns = [c["pattern"] for c in candidates]
        self.assertTrue(all(patterns.count(p) <= 2 for p in set(patterns)))
        self.assertTrue(epithet_for({"expeditions": 10, "reactions": 30,
                                     "covers": 0, "boss_kills": 0}))
        records = Records()
        records.see_enemy("骸骨剣士")
        records.see_omen("炎の兆し")
        self.assertIn("骸骨剣士", records.enemies)


class TestSaveExpedition(unittest.TestCase):
    def test_mid_expedition_export_import(self):
        game = Game()
        expedition = Expedition(seed=5)
        expedition.choose(0, Loot(currency=30, items=1))
        text = export_save(game, expedition)
        restored_game, restored_exp = import_save(text)
        self.assertEqual(restored_exp.unconfirmed.currency, 30)
        self.assertEqual(restored_exp.step_index, 1)
        self.assertEqual(len(restored_game.party), 4)
        # Town-only save still works.
        self.assertEqual(len(load_game(save_game(game)).party), 4)


class TestChainDepth(unittest.TestCase):
    def test_chain_reaction_cascades_with_depth_cap(self):
        party = sample_party()
        enemies = sample_enemies()
        for enemy in enemies:
            enemy.active_status[Status.BLEED] = 3
            enemy.max_hp = enemy.hp = 10000
        battle = Battle(party, enemies)
        actor = party[0]
        skill = Skill("zap", "雷撃", power=10, element="lightning")
        battle.act(actor, skill, enemies[0])
        chain_events = [e for e in battle.log if "連鎖" in e.text]
        self.assertGreaterEqual(len(chain_events), 2)


class TestItemIds(unittest.TestCase):
    def test_items_have_unique_ids(self):
        items = [generate_equipment(i, "weapon", 1) for i in range(5)]
        ids = [item.item_id for item in items]
        self.assertTrue(all(ids))
        self.assertEqual(len(set(ids)), 5)


class TestGameIntegration(unittest.TestCase):
    def test_game_has_new_systems(self):
        game = Game()
        self.assertTrue(game.job)
        self.assertTrue(game.guardian_id)
        self.assertTrue(game.omen["name"])
        self.assertEqual(game.level, 1)
        game.change_job("術士")
        self.assertIn("術士", game.party[0].name)


if __name__ == "__main__":
    unittest.main()


class TestCrossReviewDecisions(unittest.TestCase):
    """Decisions from the ChatGPT cross-review (2026-12-29)."""

    def test_explosion_does_not_trigger_explosion(self):
        party = sample_party()
        enemies = sample_enemies()
        for enemy in enemies:
            enemy.active_status[Status.BURN] = 3
            enemy.active_status[Status.POISON] = 3
            enemy.max_hp = enemy.hp = 10000
        battle = Battle(party, enemies)
        skill = Skill("venom", "毒", power=10, element="poison",
                      buildup={Status.POISON: 100})
        battle.act(party[0], skill, enemies[0])
        explosions = [e for e in battle.log if e.kind == "reaction"]
        self.assertEqual(len(explosions), 1)

    def test_exchanged_item_cannot_be_reexchanged_but_dismantles_low(self):
        game = Game()
        game.inventory = [generate_equipment(i, "weapon", 1) for i in range(3)]
        candidates = exchange(game, list(game.inventory), seed=3)
        from core.economy import take_exchange
        item = take_exchange(game, 0)
        self.assertTrue(item.exchanged)
        game.inventory = [item] + [generate_equipment(i + 10, "weapon", 1)
                                   for i in range(2)]
        with self.assertRaises(ValueError):
            exchange(game, list(game.inventory), seed=4)
        game.inventory[1].rarity = item.rarity
        normal = dismantle(game, game.inventory[1])
        low = dismantle(game, item)
        self.assertLessEqual(low, normal)

    def test_facility_unlock_order_and_title(self):
        from core.facilities import FACILITY_ORDER, TITLE_CANDIDATE
        self.assertEqual(FACILITY_ORDER,
                         ["酒場", "工房", "分解交換", "記録庫", "作戦情報"])
        self.assertEqual(TITLE_CANDIDATE, "REACTION DEPTH")

    def test_mercenary_holding_cap_and_dismissal(self):
        from core.tavern import MAX_HELD, dismiss, hire
        game = Game()
        for pattern in ["粉砕役", "爆発役", "連鎖役"]:
            hire(game, pattern)
        self.assertLessEqual(len(game.held_mercenaries), MAX_HELD)
        game.record_mercenary("爆発役", expeditions=5)
        dismiss(game, "爆発役")
        self.assertNotIn("爆発役", game.held_mercenaries)
        self.assertEqual(game.merc_records["爆発役"]["expeditions"], 5)
        hire(game, "爆発役")  # re-hire keeps records
        self.assertIn("爆発役", game.held_mercenaries)
