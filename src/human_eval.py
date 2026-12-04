"""사람 판정 시험: 관계, 비교, 설명 질문에 두 조건이 답하고, 사람이 조건을 모른 채 항목별로 판정합니다.

사용: python src/human_eval.py answer [--questions eval/human/trial_questions.jsonl]   두 조건의 답
      python src/human_eval.py items                                                 항목으로 나누고 합치기
      python src/human_eval.py code                                                  코드 판정(비교 관계 항목)
      python src/human_eval.py serve [--port 8766]                                  판정 화면
      python src/human_eval.py report                                                조건별 집계

- 조건: kb(지식 베이스와 위키, src/kb_ask.py), rag(조건 1의 검색, 답 단계만 자유 서술).
  두 조건은 같은 모델, 같은 33편, 같은 id 인용 형식과 다시 쓰기 규칙(kb_ask.compose)을 씁니다.
- 판정 기준과 계산 방법은 docs/PLAN.md의 사람 판정 시험 절에 답을 보기 전에 적었습니다.
- 정답을 만들지 않습니다. 사람의 판정은 평가 단계에서만 쓰고 파이프라인에 들어가지 않습니다.
"""
import argparse
import json
import random
import re
import time
from collections import Counter, defaultdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import kb_ask
import llm
import names
import rag
import tables
import wiki_ask
from download_papers import ROOT, read_papers
from wiki import PARSED

OUT = ROOT / "eval" / "human"
DIR = OUT / "main"  # 질문 묶음마다 폴더(trial: 3문제 시험, main: 30문제). main()에서 --set으로 바꿉니다.
VERDICTS = ("correct", "wrong", "unsure", "meta")  # meta: 확인할 사실이 아닌 문장, 집계에서 제외
ARXIV = re.compile(r"\d{4}\.\d{4,5}")
RAG_SYSTEM = (
    "You answer questions about video retrieval research using only the given paper excerpts. Each excerpt has "
    "a number id and is labelled with its paper. After every fact you use, write the id of the excerpt it comes "
    "from in square brackets, for example [3]; for a list, put the id after each item. Write only ids, not table "
    "numbers or quotes; the sources are attached to your answer afterwards. When you compare results from "
    "different test splits or settings, note that they are not directly comparable. If the given material does "
    "not contain the answer, say that you do not know.")


def read_jsonl(path) -> list:
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()] if path.exists() else []


# ---------- 답 ----------
def answer_all(questions: list) -> None:
    out = DIR / "answers.jsonl"
    total = 2 * len(questions)
    # 이어 하기: 이미 답한 (질문, 조건)은 건너뜁니다. 실패한 답은 다시 풉니다.
    done = {(r["id"], r["condition"]) for r in read_jsonl(out) if r.get("answer") or r.get("error", "").startswith("출력이")}
    kept = [r for r in read_jsonl(out) if (r["id"], r["condition"]) in done]
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kept), encoding="utf-8")
    with out.open("a", encoding="utf-8", newline="\n") as f:
        def write(q, condition, began, result):
            row = {"id": q["id"], "condition": condition, "question": q["question"], **result,
                   "seconds": round(time.time() - began, 1), "total": total}
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            print(f'{q["id"]} {condition} {row["seconds"]}s {str(row.get("answer"))[:120]!r}', flush=True)

        # RAG 먼저: 검색(임베딩 모델)을 모두 끝내고 내려, 두 모델이 GPU에서 번갈아 올라오지 않게 합니다.
        papers = read_papers()
        chunks = [c for p in papers for c in rag.chunk_paper(
            p["arxiv_id"], p["title"], (PARSED / f'{p["arxiv_id"]}.md').read_text(encoding="utf-8"))]
        index = rag.Index(chunks, rag.embed_chunks(chunks))
        titles = {p["title"]: p["arxiv_id"] for p in papers}
        todo = [q for q in questions if (q["id"], "rag") not in done]
        found = {q["id"]: rag.retrieve(index, q["question"], titles, True) for q in todo}
        llm.unload(llm.EMBED_MODEL)
        for q in todo:
            began = time.time()
            try:
                given = [{"relation": f'{c["paper"]} {c["section"]}', "evidence": f'excerpt {c["id"]}'}
                         for c in found[q["id"]]]
                context = "\n\n".join(f'## [{n}] {c["paper"]}, {c["section"]}\n{c["text"]}'
                                      for n, c in enumerate(found[q["id"]], 1))
                excerpts = {str(n): c["text"] for n, c in enumerate(found[q["id"]], 1)}
                text, check = kb_ask.compose(RAG_SYSTEM, f"# Paper excerpts\n{context}\n\n# Question\n{q['question']}",
                                             given, {}, excerpts)
                write(q, "rag", began, {"answer": text, "citations": check, "chunks": [c["id"] for c in found[q["id"]]]})
            except (RuntimeError, ValueError, KeyError) as error:
                write(q, "rag", began, {"answer": None, "error": str(error)[:300]})
        kb = kb_ask.KnowledgeBase()
        for q in [q for q in questions if (q["id"], "kb") not in done]:
            began = time.time()
            try:
                result = kb_ask.ask(kb, q["question"])
                write(q, "kb", began, {"answer": result["answer"], "citations": result["citations"],
                                       "plan": result["plan"], "notes": result["notes"]})
            except (RuntimeError, ValueError, KeyError) as error:
                write(q, "kb", began, {"answer": None, "error": str(error)[:300]})


def scope_questions() -> list:
    """이 묶음에서 판정에 쓰는 질문(round2는 origin.json의 10개, 그 밖에는 subset.json의 질문)."""
    origin = DIR / "origin.json"
    ids = set(json.loads(origin.read_text(encoding="utf-8"))["questions"]) if origin.exists() else chosen_questions()
    return [q for q in read_jsonl(DIR / "questions.jsonl") if q["id"] in ids]


def answer_wiki() -> None:
    """위키만 쓰는 조건(src/wiki_ask.py)의 답. kb, rag의 답(answers.jsonl)이 바뀌지 않게 answers_wiki.jsonl에 따로 씁니다."""
    out = DIR / "answers_wiki.jsonl"
    done = {r["id"] for r in read_jsonl(out) if r.get("answer")}
    kept = [r for r in read_jsonl(out) if r["id"] in done]
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kept), encoding="utf-8", newline="\n")
    todo = [q for q in scope_questions() if q["id"] not in done]
    with out.open("a", encoding="utf-8", newline="\n") as f:
        for q in todo:
            began = time.time()
            try:
                result = wiki_ask.ask(q["question"])
                row = {"answer": result["answer"], "citations": result["citations"], "pages": result["pages"],
                       "chosen": result["chosen"], "fallback": result["fallback"]}
            except (RuntimeError, ValueError, KeyError) as error:
                row = {"answer": None, "error": str(error)[:300]}
            row = {"id": q["id"], "condition": "wiki", "question": q["question"], **row,
                   "seconds": round(time.time() - began, 1), "total": len(todo)}
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            print(f'{q["id"]} wiki {row["seconds"]}s {str(row.get("answer"))[:120]!r}', flush=True)


def extend_items() -> None:
    """위키만 쓰는 조건의 답을 기존 항목(items.json)에 더합니다. 기존 항목의 번호와 글은 바꾸지 않습니다.
    같은 항목(item_key가 같음)이면 그 항목의 조건에 wiki를 더하고, 새 항목이면 번호를 이어서 붙입니다.
    새로 만든 항목은 added_by가 wiki입니다. 이미 있는 판정은 그대로 유효합니다."""
    kb = kb_ask.KnowledgeBase()
    types = {q["id"]: q["type"] for q in read_jsonl(DIR / "questions.jsonl")}
    # 다시 실행해도 같은 결과가 되도록 처음 항목(kb, rag, kb_before)을 items_base.json에 보관하고 거기서 시작합니다.
    base = DIR / "items_base.json"
    if not base.exists():
        base.write_text((DIR / "items.json").read_text(encoding="utf-8"), encoding="utf-8")
    items = json.loads(base.read_text(encoding="utf-8"))
    by_key = {(i["question_id"], i["key"]): i for i in items}
    number = max((int(i["id"][1:]) for i in items), default=0)
    rng = random.Random(0)
    parts_total, joined, merged_new, added = 0, 0, 0, []
    for row in read_jsonl(DIR / "answers_wiki.jsonl"):
        parts = items_of(row.get("answer"))
        parts_total += len(parts)
        for text in parts:
            key = (row["id"], item_key(kb, text))
            if key in by_key:
                item = by_key[key]
                if item.get("added_by") == "wiki":
                    merged_new += 1
                else:
                    joined += 1
                if "wiki" not in item["conditions"]:
                    item["conditions"].append("wiki")
                item["texts"].append(text)
            else:
                item = {"question_id": row["id"], "question": row["question"], "texts": [text],
                        "conditions": ["wiki"], "key": key[1], "added_by": "wiki"}
                by_key[key] = item
                added.append(item)
    rng.shuffle(added)
    for item in added:
        number += 1
        item["id"] = f"i{number}"
        item["text"] = max(item["texts"], key=len)
        item["passages"] = passages(kb, item["question"], item["text"], types[item["question_id"]])
    (DIR / "items.json").write_text(json.dumps(items + added, ensure_ascii=False, indent=1), encoding="utf-8")
    # 말없이 버리는 것이 없는지: 답에서 나눈 항목 수 = 기존 항목에 합친 수 + 새 항목에 합친 수 + 새 항목 수
    print(f"wiki answer items: {parts_total} = joined an existing item {joined} + joined a new item {merged_new} + "
          f"new items {len(added)}; items now {len(items) + len(added)} (before {len(items)})")
    assert parts_total == joined + merged_new + len(added)


# ---------- 항목 ----------
def clean(text: str) -> str:
    """인용 id와 꾸밈을 뗍니다. RAG 답의 '(Excerpt [1], [9])'와 제목을 감싼 대괄호도 뗍니다."""
    text = re.sub(r"\s*\((?:Excerpts?|excerpts?)\s[^)]*\)", "", text)
    text = re.sub(r"\s*\[(?:W?\d+\s*,?\s*)+\]", "", text)
    text = re.sub(r"\[([^\]]{4,})\]", r"\1", text)
    return re.sub(r"\*\*|__", "", text).strip(" -*")


CODE_BLOCK = re.compile(r"\n\n[^\n]*\(added by code[^\n]*(?:\n- [^\n]*)*")


def items_of(answer: str) -> list:
    """목록 답은 목록 항목, 서술은 문장이 항목입니다. 도입 문장(콜론으로 끝남)과 모른다는 답은 제외합니다.
    코드가 붙인 블록(기준값, 근거 점검)은 모델이 답한 것이 아니라 항목에서 뺍니다."""
    body = CODE_BLOCK.sub("", (answer or "").split("\n\nSources\n")[0]).strip()
    if not body or (re.search(r"do not know|don't know", body, re.I) and len(body) < 300):
        return []
    parts = []
    for line in [l.strip() for l in body.split("\n") if l.strip()]:
        if re.match(r"([*\-•]|\d+\.)\s", line):
            parts.append(re.sub(r"^([*\-•]|\d+\.)\s+", "", line))
        else:
            for sentence in re.split(r"(?<=[.!?])\s+(?=[A-Z(])", line):
                parts += inline_list(sentence)
    # CE, MMT처럼 짧은 방법 이름도 항목입니다. 글자가 두 개 이상이면 둡니다.
    return [clean(p) for p in parts if re.search(r"[A-Za-z]{2}", clean(p)) and not clean(p).endswith(":")]


CITE = r"\[(?:W?\d+\s*,?\s*)+\]"


def inline_list(sentence: str) -> list:
    """'... against HERO: A (id) [1], B (id) [2], and C [3].'처럼 한 문장에 쓴 목록은 원소마다 항목으로 나눕니다.
    인용이 두 개 이상이고 인용 뒤가 쉼표나 and로 이어질 때만 나눕니다."""
    if len(re.findall(CITE, sentence)) < 2 or not re.search(CITE + r"\s*(,|and\s)", sentence):
        return name_list(sentence) or [sentence]
    body = sentence.split(": ", 1)[1] if ": " in sentence.split("[")[0] else sentence
    pieces = re.split(r"(?<=\])\s*,\s*(?:and\s+)?|(?<=\])\s+and\s+", body)
    return [p.strip().rstrip(".") for p in pieces if re.search(r"[A-Za-z]{2}", p)]


def name_list(sentence: str) -> list:
    """'... the following baselines: A, B, C, and D [1][2][3][4]'처럼 콜론 뒤에 이름만 쉼표로 이은 목록(인용은 끝에 몰림).
    원소가 4개 이상이고 모두 4단어 이하일 때만 나눕니다. 설명 문장의 짧은 나열은 그대로 둡니다. 아니면 []."""
    if ": " not in sentence:
        return []
    body = re.sub(r"(\s*" + CITE + r")+\s*\.?\s*$", "", sentence.split(": ", 1)[1]).rstrip(". ")
    pieces = [p.strip() for p in re.split(r",\s*(?:and\s+)?|\s+and\s+", body) if p.strip()]
    # 괄호 안의 쉼표에서 자르면 안 됩니다('as reported (27 rows, best 41.4)'). 원소마다 괄호 짝이 맞아야 합니다.
    if len(pieces) < 4 or any(len(p.split()) > 4 or p.count("(") != p.count(")") for p in pieces):
        return []
    return pieces


def head_of(text: str) -> str:
    return re.split(r"\s[(\-–:]|:|\s(?:achieves|reports|with|has|is|builds|uses)\s", text)[0].strip()


def papers_named(kb, text: str) -> list:
    """글에 든 arXiv id, 그리고 글의 앞부분 이름이 코퍼스 논문의 방법이면 그 논문."""
    ids = list(dict.fromkeys(ARXIV.findall(text)))
    # 논문 제목을 그대로 쓴 항목(RAG 답)은 그 논문으로 봅니다.
    if not ids:
        ids = [p["arxiv_id"] for p in read_papers() if len(names.key(p["title"])) >= 20
               and names.key(p["title"]) in names.key(text)]
    mid = kb.method(head_of(text))
    if not ids and mid and kb.kb["methods"][mid]["paper"]:
        ids = [kb.kb["methods"][mid]["paper"]]
    return ids


def item_key(kb, text: str) -> str:
    """같은 항목은 한 번만 판정합니다: 같은 논문(또는 이름)과 같은 수치."""
    ids = papers_named(kb, text)
    numbers = sorted(set(re.findall(r"\d+\.\d+|\d+(?=%)", ARXIV.sub(" ", text))))
    if ids or numbers:
        return "|".join(ids or [names.key(head_of(text))[:40]]) + "|" + ",".join(numbers)
    return names.key(text)[:160]


def targets_of(kb, question: str) -> list:
    """질문에 나온 방법의 모든 이름(원문에서 찾을 낱말)."""
    found = []
    for mid, m in kb.kb["methods"].items():
        labels = [m["label"]] + m["aliases"]
        if any(len(a) >= 3 and re.search(r"(?<![A-Za-z0-9\-])" + re.escape(a) + r"(?![A-Za-z0-9\-])", question, re.I)
               for a in labels):
            found += labels
    # 질문의 표기가 별칭과 조금 다르면(TeachText와 TT-CE+, TeachText-CE+) 이름 맞추기로 찾은 방법의 별칭도 씁니다.
    words = re.findall(r"[A-Za-z][\w\-+]*", question)
    for n in (1, 2, 3):
        for i in range(len(words) - n + 1):
            phrase = " ".join(words[i:i + n])
            if any(c.isupper() for c in phrase[1:] + phrase[:1]) and len(phrase) >= 3:
                mid = kb.method(phrase)
                if mid:
                    found += [kb.kb["methods"][mid]["label"]] + kb.kb["methods"][mid]["aliases"]
    return list(dict.fromkeys(a for a in found if len(a) >= 3))


def lines_with_captions(source: str) -> list:
    """원문의 (줄, 그 줄이 속한 표의 제목). 표 제목이 표 앞인지 뒤인지는 논문마다 달라 rag.attach_captions가 문서별로 정합니다.
    예전에는 제목을 '직전의 Table 줄'로 보아, 제목이 표 아래에 있는 논문(QB-Norm 등)은 표마다 앞 표의 제목이 붙었습니다."""
    source = re.sub(r"^TABLE(?=\s*[\dIVX]+\b)", "Table", source, flags=re.M)  # IEEE 형식(tables.py와 같은 처리)
    pairs = []
    headings = iter([line for line in source.split("\n") if line.startswith("#") and line.strip()])
    for kind, content in rag.attach_captions(rag.blocks(source)):
        if kind != "table":
            # rag.blocks는 제목 줄의 #을 떼므로, 화면에 보이던 원래 줄(# 제목)로 되돌립니다
            pairs.append((next(headings) if kind == "heading" else content, ""))
            continue
        lines = content.split("\n")
        caption = lines[0][:160] if not lines[0].startswith("|") else ""
        pairs += [(line, caption) for line in lines[1 if caption else 0:]]
    return pairs


def passages(kb, question: str, text: str, kind: str) -> list:
    """조건과 관계없이 같은 방식으로 원문 대목을 고릅니다: 질문의 방법 이름, 항목의 이름과 수치, 낱말 겹침.
    항목의 논문에서 3줄, 질문에 나온 방법의 논문에서 2줄까지 고릅니다."""
    targets = targets_of(kb, question)
    own = papers_named(kb, text)
    quota = {p: 3 for p in own}
    for t in targets:
        mid = kb.method(t)
        if mid and kb.kb["methods"][mid]["paper"]:
            quota.setdefault(kb.kb["methods"][mid]["paper"], 2)
    papers = list(quota)
    numbers = set(re.findall(r"\d+\.\d+", ARXIV.sub(" ", text)))
    head = head_of(text)
    # 두 글자 이름은 대문자일 때만 씁니다(CE, MMT 같은 약칭).
    usable = len(head) >= 3 or (len(head) == 2 and head.isupper())
    head = head.lower()
    head_re = re.compile(r"(?<![a-z0-9\-])" + re.escape(head) + r"(?![a-z0-9])") if usable else None
    words = set(re.findall(r"[a-z]{4,}", text.lower()))
    picked = []
    for paper in papers:
        # 질문 방법의 자기 논문에서는 그 이름이 거의 모든 줄에 있어 변별력이 없으므로, 항목 이름에 무게를 둡니다.
        target_weight, head_weight = (4, 2) if paper in own else (0, 4)
        path = PARSED / f"{paper}.md"
        if not path.exists():
            continue
        scored = []
        for line, caption in lines_with_captions(path.read_text(encoding="utf-8")):
            if not line.strip() or len(line) > 2000:
                continue
            low = line.lower()
            # 질문의 방법 이름과 항목의 수치가 든 줄(대개 표의 행)을 먼저 고릅니다.
            # 관계, 비교 질문은 표의 행이, 설명 질문은 본문 문장이 근거입니다(질문 유형은 미리 정함).
            overlap = len(words & set(re.findall(r"[a-z]{4,}", low))) / max(1, len(words))
            table_row = line.startswith("|") and bool(re.search(r"\d", line))
            score = (target_weight * any(t.lower() in low for t in targets) + 3 * sum(n in line for n in numbers)
                     + head_weight * bool(head_re and head_re.search(low))
                     + ((4 * overlap - line.startswith("|")) if kind == "explanation" else (overlap + table_row)))
            if score >= 2:
                scored.append((score, caption if line.startswith("|") else "", line[:700]))
        scored.sort(key=lambda x: -x[0])
        picked += [{"paper": paper, "caption": c, "line": l} for _, c, l in scored[:quota[paper]]]
    return picked


def build_items() -> None:
    kb = kb_ask.KnowledgeBase()
    questions = {q["id"]: q for q in read_jsonl(DIR / "questions.jsonl")}
    pooled = {}
    counts = Counter()
    for row in read_jsonl(DIR / "answers.jsonl"):
        parts = items_of(row.get("answer"))
        counts[(row["id"], row["condition"])] = len(parts)
        for text in parts:
            key = (row["id"], item_key(kb, text))
            item = pooled.setdefault(key, {"question_id": row["id"], "question": row["question"], "texts": [],
                                           "conditions": [], "key": key[1]})
            item["texts"].append(text)
            if row["condition"] not in item["conditions"]:
                item["conditions"].append(row["condition"])
    items = list(pooled.values())
    rng = random.Random(0)
    ordered = []
    for qid in questions:  # 질문 순서대로, 질문 안에서는 섞습니다
        group = [i for i in items if i["question_id"] == qid]
        rng.shuffle(group)
        ordered += group
    for n, item in enumerate(ordered, 1):
        item["id"] = f"i{n}"
        item["text"] = max(item["texts"], key=len)  # 합친 항목은 가장 긴 표현을 보여 줍니다
        item["passages"] = passages(kb, item["question"], item["text"], questions[item["question_id"]]["type"])
    (DIR / "items.json").write_text(json.dumps(ordered, ensure_ascii=False, indent=1), encoding="utf-8")
    # 말없이 버리는 것이 없는지: 조건별 항목 수와 합친 뒤 항목 수
    print("items per answer:", dict(counts))
    print(f"pooled items: {len(ordered)} (from {sum(counts.values())})",
          "by question:", dict(Counter(i["question_id"] for i in ordered)))


# ---------- 코드 판정 ----------
# '비교했다' 관계 질문만 코드로 판정합니다. KB의 별칭과 이름 잇기는 쓰지 않습니다(KB에 유리하게 기울지 않도록).
# 질문에 적힌 이름 그대로가 원문 표의 행 이름 칸 앞에 있으면 맞음입니다. 못 찾으면 사람에게 넘기고, 틀림은 내리지 않습니다.
INCOMING = re.compile(r"^Which papers compare against (.+)\?$")
OUTGOING = re.compile(r"^(?:What baselines does|Which methods does) (.+?) compare against\?$")
CHECK_SHARE, CHECK_MIN = 0.2, 20  # 코드 판정 중 사람이 다시 보는 몫(일치율 보고용)


def corpus_paper(name: str):
    """코퍼스 논문 중 제목의 콜론 앞 이름이 name인 논문."""
    return next((p["arxiv_id"] for p in read_papers() if names.key(p["title"].split(":")[0]) == names.key(name)), None)


def paper_of_item(text: str):
    """항목이 가리키는 코퍼스 논문 하나: arXiv id 또는 논문 제목(KB의 이름 맞추기는 쓰지 않음). 여럿이면 None."""
    ids = set(ARXIV.findall(text)) & {p["arxiv_id"] for p in read_papers()}
    if not ids:
        ids = {p["arxiv_id"] for p in read_papers() if len(names.key(p["title"])) >= 20
               and names.key(p["title"]) in names.key(text)}
    return ids.pop() if len(ids) == 1 else None


def bare(text: str, name: str) -> bool:
    """항목이 이름(과 괄호 속 id, 연도)뿐인지. 다른 주장(수치, 설명)이 붙으면 사람이 봅니다."""
    # 괄호는 id나 짧은 꼬리(ViT-B/32, 2021)일 때만 무시합니다. 괄호 속 설명도 주장입니다.
    rest = re.sub(r"\(([^)]*)\)", lambda m: " " if ARXIV.search(m.group(1)) or len(m.group(1).split()) <= 2
                  else m.group(0), text)
    rest = rest.replace(name, " ") if name else rest
    return not re.search(r"\d", rest) and len(re.findall(r"[A-Za-z]{2,}", rest)) <= 2


def table_rows(paper: str) -> list:
    """원문 표의 행마다 (이름 칸, 줄). 이름 칸은 처음 나오는 글자 칸입니다."""
    path = PARSED / f"{paper}.md"
    rows = []
    for line in (path.read_text(encoding="utf-8").split("\n") if path.exists() else []):
        if line.startswith("|") and re.search(r"\d", line):
            cell = next((c for c in tables.cells(line) if tables.is_text(c)), "")
            rows.append((re.sub(r"[*_`]", "", cell).strip(), line))
    return rows


CITED = re.compile(r"\[\d+[^\]]*\]|\([^)]*(?:19|20)\d{2}[a-z]?\)")


def row_named(paper: str, name: str, cited: bool = False):
    """이름 칸이 name으로 시작하는 표의 행(뒤가 글자, 숫자, +로 이어지면 다른 이름).
    cited면 이름 칸에 인용이 있는 행만 봅니다(논문 자신의 ablation 변형이 아닌 외부 방법)."""
    pattern = re.compile(re.escape(name.lower()) + r"(?![a-z0-9+])")
    return next((line for cell, line in table_rows(paper)
                 if pattern.match(cell.lower()) and (not cited or CITED.search(cell))), None)


def code_verdict(question: str, text: str):
    """(판정, 이유, 근거 줄) 또는 None(사람이 봄)."""
    incoming, outgoing = INCOMING.match(question), OUTGOING.match(question)
    if incoming:
        name = incoming.group(1)
        paper = paper_of_item(text)
        if not paper or paper == corpus_paper(name):
            return None
        title = next(p["title"] for p in read_papers() if p["arxiv_id"] == paper)
        head = head_of(text)
        if not (bare(text, head) or bare(text.replace(title, " "), "")):
            return None
        line = row_named(paper, name)
        return ("correct", f"{paper}의 표에 {name} 행이 있음", line) if line else None
    if outgoing:
        name = outgoing.group(1)
        paper = corpus_paper(name)
        head = head_of(text).rstrip(".,; ")
        if (not paper or len(head) < 2 or len(head) > 40 or len(head.split()) > 4 or not bare(text, head)
                or re.match(re.escape(name.lower()) + r"(?![a-z0-9])", head.lower())):
            return None
        line = row_named(paper, head, cited=True)
        return ("correct", f"{paper}의 표에 {head} 행이 있음", line) if line else None
    return None


def code_judge() -> None:
    """코드 판정과 사람이 다시 볼 표본을 code_judgments.json에 씁니다."""
    items = json.loads((DIR / "items.json").read_text(encoding="utf-8"))
    judged = {}
    for item in items:
        found = code_verdict(item["question"], item["text"])
        if found:
            judged[item["id"]] = {"verdict": found[0], "reason": found[1], "line": found[2][:300]}
    ids = sorted(judged, key=lambda i: int(i[1:]))
    check = sorted(random.Random(0).sample(ids, min(len(ids), max(CHECK_MIN, round(CHECK_SHARE * len(ids))))),
                   key=lambda i: int(i[1:]))
    (DIR / "code_judgments.json").write_text(json.dumps({"judged": judged, "check": check}, ensure_ascii=False,
                                                        indent=1), encoding="utf-8")
    relation = [i for i in items if INCOMING.match(i["question"]) or OUTGOING.match(i["question"])]
    print(f"code judged: {len(judged)} of {len(relation)} compare-relation items ({len(items)} items in all); "
          f"human re-checks {len(check)}; human sees {len(items) - len(judged) + len(check)}")
    print("by question:", dict(Counter(i["question_id"] for i in items if i["id"] in judged)))


def chosen_questions() -> set:
    """판정할 질문. subset.json이 있으면 그 질문만(판정 전에 번호 규칙으로 정함), 없으면 모두."""
    path = DIR / "subset.json"
    if path.exists():
        return set(json.loads(path.read_text(encoding="utf-8"))["questions"])
    return {q["id"] for q in read_jsonl(DIR / "questions.jsonl")}


def choose_subset(every: int) -> None:
    """질문 번호를 every로 나눈 나머지가 1인 질문만 고릅니다(m01, m04, ...)."""
    questions = read_jsonl(DIR / "questions.jsonl")
    picked = [q["id"] for q in questions if int(q["id"][1:]) % every == 1]
    rule = f"질문 번호를 {every}로 나눈 나머지가 1"
    (DIR / "subset.json").write_text(json.dumps({"rule": rule, "questions": picked}, ensure_ascii=False, indent=1),
                                     encoding="utf-8")
    print(rule, picked, dict(Counter(q["type"] for q in questions if q["id"] in picked)))


def derive(source: str, every: int, remainder: int) -> None:
    """다른 묶음의 질문 중 번호를 every로 나눈 나머지가 remainder인 것으로 새 묶음을 만듭니다.
    그 묶음에 이미 있는 KB 답은 kb_before 조건으로 가져옵니다(개선 전 시스템의 답)."""
    origin = OUT / source
    questions = [q for q in read_jsonl(origin / "questions.jsonl") if int(q["id"][1:]) % every == remainder]
    ids = {q["id"] for q in questions}
    DIR.mkdir(parents=True, exist_ok=True)
    if (DIR / "answers.jsonl").exists() or (DIR / "judgments.jsonl").exists():
        raise SystemExit(f"{DIR}에 이미 답이나 판정이 있습니다")
    (DIR / "questions.jsonl").write_text("".join(json.dumps(q, ensure_ascii=False) + "\n" for q in questions),
                                         encoding="utf-8", newline="\n")
    before = [{**a, "condition": "kb_before"} for a in read_jsonl(origin / "answers.jsonl")
              if a["id"] in ids and a["condition"] == "kb"]
    (DIR / "answers.jsonl").write_text("".join(json.dumps(a, ensure_ascii=False) + "\n" for a in before),
                                       encoding="utf-8", newline="\n")
    rule = {"source": source, "rule": f"질문 번호를 {every}로 나눈 나머지가 {remainder}",
            "questions": [q["id"] for q in questions], "kb_before_answers": len(before)}
    (DIR / "origin.json").write_text(json.dumps(rule, ensure_ascii=False, indent=1), encoding="utf-8")
    print(rule, dict(Counter(q["type"] for q in questions)))


def code_judgments() -> dict:
    path = DIR / "code_judgments.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"judged": {}, "check": []}


# ---------- 판정 화면 ----------
def judgments() -> dict:
    """항목마다 마지막 판정."""
    return {j["item"]: j for j in read_jsonl(DIR / "judgments.jsonl")}


class Handler(BaseHTTPRequestHandler):
    def send(self, status, body, kind="application/json"):
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlparse(self.path)
        query = {k: v[0] for k, v in parse_qs(url.query).items()}
        if url.path == "/":
            return self.send(200, PAGE, "text/html")
        if url.path == "/items":
            done = judgments()
            code = code_judgments()
            chosen = chosen_questions()
            types = {q["id"]: q["type"] for q in read_jsonl(DIR / "questions.jsonl")}
            # 코드가 판정한 항목은 다시 볼 표본만 보냅니다. 코드 판정 여부, 조건 이름, 합친 표현들은 보내지 않습니다(가림).
            shown = [{k: i[k] for k in ("id", "question_id", "question", "text", "passages")} |
                     {"verdict": done.get(i["id"], {}).get("verdict"), "type": types[i["question_id"]]}
                     for i in json.loads((DIR / "items.json").read_text(encoding="utf-8"))
                     if i["question_id"] in chosen and (i["id"] not in code["judged"] or i["id"] in code["check"])]
            return self.send(200, json.dumps(shown, ensure_ascii=False))
        if url.path == "/paper" and ARXIV.fullmatch(query.get("id", "")):
            path = PARSED / f'{query["id"]}.md'
            return self.send(200, path.read_text(encoding="utf-8") if path.exists() else "(없음)", "text/plain")
        self.send(404, "{}")

    def do_POST(self):
        if urlparse(self.path).path != "/judge":
            return self.send(404, "{}")
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        if body.get("verdict") not in VERDICTS or not re.fullmatch(r"i\d+", body.get("item", "")):
            return self.send(400, "{}")
        row = {"item": body["item"], "verdict": body["verdict"], "note": str(body.get("note", ""))[:500],
               "seconds": round(float(body.get("seconds", 0)), 1), "at": time.strftime("%Y-%m-%d %H:%M:%S")}
        with (DIR / "judgments.jsonl").open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
        self.send(200, "{}")

    def log_message(self, *args):
        pass


PAGE = r"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><title>사람 판정</title>
<style>
 body { font-family: "Segoe UI", "Malgun Gothic", sans-serif; margin: 0; background: #fafafa; color: #222; }
 header { padding: 12px 24px; background: #fff; border-bottom: 1px solid #ddd; display: flex; gap: 16px; align-items: center; }
 main { max-width: 1100px; margin: 16px auto; padding: 0 24px; }
 .card { background: #fff; border: 1px solid #ddd; border-radius: 8px; padding: 16px 18px; margin-bottom: 12px; }
 .q { color: #555; font-size: 14px; }
 .item { font-size: 18px; margin: 10px 0 4px; line-height: 1.5; }
 .p { font-size: 13px; border-left: 3px solid #ddd; padding: 4px 10px; margin: 8px 0; white-space: pre-wrap; word-break: break-word; }
 .cap { color: #777; font-size: 12px; }
 button { padding: 8px 18px; font-size: 15px; border-radius: 6px; border: 1px solid #888; background: #fff; cursor: pointer; margin-right: 6px; }
 button.c { border-color: #15803d; } button.w { border-color: #b91c1c; } button.u { border-color: #888; }
 input { width: 60%; padding: 6px 8px; }
 .rule { font-size: 12px; color: #666; }
 a { color: #0b57d0; }
</style></head><body>
<header><b>사람 판정</b><span id="progress"></span><span id="timer" class="rule"></span>
 <span class="rule">단축키: 1 맞음, 2 틀림, 3 모르겠음, 4 메타, ← 이전</span></header>
<main>
 <div class="card rule"><b>순서</b>: 질문을 읽고, 항목이 무엇을 주장하는지 보고, 아래 원문 대목에서 그 주장을 찾습니다.
 대목에 없으면 '원문 전체' 링크를 열어 Ctrl+F로 이름을 찾아봅니다. 30초 넘게 고민되면 3(모르겠음)으로 넘어갑니다.<br>
 1 맞음: 주장이 원문에서 그대로 확인됨. 2 틀림: 원문과 어긋나거나 원문에서 찾을 수 없음. 3 모르겠음: 판단할 수 없음.
 4 메타: 논문에 대한 사실이 아니라 답이나 자료에 대한 말(목록은 위와 같다, 발췌문에는 없다, "Baselines." 같은 조각). 집계에서 제외합니다.
 질문에 대한 답이면 부정문이어도(더 높은 방법이 없다) 메타가 아닙니다.</div>
 <div class="card" id="card"></div>
</main>
<script>
const GUIDE = {
  relation: `<b>관계 질문</b>: 항목은 "이 논문(방법)이 질문의 방법과 비교했다" 또는 "그것을 기반으로 한다"는 주장입니다.
   비교: 그 논문의 결과 표에 질문의 방법 행이 있으면(이름 표기가 조금 달라도 같은 방법이면) 맞음. 예: "HERO와 비교한 논문?"에 "COTS"가 나왔고 COTS 표에 HERO 행이 있으면 맞음.
   방향이 반대이면(질문의 방법 쪽이 그 논문과 비교) 틀림. 기반: 원문이 build on, based on, backbone, initialize from처럼 말하면 맞음, 인용만 하면 틀림.`,
  comparison: `<b>비교 질문</b>: 항목은 방법 이름과 수치, 또는 "더 높다/최고다"는 주장입니다.
   수치가 원문 표의 그 방법 행에 있고, 질문의 데이터셋, 방향(text-to-video인지 video-to-text인지), 지표(R@1, R@5)와 맞으면 맞음.
   "더 높다"는 실제로 기준 방법 값보다 높아야 합니다. 같은 데이터셋이라도 분할이 다른 값(MSR-VTT 1k-A와 7k)을 말없이 비교하면 틀림. 수치를 말하지 않은 항목은 이름과 주장만 봅니다.`,
  explanation: `<b>설명 질문</b>: 항목 문장이 원문 대목과 같은 뜻이면 맞음(표현이 달라도 됨).
   모듈 이름, 순서, 수치 같은 세부가 원문과 다르면 틀림. 원문에서 근거를 찾을 수 없으면 틀림. 너무 일반적이라 맞다 틀리다 하기 어려우면 모르겠음.`};
const esc = s => String(s).replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
let items = [], pos = 0, shownAt = 0;
async function load() {
  items = await (await fetch("/items")).json();
  pos = items.findIndex(i => !i.verdict); if (pos < 0) pos = items.length;
  render();
}
function render() {
  const done = items.filter(i => i.verdict).length;
  document.getElementById("progress").textContent = `${done} / ${items.length} 판정`;
  const card = document.getElementById("card");
  if (pos >= items.length) { card.innerHTML = "<b>모든 항목을 판정했습니다.</b> 집계: python src/human_eval.py report"; return; }
  const it = items[pos];
  const papers = [...new Set(it.passages.map(p => p.paper))];
  card.innerHTML = `<div class="q">${esc(it.question_id)}. ${esc(it.question)}</div>
    <div class="item">${esc(it.text)}</div>
    <div class="rule" style="background:#f3f6fb;padding:6px 10px;border-radius:6px;margin:6px 0">${GUIDE[it.type] || ""}</div>
    <div class="rule">항목 ${pos + 1} / ${items.length}${it.verdict ? " (이전 판정: " + it.verdict + ")" : ""}</div>
    <div style="margin:12px 0"><button class="c" onclick="judge('correct')">1 맞음</button>
    <button class="w" onclick="judge('wrong')">2 틀림</button><button class="u" onclick="judge('unsure')">3 모르겠음</button>
    <button class="u" onclick="judge('meta')">4 메타</button>
    <input id="note" placeholder="메모(선택)"></div>
    <div class="rule">코드가 찾은 원문 대목 ${it.passages.length}개` +
    (papers.length ? " | 원문 전체: " + papers.map(p => `<a href="/paper?id=${p}" target="_blank">${p}</a>`).join(", ") : "") + `</div>` +
    it.passages.map(p => `<div class="p"><span class="cap">${esc(p.paper)} ${esc(p.caption)}</span>\n${esc(p.line)}</div>`).join("");
  shownAt = Date.now();
}
async function judge(verdict) {
  const it = items[pos];
  const seconds = (Date.now() - shownAt) / 1000;
  await fetch("/judge", {method: "POST", body: JSON.stringify({item: it.id, verdict, seconds,
    note: document.getElementById("note").value})});
  it.verdict = verdict; pos += 1; render();
}
document.addEventListener("keydown", e => {
  if (e.target.tagName === "INPUT") return;
  if (e.key === "1") judge("correct"); else if (e.key === "2") judge("wrong"); else if (e.key === "3") judge("unsure");
  else if (e.key === "4") judge("meta");
  else if (e.key === "ArrowLeft" && pos > 0) { pos -= 1; render(); }
});
setInterval(() => { if (shownAt) document.getElementById("timer").textContent = `이 항목 ${Math.round((Date.now() - shownAt) / 1000)}초`; }, 1000);
load();
</script></body></html>"""


# ---------- 집계 ----------
def interval(items: list, verdict: dict, a: str, b: str, rounds: int = 10000, digits: int = 3) -> dict:
    """질문 단위 bootstrap으로 두 조건의 정밀도, 재현율 차이(a - b)의 95% 구간. 재현율의 분모는 뽑은 질문들의 맞음 합집합."""
    by_q = defaultdict(list)
    for i in items:
        by_q[i["question_id"]].append(i)
    qids = sorted(by_q)

    def scores(sample):
        out = {}
        pooled = [i for q in sample for i in by_q[q] if verdict[i["id"]] == "correct"]
        for c in (a, b):
            mine = [i for q in sample for i in by_q[q] if c in i["conditions"]]
            right = sum(verdict[i["id"]] == "correct" for i in mine)
            decided = right + sum(verdict[i["id"]] == "wrong" for i in mine)
            out[c] = (right / decided if decided else None, right / len(pooled) if pooled else None)
        return out
    rng = random.Random(0)
    diffs = {"precision": [], "recall": []}
    for _ in range(rounds):
        s = scores([rng.choice(qids) for _ in qids])
        for n, name in enumerate(("precision", "recall")):
            if s[a][n] is not None and s[b][n] is not None:
                diffs[name].append(s[a][n] - s[b][n])
    whole = scores(qids)
    out = {}
    for n, name in enumerate(("precision", "recall")):
        d = sorted(diffs[name])
        point = whole[a][n] - whole[b][n] if whole[a][n] is not None and whole[b][n] is not None else None
        out[name] = {"difference": round(point, digits) if point is not None else None,
                     "low": round(d[int(0.025 * len(d))], digits) if d else None,
                     "high": round(d[int(0.975 * len(d)) - 1], digits) if d else None, "rounds": len(d)}
    return out


def report(done: dict = None, target=None, chosen: set = None, quiet: bool = False, only: tuple = None) -> dict:
    """조건별 집계. done을 주면 사람의 판정 대신 그 판정({item: {'verdict'}})을 씁니다(LLM 판정, src/llm_judge.py).
    only를 주면 그 조건들의 답만 셉니다: 재현율의 분모(맞음의 합집합)도 그 조건 중 하나라도 낸 항목만으로 만들어,
    조건을 더하기 전의 집계가 같은 값으로 다시 나옵니다."""
    chosen = chosen or chosen_questions()
    items = [i for i in json.loads((DIR / "items.json").read_text(encoding="utf-8")) if i["question_id"] in chosen]
    if only:
        items = [i for i in items if set(only) & set(i["conditions"])]
    done = judgments() if done is None else done
    answers = [a for a in read_jsonl(DIR / "answers.jsonl") + read_jsonl(DIR / "answers_wiki.jsonl")
               if a["id"] in chosen]
    types = {q["id"]: q["type"] for q in read_jsonl(DIR / "questions.jsonl")}
    code = code_judgments()
    # 사람의 판정이 있으면 그것을, 없으면 코드 판정을 씁니다. 표본에서 둘이 어긋난 것은 따로 셉니다.
    verdict = {i["id"]: done.get(i["id"], {}).get("verdict") or code["judged"].get(i["id"], {}).get("verdict", "not judged")
               for i in items}
    ids = {i["id"] for i in items}
    checked = [i for i in code["check"] if i in done and i in ids]
    result = {"chosen_questions": sorted(chosen), "judged": sum(i["id"] in done for i in items), "items": len(items),
              "code_judged": sum(i in ids for i in code["judged"]), "code_check": {
                  "sampled": sum(i in ids for i in code["check"]), "human_judged": len(checked),
                  "agree": sum(done[i]["verdict"] == code["judged"][i]["verdict"] for i in checked),
                  "disagree": [{"item": i, "human": done[i]["verdict"], "code": code["judged"][i]["reason"]}
                               for i in checked if done[i]["verdict"] != code["judged"][i]["verdict"]]},
              "meta_excluded": sum(v == "meta" for v in verdict.values()), "conditions": {}, "by_type": {},
              "questions": {}}
    counted = [i for i in items if verdict[i["id"]] != "meta"]  # 메타 문장은 집계에서 제외합니다

    def summary(subset, condition):
        pooled_correct = [i for i in subset if verdict[i["id"]] == "correct"]
        mine = [i for i in subset if condition in i["conditions"]]
        votes = Counter(verdict[i["id"]] for i in mine)
        decided = votes["correct"] + votes["wrong"]
        return {"items": len(mine), **votes,
                "precision": round(votes["correct"] / decided, 3) if decided else None,
                "recall": round(votes["correct"] / len(pooled_correct), 3) if pooled_correct else None,
                "questions_without_items": sum(not any(i["question_id"] == q and condition in i["conditions"]
                                                       for i in subset) for q in {i["question_id"] for i in subset})}

    conditions = [c for c in only or ("kb", "rag", "kb_before") if any(a["condition"] == c for a in answers)]
    for condition in conditions:
        result["conditions"][condition] = {
            **summary(counted, condition),
            "meta_excluded": sum(condition in i["conditions"] and verdict[i["id"]] == "meta" for i in items),
            "answer_seconds": round(sum(a["seconds"] for a in answers if a["condition"] == condition), 1),
            "failed_answers": sum(a["condition"] == condition and not a.get("answer") for a in answers)}
    for kind in sorted(set(types.values())):
        subset = [i for i in counted if types.get(i["question_id"]) == kind]
        result["by_type"][kind] = {c: summary(subset, c) for c in conditions}
    result["intervals"] = {f"{a} - {b}": interval(counted, verdict, a, b)
                           for a, b in (("kb", "rag"), ("kb", "kb_before"), ("kb", "wiki"), ("wiki", "rag"))
                           if a in conditions and b in conditions}
    seconds = defaultdict(list)
    for i in items:
        if i["id"] in done:
            seconds[i["question_id"]].append(done[i["id"]]["seconds"])
    for qid, values in seconds.items():
        result["questions"][qid] = {"items": sum(i["question_id"] == qid for i in items), "judged": len(values),
                                    "judge_seconds": round(sum(values), 1)}
    all_seconds = [s for v in seconds.values() for s in v]
    result["judge_seconds_total"] = round(sum(all_seconds), 1)
    result["judge_seconds_per_item"] = round(sum(all_seconds) / len(all_seconds), 1) if all_seconds else None
    (target or DIR / "report.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    if not quiet:
        print(json.dumps(result, ensure_ascii=False, indent=1))
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("step", choices=["answer", "wiki", "items", "extend", "code", "subset", "derive", "serve",
                                         "report"])
    parser.add_argument("--every", type=int, default=3, help="subset: 질문 번호를 이 수로 나눈 나머지가 1인 질문")
    parser.add_argument("--remainder", type=int, default=2, help="derive: 나머지가 이 값인 질문")
    parser.add_argument("--source", default="main", help="derive: 질문과 kb_before 답을 가져올 묶음")
    parser.add_argument("--set", default="main", choices=["trial", "main", "round2"],
                        help="질문 묶음 폴더 eval/human/<set>")
    parser.add_argument("--port", type=int, default=8766)
    args = parser.parse_args()
    global DIR
    DIR = OUT / args.set
    if args.step == "answer":
        answer_all(read_jsonl(DIR / "questions.jsonl"))
    elif args.step == "wiki":
        answer_wiki()
    elif args.step == "items":
        build_items()
    elif args.step == "extend":
        extend_items()
    elif args.step == "code":
        code_judge()
    elif args.step == "subset":
        choose_subset(args.every)
    elif args.step == "derive":
        derive(args.source, args.every, args.remainder)
    elif args.step == "serve":
        print(f"http://127.0.0.1:{args.port}  (Ctrl+C로 끝냅니다)", flush=True)
        ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()
    else:
        report()


if __name__ == "__main__":
    main()
