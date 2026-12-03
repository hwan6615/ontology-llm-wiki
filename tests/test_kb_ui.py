import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import kb_ui  # noqa: E402


class RefsTest(unittest.TestCase):
    def test_table_refs_from_source_line(self):
        line = ("CLIP2Video (2106.11097) compared with CLIP4Clip (2104.08860): 2106.11097 Table 1 (written as Mean "
                "Pooling); 2106.11097 Table 1 (written as Temporal Transformer); 2106.11097 Table 3 (written as X)")
        self.assertEqual(kb_ui.refs_of(line), [{"paper": "2106.11097", "table": "1"},
                                               {"paper": "2106.11097", "table": "3"}])

    def test_code_read_table_and_sentence(self):
        self.assertEqual(kb_ui.refs_of("VindLU: 2212.05051 Table 4 (read by code)"),
                         [{"paper": "2212.05051", "table": "4"}])
        self.assertEqual(kb_ui.refs_of('X-Pool builds on CLIP: 2203.15086 sentence: "We bootstrap from CLIP"'), [])


if __name__ == "__main__":
    unittest.main()
