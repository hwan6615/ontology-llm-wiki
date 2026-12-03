"""질문과 근거 글로 답을 만듭니다. 세 조건이 함께 쓰며, 조건마다 다른 것은 근거 글뿐입니다.

질문 파일에서 id와 question만 받습니다. answer와 evidence는 읽지 않습니다.
"""
import json
import time

import llm
from score import QUESTIONS, candidates_of, read_jsonl
from stages import SMOKE_QUESTIONS, STAGES

MAX_CHARS = 60000  # 근거 전체 상한 (문맥 32K 토큰 안에 들도록). 세 조건이 같습니다.

SYSTEM = (
    "You answer questions about research papers using only the given excerpts. "
    "Each excerpt is labelled with its paper title. For each paper, find the table row of the "
    "method proposed by that paper, not the baselines it compares with, then read the requested "
    "dataset, retrieval direction and metric. Report numbers as printed, without any ± deviation. "
    "If the excerpts do not contain a number, use null."
)


NAME_NOTE = (
    " A method name refers to the paper that proposes that method: use that paper's own results, "
    "not numbers that other papers quote for it."
)


def is_pick(question: str) -> bool:
    return "Papers: " in question or "Methods: " in question


def by_method_name(question: str) -> bool:
    return "Methods: " in question or question.startswith("For the method ")


def schema_for(question: str) -> dict:
    if not is_pick(question):
        return {"type": "object", "properties": {"answer": {"type": ["number", "null"]}},
                "required": ["answer"]}
    titles = candidates_of({"question": question})
    field = "method" if "Methods: " in question else "paper"
    value = {"type": "object",
             "properties": {field: {"type": "string", "enum": titles},
                            "value": {"type": ["number", "null"]}},
             "required": [field, "value"]}
    # 값을 먼저 쓰고 나서 고르게 합니다(속성 순서대로 생성됨).
    return {"type": "object",
            "properties": {"values": {"type": "array", "items": value,
                                      "minItems": len(titles), "maxItems": len(titles)},
                           "answer": {"type": ["string", "null"], "enum": titles + [None]}},
            "required": ["values", "answer"]}


def fit(parts: list) -> str:
    """논문별 글을 상한 안에서 똑같이 나눠 담습니다."""
    limit = MAX_CHARS // max(1, len(parts))
    return "\n\n---\n\n".join(part[:limit] for part in parts)


def questions_for(stage: str, question_stages: set = None) -> list:
    """시스템에 넘기는 질문. id와 question만 남깁니다."""
    wanted = question_stages or STAGES[stage][1]
    questions = [{"id": q["id"], "question": q["question"]}
                 for q in read_jsonl(QUESTIONS) if q["stage"] in wanted]
    questions.sort(key=lambda q: (is_pick(q["question"]), q["question"]))
    if stage.startswith("smoke"):  # 이름/제목/비교 질문이 모두 섞이도록 고르게 뽑습니다
        return questions[::max(1, len(questions) // SMOKE_QUESTIONS)][:SMOKE_QUESTIONS]
    return questions


def run_questions(out, questions: list, answer_one, resume: bool = False) -> None:
    """질문마다 바로 저장합니다. 한 질문이 실패해도 계속하고, resume이면 남은 질문만 풉니다."""
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {row["id"] for row in read_jsonl(out)} if resume and out.exists() else set()
    failures = 0
    with out.open("a" if resume else "w", encoding="utf-8", newline="\n") as f:
        for number, q in enumerate(questions, start=1):
            if q["id"] in done:
                continue
            began = time.time()
            try:
                result = answer_one(q["question"])
                failures = 0
            except (RuntimeError, ValueError, KeyError) as error:
                failures += 1
                if failures >= llm.MAX_CONSECUTIVE_FAILURES:  # 환경 문제일 수 있어 멈춥니다
                    raise
                result = {"answer": None, "error": str(error)[:300]}
            result["seconds"] = round(time.time() - began, 1)
            f.write(json.dumps({"id": q["id"], **result, "total": len(questions)}, ensure_ascii=False) + "\n")
            f.flush()
            print(f'{number}/{len(questions)} {q["id"]} {result["seconds"]}s '
                  f'answer={str(result["answer"])[:50]}', flush=True)


def answer(question: str, context: str) -> dict:
    system = SYSTEM + NAME_NOTE if by_method_name(question) else SYSTEM
    result = llm.chat(system, f"{context}\n\nQuestion: {question}",
                      schema=schema_for(question), num_predict=1024 if is_pick(question) else 256)
    parsed = json.loads(result["text"])
    return {"answer": parsed.get("answer"), "values": parsed.get("values"),
            "prompt_tokens": result["prompt_tokens"], "output_tokens": result["output_tokens"],
            "seconds": result["total_seconds"]}
