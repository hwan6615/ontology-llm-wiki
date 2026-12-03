"""조건 3의 SHACL 수정 루프 테스트. 모델 호출은 가짜로 바꿉니다."""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import lint  # noqa: E402
import onto  # noqa: E402


def bad(i):
    return {"kind": "Result", "fields": {"n": str(i)}, "evidence": ""}  # 근거가 없어 위반


def reply(records):
    return {"records": [{"kind": "Result", "fields": f"n={r}", "evidence": "Table 1"} for r in records]}


def history():
    return [{"kind": "Result", "fields": {"score": "1.5", "set": "One"}, "evidence": "T", "paper": f"p{i % 2}"}
            for i in range(20)]


class SeverityTest(unittest.TestCase):
    def test_missing_property_is_kept_with_a_warning_and_not_re_extracted(self):
        record = {"kind": "Result", "fields": {"score": "2.5"}, "evidence": "Table 1"}
        with mock.patch.object(lint, "ask", side_effect=AssertionError("must not be called")):
            good, rejected, initial = onto.repair([record], history(), "rules", "")
        self.assertEqual((good[0]["warnings"], rejected, initial), (['"set" is missing'], [], 0))

    def test_unfixed_number_error_is_kept_with_a_warning(self):
        record = {"kind": "Result", "fields": {"score": "high", "set": "One"}, "evidence": "Table 1"}
        same = {"records": [{"kind": "Result", "fields": "score=high; set=One", "evidence": "Table 1"}]}
        with mock.patch.object(lint, "ask", return_value=same):
            good, rejected, initial = onto.repair([record], history(), "rules", "")
        self.assertEqual((good[0]["warnings"], rejected, initial), (['"score" must be a plain number'], [], 1))


class UnparsedTest(unittest.TestCase):
    def test_counts_fields_the_parser_drops(self):
        kept = [{"fields": "set=One; set=Two; set=Two; metric=R@1=1.5; metric=R@5; value=2.5; empty=;"}]
        self.assertEqual(onto.unparsed_fields(kept), 0)
        self.assertEqual(onto.unparsed_fields([{"fields": "set=One; free text; #=3"}]), 2)


class BlankTest(unittest.TestCase):
    def test_unverified_numbers_with_units_are_dropped(self):
        records = [{"fields": {"R@1": "45.6%", "R@10": "82.9%", "note": "up 82.9 points", "split": "1k-A"}}]
        onto.drop_unverified(records, {"82.9"})
        self.assertEqual(records[0]["fields"], {"R@1": "45.6%", "split": "1k-A"})


class RepairTest(unittest.TestCase):
    def test_records_beyond_one_batch_are_not_lost(self):
        records = [bad(i) for i in range(onto.REPAIR_BATCH + 5)]
        with mock.patch.object(lint, "ask", side_effect=[reply(range(onto.REPAIR_BATCH)), reply(range(5))]):
            good, rejected, initial = onto.repair(records, [], "rules", "source 1 2 3")
        self.assertEqual((len(good), len(rejected), initial), (len(records), 0, len(records)))

    def test_records_the_model_leaves_out_are_quarantined(self):
        with mock.patch.object(lint, "ask", return_value=reply([0])):
            good, rejected, _ = onto.repair([bad(0), bad(1), bad(2)], [], "rules", "")
        self.assertEqual((len(good), len(rejected)), (1, 2))

    def test_failed_calls_keep_records_in_quarantine(self):
        with mock.patch.object(lint, "ask", side_effect=RuntimeError("too long")):
            good, rejected, initial = onto.repair([bad(0), bad(1)], [], "rules", "")
        self.assertEqual((good, len(rejected), initial), ([], 2, 2))


if __name__ == "__main__":
    unittest.main()
