"""틀린 답이 어느 단계에서 생겼는지 나눕니다. 모델은 쓰지 않고 저장된 결과를 읽기만 합니다.

사용: python src/errors.py   (증분 투입 뒤의 결과와 위키를 봅니다)

정답은 R@1/5/10이 원문의 한 줄에 함께 있는 값만 남긴 것이므로, 세 값과 묻는 값이 모두 있는 줄을
정답 행으로 봅니다. 정답 행이 원문 변환, 조건의 근거 글(검색 조각이나 위키 페이지), 답의 어디까지
남았는지 따라갑니다. 지표를 줄마다 나눠 적으면 값이 있어도 정답 행으로 세지 않습니다.
"""
import collections
import re

from answer import by_method_name
from build_questions import DATASETS, locate, normalize, pdf_numbers
from download_papers import ROOT, pdf_path
from rag import PARSED, chunk_paper
from score import QUESTIONS, is_correct, parse_number, read_jsonl
from select_papers import load_values
from stages import papers_for

RUNS = ROOT / "eval" / "runs"
CONDITIONS = {"rag": "rag_after", "wiki": "wiki_after", "onto": "onto_after"}
PAGES = {"wiki": ROOT / "wiki" / "text_after", "onto": ROOT / "wiki" / "onto_after"}
STEPS = ("correct", "other paper", "row lost in parsing", "row not in context",
         "row given, said unknown", "row given, wrong value")


def numbers(line: str) -> set:
    return {float(x) for x in re.findall(r"(?<![A-Za-z0-9.@])\d+(?:\.\d+)?", line)}


def gold_rows(papers: list) -> dict:
    """(논문, 데이터셋, 방향, 지표) -> (묻는 값, 정답 행에 있어야 하는 값들)."""
    raw = load_values(set(DATASETS))
    result = {}
    for paper in papers:
        gold = locate(normalize(raw[paper["arxiv_id"]]), pdf_numbers(pdf_path(paper)))
        for (dataset, direction, metric), item in gold.items():
            trio = {gold[(dataset, direction, m)]["value"] for m in ("R@1", "R@5", "R@10")}
            result[(paper["arxiv_id"], dataset, direction, metric)] = (item["value"], trio | {item["value"]})
    return result


def rows_with(text: str, wanted: set) -> list:
    return [line for line in text.split("\n") if wanted <= numbers(line)]


def key_of_question(q: dict) -> tuple:
    direction, metric, dataset = re.search(
        r"what (text-to-video|video-to-text) (R@\d+|Median Rank|Mean Rank) on (.+?) is reported",
        q["question"]).groups()
    return q["papers"][0], next(k for k, v in DATASETS.items() if v == dataset), direction, metric


def main() -> None:
    papers = papers_for("after")
    titles = {p["arxiv_id"]: p["title"] for p in papers}
    gold = gold_rows(papers)
    source = {i: (PARSED / f"{i}.md").read_text(encoding="utf-8") for i in titles}
    chunks = {c["id"]: c["text"] for i in titles for c in chunk_paper(i, titles[i], source[i])}
    pages = {c: {i: (folder / "papers" / f"{i}.md").read_text(encoding="utf-8")
                 for i in titles if (folder / "papers" / f"{i}.md").exists()}
             for c, folder in PAGES.items()}

    print(f"== gold values whose row survives (papers {len(titles)}, values {len(gold)})")
    for label, texts in (("parsed source", source), ("wiki page", pages["wiki"]), ("onto page", pages["onto"])):
        row = sum(bool(rows_with(texts.get(k[0], ""), wanted)) for k, (_, wanted) in gold.items())
        value = sum(v in numbers(texts.get(k[0], "")) for k, (v, _) in gold.items())
        print(f"{label:14} row {row:3d} ({row / len(gold):.1%})   value anywhere {value:3d} ({value / len(gold):.1%})")

    questions = {q["id"]: q for q in read_jsonl(QUESTIONS)}
    # 이름은 제목의 콜론 앞이 아니라 질문에 쓴 이름을 씁니다.
    names = {q["papers"][0]: q["question"].split('"')[1] for q in questions.values()
             if q["type"] == "lookup" and by_method_name(q["question"])}
    steps, wrong_values, without_row = {}, {}, {}
    for condition, run in CONDITIONS.items():
        steps[condition] = collections.Counter()
        wrong_values[condition] = collections.Counter()
        without_row[condition] = 0
        for row in read_jsonl(RUNS / f"{run}.jsonl"):
            q = questions[row["id"]]
            if q["type"] != "lookup":
                continue
            key = key_of_question(q)
            paper, wanted = key[0], gold[key][1]
            if condition == "rag":
                own = [chunks[c] for c in row["chunks"] if c.startswith(paper)]
                context = "\n".join(own)
            else:
                own = [p for p in row["pages"] if p == f"papers/{paper}.md"]
                context = pages[condition][paper] if own else ""
            given = rows_with(context, wanted)
            if is_correct(q, row["answer"]):
                step = "correct"
                without_row[condition] += not given
            elif not own:
                step = "other paper"
            elif not rows_with(source[paper], wanted):
                step = "row lost in parsing"
            elif not given:
                step = "row not in context"
            elif row["answer"] is None:
                step = "row given, said unknown"
            else:
                step = "row given, wrong value"
                answered = parse_number(row["answer"])
                mine = r"\bours\b" + (f"|{re.escape(names[paper])}" if paper in names else "")
                if any(answered in numbers(line) for line in given):
                    kind = "another column of the gold row"
                elif any(answered in numbers(line) and re.search(mine, line, re.I) for line in context.split("\n")):
                    kind = "another row of the proposed method"
                elif any(answered in numbers(line) for line in context.split("\n")):
                    kind = "some other row"
                else:
                    kind = "not in the context"
                wrong_values[condition][kind] += 1
            steps[condition][step] += 1

    total = sum(steps["rag"].values())
    print(f"\n== single-value lookups after incremental ({total} questions)")
    print(f'{"step":26}' + "".join(f"{c:>8}" for c in CONDITIONS))
    for step in STEPS:
        print(f"{step:26}" + "".join(f"{steps[c][step]:8d}" for c in CONDITIONS))
    print(f'{"(correct without the row)":26}' + "".join(f"{without_row[c]:8d}" for c in CONDITIONS))
    print("\n== where the wrong value came from")
    for kind in ("another column of the gold row", "another row of the proposed method", "some other row",
                 "not in the context"):
        print(f"{kind:36}" + "".join(f"{wrong_values[c][kind]:6d}" for c in CONDITIONS))


if __name__ == "__main__":
    main()
