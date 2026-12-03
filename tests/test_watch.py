"""감시 규칙 테스트. 가상 데이터로 돌립니다."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from watch import entity_alerts, row_alerts  # noqa: E402


class WatchTest(unittest.TestCase):
    def test_healthy_row_is_quiet(self):
        self.assertEqual(row_alerts({"id": "p", "ok": True, "blanked": 0, "page_retries": 1,
                                     "page_tokens": 1500, "rules_accepted": 0}), [])

    def test_problem_rows(self):
        self.assertEqual(len(row_alerts({"id": "p", "ok": False, "error": "x"})), 1)
        self.assertEqual(len(row_alerts({"id": "p", "ok": True, "blanked": 30, "page_retries": 2,
                                         "page_tokens": 1500})), 2)

    def test_mixed_entities_are_flagged(self):
        entities = {"a": {"name": "SetOne", "aliases": ["SetTwo"]},
                    "b": {"name": "SetTwo", "aliases": []},
                    "c": {"name": "Alpha", "aliases": ["(Ours)"]}}
        alerts = entity_alerts(entities)
        self.assertEqual(len(alerts), 2)


if __name__ == "__main__":
    unittest.main()
