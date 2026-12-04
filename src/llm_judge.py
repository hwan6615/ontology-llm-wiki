"""LLM 판정: 사람 판정과 같은 항목을, 조건을 모르는 별도의 Claude 판정자가 원문을 인용하며 판정합니다.

사용: python src/llm_judge.py prepare   판정자 입력(eval/llm_judge/batches/*.jsonl)
      (판정자 실행: eval/llm_judge/PROMPT.md를 지시문으로 배치마다 별도 에이전트가 out/*.jsonl을 씀)
      python src/llm_judge.py check     출력 형식과 인용 확인, verdicts.json
      python src/llm_judge.py report    집계, 사람 판정과 코드 판정과의 비교

- 판정자는 질문, 항목, 원문만 봅니다. 어느 조건의 답인지, 사람의 판정, 코드 판정은 입력에 없습니다.
- 맞음과 틀림에는 원문을 그대로 인용해야 합니다. 인용이 원문에 없으면 그 판정은 버리고 '판정 없음'으로 셉니다.
  원문에서 찾을 수 없어 틀림이면 인용 대신 찾아본 논문 id를 적습니다.
- 이유: 사람 판정자(개발자 본인)가 판정을 확신하지 못했습니다(docs/PLAN.md의 LLM 판정 절).
"""
import argparse
import json
import random
import re
import sys
from collections import Counter, defaultdict

import human_eval as h
from download_papers import read_papers
from wiki import PARSED

OUT = h.ROOT / "eval" / "llm_judge"
SETS = ("main", "round2")
BATCH = 40
VERDICTS = ("correct", "wrong", "unsure", "meta")


def uid(set_name: str, item_id: str) -> str:
    return f"{set_name}:{item_id}"


def scope() -> list:
    """(묶음, 항목, 쓰임). main은 사람이 판정한 10문제와, 코드가 판정한 다른 질문의 항목(판정자 시험용)."""
    picked = []
    for s in SETS:
        h.DIR = h.OUT / s
        items = json.loads((h.DIR / "items.json").read_text(encoding="utf-8"))
        origin = h.DIR / "origin.json"
        chosen = (set(json.loads(origin.read_text(encoding="utf-8"))["questions"]) if origin.exists()
                  else h.chosen_questions())
        code = h.code_judgments()["judged"]
        for i in items:
            if i["question_id"] in chosen:
                picked.append((s, i, "report"))
            elif i["id"] in code:
                picked.append((s, i, "calibration"))
    return picked


def prepare() -> None:
    types = {}
    for s in SETS:
        types.update({(s, q["id"]): q["type"] for q in h.read_jsonl(h.OUT / s / "questions.jsonl")})
    by_question = defaultdict(list)
    for s, i, _ in scope():
        # 판정자에게 주는 것: 질문, 유형, 항목, 사람에게 보인 것과 같은 대목(출발점). 조건과 판정은 주지 않습니다.
        by_question[(s, i["question_id"])].append({
            "uid": uid(s, i["id"]), "question": i["question"], "type": types[(s, i["question_id"])],
            "item": i["text"], "passages": i["passages"]})
    rng = random.Random(0)
    batches, current = [], []
    for key in sorted(by_question):
        group = by_question[key]
        rng.shuffle(group)
        if current and len(current) + len(group) > BATCH:
            batches.append(current)
            current = []
        current += group
    if current:
        batches.append(current)
    (OUT / "batches").mkdir(parents=True, exist_ok=True)
    (OUT / "out").mkdir(exist_ok=True)
    for n, batch in enumerate(batches, 1):
        (OUT / "batches" / f"b{n:02d}.jsonl").write_text(
            "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in batch), encoding="utf-8", newline="\n")
    (OUT / "papers.tsv").write_text("".join(f'{p["arxiv_id"]}\t{p["title"]}\n' for p in read_papers()),
                                    encoding="utf-8", newline="\n")
    print(f"{sum(len(b) for b in batches)} items in {len(batches)} batches:", [len(b) for b in batches])


def squash(text: str) -> str:
    """인용 대조용: 공백과 마크다운 꾸밈, 따옴표 모양을 맞춥니다."""
    text = text.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", re.sub(r"[*_`]", "", text)).strip().lower()


SOURCES = {}


def source(paper: str) -> str:
    if paper not in SOURCES:
        path = PARSED / f"{paper}.md"
        SOURCES[paper] = squash(path.read_text(encoding="utf-8")) if path.exists() else ""
    return SOURCES[paper]


def problem(row: dict, expected: set):
    """판정 한 줄의 문제. 없으면 None."""
    if row.get("uid") not in expected:
        return "unknown uid"
    if row.get("verdict") not in VERDICTS:
        return "bad verdict"
    quotes = row.get("quotes") or []
    for q in quotes:
        text = squash(str(q.get("text", "")))
        if len(text) < 12:
            return "quote too short"
        if not source(str(q.get("paper", ""))):
            return f"no source for paper {q.get('paper')}"
        if text not in source(str(q["paper"])):
            return f"quote not in {q['paper']}"
    if row["verdict"] == "correct" and not quotes:
        return "correct without quote"
    if row["verdict"] == "wrong" and not quotes and not row.get("not_found"):
        return "wrong without quote or not_found"
    return None


def check() -> dict:
    expected = {x["uid"] for f in sorted((OUT / "batches").glob("*.jsonl")) for x in h.read_jsonl(f)}
    rows, raw_lines, bad = {}, 0, Counter()
    examples = defaultdict(list)
    for f in sorted((OUT / "out").glob("*.jsonl")):
        for line in open(f, encoding="utf-8"):
            if not line.strip():
                continue
            raw_lines += 1
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                bad["not json"] += 1
                continue
            why = problem(row, expected)
            if why:
                bad[why.split(" for paper")[0].split(" in ")[0]] += 1
                examples[why].append(row.get("uid"))
                row = {**row, "verdict": None, "rejected": why}
            rows[row["uid"]] = row  # 같은 uid가 두 번이면 뒤의 것
    verdicts = {u: r for u, r in rows.items() if r.get("verdict")}
    (OUT / "verdicts.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    # 말없이 버리는 것이 없는지: 출력 줄 수, 읽은 판정 수, 버린 이유별 수, 판정이 없는 항목 수
    print(f"output lines {raw_lines}, parsed {len(rows)}, accepted {len(verdicts)}, rejected {dict(bad)}, "
          f"missing {len(expected - set(rows))} of {len(expected)}")
    for why, uids in examples.items():
        print(f"  {why}: {uids[:5]}")
    print("verdicts:", dict(Counter(r["verdict"] for r in verdicts.values())))
    return verdicts


def report() -> None:
    rows = json.loads((OUT / "verdicts.json").read_text(encoding="utf-8"))
    accepted = {u: r for u, r in rows.items() if r.get("verdict")}
    result = {"sets": {}, "calibration": {}}
    for s in SETS:
        h.DIR = h.OUT / s
        mine = {u.split(":", 1)[1]: {"verdict": r["verdict"], "seconds": 0} for u, r in accepted.items()
                if u.startswith(s + ":")}
        origin = h.DIR / "origin.json"
        everything = (set(json.loads(origin.read_text(encoding="utf-8"))["questions"]) if origin.exists()
                      else h.chosen_questions())
        reports = {"all": h.report(mine, OUT / f"report_{s}.json", everything, quiet=True)}
        if s == "round2":  # 사람 판정의 집계와 같은 범위(m08 제외)도 냅니다
            reports["as_human"] = h.report(mine, OUT / f"report_{s}_as_human.json", h.chosen_questions(), quiet=True)
        result["sets"][s] = {k: {"conditions": {c: {x: v[x] for x in ("items", "correct", "wrong", "unsure",
                                                                       "precision", "recall") if x in v}
                                                for c, v in r["conditions"].items()},
                                 "by_type": {t: {c: (x["precision"], x["recall"]) for c, x in v.items()}
                                             for t, v in r["by_type"].items()},
                                 "intervals": r["intervals"], "not_judged": r["items"] - r["judged"]}
                             for k, r in reports.items()}
        # 판정자 시험: 코드가 원문 표로 맞음을 확정한 항목, 그리고 사람의 판정과의 비교
        code = h.code_judgments()["judged"]
        human = h.judgments()
        on_code = Counter(mine.get(i, {}).get("verdict", "not judged") for i in code)
        pairs = Counter((human[i]["verdict"], mine[i]["verdict"]) for i in human if i in mine)
        agree = sum(n for (a, b), n in pairs.items() if a == b)
        result["calibration"][s] = {
            "code_confirmed_items": len(code), "llm_on_code_confirmed": dict(on_code),
            "human_vs_llm": {f"{a} -> {b}": n for (a, b), n in sorted(pairs.items())},
            "human_llm_agreement": round(agree / sum(pairs.values()), 3) if pairs else None,
            "compared": sum(pairs.values())}
    (OUT / "report.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=1))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("step", choices=["prepare", "check", "report"])
    args = parser.parse_args()
    {"prepare": prepare, "check": check, "report": report}[args.step]()


if __name__ == "__main__":
    sys.exit(main())
