"""본 측정 절차와 이어서 실행의 테스트. 모델 없이 돌립니다."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import answer  # noqa: E402
import measure  # noqa: E402
import stages  # noqa: E402


class PlanTest(unittest.TestCase):
    def test_order_and_unique_names(self):
        plan = measure.steps("build", "after")
        names = [n for _, n, _, _ in plan]
        self.assertEqual(len(names), len(set(names)))
        self.assertLess(names.index("wiki_build"), names.index("wiki_ingest_after"))
        self.assertLess(names.index("onto_build_strict"), names.index("onto_ingest_after"))
        self.assertEqual([c for c, _, _, _ in plan], sorted(c for c, _, _, _ in plan))

    def test_after_stage_extends_build(self):
        build = [p["arxiv_id"] for p in stages.papers_for("build")]
        after = [p["arxiv_id"] for p in stages.papers_for("after")]
        self.assertEqual((len(build), len(after)), (20, 30))
        self.assertTrue(set(build) <= set(after))
        self.assertFalse({p["arxiv_id"] for p in stages.papers_for("dev")} & set(after))


class RunQuestionsTest(unittest.TestCase):
    def test_resume_and_single_failure(self):
        questions = [{"id": i, "question": i} for i in ("a", "b", "c")]
        asked = []

        def answer_one(question):
            asked.append(question)
            if question == "b":
                raise RuntimeError("too long")
            return {"answer": 1}

        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "run.jsonl"
            out.write_text(json.dumps({"id": "a", "answer": 1}) + "\n", encoding="utf-8")
            answer.run_questions(out, questions, answer_one, resume=True)
            rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(asked, ["b", "c"])
        self.assertEqual([(r["id"], r["answer"]) for r in rows], [("a", 1), ("b", None), ("c", 1)])

    def test_repeated_failures_stop_the_run(self):
        questions = [{"id": str(i), "question": str(i)} for i in range(10)]
        with tempfile.TemporaryDirectory() as folder, self.assertRaises(RuntimeError):
            answer.run_questions(Path(folder) / "r.jsonl", questions,
                                 mock.Mock(side_effect=RuntimeError("down")))

    def test_context_is_shared_equally(self):
        text = answer.fit(["a" * 100_000, "b" * 100_000])
        self.assertEqual(text.count("a"), answer.MAX_CHARS // 2)
        self.assertEqual(text.count("b"), answer.MAX_CHARS // 2)


if __name__ == "__main__":
    unittest.main()
