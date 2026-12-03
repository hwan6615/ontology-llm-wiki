import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import human_eval  # noqa: E402


class ItemsTest(unittest.TestCase):
    def test_list_answer(self):
        answer = ("The following papers compare against ClipBERT:\n\n*   **Cap4Video** (2301.00184) [1, W2]\n"
                  "*   VindLU (2212.05051) [3]\n\nNote that these use different splits [1].\n\nSources\n[1] x")
        self.assertEqual(human_eval.items_of(answer),
                         ["Cap4Video (2301.00184)", "VindLU (2212.05051)", "Note that these use different splits."])

    def test_prose_answer(self):
        answer = "CenterCLIP builds on CLIP4Clip [1]. It clusters visual tokens [W1]. (It is cheaper.) [2]"
        self.assertEqual(human_eval.items_of(answer),
                         ["CenterCLIP builds on CLIP4Clip.", "It clusters visual tokens.", "(It is cheaper.)"])

    def test_rag_title_with_excerpt_ids(self):
        answer = "Papers:\n1. [X-Pool: Cross-Modal Language-Video Attention] (Excerpt [4], [9])"
        self.assertEqual(human_eval.items_of(answer), ["X-Pool: Cross-Modal Language-Video Attention"])

    def test_inline_list(self):
        answer = ("The following papers compare against HERO: S3MA (2302.09473) [1], COTS (2204.07441) [5], and "
                  "Frozen in Time (2104.00650) [7]. The evidence is in their tables [1].")
        self.assertEqual(human_eval.items_of(answer), ["S3MA (2302.09473)", "COTS (2204.07441)",
                                                       "Frozen in Time (2104.00650)", "The evidence is in their tables."])
        self.assertEqual(human_eval.items_of("CLIP4clip [2, 3], XCLIP [2], DRL [4, 6]"), ["CLIP4clip", "XCLIP", "DRL"])
        # 인용이 하나면 나누지 않습니다
        self.assertEqual(human_eval.items_of("It uses A, B, and C for training [1]."), ["It uses A, B, and C for training."])

    def test_name_list_with_citations_at_the_end(self):
        answer = ("Cap4Video compares against the following baselines: Frozen in Time, CLIP4Clip, Querybank "
                  "Normalisation, CE, and Zero-shot Video Captioning [1][2][3][4][5]")
        self.assertEqual(human_eval.items_of(answer), ["Frozen in Time", "CLIP4Clip", "Querybank Normalisation", "CE",
                                                       "Zero-shot Video Captioning"])
        # 짧은 나열(3개 이하)이나 긴 원소가 있는 설명 문장은 나누지 않습니다
        self.assertEqual(len(human_eval.items_of("It has three parts: A encoder, B decoder, and C head [1].")), 1)
        self.assertEqual(len(human_eval.items_of("not comparable: as reported (27 rows, best 41.4), zero-shot "
                                                 "(1 rows, best 16.6) [8].")), 1)   # 괄호 안 쉼표
        self.assertEqual(len(human_eval.items_of(
            "It uses captions for: augmenting the training pairs with new text, fusion, ranking, and pooling [1]")), 1)

    def test_code_blocks_are_not_items(self):
        # 실제 블록은 kb_ask가 만든 것을 씁니다(형식이 바뀌어도 테스트가 따라가게)
        import kb_ask
        rows = [{"method": "A", "split": "1k-A", "R@1": 43.4, "evidence": "1111.11111 Table 1",
                 "role": "the asked method (reference)"}]
        answer = kb_ask.with_reference("* **VLAB** (2305.13167): 50.0 [2]\n\nSources\n[2] VLAB", rows, "R@1")
        answer = kb_ask.flag_unsupported(answer, {}, {"2": '{"method": "VLAB", "R@1": 49.0}'})
        self.assertEqual(answer.count("added by code"), 2)   # 기준값 블록과 근거 점검 블록
        self.assertEqual(human_eval.items_of(answer), ["VLAB (2305.13167): 50.0"])

    def test_do_not_know(self):
        self.assertEqual(human_eval.items_of("I do not know based on the given material."), [])
        self.assertEqual(human_eval.items_of(None), [])


class CodeJudgeTest(unittest.TestCase):
    def setUp(self):
        self.saved = human_eval.table_rows
        rows = ["| CE [21] | 15.6 | 40.9 |", "| Sum | 43.8 | 71.5 |", "| TT-CE+ (Croitoru et al., 2021) | 29.6 |",
                "| CLIP4Clip-MeanP (ViT-B/32) (Luo et al., 2021) | 43.1 |"]
        human_eval.table_rows = lambda paper: [(human_eval.tables.cells(r)[0], r) for r in rows]

    def tearDown(self):
        human_eval.table_rows = self.saved

    def test_cited_rows_only(self):
        self.assertTrue(human_eval.row_named("p", "CE", cited=True))
        # 논문 자신의 ablation 변형(인용 없음)은 비교 대상이 아닙니다
        self.assertIsNone(human_eval.row_named("p", "Sum", cited=True))
        self.assertTrue(human_eval.row_named("p", "Sum"))

    def test_name_boundary(self):
        self.assertIsNone(human_eval.row_named("p", "TT-CE"))  # TT-CE와 TT-CE+는 다른 이름
        self.assertTrue(human_eval.row_named("p", "CLIP4Clip", cited=True))

    def test_bare(self):
        self.assertTrue(human_eval.bare("DiffusionRet (2303.09867)", "DiffusionRet"))
        self.assertTrue(human_eval.bare("MMT", "MMT"))
        self.assertFalse(human_eval.bare("CLIP4Clip (which only utilizes video-sentence alignment).", "CLIP4Clip"))
        self.assertFalse(human_eval.bare("MMT achieves 26.6", "MMT"))


if __name__ == "__main__":
    unittest.main()
