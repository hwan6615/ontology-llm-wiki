"""RAG의 조각 나누기와 검색 테스트. 모델 없이 가상 데이터로 돌립니다."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from rag import TABLE_CHARS, Index, chunk_paper, split_table  # noqa: E402

ROWS_A = "| Method | R@1 |\n| AlphaA | 11.0 |"
ROWS_B = "| Method | R@1 |\n| AlphaB | 22.0 |"


def tables_of(text: str) -> list:
    return [c["text"] for c in chunk_paper("p", "T", text) if "| Method" in c["text"]]


class ChunkTest(unittest.TestCase):
    def test_caption_before_table(self):
        found = tables_of(f"## Results\nTable 1: on SetOne\n\n{ROWS_A}\n\nTable 2: on SetTwo\n\n{ROWS_B}\n\nText.\n")
        self.assertTrue("SetOne" in found[0] and "AlphaA" in found[0])
        self.assertTrue("SetTwo" in found[1] and "AlphaB" in found[1])

    def test_caption_after_table(self):
        found = tables_of(f"## Results\n{ROWS_A}\n\nTable 1: on SetOne\n\n{ROWS_B}\n\nTable 2: on SetTwo\n")
        self.assertTrue("SetOne" in found[0] and "AlphaA" in found[0] and "SetTwo" not in found[0])
        self.assertTrue("SetTwo" in found[1] and "AlphaB" in found[1])

    def test_nothing_lost_and_labelled(self):
        text = "# T\n## Intro\n" + "\n".join(f"sentence {i} " + "x" * 100 for i in range(60))
        chunks = chunk_paper("p", "T", text)
        self.assertGreater(len(chunks), 2)
        self.assertTrue(all(c["text"].startswith("[T] Intro\n") for c in chunks))
        joined = "\n".join(c["text"] for c in chunks)
        self.assertTrue(all(f"sentence {i} " in joined for i in range(60)))

    def test_large_table_repeats_header(self):
        table = "Table 1: big\n| Method | R@1 |\n" + "\n".join(f"| m{i} | {i}.0 |" for i in range(600))
        parts = split_table(table)
        self.assertGreater(len(parts), 1)
        self.assertTrue(all("Table 1: big" in p and "| Method |" in p for p in parts))
        self.assertTrue(all(len(p) <= TABLE_CHARS for p in parts))
        self.assertTrue(all(f"| m{i} |" in "".join(parts) for i in range(600)))


class SearchTest(unittest.TestCase):
    def test_bm25_and_paper_filter(self):
        chunks = [{"id": str(i), "paper": p, "section": "", "text": t} for i, (p, t) in enumerate(
            [("a", "results on SetOne R@1"), ("a", "method overview"), ("b", "results on SetOne R@1")])]
        index = Index(chunks)
        self.assertEqual(index.search("SetOne R@1", 1, paper="a")[0]["id"], "0")
        self.assertEqual({c["paper"] for c in index.search("SetOne", 3, paper="b")}, {"b"})


if __name__ == "__main__":
    unittest.main()
