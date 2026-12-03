"""예측 파일을 eval/questions.jsonl로 채점합니다. LLM 판정은 쓰지 않습니다.

예측 파일은 한 줄에 {"id": "q0001", "answer": ...} 하나인 JSONL입니다.
수치 질문의 answer는 숫자, 논문을 고르는 질문의 answer는 논문 제목입니다. 모르면 null입니다.
시스템에는 질문 파일의 id, question만 전달해야 합니다. answer, evidence를 주면 안 됩니다.

사용
  python src/score.py run1.jsonl [run2.jsonl ...]        반복 실행의 평균과 범위
  python src/score.py --before a.jsonl --after b.jsonl   증분 투입 전후에 깨진 답
"""
import argparse
import collections
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUESTIONS = ROOT / "eval" / "questions.jsonl"
TOLERANCE = 0.05


def read_jsonl(path) -> list:
    with open(path, encoding="utf-8-sig") as f:
        return [json.loads(line) for line in f if line.strip()]


def normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def candidates_of(question: dict) -> list:
    """비교/집계 질문에 적힌 후보(논문 제목 또는 방법 이름)."""
    return re.findall(r'"([^"]+)"', re.split(r"(?:Papers|Methods): ", question["question"], 1)[1])


def match_title(answer: str, titles: list) -> str:
    """답이 정확히 한 후보를 가리킬 때만 그 제목을 돌려줍니다."""
    given = normalize(answer)
    matched = []
    for title in titles:
        full = normalize(title)
        short = normalize(title.split(":", 1)[0]) if ":" in title else full
        if given in (full, short) or full in given:
            matched.append(title)
    return matched[0] if len(matched) == 1 else ""


def parse_number(answer):
    if isinstance(answer, bool):
        return None
    if isinstance(answer, (int, float)):
        return float(answer)
    match = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*%?\s*", str(answer))
    return float(match.group(1)) if match else None


def is_correct(question: dict, answer) -> bool:
    if answer is None:
        return False
    if question["type"] == "lookup":
        number = parse_number(answer)
        return number is not None and abs(number - question["answer"]) <= TOLERANCE + 1e-9
    if question.get("reference") == "name":
        # 이름은 정확히 같아야 합니다. MDMMT와 MDMMT-2처럼 서로 포함하는 이름이 있습니다.
        return normalize(str(answer)) == normalize(question["answer"])
    return match_title(str(answer), candidates_of(question)) == question["answer"]


def grade(questions: list, predictions: list) -> dict:
    """id -> (정답 여부, 응답 여부). 예측이 없는 질문은 오답입니다."""
    answers = {}
    for row in predictions:
        if row["id"] in answers:
            raise ValueError(f'같은 id가 두 번 있습니다: {row["id"]}')
        answers[row["id"]] = row.get("answer")
    unknown = set(answers) - {q["id"] for q in questions}
    if unknown:
        raise ValueError(f"질문에 없는 id가 있습니다: {sorted(unknown)[:5]}")
    return {q["id"]: (is_correct(q, answers.get(q["id"])), answers.get(q["id"]) is not None)
            for q in questions}


def accuracy(questions: list, graded: dict) -> dict:
    """(stage, type) -> (정답 수, 응답 수, 문항 수). all은 해당 stage의 전체입니다.

    방법 이름 질문은 type 앞에 name-을 붙여 따로 셉니다.
    """
    table = collections.defaultdict(lambda: [0, 0, 0])
    for q in questions:
        correct, answered = graded[q["id"]]
        prefix = "name-" if q.get("reference") == "name" else ""
        for key in ((q["stage"], prefix + q["type"]), (q["stage"], prefix + "all")):
            table[key][0] += correct
            table[key][1] += answered
            table[key][2] += 1
    return {key: tuple(value) for key, value in table.items()}


def broken(questions: list, before: dict, after: dict) -> tuple:
    """구축 질문 중 투입 전에 맞았다가 투입 후 틀린 id, 투입 전에 맞은 수."""
    right = [q["id"] for q in questions if q["stage"] == "build" and before[q["id"]][0]]
    return [i for i in right if not after[i][0]], len(right)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("runs", nargs="*")
    parser.add_argument("--before")
    parser.add_argument("--after")
    args = parser.parse_args()
    questions = read_jsonl(QUESTIONS)

    if args.before or args.after:
        if not (args.before and args.after) or args.runs:
            parser.error("--before와 --after는 둘 다 필요하며 다른 파일과 섞지 않습니다")
        lost, right = broken(questions, grade(questions, read_jsonl(args.before)),
                             grade(questions, read_jsonl(args.after)))
        print(f"broken {len(lost)} / {right} (build questions correct before)")
        print(" ".join(lost))
        return
    if not args.runs:
        parser.error("예측 파일이 필요합니다")

    tables = [accuracy(questions, grade(questions, read_jsonl(path))) for path in args.runs]
    print(f"runs: {len(tables)}")
    print(f'{"stage":12}{"type":16}{"n":>4}{"mean":>8}{"min":>8}{"max":>8}{"answered":>10}')
    for key in sorted(tables[0]):
        total = tables[0][key][2]
        scores = [t[key][0] / total for t in tables]
        answered = sum(t[key][1] for t in tables) / (total * len(tables))
        print(f"{key[0]:12}{key[1]:16}{total:4d}{sum(scores) / len(scores):8.3f}"
              f"{min(scores):8.3f}{max(scores):8.3f}{answered:10.3f}")


if __name__ == "__main__":
    main()
