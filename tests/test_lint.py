"""lint의 코드 안전장치 테스트. 모델 호출은 가짜로 바꿉니다."""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import lint  # noqa: E402


def entity(name, aliases=()):
    return {"name": name, "type": "T", "aliases": list(aliases),
            "facts": [{"text": name, "evidence": "e", "paper": "P"}]}


class NumberTest(unittest.TestCase):
    def test_unsupported_numbers_are_blanked(self):
        page = "Text 9.9\n| R@1 | R@5 |\n| 11.3 | 99.9 |"
        self.assertEqual(lint.unsupported(page, "row 11.3±0.1 and 22.7"), ["99.9"])
        self.assertEqual(lint.blank(page, ["99.9"]), "Text 9.9\n| R@1 | R@5 |\n| 11.3 |  |")

    def test_number_formats_match(self):
        self.assertEqual(lint.unsupported("| 37.0 |", "CLIP W 37 64.1"), [])

    def test_numbers_with_subscripts_in_source_are_found(self):
        source = "| QB-Norm | 15.8_{± 0.0} | $39.1^{*}$ | 51.8±0.3 | gain+2.4pp |"
        self.assertEqual(lint.unsupported("| 15.8 | 39.1 | 51.8 | 2.4 |", source), [])
        self.assertEqual(lint.unsupported("| 15.8_{± 0.0} | 15.9_{x} |", source), ["15.9"])


class RuleTest(unittest.TestCase):
    def test_seed_rules_stay_and_split_round_trips(self):
        text = lint.join_rules("# Wiki rules\n\n1. seed\n", ["learned one"])
        self.assertEqual(lint.split_rules(text), ("# Wiki rules\n\n1. seed\n", ["learned one"]))

    def test_guards(self):
        full = [f"rule {i}" for i in range(lint.MAX_LEARNED_RULES)]
        self.assertIsNone(lint.apply_change(full, {"action": "add", "rule": "one more"}))
        self.assertIsNone(lint.apply_change(["a rule"], {"action": "add", "rule": "A rule."}))
        self.assertIsNone(lint.apply_change(["a"], {"action": "remove", "number": 2}))
        self.assertIsNone(lint.apply_change([], {"action": "add", "rule": "x" * 400}))
        self.assertEqual(lint.apply_change(["a"], {"action": "replace", "number": 1, "rule": "b"}), ["b"])


class ReviewTest(unittest.TestCase):
    def test_review_renames_without_deleting_anything(self):
        items = [{"name": "Beta", "type": "M", "aliases": [], "facts": []},
                 {"name": "Alpha Network", "type": "M", "aliases": ["AN"], "facts": []}]
        reply = {"reviews": [{"index": 1, "same_as": "AlphaNet"}]}
        with mock.patch.object(lint, "ask", return_value=reply):
            kept, events = lint.review_entities("rules", {"alphanet": entity("AlphaNet")}, items)
        self.assertEqual([(k["name"], k["aliases"]) for k in kept],
                         [("Beta", []), ("AlphaNet", ["AN", "Alpha Network"])])
        self.assertEqual([e["event"] for e in events], ["same_as"])

    def test_existing_page_entries_are_not_renamed(self):
        items = [{"name": "S1", "type": "D", "aliases": [], "facts": []}]
        reply = {"reviews": [{"index": 0, "same_as": "SetTwo"}]}
        entities = {"setone": entity("SetOne", ["S1"]), "settwo": entity("SetTwo")}
        with mock.patch.object(lint, "ask", return_value=reply):
            kept, events = lint.review_entities("rules", entities, items)
        self.assertEqual(([k["name"] for k in kept], events), (["S1"], []))

    def test_mass_removal_is_rejected(self):
        entities = {n: entity(n) for n in ("a1", "b1", "c1", "d1")}
        reply = {"remove": ["a1", "b1", "c1"], "merge": []}
        with mock.patch.object(lint, "ask", return_value=reply):
            removed, _, events = lint.migrate("rules", entities)
        self.assertEqual((removed, len(entities), events[-1]["event"]), ([], 4, "removal_rejected"))

    def test_merge_keeps_facts(self):
        entities = {"a1": entity("a1"), "b1": entity("b1")}
        reply = {"remove": [], "merge": [{"from": "b1", "into": "a1"}]}
        with mock.patch.object(lint, "ask", return_value=reply):
            removed, changed, _ = lint.migrate("rules", entities)
        self.assertEqual((removed, changed), (["b1"], {"a1"}))
        self.assertEqual(len(entities["a1"]["facts"]), 2)
        self.assertEqual(entities["a1"]["aliases"], ["b1"])


if __name__ == "__main__":
    unittest.main()
