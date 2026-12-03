import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import tables  # noqa: E402
import kb_build  # noqa: E402
from kb_build import canonical_dataset, column_problem, line_numbers, row_problem  # noqa: E402

VINDLU = "| 25M | 82 | 46.5 | 71.5 | 80.4 | 66.1 | 61.2 | 85.8 | 91.0 | 79.3 |"
LAFF = "| LAFF-ml | 29.1 | 54.9 | 65.8 | | 45.4 | 76.0 | 84.6 |\nTGIF reported 45.2 elsewhere"


class RowCheckTest(unittest.TestCase):
    def test_adjacent_metrics_pass(self):
        self.assertIsNone(row_problem([46.5, 71.5, 80.4], line_numbers(VINDLU)))

    def test_single_metric_is_rejected(self):  # 평균 열을 R@1로 읽은 경우
        self.assertEqual(row_problem([79.3, None, None], line_numbers(VINDLU)), "only one metric")

    def test_misread_value_is_rejected(self):
        self.assertIsNotNone(row_problem([45.2, 76.0, 84.6], line_numbers(LAFF)))

    def test_missing_r10_and_plain_text_table(self):
        rows = line_numbers("Ours+B/16+DSL 55.0 80.4 86.8 1.0 10.3")  # PDF에서 온 한 줄 표
        self.assertIsNone(row_problem([55.0, 80.4, None], rows))

    def test_deviation_is_ignored(self):
        self.assertIsNone(row_problem([46.5, 74.3, 83.3], line_numbers("| full | 46.5±0.8 | 74.3 | 83.3 |")))


class DatasetTest(unittest.TestCase):
    def test_split_suffix_merges_but_other_task_does_not(self):
        known = {"msrvtt", "msrvtt1ka", "msrvttqa"}
        self.assertEqual(canonical_dataset("msrvtt1ka", known), "msrvtt")
        self.assertEqual(canonical_dataset("msrvttqa", known), "msrvttqa")


# 2211.11427 표 1에서 줄인 것: MSR-VTT는 R@10, ActivityNet은 R@50
ANET = """Table 4: Results on MSR-VTT and ActivityNet.

| Methods | MSR-VTT | ActivityNet |
| | R@1 | R@5 | R@10 | R@1 | R@5 | R@50 |
| Ours | 44.5 | 71.4 | 81.6 | 40.5 | 72.4 | 98.1 |
"""
MSRVTT = """Table 1: Results on MSR-VTT.

| Methods | R@1 | R@5 | R@10 | MdR |
| Ours | 44.5 | 71.4 | 81.6 | 2.0 |
"""


class ColumnCheckTest(unittest.TestCase):
    def test_r50_read_as_r10(self):
        rows = tables.read(ANET, "4", {"activitynet"})
        self.assertEqual(column_problem({"R@1": "40.5", "R@5": "72.4", "R@10": "98.1"}, rows),
                         ("no R@10 column", None))

    def test_matching_and_differing_r10(self):
        rows = tables.read(MSRVTT, "1", {"msrvtt"})
        self.assertIsNone(column_problem({"R@1": "44.5", "R@5": "71.4", "R@10": "81.6"}, rows))
        self.assertEqual(column_problem({"R@1": "44.5", "R@5": "71.4", "R@10": "2"}, rows), ("R@10 differs", 81.6))
        self.assertIsNone(column_problem({"R@1": "10.0", "R@5": "20.0", "R@10": "30.0"}, rows))  # 같은 행 없음

class ComparisonFilterTest(unittest.TestCase):
    def edge(self, name, to, table, cites=(), paper="1111.11111"):
        return {"from": f"paper:{paper}", "relation": "compared_with", "to": to, "name_in_paper": name,
                "paper": paper, "evidence": f"Table {table}", "cites": list(cites)}

    def test_filter(self):
        methods = {"paper:1111.11111": {"label": "MyNet", "aliases": [], "paper": "1111.11111"}}
        edges = [self.edge("CE", "ref:ce", 1, [3]),              # 인용 있음: 남김
                 self.edge("Top-1", "name:top1", 1),             # 외부 방법과 섞인 표의 인용 없는 행: 경고
                 self.edge("MyNet (ViT-B/16)", "name:mynetb16", 1),  # 자기 변형: 제외
                 self.edge("Baseline", "name:baseline", 1),      # 일반 표현: 제외
                 self.edge("DP", "name:dp", 4), self.edge("MLP", "name:mlp", 4),  # 외부 방법이 없는 표: 제외
                 {"from": "paper:1111.11111", "relation": "builds_on", "to": "name:dp", "name_in_paper": "DP",
                  "paper": "1111.11111", "evidence": "sentence", "cites": []}]  # 기반 관계는 건드리지 않음
        kept, dropped = kb_build.filter_comparisons(edges, methods)
        self.assertEqual([(e["name_in_paper"], bool(e.get("warning"))) for e in kept],
                         [("CE", False), ("Top-1", True), ("DP", False)])
        self.assertEqual(sorted(d["name_in_paper"] for d in dropped), ["Baseline", "DP", "MLP", "MyNet (ViT-B/16)"])


if __name__ == "__main__":
    unittest.main()
