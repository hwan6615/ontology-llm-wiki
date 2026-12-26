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

# QB-Norm(2112.12777)에서 줄인 것: 표 제목이 표 아래에 있어(Table 18: LSMDC가 위쪽 표의 제목),
# 모델이 아래 표(R@50, 제목은 Table 19: ActivityNet)의 값을 LSMDC 표 18의 것으로 적었습니다.
CAPTION_BELOW = """| Model | R@1 | R@5 | R@10 | MdR |
| CLIP4Clip [76] | 21.3 | 40.0 | 49.5 | 11.0 |
| CLIP4Clip (+QB-Norm) | 22.4 | 40.1 | 49.5 | 11.0 |

Table 18: LSMDC: Comparison to state of the art methods.

| Model | R@1 | R@5 | R@50 | MdR |
| CLIP4Clip [76] | 40.5 | 72.4 | 98.1 | 2.0 |
| CLIP4Clip (+QB-Norm) | 41.4 | 71.4 | 97.6 | 2.0 |

Table 19: ActivityNet: Comparison to state of the art methods.

| Model | R@1 | R@5 | R@10 | MdR |
| Ours | 30.0 | 50.0 | 60.0 | 3.0 |
| CLIP4Clip (+QB-Norm) | 41.4 | 71.4 | 97.6 | 2.0 |

Table 20: MSVD: Comparison to state of the art methods.
"""


class MovedTableTest(unittest.TestCase):
    def setUp(self):
        self.found = tables.tables(CAPTION_BELOW)

    def test_values_in_another_table_are_moved(self):
        moved = kb_build.moved_table(self.found[:2], "18", {"R@1": "41.4", "R@5": "71.4", "R@10": "97.6"})
        self.assertEqual(moved["number"], "19")
        self.assertEqual(kb_build.caption_dataset(moved["caption"]), "ActivityNet")

    def test_correct_table_is_left_alone(self):
        self.assertIsNone(kb_build.moved_table(self.found, "19", {"R@1": "41.4", "R@5": "71.4", "R@10": "97.6"}))
        self.assertIsNone(kb_build.moved_table(self.found, "18", {"R@1": "22.4", "R@5": "40.1", "R@10": "49.5"}))

    def test_ambiguous_or_missing_is_left_alone(self):
        # 값이 두 표(19, 20)에 있으면 어느 표인지 모르므로 건드리지 않습니다
        self.assertIsNone(kb_build.moved_table(self.found, "18", {"R@1": "41.4", "R@5": "71.4"}))
        self.assertIsNone(kb_build.moved_table(self.found, "18", {"R@1": "99.9", "R@5": "88.8"}))  # 어느 표에도 없음
        self.assertIsNone(kb_build.moved_table(self.found, "18", {"R@1": "41.4"}))  # R@5가 없으면 판단하지 않음

    def test_caption_dataset(self):
        self.assertEqual(kb_build.caption_dataset("Table II: We compare on MSR-VTT. More"), "We compare on MSR-VTT")
        self.assertEqual(kb_build.caption_dataset("not a caption"), "")


class FillEmptyTest(unittest.TestCase):
    """결과가 빈 논문만 다시 뽑아 채우는지(모델은 가짜로 바꿉니다)."""

    def setUp(self):
        import json
        import tempfile
        self.json = json
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "extracted").mkdir()
        (self.tmp / "parsed").mkdir()
        self.saved = (kb_build.KB, kb_build.PARSED, kb_build.reread_empty)
        kb_build.KB, kb_build.PARSED = self.tmp, self.tmp / "parsed"
        self.calls = []

        def fake(source):
            self.calls.append(source)
            return [{"where": "Table 1", "dataset": "MSR-VTT", "split": "", "direction": "text-to-video",
                     "setting": "", "R@1": 44.5, "R@5": 71.4, "R@10": 99.9}]
        kb_build.reread_empty = fake

    def tearDown(self):
        kb_build.KB, kb_build.PARSED, kb_build.reread_empty = self.saved

    def paper(self, arxiv, results, text):
        (self.tmp / "parsed" / f"{arxiv}.md").write_text(text, encoding="utf-8")
        (self.tmp / "extracted" / f"{arxiv}.json").write_text(
            self.json.dumps({"data": {"results": results}, "blanked": []}), encoding="utf-8")
        return {"arxiv_id": arxiv}

    def test_has_recall_tables(self):
        self.assertTrue(kb_build.has_recall_tables("| Method | R@1 | R@5 |\n| A | 1 | 2 |"))
        self.assertFalse(kb_build.has_recall_tables("no table here, only R1 and R5 words"))

    def test_only_empty_papers_with_a_recall_table_are_filled(self):
        table = "| Method | R@1 | R@5 | R@10 |\n| Ours | 44.5 | 71.4 | 81.6 |\n"
        row = {"where": "Table 1", "dataset": "d", "split": "", "direction": "x", "setting": "", "R@1": "1",
               "R@5": "2", "R@10": "3"}
        papers = [self.paper("1111.11111", [], table),                 # 비었고 표가 있음: 채움
                  self.paper("2222.22222", [row], table),              # 이미 결과가 있음: 그대로
                  self.paper("3333.33333", [], "no recall columns")]   # 비었지만 표가 없음: 그대로
        before = (self.tmp / "extracted" / "2222.22222.json").read_text(encoding="utf-8")
        self.assertEqual(kb_build.fill_empty(papers), [("1111.11111", 1)])
        self.assertEqual(len(self.calls), 1)
        self.assertEqual((self.tmp / "extracted" / "2222.22222.json").read_text(encoding="utf-8"), before)
        filled = self.json.loads((self.tmp / "extracted" / "1111.11111.json").read_text(encoding="utf-8"))
        self.assertEqual([r["R@1"] for r in filled["data"]["results"]], ["44.5"])
        self.assertEqual(filled["data"]["results"][0]["R@10"], "")      # 원문에 없는 99.9는 비워짐
        self.assertIn("99.9", filled["blanked"])
        self.assertEqual(filled["raw_empty_reread"][0]["R@1"], 44.5)    # 모델 원본은 그대로 남김
        self.assertEqual(self.json.loads((self.tmp / "extracted" / "3333.33333.json").read_text(encoding="utf-8"))
                         ["data"]["results"], [])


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


class CorrectionTest(unittest.TestCase):
    ROWS = [[43.6, 74.9, 84.9], [12.2, 25.9, 32.2]]

    def row(self, r1="12.2", **kw):
        return {"method": "paper:1", "paper": "1", "dataset": "MSVD", "dataset_key": "msvd", "split": "", "setting": "",
                "direction": "text-to-video", "R@1": r1, "R@5": "25.9", "R@10": "32.2", "table": "Table 2", **kw}

    def apply(self, results, **c):
        return kb_build.apply_corrections(results, c, lambda a: self.ROWS)

    def test_fix_drop_and_add(self):
        new = {k: v for k, v in self.row("43.6").items() if k not in ("method", "dataset_key")}
        out = self.apply([self.row(), self.row("9.9")],
                         fix=[{"match": {"R@1": "12.2"}, "set": {"dataset": "LSMDC", "R@10": None}}],
                         drop=[{"match": {"R@1": "9.9"}}], add=[{**new, "R@5": "74.9", "R@10": "84.9"}])
        self.assertEqual([(r["dataset_key"], r["R@1"], r.get("R@10")) for r in out],
                         [("lsmdc", "12.2", None), ("msvd", "43.6", "84.9")])

    def test_stale_or_ambiguous_match_stops(self):
        for results in ([self.row("1")], [self.row(), self.row()]):
            with self.assertRaises(ValueError):
                self.apply(results, drop=[{"match": {"R@1": "12.2"}}])

    def test_value_not_in_the_paper_stops(self):
        with self.assertRaises(ValueError):
            self.apply([self.row()], fix=[{"match": {"R@1": "12.2"}, "set": {"R@1": "43.6"}}])


class EdgeCorrections(unittest.TestCase):
    """원문과 대조한 관계 수정(kb/corrections.json의 edges)."""
    METHODS = {"paper:1": {"paper": "1"}, "ref:x": {"paper": None}}
    EDGES = [{"from": "paper:2", "to": "ref:x", "name_in_paper": "X", "evidence": "Table 4"}]

    def test_points_the_edge_to_the_paper(self):
        out = kb_build.correct_edges(self.EDGES, [{"match": {"to": "ref:x"}, "set": {"to": "paper:1", "evidence": "Table 5"}}],
                                     self.METHODS)
        self.assertEqual((out[0]["to"], out[0]["evidence"]), ("paper:1", "Table 5"))
        self.assertEqual(self.EDGES[0]["to"], "ref:x")

    def test_stale_match_or_unknown_target_stops(self):
        for c in ({"match": {"to": "ref:gone"}, "set": {"to": "paper:1"}}, {"match": {"to": "ref:x"}, "set": {"to": "paper:9"}}):
            with self.assertRaises(ValueError):
                kb_build.correct_edges(self.EDGES, [c], self.METHODS)

    def fix(self, *corrections, edges=None, source="| Y [3] | 1.0 |\nTable 4: Results. We use Y [3] here."):
        methods = {k: {**m, "aliases": []} for k, m in self.METHODS.items()}
        edges = edges or [{**self.EDGES[0], "paper": "2", "relation": "compared_with", "warning": "no citation"}]
        return kb_build.correct_edges(edges, list(corrections), methods, lambda arxiv: source), methods

    def test_drop_and_add_with_a_new_method(self):
        add = {"paper": "2", "relation": "compared_with", "to": "ref:y", "name_in_paper": "Y", "evidence": "Table 4"}
        out, methods = self.fix({"match": {"to": "ref:x"}, "drop": True},
                                {"add": add, "method": {"label": "Y", "reference": "Why Y"}})
        self.assertEqual(out, [{"from": "paper:2", "cites": [], **add}])
        self.assertEqual((methods["ref:y"]["label"], methods["ref:y"]["reference"]), ("Y", "Why Y"))

    def test_merged_edge_loses_the_warning_and_keeps_the_name(self):
        out, methods = self.fix({"match": {"to": "ref:x"}, "set": {"to": "paper:1"}, "alias": "X long"})
        self.assertNotIn("warning", out[0])
        self.assertEqual(methods["paper:1"]["aliases"], ["X long"])

    def test_added_evidence_must_be_in_the_paper(self):
        add = {"paper": "2", "relation": "builds_on", "to": "paper:1", "name_in_paper": "Y"}
        self.assertEqual(len(self.fix({"add": {**add, "evidence": 'sentence: "We use Y [3] here."'}})[0]), 2)
        for e in ('sentence: "We use Z here."', "Table 9"):
            with self.assertRaises(ValueError):
                self.fix({"add": {**add, "evidence": e}})

    def test_adding_an_existing_edge_or_method_stops(self):
        add = {"paper": "2", "relation": "compared_with", "to": "ref:x", "name_in_paper": "Y", "evidence": "Table 4"}
        for c in ({"add": add}, {"add": {**add, "to": "paper:1"}, "method": {"label": "Y"}}):
            with self.assertRaises(ValueError):
                self.fix(c)


if __name__ == "__main__":
    unittest.main()
