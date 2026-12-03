"""조건 1: 일반 RAG. 원문 조각을 BM25와 임베딩으로 검색해 답합니다.

사용: python src/rag.py --stage dev|dev3|build|after [--no-title-filter]

  dev    개발 질문, 색인은 33편 전체 (평가 논문은 검색을 어렵게 하는 방해 문서)
  dev3   개발 질문, 색인은 개발 3편
  build  구축 질문, 색인은 구축 20편
  after  구축+증분 질문, 색인은 구축+증분 30편

질문에 따옴표로 적힌 논문 제목이 색인의 제목과 같으면 그 논문 안에서 검색합니다.
--no-title-filter는 이 기능을 끄고 색인 전체에서 검색합니다.
"""
import argparse
import hashlib
import json
import math
import re
import time
from collections import Counter

import llm
from answer import answer, by_method_name, questions_for, run_questions
from download_papers import ROOT, read_papers
from stages import STAGES, papers_for

PARSED = ROOT / "raw" / "parsed"
CACHE = ROOT / "raw" / "index"
RUNS = ROOT / "eval" / "runs"

TEXT_CHARS = 1800       # 본문 조각 크기
TABLE_CHARS = 4000      # 이보다 큰 표는 머리 행을 반복해 나눔
HEADER_ROWS = 3
TOP_SINGLE = 12         # 논문 하나를 묻는 질문의 조각 수
TOP_PER_PAPER = 4       # 여러 논문 질문에서 논문당 조각 수
MAX_CHARS = 60000       # 근거 전체 상한 (문맥 32K 토큰 안에 들도록)
TOP_GLOBAL = 12         # 제목 필터를 쓰지 않을 때
TOP_PER_NAME = 5        # 방법 이름이 여럿인 질문의 이름당 조각 수 (1단계 검색)
PAPERS_PER_NAME = 2     # 2단계 검색에서 이름당 논문 후보 수
RRF_K = 60
RAG_STAGES = {**STAGES,
              "dev": ({"dev", "build", "incremental"}, {"dev"}),  # 개발 질문, 색인 33편
              "dev3": ({"dev"}, {"dev"})}  # 개발 3편 색인


# ---------- 조각 나누기 ----------

def blocks(text: str) -> list:
    """(종류, 내용) 목록. 종류는 heading / table / caption / text."""
    result, table = [], []
    for line in text.split("\n"):
        if line.startswith("|"):
            table.append(line)
            continue
        if table:
            result.append(("table", "\n".join(table)))
            table = []
        if not line.strip():
            continue
        if line.startswith("#"):
            result.append(("heading", line.lstrip("# ").strip()))
        elif re.match(r"Table\s*\.?\s*[\dIVX]+\s*[:.|]", line):
            result.append(("caption", line))
        else:
            result.append(("text", line))
    if table:
        result.append(("table", "\n".join(table)))
    return result


def attach_captions(items: list) -> list:
    """표 제목을 표에 붙입니다. 제목이 표 앞인지 뒤인지는 논문마다 달라 문서별로 판단합니다."""
    kinds = [k for k, _ in items]
    before = after = 0
    for i, kind in enumerate(kinds):
        if kind in ("table", "caption") and (i == 0 or kinds[i - 1] not in ("table", "caption")):
            run = []
            while i < len(kinds) and kinds[i] in ("table", "caption"):
                run.append(kinds[i])
                i += 1
            if len(run) > 1 and len(set(run)) == 2:
                before += run[0] == "caption"
                after += run[0] == "table"
    step = 1 if before > after else -1  # 제목에서 표가 있는 방향

    owner = {}
    for i, kind in enumerate(kinds):
        if kind != "caption":
            continue
        for j in (i + step, i - step):
            if 0 <= j < len(items) and kinds[j] == "table" and j not in owner:
                owner[j] = i
                break
    used = set(owner.values())
    merged = []
    for i, (kind, content) in enumerate(items):
        if i in used:
            continue
        if i in owner:
            content = items[owner[i]][1] + "\n" + content
        merged.append(("text" if kind == "caption" else kind, content))
    return merged


def split_table(content: str) -> list:
    if len(content) <= TABLE_CHARS:
        return [content]
    lines = content.split("\n")
    first_row = next((i for i, line in enumerate(lines) if line.startswith("|")), 0)
    head = lines[:first_row + HEADER_ROWS]
    parts, current = [], list(head)
    for line in lines[first_row + HEADER_ROWS:]:
        if len("\n".join(current + [line])) > TABLE_CHARS and len(current) > len(head):
            parts.append("\n".join(current))
            current = list(head)
        current.append(line)
    parts.append("\n".join(current))
    return parts


def chunk_paper(paper_id: str, title: str, text: str) -> list:
    chunks, buffer, section = [], [], ""

    def add(body: str, where: str):
        chunks.append({"id": f"{paper_id}#{len(chunks):03d}", "paper": paper_id, "section": where,
                       "text": f"[{title}] {where}\n{body}"})

    def flush():
        if buffer:
            add("\n".join(buffer), section)
            buffer.clear()

    for kind, content in attach_captions(blocks(text)):
        if kind == "heading":
            flush()
            section = content
        elif kind == "table":
            flush()
            for part in split_table(content):
                add(part, section)
        else:
            if buffer and len("\n".join(buffer + [content])) > TEXT_CHARS:
                flush()
            buffer.append(content)
    flush()
    return chunks


# ---------- 검색 ----------

def tokens(text: str) -> list:
    return re.findall(r"r@\d+|[a-z0-9]+(?:\.\d+)?", text.lower())


class Index:
    def __init__(self, chunks: list, vectors: list = None):
        self.chunks = chunks
        self.vectors = vectors
        self.counts = [Counter(tokens(c["text"])) for c in chunks]
        self.lengths = [sum(c.values()) for c in self.counts]
        self.average = sum(self.lengths) / max(1, len(chunks))
        frequency = Counter(t for c in self.counts for t in c)
        self.idf = {t: math.log(1 + (len(chunks) - n + 0.5) / (n + 0.5)) for t, n in frequency.items()}

    def bm25(self, query: str, i: int, k1: float = 1.5, b: float = 0.75) -> float:
        norm = k1 * (1 - b + b * self.lengths[i] / self.average)
        return sum(self.idf.get(t, 0) * self.counts[i][t] * (k1 + 1) / (self.counts[i][t] + norm)
                   for t in set(tokens(query)) if t in self.counts[i])

    def search(self, query: str, k: int, paper: str = None, query_vector: list = None) -> list:
        """BM25 순위와 임베딩 순위를 reciprocal rank fusion으로 합칩니다."""
        pool = [i for i, c in enumerate(self.chunks) if paper is None or c["paper"] == paper]
        rankings = [sorted(pool, key=lambda i: -self.bm25(query, i))]
        if query_vector is not None:
            rankings.append(sorted(
                pool, key=lambda i: -sum(a * b for a, b in zip(query_vector, self.vectors[i]))))
        score = Counter()
        for ranking in rankings:
            for rank, i in enumerate(ranking, start=1):
                score[i] += 1 / (RRF_K + rank)
        return [self.chunks[i] for i in sorted(pool, key=lambda i: (-score[i], i))[:k]]

    def abstract(self, paper: str) -> dict:
        own = [c for c in self.chunks if c["paper"] == paper]
        return next((c for c in own if "abstract" in c["section"].lower()), own[0])


def retrieve(index: Index, question: str, titles: dict, title_filter: bool,
             two_stage: bool = True) -> list:
    quoted = re.findall(r'"([^"]+)"', question)
    papers = [titles[t] for t in quoted if t in titles] if title_filter else []
    if not papers:
        if by_method_name(question) and two_stage:
            return retrieve_by_name(index, question, quoted)
        if len(quoted) > 1 and not any(t in titles for t in quoted):
            return retrieve_each_name(index, question, quoted)
        return within_budget(index.search(question, TOP_GLOBAL, query_vector=llm.embed([question])[0]),
                             MAX_CHARS)
    # 제목은 논문을 고르는 데 썼으므로 논문 안 검색어에서는 제외합니다.
    query = re.sub(r'"[^"]+"', "", question)
    vector = llm.embed([query])[0]
    found = []
    for paper in papers:
        chosen = index.search(query, TOP_SINGLE if len(papers) == 1 else TOP_PER_PAPER,
                              paper=paper, query_vector=vector)
        first = index.abstract(paper)  # 제안 방법의 이름을 알 수 있게 초록을 항상 포함
        ranked = [first] + [c for c in chosen if c["id"] != first["id"]]
        found += within_budget(ranked, MAX_CHARS // len(papers))
    return found


def retrieve_by_name(index: Index, question: str, names: list) -> list:
    """2단계 검색: 이름으로 초록을 검색해 논문 후보를 고른 뒤 그 논문 안에서 검색합니다."""
    abstracts = [index.abstract(p) for p in dict.fromkeys(c["paper"] for c in index.chunks)]
    position = {c["id"]: i for i, c in enumerate(index.chunks)}
    first_stage = Index(abstracts, [index.vectors[position[c["id"]]] for c in abstracts])
    query = re.sub(r'"[^"]+";?', "", question)
    vectors = llm.embed([query] + names)
    papers = dict.fromkeys(
        c["paper"] for name, vector in zip(names, vectors[1:])
        for c in first_stage.search(name, PAPERS_PER_NAME, query_vector=vector))
    found = []
    for paper in papers:
        first = index.abstract(paper)
        chosen = index.search(query, TOP_SINGLE if len(names) == 1 else TOP_PER_PAPER,
                              paper=paper, query_vector=vectors[0])
        ranked = [first] + [c for c in chosen if c["id"] != first["id"]]
        found += within_budget(ranked, MAX_CHARS // len(papers))
    return found


def retrieve_each_name(index: Index, question: str, names: list) -> list:
    """방법 이름이 여럿이면 이름마다 따로 검색해 한 방법이 조각을 독차지하지 않게 합니다."""
    base = re.sub(r'"[^"]+";?', "", question)
    queries = [f"{name} {base}" for name in names]
    found, seen = [], set()
    for query, vector in zip(queries, llm.embed(queries)):
        chosen = index.search(query, TOP_PER_NAME, query_vector=vector)
        new = [c for c in within_budget(chosen, MAX_CHARS // len(names)) if c["id"] not in seen]
        seen.update(c["id"] for c in new)
        found += new
    return found


def within_budget(ranked: list, limit: int) -> list:
    """순위가 높은 조각부터 글자 수 상한까지 담습니다."""
    kept, used = [], 0
    for chunk in ranked:
        if used + len(chunk["text"]) <= limit:
            kept.append(chunk)
            used += len(chunk["text"])
    return kept


def embed_chunks(chunks: list) -> list:
    """조각 임베딩은 raw/index/에 저장해 다시 씁니다."""
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"{llm.EMBED_MODEL}.json"
    cache = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    keys = [hashlib.sha256(c["text"].encode("utf-8")).hexdigest() for c in chunks]
    missing = {k: c["text"] for k, c in zip(keys, chunks) if k not in cache}
    if missing:
        print(f"embedding {len(missing)} chunks", flush=True)
        cache.update(zip(missing, llm.embed(list(missing.values()))))
        path.write_text(json.dumps(cache), encoding="utf-8")
    return [cache[k] for k in keys]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=RAG_STAGES, required=True)
    parser.add_argument("--no-title-filter", action="store_true", help="제목 질문만, 색인 전체에서 검색")
    parser.add_argument("--plain-names", action="store_true", help="이름 질문만, 2단계 검색 없이")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    corpus_splits, question_stages = RAG_STAGES[args.stage]

    papers = papers_for(args.stage) if args.stage.startswith("smoke") \
        else [p for p in read_papers() if p["split"] in corpus_splits]
    titles = {p["title"]: p["arxiv_id"] for p in papers}
    started = time.time()
    chunks = [c for p in papers for c in chunk_paper(
        p["arxiv_id"], p["title"], (PARSED / f'{p["arxiv_id"]}.md').read_text(encoding="utf-8"))]
    index = Index(chunks, embed_chunks(chunks))
    print(f"index: {len(papers)} papers, {len(chunks)} chunks, {time.time() - started:.0f}s", flush=True)

    questions = questions_for(args.stage, question_stages)
    # 변형 실행은 영향을 받는 질문만 풉니다.
    if args.no_title_filter:
        questions = [q for q in questions if not by_method_name(q["question"])]
    if args.plain_names:
        questions = [q for q in questions if by_method_name(q["question"])]

    # 검색을 먼저 끝내고 임베딩 모델을 내려, 두 모델이 GPU에서 번갈아 올라오지 않게 합니다.
    retrieved = {q["question"]: retrieve(index, q["question"], titles, not args.no_title_filter,
                                         not args.plain_names) for q in questions}
    llm.unload(llm.EMBED_MODEL)

    def answer_one(question: str) -> dict:
        found = retrieved[question]
        return {**answer(question, "\n\n---\n\n".join(c["text"] for c in found)),
                "chunks": [c["id"] for c in found]}

    suffix = ("_nofilter" if args.no_title_filter else "") + ("_plainnames" if args.plain_names else "")
    out = RUNS / f"rag_{args.stage}{suffix}.jsonl"
    run_questions(out, questions, answer_one, args.resume)
    print(f"saved {out.relative_to(ROOT)}  채점: python src/score.py {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
