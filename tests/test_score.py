"""채점 코드 테스트. 가상 데이터를 씁니다.

사용: python -m unittest discover tests
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from score import QUESTIONS, accuracy, broken, grade, is_correct, read_jsonl  # noqa: E402

LOOKUP = {"id": "a", "type": "lookup", "stage": "build", "answer": 38.5, "question": "fixture"}
PICK = {
    "id": "b", "type": "compare", "stage": "build", "answer": "AlphaNet: A Fixture Method",
    "question": 'Which? Papers: "AlphaNet: A Fixture Method"; "Beta Retrieval Without Colon"',
}


class ScoreTest(unittest.TestCase):
    def test_numbers(self):
        for answer in (38.5, "38.5", " 38.5% ", 38.54):
            self.assertTrue(is_correct(LOOKUP, answer), answer)
        for answer in (38.6, 385, None, True, "R@5 is 38.5", "38.5 or 40.1", ""):
            self.assertFalse(is_correct(LOOKUP, answer), answer)

    def test_titles(self):
        for answer in ("AlphaNet: A Fixture Method", "alphanet", "The paper AlphaNet: A Fixture Method."):
            self.assertTrue(is_correct(PICK, answer), answer)
        both = "AlphaNet: A Fixture Method or Beta Retrieval Without Colon"
        for answer in ("Beta Retrieval Without Colon", "Alpha", "", None, both):
            self.assertFalse(is_correct(PICK, answer), answer)

    def test_method_names_must_match_exactly(self):
        question = {"id": "n", "type": "compare", "stage": "build", "reference": "name", "answer": "Fix-2",
                    "question": 'Which? Methods: "Fix"; "Fix-2"'}
        for answer in ("Fix-2", "fix-2"):
            self.assertTrue(is_correct(question, answer), answer)
        for answer in ("Fix", "Fix-2 or Fix", None):
            self.assertFalse(is_correct(question, answer), answer)
        graded = grade([question], [{"id": "n", "answer": "Fix-2"}])
        self.assertEqual(accuracy([question], graded)[("build", "name-all")], (1, 1, 1))

    def test_missing_prediction_is_wrong(self):
        graded = grade([LOOKUP, PICK], [{"id": "a", "answer": 38.5}])
        self.assertEqual(accuracy([LOOKUP, PICK], graded)[("build", "all")], (1, 1, 2))

    def test_bad_prediction_file(self):
        with self.assertRaises(ValueError):
            grade([LOOKUP], [{"id": "a", "answer": 1}, {"id": "a", "answer": 2}])
        with self.assertRaises(ValueError):
            grade([LOOKUP], [{"id": "zz", "answer": 1}])

    def test_broken(self):
        before = grade([LOOKUP, PICK], [{"id": "a", "answer": 38.5}, {"id": "b", "answer": "AlphaNet"}])
        after = grade([LOOKUP, PICK], [{"id": "a", "answer": 1.0}, {"id": "b", "answer": "AlphaNet"}])
        self.assertEqual(broken([LOOKUP, PICK], before, after), (["a"], 2))

    def test_real_questions_accept_their_own_gold(self):
        questions = read_jsonl(QUESTIONS)
        perfect = grade(questions, [{"id": q["id"], "answer": q["answer"]} for q in questions])
        self.assertEqual([i for i, (ok, _) in perfect.items() if not ok], [])


if __name__ == "__main__":
    unittest.main()
