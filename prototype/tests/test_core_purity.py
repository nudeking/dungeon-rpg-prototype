"""Architecture tests: core must stay portable (no pygame imports)."""
import ast
import sys
import unittest
from pathlib import Path

CORE = Path(__file__).resolve().parents[1] / "core"
sys.path.insert(0, str(CORE.parent))


class TestCorePurity(unittest.TestCase):
    def test_core_does_not_import_pygame(self):
        offenders = []
        for path in CORE.glob("*.py"):
            tree = ast.parse(path.read_text())
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    names = [node.module or ""]
                else:
                    continue
                if any(n.split(".")[0] == "pygame" for n in names):
                    offenders.append(path.name)
        self.assertEqual(offenders, [])

    def test_simulation_smoke_is_deterministic(self):
        from core.simulate import run_battle

        first = run_battle("A_粉砕", "雑魚集団", "reaction", seed=5)
        second = run_battle("A_粉砕", "雑魚集団", "reaction", seed=5)
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
