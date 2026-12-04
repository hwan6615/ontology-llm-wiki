import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import llm_judge  # noqa: E402

PAPER = "| X-Pool [13] | CVPR’22 | 46.9 | 72.8 | 82.2 | 2.0 | 14.3 |\n| CLIP4Clip [24] | arXiv’21 | 44.5 |"
EXPECTED = {"main:i1", "main:i2"}


class QuoteCheckTest(unittest.TestCase):
    def setUp(self):
        llm_judge.SOURCES.clear()
        llm_judge.SOURCES["2301.00184"] = llm_judge.squash(PAPER)

    def judge(self, **row):
        return llm_judge.problem({"uid": "main:i1", **row}, EXPECTED)

    def test_quote_found_ignoring_markup_and_quotes(self):
        quote = "| X-Pool [13] | CVPR'22 | 46.9 |"   # 곧은 따옴표, 원문은 ’
        self.assertIsNone(self.judge(verdict="correct", quotes=[{"paper": "2301.00184", "text": quote}]))
        self.assertIsNone(self.judge(verdict="correct", quotes=[{"paper": "2301.00184", "text": "**X-Pool [13]** | CVPR’22"}]))

    def test_made_up_quote_is_rejected(self):
        why = self.judge(verdict="correct", quotes=[{"paper": "2301.00184", "text": "| X-Pool [13] | CVPR’22 | 47.0 |"}])
        self.assertEqual(why, "quote not in 2301.00184")

    def test_quote_needs_paper_and_length(self):
        self.assertEqual(self.judge(verdict="correct", quotes=[{"paper": "2301.00184", "text": "X-Pool"}]),
                         "quote too short")
        self.assertIn("no source", self.judge(verdict="correct", quotes=[{"paper": "9999.99999", "text": "x" * 20}]))

    def test_correct_needs_a_quote_and_wrong_needs_quote_or_not_found(self):
        self.assertEqual(self.judge(verdict="correct", quotes=[]), "correct without quote")
        self.assertEqual(self.judge(verdict="wrong", quotes=[]), "wrong without quote or not_found")
        self.assertIsNone(self.judge(verdict="wrong", quotes=[], not_found=["2301.00184"]))
        self.assertIsNone(self.judge(verdict="meta", quotes=[]))
        self.assertIsNone(self.judge(verdict="unsure"))

    def test_unknown_uid_and_verdict(self):
        self.assertEqual(llm_judge.problem({"uid": "main:i9", "verdict": "meta"}, EXPECTED), "unknown uid")
        self.assertEqual(self.judge(verdict="maybe"), "bad verdict")


class ScopeTest(unittest.TestCase):
    def test_judge_input_has_no_condition_or_verdict(self):
        # 판정자 입력에 조건 이름과 사람/코드 판정이 새지 않아야 합니다(만든 입력 파일을 직접 확인)
        batches = llm_judge.OUT / "batches"
        files = sorted(batches.glob("*.jsonl"))
        if not files:
            self.skipTest("prepare를 실행하지 않았습니다")
        for line in open(files[0], encoding="utf-8"):
            self.assertEqual(set(__import__("json").loads(line)), {"uid", "question", "type", "item", "passages"})


if __name__ == "__main__":
    unittest.main()
