import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import human_eval as h  # noqa: E402
import wiki_ask  # noqa: E402


class SearchTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        (root / "papers").mkdir()
        (root / "entities").mkdir()
        (root / "papers" / "2001.00001.md").write_text(
            "# Paper A\n\n## Results\n| Method | R@1 |\n| :--- | :--- |\n| CLIP4Clip | 44.5 |\n| CLIP | 30.0 |\n"
            "\n## Linked pages\nCLIP4Clip is linked here\n", encoding="utf-8")
        (root / "papers" / "2001.00002.md").write_text("# Paper B\n\nNothing relevant, only CLIP4Clip-v2 variant.\n",
                                                       encoding="utf-8")
        (root / "entities" / "CLIP4Clip.md").write_text("# CLIP4Clip\n\n## From [[Paper A]]\n- uses CLIP4Clip\n",
                                                        encoding="utf-8")
        (root / "index.json").write_text(json.dumps({"papers": {"Paper A": "papers/2001.00001.md",
                                                                "Paper B": "papers/2001.00002.md"}}), encoding="utf-8")
        (root / "index.md").write_text("# Index\n", encoding="utf-8")
        wiki_ask._CACHE.clear()
        patcher = mock.patch.object(wiki_ask, "WIKI", root)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(wiki_ask._CACHE.clear)

    def test_finds_lines_with_section_and_skips_noise(self):
        found = wiki_ask.search(["CLIP4Clip"], skip=set())
        # 표의 구분선과 '링크 목록' 절(page_body가 뗌)은 줄에 들지 않습니다
        self.assertEqual(found["2001.00001"], [("Results", "| CLIP4Clip | 44.5 |")])
        self.assertEqual(found["entity CLIP4Clip"], [("From [[Paper A]]", "- uses CLIP4Clip")])

    def test_word_boundary_and_skip(self):
        # CLIP은 CLIP4Clip의 앞부분이어도 이름 하나로 세지 않습니다(CLIP4Clip 줄은 걸리지 않음)
        found = wiki_ask.search(["CLIP"], skip=set())
        self.assertEqual(found["2001.00001"], [("Results", "| CLIP | 30.0 |")])
        # 이미 읽기로 고른 페이지는 검색 결과에서 뺍니다
        found = wiki_ask.search(["CLIP4Clip"], skip={"2001.00001"})
        self.assertNotIn("2001.00001", found)
        self.assertEqual(wiki_ask.search([], skip=set()), {})


class ReportAndExtendTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        old = h.DIR
        h.DIR = self.dir
        self.addCleanup(lambda: setattr(h, "DIR", old))

    def write(self, name, rows):
        (self.dir / name).write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")

    def item(self, n, conditions, key, **extra):
        return {"id": f"i{n}", "question_id": "m01", "question": "Q?", "texts": [f"T{n}"], "text": f"T{n}",
                "conditions": conditions, "key": key, "passages": [], **extra}

    def test_report_only_keeps_old_numbers_when_wiki_is_added(self):
        items = [self.item(1, ["kb", "rag"], "a"), self.item(2, ["kb"], "b"), self.item(3, ["rag"], "c"),
                 self.item(4, ["wiki"], "d", added_by="wiki"), self.item(5, ["kb", "wiki"], "e")]
        (self.dir / "items.json").write_text(json.dumps(items), encoding="utf-8")
        self.write("questions.jsonl", [{"id": "m01", "type": "relation"}])
        self.write("answers.jsonl", [{"id": "m01", "condition": c, "answer": "x", "seconds": 1} for c in ("kb", "rag")])
        self.write("answers_wiki.jsonl", [{"id": "m01", "condition": "wiki", "answer": "x", "seconds": 1}])
        done = {f"i{n}": {"verdict": "correct", "seconds": 0} for n in range(1, 6)}
        before = h.report(done, self.dir / "r1.json", {"m01"}, quiet=True, only=("kb", "rag"))
        self.assertEqual(before["conditions"]["kb"]["recall"], round(3 / 4, 3))  # 풀: i1, i2, i3, i5 (wiki만의 i4 제외)
        with_wiki = h.report(done, self.dir / "r2.json", {"m01"}, quiet=True, only=("kb", "rag", "wiki"))
        self.assertEqual(with_wiki["conditions"]["kb"]["recall"], round(3 / 5, 3))  # 풀에 i4가 더해져 분모가 커짐
        self.assertEqual(with_wiki["conditions"]["wiki"]["items"], 2)
        self.assertNotIn("wiki", before["conditions"])

    def test_extend_joins_by_key_keeps_ids_and_is_repeatable(self):
        items = [self.item(1, ["kb"], "x|1.5"), self.item(2, ["rag"], "other")]
        (self.dir / "items.json").write_text(json.dumps(items), encoding="utf-8")
        self.write("questions.jsonl", [{"id": "m01", "type": "relation"}])
        self.write("answers_wiki.jsonl", [{"id": "m01", "condition": "wiki", "question": "Q?",
                                           "answer": "- Alpha reached 1.5\n- Beta reached 2.5\n- Beta also reached 2.5 [W1]"}])

        class FakeKB:
            def method(self, name):
                return None

        with mock.patch.object(h.kb_ask, "KnowledgeBase", FakeKB), \
                mock.patch.object(h, "item_key", lambda kb, text: "x|1.5" if "1.5" in text else "new|" + text[-3:]), \
                mock.patch.object(h, "passages", lambda *a: []):
            h.extend_items()
            first = json.loads((self.dir / "items.json").read_text(encoding="utf-8"))
            h.extend_items()  # 두 번 실행해도 같은 결과
            second = json.loads((self.dir / "items.json").read_text(encoding="utf-8"))
        self.assertEqual(first, second)
        self.assertEqual([i["id"] for i in first], ["i1", "i2", "i3"])  # 기존 번호는 그대로, 새 항목은 i3
        self.assertEqual(first[0]["conditions"], ["kb", "wiki"])
        self.assertEqual(first[2]["conditions"], ["wiki"])
        self.assertEqual(first[2]["added_by"], "wiki")
        self.assertEqual(len(first[2]["texts"]), 2)  # 같은 새 항목에 합쳐진 두 문장
        base = json.loads((self.dir / "items_base.json").read_text(encoding="utf-8"))
        self.assertEqual([i["conditions"] for i in base], [["kb"], ["rag"]])


if __name__ == "__main__":
    unittest.main()
