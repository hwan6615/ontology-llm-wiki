import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import paper_level  # noqa: E402


def item(uid, question, key, conditions):
    return {"id": uid, "question_id": question, "key": key, "conditions": conditions}


class PaperUnitTest(unittest.TestCase):
    def test_item_with_and_without_value_for_the_same_paper_become_one_unit(self):
        items = [item("a", "q1", "2301.00184|52.0", ["kb"]), item("b", "q1", "2301.00184|", ["rag"])]
        verdict = {"a": "correct", "b": "correct"}
        units, judged = paper_level.paper_units(items, verdict)
        self.assertEqual(len(units), 1)
        self.assertEqual(units[0]["conditions"], ["kb", "rag"])
        self.assertEqual(judged, {units[0]["id"]: "correct"})

    def test_several_rows_of_one_paper_count_once_and_other_questions_stay_apart(self):
        items = [item("a", "q1", "2212.05051|61.2", ["kb"]), item("b", "q1", "2212.05051|59.8", ["kb"]),
                 item("c", "q2", "2212.05051|50.0", ["kb"])]
        verdict = {"a": "correct", "b": "correct", "c": "correct"}
        self.assertEqual(len(paper_level.paper_units(items, verdict)[0]), 2)

    def test_wrong_items_make_no_unit_and_items_without_paper_id_stay_single(self):
        items = [item("a", "q1", "2301.00184|52.0", ["rag"]), item("b", "q1", "43inw3|43.8", ["wiki"]),
                 item("c", "q1", "some sentence", ["wiki"]), item("d", "q1", "another sentence", ["wiki"])]
        verdict = {"a": "wrong", "b": "wrong", "c": "correct", "d": "correct"}
        units, _ = paper_level.paper_units(items, verdict)
        self.assertEqual(sorted(u["id"] for u in units), ["q1:c", "q1:d"])

    def test_recall_denominator_shrinks_when_duplicates_merge(self):
        items = [item("a", "q1", "2301.00184|52.0", ["kb"]), item("b", "q1", "2301.00184|", ["rag"]),
                 item("c", "q1", "2207.07285|47.8", ["kb"])]
        verdict = {"a": "correct", "b": "correct", "c": "correct"}
        got = paper_level.summary(items, verdict)
        self.assertEqual((got["pool_items"], got["pool_papers"]), (3, 2))
        self.assertEqual(got["conditions"]["rag"]["recall_by_item"], round(1 / 3, 4))
        self.assertEqual(got["conditions"]["rag"]["recall_by_paper"], 0.5)
        self.assertEqual(got["conditions"]["kb"]["recall_by_paper"], 1.0)


if __name__ == "__main__":
    unittest.main()
