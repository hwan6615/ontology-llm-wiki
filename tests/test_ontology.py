"""조건 3의 스키마와 SHACL 테스트. 모델 없이 가상 데이터로 돌립니다."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import ontology  # noqa: E402


def record(fields, kind="Result", evidence="Table 1"):
    return {"kind": kind, "fields": ontology.parse_fields(fields), "evidence": evidence}


class SchemaTest(unittest.TestCase):
    def test_parse_fields(self):
        self.assertEqual(ontology.parse_fields("set=One; R@1 = 11.3; broken; empty=; r@1=9"),
                         {"set": "One", "R@1": "11.3", "r@1 (2)": "9"})

    def test_metric_value_pairs_are_all_kept(self):
        self.assertEqual(ontology.parse_fields("metric=speedup; value=3x; metric=time; value=15 hours; value=1"),
                         {"speedup": "3x", "time": "15 hours", "value": "1"})

    def test_wrapped_metrics_are_all_kept(self):
        text = "set=One; metric=R@1=11.3; metric=R@5=22.4; setting=center=7; metric=MedR"
        self.assertEqual(ontology.parse_fields(text),
                         {"set": "One", "R@1": "11.3", "R@5": "22.4", "setting": "center=7", "metric": "MedR"})

    def test_names_are_promoted_after_two_papers(self):
        schema = ontology.empty_schema()
        self.assertEqual(ontology.register(schema, [record("set=One")], "p1", []), [])
        events = ontology.register(schema, [record("set=Two; extra=x")], "p2", [])
        self.assertEqual(sorted((e["what"], e["name"]) for e in events), [("fields", "set"), ("kinds", "Result")])
        graph = ontology.schema_graph(schema)
        self.assertIn((ontology.uri("p", "set"), ontology.RDF.type, ontology.OWL.DatatypeProperty), graph)
        self.assertNotIn((ontology.uri("p", "extra"), ontology.RDF.type, ontology.OWL.DatatypeProperty), graph)

    def test_mapping_is_applied_and_remembered(self):
        schema = ontology.empty_schema()
        ontology.register(schema, [record("direction=t2v")], "p1", [])
        records, events = ontology.canonicalize(schema, [record("task direction=t2v")], {},
                                                {"task direction": "direction"}, [])
        self.assertEqual(list(records[0]["fields"]), ["direction"])
        ontology.register(schema, records, "p2", events)
        again, more = ontology.canonicalize(schema, [record("task direction=v2t")], {}, {}, [])
        self.assertEqual((list(again[0]["fields"]), more), (["direction"], []))

    def test_unsafe_mappings_are_rejected(self):
        schema = ontology.empty_schema()
        ontology.register(schema, [record("R@5=1.0; split=full")], "p1", [])
        records, events = ontology.canonicalize(schema, [record("R@1=2.0; set=One")], {},
                                                {"R@1": "R@5", "set": "split"},
                                                [record("set=One; split=full")])
        self.assertEqual(list(records[0]["fields"]), ["R@1", "set"])
        self.assertEqual({e["event"] for e in events}, {"mapping_rejected"})


class ShapeTest(unittest.TestCase):
    def test_evidence_is_always_required(self):
        found = ontology.violations([record("a=1"), record("a=1", evidence="")], [])
        self.assertEqual(found, {1: (["evidence is missing"], [])})

    def test_constraints_come_from_history(self):
        history = [{**record(f"R@1={i}.5; set=One"), "paper": f"p{i % 2}"} for i in range(ontology.SHAPE_MIN)]
        one_paper = [{**r, "paper": "p0"} for r in history]
        self.assertEqual(ontology.constraints(one_paper), {"numeric": set(), "required": {}})
        good, bad_number, missing = record("R@1=3.1; set=One"), record("R@1=high; set=One"), record("R@1=3.1")
        found = ontology.violations([good, bad_number, missing], history)
        self.assertEqual(sorted(found), [1, 2])
        self.assertEqual(found[1], (['"R@1" must be a plain number'], []))
        self.assertEqual(found[2], ([], ['"set" is missing']))  # 필수 속성은 경고

    def test_no_constraints_before_enough_data(self):
        self.assertEqual(ontology.violations([record("R@1=high")], [record("R@1=1.0")] * 3), {})

    def test_render_and_graph_keep_values(self):
        records = [record("set=One; R@1=11.30")]
        self.assertIn("R@1=11.30", ontology.render("T", "1", "M", [], records))
        graph = ontology.paper_graph("2101.00001", "T", "M", records)
        self.assertEqual(len(list(graph.subjects(ontology.RDF.type, ontology.PWA.Record))), 1)


if __name__ == "__main__":
    unittest.main()
