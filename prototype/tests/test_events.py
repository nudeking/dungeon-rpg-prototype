"""Event choice tests, written before implementation (TDD)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.content import sample_party
from core.events import EVENTS, apply_choice, choices_for
from core.expedition import Loot


class TestEvents(unittest.TestCase):
    def test_three_event_types_with_choices(self):
        self.assertEqual(len(EVENTS), 3)
        party = sample_party()
        for event in EVENTS:
            self.assertGreaterEqual(len(choices_for(event, party, Loot())), 2)

    def test_aptitude_reduces_cost_not_success(self):
        party = sample_party()  # includes 粉砕役
        event = EVENTS[0]  # collapsed passage
        choices = choices_for(event, party, Loot())
        push = next(c for c in choices if c.id == "push")
        self.assertLess(push.hp_cost, 15)  # reduced by crusher aptitude

    def test_choice_applies_cost_and_loot(self):
        party = sample_party()
        for member in party:
            member.hp = member.max_hp // 2
        event = EVENTS[1]  # trader
        loot = Loot(currency=100)
        choices = choices_for(event, party, loot)
        heal = next(c for c in choices if c.id == "buy_heal")
        result_loot, message = apply_choice(event, heal, party, loot)
        self.assertLess(result_loot.currency, 100)
        self.assertGreater(party[0].hp, party[0].max_hp // 2)
        self.assertTrue(message)

    def test_unaffordable_choice_is_hidden(self):
        party = sample_party()
        event = EVENTS[1]
        choices = choices_for(event, party, Loot(currency=0))
        self.assertNotIn("buy_heal", [c.id for c in choices])


if __name__ == "__main__":
    unittest.main()


class TestMaterialCheck(unittest.TestCase):
    def test_cannot_sell_without_materials(self):
        party = sample_party()
        choices = choices_for(EVENTS[1], party, Loot(materials=1))
        self.assertNotIn("sell", [c.id for c in choices])
        choices = choices_for(EVENTS[2], party, Loot(materials=2))
        self.assertNotIn("offer", [c.id for c in choices])
