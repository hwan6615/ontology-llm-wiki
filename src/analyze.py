"""본 측정(src/measure.py) 결과의 보조 집계. 저장된 결과를 읽기만 합니다.

사용: python src/analyze.py

전체 정확도와 증분 뒤 깨진 답은 eval/runs/measure_report.txt에 있습니다.
여기의 잘림 구분, 페이지 고르기, 신뢰구간은 결과를 본 뒤 정한 분석입니다.
"""
import collections
import random
import re

from answer import by_method_name
from download_papers import ROOT
from rag import PARSED, blocks
from score import QUESTIONS, grade, read_jsonl

RUNS = ROOT / "eval" / "runs"
BOOTSTRAP = 10000


def load(name: str) -> dict:
    return {row["id"]: row for row in read_jsonl(RUNS / f"{name}.jsonl")}


def correct(questions: dict, run: dict, ids: list) -> dict:
    return {i: v[0] for i, v in grade([questions[i] for i in ids], [run[i] for i in ids]).items()}


def percent(marks: dict, ids: list) -> float:
    return round(100 * sum(marks[i] for i in ids) / len(ids), 1) if ids else float("nan")


def table(marks: dict, ids: list) -> str:
    return f"{len(ids):4d}  " + "  ".join(f"{name} {percent(m, ids)}" for name, m in marks.items())


def bootstrap(marks: dict, questions: dict, ids: list, pairs: list) -> list:
    """논문을 단위로 다시 뽑아 조건 간 정확도 차이의 95% 구간을 냅니다."""
    papers = collections.defaultdict(list)
    for i in ids:
        papers[questions[i]["papers"][0]].append(i)
    keys = sorted(papers)
    rng = random.Random(0)
    samples = [[rng.choice(keys) for _ in keys] for _ in range(BOOTSTRAP)]
    lines = []
    for a, b in pairs:
        per = {p: (sum(marks[a][i] - marks[b][i] for i in v), len(v)) for p, v in papers.items()}
        diffs = sorted(100 * sum(per[p][0] for p in s) / sum(per[p][1] for p in s) for s in samples)
        point = 100 * sum(v[0] for v in per.values()) / len(ids)
        lines.append(f"{a}-{b}: {point:+.1f} [{diffs[BOOTSTRAP // 40]:+.1f}, {diffs[-BOOTSTRAP // 40 - 1]:+.1f}] "
                     f"(papers {len(keys)})")
    return lines


def single_row_papers(questions: dict) -> set:
    """정답 값이 있는 모든 표에서 Ours나 방법 이름이 있는 행이 1개 이하인 논문."""
    names = {q["papers"][0]: q["question"].split('"')[1] for q in questions.values()
             if q.get("reference") == "name" and q["type"] == "lookup"}
    gold = collections.defaultdict(set)
    for q in questions.values():
        for e in q["evidence"]:
            gold[e["paper"]].add(e["value"])
    result = set()
    for paper, values in gold.items():
        pattern = r"\bours\b" + (f"|{re.escape(names[paper])}" if paper in names else "")
        counts = [sum(bool(re.search(pattern, row, re.I)) for row in content.split("\n"))
                  for kind, content in blocks((PARSED / f"{paper}.md").read_text(encoding="utf-8"))
                  if kind == "table"
                  and values & {float(x) for x in re.findall(r"\d+(?:\.\d+)?", content)}]
        if counts and max(counts) <= 1:
            result.add(paper)
    return result


def page_picks(questions: dict, stage: str) -> str:
    """조건 2에서 목차에 그대로 적힌 방법 이름 하나를 물었을 때 페이지를 맞게 골랐는지."""
    listed = {}
    for line in (ROOT / "wiki" / f"text_{stage}" / "index.md").read_text(encoding="utf-8").splitlines():
        parts = [p.strip() for p in line.split("|")]
        if len(parts) >= 3:
            listed[parts[2].replace("proposes:", "").strip().lower()] = parts[0].lstrip("- ")
    right, wrong = 0, collections.Counter()
    for i, row in load(f"wiki_{stage}").items():
        question = questions[i]["question"]
        quoted = re.findall(r'"([^"]+)"', question)
        if not by_method_name(question) or len(quoted) != 1 or quoted[0].lower() not in listed:
            continue
        if row["pages"] == [listed[quoted[0].lower()]]:
            right += 1
        else:
            wrong[quoted[0]] += 1
    return f"{stage}: right {right}, wrong {sum(wrong.values())} {dict(wrong)}"


def main() -> None:
    questions = {q["id"]: q for q in read_jsonl(QUESTIONS)}
    runs = {"rag": load("rag_after"), "wiki": load("wiki_after"), "onto": load("onto_after"),
            "strict": load("onto_after_strict")}
    ids = list(runs["rag"])
    marks = {name: correct(questions, run, ids) for name, run in runs.items()}

    print("== accuracy after incremental, by question stage")
    for stage in ("build", "incremental"):
        print(f"{stage:12}", table(marks, [i for i in ids if questions[i]["stage"] == stage]))
    print(f"{'total':12}", table(marks, ids))

    lookups = [i for i in ids if questions[i]["type"].endswith("lookup")]
    print("\n== single-value lookups, 95% interval of the difference (paper bootstrap)")
    print(table(marks, lookups))
    print("\n".join(bootstrap(marks, questions, lookups, [("wiki", "rag"), ("onto", "wiki"), ("onto", "rag")])))

    print("\n== build lookups by whether condition 3 extraction was retried (truncation)")
    retried = {r["id"] for r in read_jsonl(RUNS / "ingest_onto_build.jsonl") if r.get("page_retries", 0) > 0}
    build = {name: load(f"{name}_build") for name in ("rag", "wiki", "onto")}
    build_lookups = [i for i in build["rag"] if questions[i]["type"].endswith("lookup")]
    build_marks = {name: correct(questions, run, build_lookups) for name, run in build.items()}
    for label, wanted in (("retried", True), ("not retried", False)):
        group = [i for i in build_lookups if (questions[i]["papers"][0] in retried) == wanted]
        print(f"{label:12}", table(build_marks, group))

    print("\n== condition 2 page picking for method names")
    for stage in ("build", "after"):
        print(page_picks(questions, stage))

    print("\n== only papers with at most one proposed-method row per gold table")
    single = single_row_papers(questions)
    for stage in ("build", "incremental"):
        group = [i for i in ids if questions[i]["stage"] == stage and set(questions[i]["papers"]) <= single]
        print(f"{stage:12}", table(marks, group))

    print("\n== ingest, 20 build + 10 incremental papers")
    for kind in ("text", "onto"):
        total = collections.Counter()
        for stage in ("build", "after"):
            rows = [r for r in read_jsonl(RUNS / f"ingest_{kind}_{stage}.jsonl") if "seconds" in r]
            for r in rows:
                total["papers"] += 1
                total["failed"] += not r.get("ok")
                total["retried"] += r.get("page_retries", 0) > 0
                for key in ("seconds", "prompt_tokens", "output_tokens", "blanked", "records", "flagged",
                            "quarantined_records", "rules_accepted"):
                    total[key] += r.get(key, 0) or 0
        total["seconds"] = round(total["seconds"])
        print(kind, dict(total))
    for stage in ("build", "after"):
        tbox = (ROOT / "wiki" / f"onto_{stage}" / "tbox.ttl").read_text(encoding="utf-8")
        print(f"onto {stage} classes:", re.findall(r"(\S+) a owl:Class", tbox))


if __name__ == "__main__":
    main()
