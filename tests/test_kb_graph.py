import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import kb_graph  # noqa: E402


class FakeKB:
    kb = {"methods": {"ssb": {"aliases": ["Support-set Bottleneck", "SSB"], "paper": None}}}

    def method(self, name):
        return "ssb" if name else None

    def label(self, mid):
        return "Support-set Bottleneck"


RELATION_ROWS = [
    {"relation": "X-Pool (2203.15086) compared with Support-set Bottleneck", "method": "X-Pool (2203.15086)",
     "paper": "2203.15086", "evidence": ["2203.15086 Table 1 (written as SSB)"]},
    {"relation": "CLIP4Clip (2104.08860) compared with Support-set Bottleneck", "method": "CLIP4Clip (2104.08860)",
     "paper": "2104.08860", "evidence": ["2104.08860 Table 2 (written as Support-set Bottleneck)"]},
]


class RelationGraphTest(unittest.TestCase):
    def setUp(self):
        plan = {"tool": "papers_using_method_as_baseline", "method": "SSB"}
        self.g = kb_graph.answer_graph(FakeKB(), plan, RELATION_ROWS, ["2"])

    def test_incoming_edges_point_to_the_asked_method(self):
        self.assertEqual([n["id"] for n in self.g["right"]], ["c"])
        self.assertEqual({(e["from"], e["to"]) for e in self.g["edges"]}, {("n1", "c"), ("n2", "c")})
        # 논문 번호 순(2104 다음 2203)
        self.assertEqual([n["label"] for n in self.g["left"]], ["CLIP4Clip", "X-Pool"])

    def test_other_written_name_and_citation(self):
        by_row = {e["row"]: e for e in self.g["edges"]}
        self.assertEqual(by_row["1"]["label"], "[1] as SSB")   # 다른 이름으로 쓰인 것을 선에 적습니다
        self.assertEqual(by_row["2"]["label"], "[2]")          # 같은 이름이면 적지 않습니다
        self.assertEqual((by_row["1"]["cited"], by_row["2"]["cited"]), (False, True))

    def test_outgoing_puts_the_asked_method_on_the_left(self):
        g = kb_graph.answer_graph(FakeKB(), {"tool": "baselines_of_method", "method": "SSB"}, RELATION_ROWS, [])
        self.assertEqual([n["id"] for n in g["left"]], ["c"])
        self.assertTrue(all(e["from"] == "c" for e in g["edges"]))

    def test_svg_has_clickable_rows_and_escapes(self):
        rows = [dict(RELATION_ROWS[0], method="A<b> (2203.15086)")]
        out = kb_graph.svg(kb_graph.answer_graph(FakeKB(), {"tool": "papers_using_method_as_baseline",
                                                            "method": "SSB"}, rows, ["1"]))
        self.assertIn('class="edge cited" data-id="1"', out)
        self.assertIn("A&lt;b&gt;", out)
        self.assertNotIn("<b>", out)
        self.assertEqual(out.count("<svg"), 1)


class ResultGraphTest(unittest.TestCase):
    def test_rows_grouped_by_split(self):
        rows = [{"method": "CLIP4Clip (2104.08860)", "paper": "2104.08860", "dataset": "msrvtt", "R@1": 44.5,
                 "split_group": "1k-A", "role": "the asked method (reference)"},
                {"method": "X-Pool (2203.15086)", "paper": "2203.15086", "dataset": "msrvtt", "R@1": 46.9,
                 "split_group": "1k-A"},
                {"method": "VLAB (2305.13167)", "paper": "2305.13167", "dataset": "msrvtt", "R@1": None, "R@5": 70.1}]
        g = kb_graph.answer_graph(None, {"tool": "higher_than", "metric": "R@1"}, rows, ["2"])
        self.assertEqual([n["label"] for n in g["right"]], ["msrvtt: 1k-A", "msrvtt: split as reported"])
        self.assertEqual([n["role"] for n in g["left"]], ["asked", "", ""])
        self.assertEqual([e["label"] for e in g["edges"]], ["[1] R@1 44.5", "[2] R@1 46.9", "[3] R@5 70.1"])
        out = kb_graph.svg(g)
        self.assertEqual(len(re.findall(r'class="line"', out)), 3)   # 선 3개, 글자는 선 위에 따로
        self.assertEqual(len(re.findall(r'class="elabel"', out)), 3)

    def test_rows_sorted_by_split_group(self):
        rows = [{"method": f"M{i}", "dataset": "d", "R@1": 50.0 - i, "split_group": g}
                for i, g in enumerate(["1k-A", "full", "1k-A", "full"])]
        g = kb_graph.answer_graph(None, {"tool": "best", "metric": "R@1"}, rows, [])
        self.assertEqual([n["label"] for n in g["left"]], ["M0", "M2", "M1", "M3"])

    def test_nothing_to_draw(self):
        self.assertIsNone(kb_graph.answer_graph(None, {"tool": "best"}, [], []))
        self.assertEqual(kb_graph.svg(None), "")


class OverviewTest(unittest.TestCase):
    KB = {"papers": {"2101.00001": {"method": "paper:2101.00001"}, "2201.00002": {"method": "paper:2201.00002"},
                     "2301.00003": {"method": "paper:2301.00003", "title": "Third"}},
          "methods": {"paper:2101.00001": {"label": "A<1>"}, "paper:2201.00002": {"label": "B"}},
          "edges": [
              {"from": "paper:2201.00002", "to": "paper:2101.00001", "relation": "compared_with"},
              {"from": "paper:2201.00002", "to": "paper:2101.00001", "relation": "compared_with"},  # 같은 쌍
              {"from": "paper:2301.00003", "to": "paper:2101.00001", "relation": "compared_with"},
              {"from": "paper:2301.00003", "to": "paper:2201.00002", "relation": "compared_with",
               "warning": "no citation"},                                                       # 인용 없는 행
              {"from": "paper:2301.00003", "to": "paper:2201.00002", "relation": "builds_on"},    # 다른 관계
              {"from": "paper:2301.00003", "to": "ref:x", "relation": "compared_with"}]}          # 코퍼스 밖

    def test_edges(self):
        self.assertEqual(kb_graph.overview_edges(self.KB),
                         [("2201.00002", "2101.00001"), ("2301.00003", "2101.00001")])

    def test_svg(self):
        out = kb_graph.overview_svg(self.KB)
        self.assertEqual(out.count('class="arc"'), 2)
        self.assertIn("A&lt;1&gt;", out)
        self.assertIn("Third", out)                   # 방법 라벨이 없으면 제목
        self.assertIn("2101.00001 (2)", out)          # 비교 대상이 된 수
        self.assertEqual([t for t in ("2021", "2022", "2023") if f">{t}<" in out], ["2021", "2022", "2023"])


if __name__ == "__main__":
    unittest.main()
