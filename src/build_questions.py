"""PWC 값으로 평가 질문과 정답(eval/questions.jsonl)을 만듭니다. LLM은 쓰지 않습니다.

사용: python src/download_papers.py 다음에 python src/build_questions.py

제외 규칙 (시스템 출력을 보기 전에 확정)
- PWC의 MSR-VTT 항목은 제외. full split과 7K/9K 학습 설정의 1k-A 값이 섞여 있음
- 숫자가 아니거나 범위를 벗어난 값
- 같은 (논문, 데이터셋, 지표)에 서로 다른 값이 둘 이상인 경우
- 원문 PDF의 한 줄에 R@1/5/10과 함께 나오지 않는 값
- 비교/집계 질문에서 1위와 2위의 차이가 1.0 미만인 경우

방법 이름 질문 (id가 n으로 시작)
- 위 질문 가운데 대상 논문 모두에 쓸 수 있는 방법 이름이 있으면, 제목 대신 이름으로 묻는 짝을 만듭니다.
- 쓸 수 있는 이름: PWC 모델 이름(괄호 앞)이 3자 이상이고, 그 논문의 제목이나 첫 쪽에 나오며,
  다른 논문의 제목에는 단독 단어로 나오지 않아야 합니다.
"""
import collections
import itertools
import json
import random
import re

import pdfplumber

from download_papers import ROOT, pdf_path, read_papers
from select_papers import load_values

OUT = ROOT / "eval" / "questions.jsonl"
SEED = 0
MIN_GAP = 1.0
LOOKUPS_PER_PAPER = 6
CROSS_PER_STAGE = 30  # 비교, 집계 질문의 단계별 최대 수

DATASETS = {
    "MSR-VTT-1kA": "MSR-VTT (1k-A test split)",
    "MSVD": "MSVD",
    "DiDeMo": "DiDeMo",
    "LSMDC": "LSMDC",
    "ActivityNet": "ActivityNet",
}
METRIC_ALIASES = {"MeanR": "Mean Rank", "MedianR": "Median Rank"}
RECALLS = ("R@1", "R@5", "R@10", "R@50")
METRICS = RECALLS + ("Median Rank", "Mean Rank")


def normalize(raw_values: set) -> dict:
    """(데이터셋, 방향, 지표) -> 값. 모호한 키는 제외합니다."""
    seen = collections.defaultdict(set)
    for dataset, _model, name, text in raw_values:
        direction, _, metric = name.partition(" ")
        metric = METRIC_ALIASES.get(metric, metric)
        try:
            value = float(text.replace("%", "").strip())
        except ValueError:
            continue
        if direction not in ("text-to-video", "video-to-text") or metric not in METRICS:
            continue
        if value <= 0 or (metric in RECALLS and value > 100):
            continue
        seen[(dataset, direction, metric)].add(value)
    return {key: next(iter(v)) for key, v in seen.items() if len(v) == 1}


def pdf_numbers(path) -> list:
    """PDF의 줄마다 나오는 숫자 집합."""
    lines = []
    with pdfplumber.open(path) as pdf:
        for page_number, page in enumerate(pdf.pages, start=1):
            for line in (page.extract_text(x_tolerance=1.5) or "").split("\n"):
                found = {float(x) for x in re.findall(r"(?<![\w.])\d+(?:\.\d+)?(?!\w)", line)}
                if found:
                    lines.append((page_number, found))
    return lines


def locate(values: dict, lines: list) -> dict:
    """R@1/5/10과 같은 줄에 있는 값만 쪽 번호와 함께 남깁니다."""
    located = {}
    for (dataset, direction, metric), value in values.items():
        trio = {values.get((dataset, direction, m)) for m in ("R@1", "R@5", "R@10")}
        if None in trio:
            continue
        page = next((p for p, n in lines if trio <= n and value in n), None)
        if page is not None:
            located[(dataset, direction, metric)] = {"value": value, "page": page}
    return located


def stage_of(splits: list) -> str:
    if all(s == "dev" for s in splits):
        return "dev"
    if "dev" in splits or "reserve" in splits:
        return ""
    return "incremental" if "incremental" in splits else "build"


def describe(key: tuple) -> str:
    dataset, direction, metric = key
    return f"{direction} {metric} on {DATASETS[dataset]}"


def lookup_questions(gold: dict, papers: dict, rng) -> list:
    questions = []
    for arxiv_id, paper in papers.items():
        keys = sorted(gold[arxiv_id])
        for key in sorted(rng.sample(keys, min(LOOKUPS_PER_PAPER, len(keys)))):
            item = gold[arxiv_id][key]
            questions.append({
                "type": "lookup",
                "key": key,
                "stage": paper["split"],
                "question": f'In the paper "{paper["title"]}", what {describe(key)} is reported '
                            "for the proposed method? If several settings are reported, "
                            "give the main result.",
                "answer": item["value"],
                "papers": [arxiv_id],
                "evidence": [{"paper": arxiv_id, "value": item["value"], "page": item["page"]}],
            })
    return questions


def cross_questions(gold: dict, papers: dict, rng, kind: str, sizes: tuple) -> list:
    """후보 논문을 질문에 명시합니다. PWC에 없는 결과 때문에 정답이 흔들리지 않게 하기 위해서입니다."""
    by_key = collections.defaultdict(list)
    for arxiv_id, values in gold.items():
        for key in values:
            if key[2] in ("R@1", "R@5", "R@10"):
                by_key[key].append(arxiv_id)

    pools = collections.defaultdict(list)
    for key in sorted(by_key):
        ids = sorted(by_key[key])
        for size in sizes:
            if len(ids) < size:
                continue
            if size == 2:
                groups = itertools.combinations(ids, 2)
            else:
                groups = {tuple(sorted(rng.sample(ids, size))) for _ in range(40)}
            for group in sorted(groups):
                stage = stage_of([papers[i]["split"] for i in group])
                ranked = sorted(group, key=lambda i: -gold[i][key]["value"])
                gap = gold[ranked[0]][key]["value"] - gold[ranked[1]][key]["value"]
                if stage and gap >= MIN_GAP:
                    pools[stage].append((key, group, ranked[0]))

    questions = []
    for stage in sorted(pools):
        for key, group, best in rng.sample(pools[stage], min(CROSS_PER_STAGE, len(pools[stage]))):
            order = rng.sample(group, len(group))
            titles = "; ".join(f'"{papers[i]["title"]}"' for i in order)
            questions.append({
                "type": kind,
                "key": key,
                "stage": stage,
                "question": f"Among these papers, which one reports the highest {describe(key)} "
                            f"for its proposed method? Papers: {titles}",
                "answer": papers[best]["title"],
                "answer_id": best,
                "papers": order,
                "evidence": [{"paper": i, "value": gold[i][key]["value"],
                              "page": gold[i][key]["page"]} for i in order],
            })
    return questions


def has_word(name: str, text: str) -> bool:
    """하이픈까지 한 단어로 봅니다. MDMMT와 MDMMT-2는 다른 단어입니다."""
    return re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", text, re.IGNORECASE) is not None


def method_names(papers: dict, raw: dict) -> dict:
    """arXiv ID -> 질문에서 논문을 가리킬 수 있는 방법 이름."""
    names = {}
    for arxiv_id, paper in papers.items():
        found = {model.split("(")[0].strip() for _d, model, _m, _v in raw[arxiv_id] if model}
        with pdfplumber.open(pdf_path(paper)) as pdf:
            first_page = paper["title"] + "\n" + (pdf.pages[0].extract_text(x_tolerance=1.5) or "")
        usable = [n for n in found
                  if len(n) >= 3 and has_word(n, first_page)
                  and not any(has_word(n, o["title"]) for i, o in papers.items() if i != arxiv_id)]
        if usable:
            names[arxiv_id] = min(usable, key=lambda n: (len(n), n))
    duplicated = {n for n, c in collections.Counter(v.lower() for v in names.values()).items() if c > 1}
    return {i: n for i, n in names.items() if n.lower() not in duplicated}


def name_question(question: dict, gold: dict, names: dict) -> dict:
    """제목으로 묻는 질문과 같은 정답을 방법 이름으로 묻습니다."""
    key = question["key"]
    if question["type"] == "lookup":
        target = names[question["papers"][0]]
        text = (f'For the method "{target}", what {describe(key)} is reported by the paper that '
                "proposes it? If several settings are reported, give the main result.")
        answer = question["answer"]
    else:
        listed = "; ".join(f'"{names[i]}"' for i in question["papers"])
        text = (f"Among these methods, which one has the highest {describe(key)}, as reported by "
                f"the paper that proposes it? Methods: {listed}")
        answer = names[question["answer_id"]]
    extra = {"answer_id": question["answer_id"]} if "answer_id" in question else {}
    return {"id": "n" + question["id"][1:], "type": question["type"], "stage": question["stage"],
            "reference": "name", "pair": question["id"], "question": text, "answer": answer,
            **extra, "papers": question["papers"], "evidence": question["evidence"]}


def main() -> None:
    papers = {p["arxiv_id"]: p for p in read_papers() if p["split"] != "reserve"}
    raw = load_values(set(DATASETS))
    gold, stats = {}, collections.Counter()
    for arxiv_id, paper in papers.items():
        raw_keys = {(d, n) for d, _m, n, _v in raw[arxiv_id]}
        values = normalize(raw[arxiv_id])
        located = locate(values, pdf_numbers(pdf_path(paper)))
        gold[arxiv_id] = located
        stats["keys"] += len(raw_keys)
        stats["after_rules"] += len(values)
        stats["found_in_pdf"] += len(located)
        print(f'{arxiv_id} {paper["split"]:11} keys={len(raw_keys):3} rules={len(values):3} '
              f'gold={len(located):3}')

    rng = random.Random(SEED)
    questions = lookup_questions(gold, papers, rng)
    questions += cross_questions(gold, papers, rng, "compare", (2,))
    questions += cross_questions(gold, papers, rng, "aggregate", (3, 4, 5))
    questions = [{"id": f"q{number:04d}", **q} for number, q in enumerate(questions, start=1)]
    names = method_names(papers, raw)
    named = [name_question(q, gold, names) for q in questions if all(i in names for i in q["papers"])]
    with OUT.open("w", encoding="utf-8", newline="\n") as f:
        for question in questions + named:
            question = {k: v for k, v in question.items() if k != "key"}
            f.write(json.dumps(question, ensure_ascii=False) + "\n")

    print(dict(stats))
    print(f"method names: {len(names)} {names}")
    for label, group in (("title", questions), ("name", named)):
        print(label, len(group), sorted(collections.Counter((q["type"], q["stage"]) for q in group).items()))


if __name__ == "__main__":
    main()
