"""위키만 쓰는 조건: 지식 베이스(그래프, 표 행 질의) 없이 위키 페이지만 읽고 답합니다.

Karpathy의 LLM Wiki 질의 방식입니다: 모델이 index를 읽고 필요한 페이지를 고르고, 그 페이지만 읽고 답합니다.
검색 시스템(kb_ask.py)과 같은 위키(wiki/text_all), 같은 모델, 같은 답 쓰기와 근거 점검(kb_ask.compose),
같은 근거 상한(60,000자)을 씁니다. 다른 것은 그래프 질의가 없다는 것뿐입니다. 위키는 지식 베이스와 따로
만들어진 것이라(wiki.py, 스키마는 텍스트 규칙) 이 조건은 온톨로지 없이 위키만 쓴 결과입니다.

- 모델이 index(논문 목록)와 엔티티 이름 목록을 보고 읽을 페이지를 최대 5개 고르고, 질문에 적힌 이름 최대 3개를
  검색어로 냅니다. 고른 페이지는 통째로, 나머지 페이지는 검색어가 든 줄(절 제목과 함께)만 줍니다(위키 전체 grep).
- 답이 같은 말을 되풀이하다 잘리면 짧게 쓰라는 지시를 더해 한 번 더 답합니다(fallback 표시).

사용: python src/wiki_ask.py "질문"
      python src/wiki_ask.py --file eval/kb_trial_questions.txt     한 줄에 한 질문, eval/runs/wiki_ask.jsonl에 저장
"""
import argparse
import json
import re
import sys
import time

import kb_ask
import llm
from answer import MAX_CHARS
from download_papers import ROOT
from wiki import RUNS, page_body

WIKI = ROOT / "wiki" / "text_all"
MAX_PAGES = 5
SEARCH_CHARS, SNIPPET_CHARS, MAX_HITS_PER_PAGE = 16000, 400, 6  # 검색으로 더하는 줄의 총량, 줄 길이, 페이지당 줄 수
SELECT_SYSTEM = (
    "You read a wiki about video retrieval papers and choose which pages to open to answer a question. "
    "A paper page holds one paper's summary, its proposed method and its result tables (including the rows of "
    "other methods when the paper reports them). An entity page holds, for one named method, model, dataset or "
    "metric, what each paper says about it, one section per paper. For a question about which papers compare "
    "against or build on a method, open that method's entity page and the page of the paper that proposes it. "
    "For a question about what a paper's method does, what it compares against or what its results are, open that "
    f"paper's page. Choose at most {MAX_PAGES} pages in total and only pages that help answer the question. "
    "Also give up to three terms to search for in every page: the names of the methods or datasets in the question, "
    "exactly as written there (not metrics such as R@1, not generic words). The lines that mention them in the "
    "other pages are added.")
ANSWER_SYSTEM = (
    "You answer questions about video retrieval research using only the given wiki pages. Each page has an id such "
    "as W1. After every fact you use, write the id of the page it comes from in square brackets, for example [W1]; "
    "for a list, put the id after each item. Write only ids, not table numbers or quotes; the sources are attached "
    "to your answer afterwards. When you compare results from different test splits or settings, note that they "
    "are not directly comparable. If the given pages do not contain the answer, say that you do not know.")

_CACHE = {}


def catalogue() -> dict:
    """index.md의 논문 목록, 논문 페이지(arXiv id -> 제목), 엔티티 페이지(이름 -> 파일)."""
    if not _CACHE:
        index = json.loads((WIKI / "index.json").read_text(encoding="utf-8"))["papers"]
        entities = {}
        for path in sorted((WIKI / "entities").glob("*.md")):
            heading = path.read_text(encoding="utf-8").split("\n", 1)[0].lstrip("# ").strip()
            entities[heading or path.stem] = path
        _CACHE.update(listing=(WIKI / "index.md").read_text(encoding="utf-8"),
                      papers={p.split("/")[-1][:-3]: title for title, p in index.items()}, entities=entities)
    return _CACHE


def choose(question: str) -> dict:
    cat = catalogue()
    schema = {"type": "object", "properties": {
        "papers": {"type": "array", "items": {"type": "string", "enum": list(cat["papers"])}, "maxItems": MAX_PAGES},
        "entities": {"type": "array", "items": {"type": "string", "enum": list(cat["entities"])},
                     "maxItems": MAX_PAGES},
        "terms": {"type": "array", "items": {"type": "string"}, "maxItems": 3}},
        "required": ["papers", "entities", "terms"]}
    user = (f"# Paper pages (arXiv id, title, proposed method)\n{cat['listing']}\n\n# Entity pages\n"
            + ", ".join(cat["entities"]) + f"\n\n# Question\n{question}")
    picked = json.loads(llm.chat(SELECT_SYSTEM, user, schema=schema, num_predict=256)["text"])
    papers = list(dict.fromkeys(picked["papers"]))[:MAX_PAGES]  # 모델이 같은 페이지를 되풀이해 고르기도 합니다
    # 검색어는 질문에 그대로 적힌 이름만 씁니다(모델이 질문에 없는 이름이나 R@1 같은 지표를 넣었습니다).
    terms = [t.strip() for t in dict.fromkeys(picked["terms"])
             if len(t.strip()) >= 3 and t.strip().lower() in question.lower() and not re.fullmatch(r"R@?\d+", t.strip())]
    return {"papers": papers, "entities": list(dict.fromkeys(picked["entities"]))[:max(0, MAX_PAGES - len(papers))],
            "terms": terms}


def search(terms: list, skip: set) -> dict:
    """위키 전체에서 이름이 들어 있는 줄을 찾습니다(grep). 읽기로 고르지 않은 페이지마다 {라벨: [(절 제목, 줄)]}.
    위키가 커지면 페이지 하나로는 모자라, 이름이 적힌 곳을 찾는 검색을 함께 씁니다."""
    cat = catalogue()
    pattern = re.compile(r"(?<![A-Za-z0-9\-])(?:" + "|".join(re.escape(t) for t in terms) + r")(?![A-Za-z0-9])",
                         re.I) if terms else None
    found = {}
    if not pattern:
        return found
    pages = [(a, WIKI / "papers" / f"{a}.md") for a in cat["papers"]] + [
        (f"entity {n}", p) for n, p in cat["entities"].items()]
    for label, path in pages:
        if label in skip or not path.exists():
            continue
        section, hits = "", []
        for line in page_body(path.read_text(encoding="utf-8")).split("\n"):
            if line.startswith("#"):
                section = line.lstrip("# ").strip()
            elif line.strip() and pattern.search(line) and not line.startswith("| :---"):
                hits.append((section, line.strip()[:SNIPPET_CHARS]))
        if hits:
            found[label] = hits[:MAX_HITS_PER_PAGE]
    return found


def ask(question: str) -> dict:
    cat = catalogue()
    picked = choose(question)
    labels, texts = {}, {}
    for arxiv in picked["papers"]:
        path = WIKI / "papers" / f"{arxiv}.md"
        if path.exists():
            labels[f"W{len(labels) + 1}"] = arxiv
            texts[f"W{len(labels)}"] = path.read_text(encoding="utf-8")
    for name in picked["entities"]:
        labels[f"W{len(labels) + 1}"] = f"entity {name}"
        texts[f"W{len(labels)}"] = cat["entities"][name].read_text(encoding="utf-8")
    # 검색: 고르지 않은 페이지에서 질문의 이름이 든 줄. 페이지마다 id를 붙이고 총량을 제한합니다.
    hits = search(picked["terms"], set(labels.values()))
    snippets, used = {}, 0
    for label, lines in hits.items():
        body = "\n".join(f"[{section}] {line}" for section, line in lines)
        if used + len(body) > SEARCH_CHARS:
            break
        used += len(body)
        w = f"W{len(labels) + 1}"
        labels[w] = f"{label} (lines that mention {', '.join(picked['terms'])})"
        snippets[w] = body
    # 읽기로 고른 페이지는 남은 근거 상한을 똑같이 나눕니다(answer.fit과 같은 규칙)
    limit = (MAX_CHARS - used) // max(1, len(texts))
    material = {w: f"## [{w}] wiki page of {labels[w]}\n" + page_body(t)[:limit] for w, t in texts.items()}
    material.update({w: f"## [{w}] wiki page of {labels[w]}\n{b}" for w, b in snippets.items()})
    fallback = False
    try:
        answer, check = kb_ask.compose(ANSWER_SYSTEM, wiki_request(material, question), [], labels, material)
    except llm.Truncated:
        # 답이 같은 말을 되풀이하다 잘리면(9B 모델) 짧게, 되풀이 없이 쓰라고 하고 한 번 더 답합니다.
        fallback = True
        answer, check = kb_ask.compose(ANSWER_SYSTEM, wiki_request(material, question, BRIEF), [], labels, material)
    return {"answer": answer, "citations": check, "pages": labels, "chosen": picked, "fallback": fallback}


BRIEF = ("Answer briefly: at most eight sentences or list items, say each fact once and never repeat a sentence.")


def wiki_request(material: dict, question: str, note: str = "") -> str:
    return ("# Wiki pages\n" + ("\n\n---\n\n".join(material.values()) or "(none)") + f"\n\n# Question\n{question}"
            + (f"\n\n{note}" if note else ""))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("question", nargs="?")
    parser.add_argument("--file")
    args = parser.parse_args()
    if args.question:
        out = ask(args.question)
        print(json.dumps({"pages": out["pages"], "citations": out["citations"]}, ensure_ascii=False))
        print("\n" + out["answer"])
        return
    questions = [q.strip() for q in open(args.file, encoding="utf-8") if q.strip()]
    log = RUNS / "wiki_ask.jsonl"
    with log.open("w", encoding="utf-8", newline="\n") as f:
        for number, question in enumerate(questions, start=1):
            began = time.time()
            try:
                out = ask(question)
            except (RuntimeError, ValueError, KeyError) as error:
                out = {"answer": None, "error": str(error)[:300]}
            row = {"id": f"q{number}", "question": question, **out, "seconds": round(time.time() - began, 1),
                   "total": len(questions)}
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            chosen = out.get("chosen") or {}
            print(f'{number}/{len(questions)} {row["seconds"]}s {question}\n  chosen: {chosen.get("papers")} '
                  f'{chosen.get("entities")} terms {chosen.get("terms")}; pages given {len(out.get("pages") or {})}'
                  f'{" (fallback)" if out.get("fallback") else ""}\n  -> {str(row["answer"])[:260]!r}', flush=True)


if __name__ == "__main__":
    sys.exit(main())
