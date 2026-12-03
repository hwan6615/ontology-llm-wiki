"""위키의 엔티티 병합과 파일 이름 테스트. 모델 없이 가상 데이터로 돌립니다."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from wiki import merge, slug  # noqa: E402


def item(name, aliases=(), evidence="Table 1"):
    return {"name": name, "type": "Method", "aliases": list(aliases),
            "facts": [{"text": "fact", "evidence": evidence}]}


class WikiTest(unittest.TestCase):
    def test_alias_merges_into_one_page(self):
        entities = {}
        merge(entities, [item("Alpha Net", ["AN"])], {"title": "P1"})
        merge(entities, [item("an")], {"title": "P2"})
        self.assertEqual(len(entities), 1)
        self.assertEqual([f["paper"] for f in next(iter(entities.values()))["facts"]], ["P1", "P2"])

    def test_generic_names_do_not_merge_methods(self):
        entities = {}
        merge(entities, [item("AlphaNet", ["(Ours)"])], {"title": "P1"})
        merge(entities, [item("BetaNet", ["Ours"]), item("(ours)")], {"title": "P2"})
        self.assertEqual(sorted(e["name"] for e in entities.values()), ["AlphaNet", "BetaNet"])

    def test_bad_alias_does_not_capture_another_page(self):
        entities = {}
        merge(entities, [item("SetOne"), item("SetTwo")], {"title": "P1"})
        merge(entities, [item("SetOne", ["SetTwo"])], {"title": "P2"})
        merge(entities, [item("SetTwo")], {"title": "P3"})
        by_name = {e["name"]: e for e in entities.values()}
        self.assertEqual(by_name["SetOne"]["aliases"], [])
        self.assertEqual([f["paper"] for f in by_name["SetOne"]["facts"]], ["P1", "P2"])
        self.assertEqual([f["paper"] for f in by_name["SetTwo"]["facts"]], ["P1", "P3"])

    def test_alias_of_another_page_is_not_shared(self):
        entities = {}
        merge(entities, [item("Alpha", ["AL"])], {"title": "P1"})
        merge(entities, [item("Beta", ["AL"])], {"title": "P2"})
        self.assertEqual({e["name"]: e["aliases"] for e in entities.values()}, {"Alpha": ["AL"], "Beta": []})

    def test_fact_without_evidence_is_dropped(self):
        entities = {}
        merge(entities, [item("AlphaNet", evidence=" ")], {"title": "P1"})
        self.assertEqual(next(iter(entities.values()))["facts"], [])

    def test_slug_is_a_safe_file_name(self):
        for name in ("$\\Lambda_{avg}$", "R@1", "AUX", "con.v2", "...", "x" * 200):
            result = slug(name)
            self.assertRegex(result, r"^[A-Za-z0-9._-]{1,65}$")
            self.assertNotIn(result.split(".")[0].lower(), {"aux", "con"})


if __name__ == "__main__":
    unittest.main()
