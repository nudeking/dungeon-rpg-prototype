"""Board (盤) tests, written before the implementation (TDD)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.board import Board, BoardItem, generate_board_item


class TestBoard(unittest.TestCase):
    def test_board_has_six_slots(self):
        board = Board()
        self.assertEqual(len(board.slots), 6)

    def test_frames_sum_prefix_bonuses(self):
        board = Board(slots=[
            BoardItem("炎の刻印", base=10, element=20, reaction=0),
            BoardItem("砕の刻印", base=0, element=0, reaction=30),
            None, None, None, None,
        ])
        frames = board.frames()
        self.assertEqual((frames.base, frames.element, frames.reaction), (10, 20, 30))

    def test_items_are_sideways_same_budget(self):
        # Board items have no vertical strength: every generated item
        # spends the same total bonus budget, only the distribution differs.
        for seed in range(50):
            item = generate_board_item(seed)
            self.assertEqual(item.base + item.element + item.reaction, 60)

    def test_generation_is_seeded_and_reproducible(self):
        self.assertEqual(generate_board_item(7), generate_board_item(7))

    def test_suffix_connects_to_reaction(self):
        item = generate_board_item(3)
        self.assertTrue(item.suffix)
        self.assertIn(item.suffix_reaction, {"粉砕", "爆発", "連鎖", "蒸発", "融解", None})


if __name__ == "__main__":
    unittest.main()
