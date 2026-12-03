"""로컬 모델 점검: 개발용 논문 전체를 주고 개발 단일 조회 질문에 답하게 합니다.

검색 단계 없이 정답 논문을 통째로 주므로, 모델의 읽기 능력 상한을 보는 점검이며 RAG 결과가 아닙니다.

사용: python src/probe_local.py [--think]
"""
import argparse
import json

import llm
from download_papers import ROOT
from score import is_correct, read_jsonl, QUESTIONS

SYSTEM = (
    "You answer a question about one research paper. Use only the paper text. "
    "Find the table row of the method proposed by the paper, then read the requested "
    "dataset, retrieval direction and metric. Report the number as printed, without any "
    "± deviation. If the paper does not report it, answer null."
)
SCHEMA = {
    "type": "object",
    "properties": {"answer": {"type": ["number", "null"]}},
    "required": ["answer"],
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--think", action="store_true")
    args = parser.parse_args()

    questions = [q for q in read_jsonl(QUESTIONS) if q["stage"] == "dev" and q["type"] == "lookup"]
    questions.sort(key=lambda q: (q["papers"][0], q["id"]))  # 같은 논문을 이어서 처리

    out = ROOT / "eval" / "runs" / f'probe_dev{"_think" if args.think else ""}.jsonl'
    out.parent.mkdir(parents=True, exist_ok=True)
    correct, seen = 0, set()
    with out.open("w", encoding="utf-8", newline="\n") as f:
        for q in questions:
            arxiv_id = q["papers"][0]
            paper = (ROOT / "raw" / "parsed" / f"{arxiv_id}.md").read_text(encoding="utf-8")
            result = llm.chat(SYSTEM, f"{paper}\n\nQuestion: {q['question']}", schema=SCHEMA,
                              think=args.think, num_predict=8192 if args.think else 256)
            answer = json.loads(result["text"]).get("answer")
            ok = is_correct(q, answer)
            correct += ok
            first = "first" if arxiv_id not in seen else "next "
            seen.add(arxiv_id)
            print(f'{q["id"]} {arxiv_id} {first} gold={q["answer"]} got={answer} '
                  f'{"O" if ok else "X"} prompt={result["prompt_tokens"]} out={result["output_tokens"]} '
                  f'time={result["total_seconds"]:.1f}s', flush=True)
            f.write(json.dumps({"id": q["id"], "answer": answer, "total": len(questions),
                                "seconds": round(result["total_seconds"], 1)}) + "\n")
            f.flush()  # 대시보드(src/dashboard.py)가 바로 읽을 수 있게
    print(f"correct {correct}/{len(questions)}")


if __name__ == "__main__":
    main()
