"""조건 2: 텍스트 규칙 LLM Wiki (ingest, lint와 규칙 자동 갱신, query). lint는 src/lint.py에 있습니다.

사용
  python src/wiki.py ingest --stage dev     wiki/text_dev/를 새로 만듭니다
  python src/wiki.py query  --stage dev     위키 페이지만 보고 개발 질문에 답합니다
  --stage all     색인은 33편 전체, 질문은 개발 질문
  ingest --resume 중단된 곳부터 이어서 만듭니다 (실패해 격리된 논문은 다시 시도)

한 논문에서 실패하면 격리해 기록하고 다음 논문으로 넘어갑니다.
"""
import argparse
import json
import re
import time

import lint
import llm
from answer import answer, fit, questions_for, run_questions
from download_papers import ROOT
from stages import BASE, STAGES, copy_base, papers_for

PARSED = ROOT / "raw" / "parsed"
RUNS = ROOT / "eval" / "runs"
NUM_PREDICT = 6144
WINDOWS_RESERVED = {"con", "prn", "aux", "nul"} | {f"{d}{i}" for d in ("com", "lpt") for i in range(1, 10)}
# 모든 논문의 제안 방법이 같은 페이지로 합쳐지는 것을 막기 위한 목록
NOT_NAMES = {"ours", "our method", "our model", "our approach", "proposed method", "baseline", "the model"}

# 조건 2와 3이 같이 쓰는 시작 규칙
SEED_RULES = """# Wiki rules

1. One page per paper, and one page per entity that other papers may also mention (for example a method, a model, a dataset or a metric).
2. Every entity has one canonical name; other spellings are aliases. Reuse an existing page instead of creating a second page for the same thing.
3. Every fact states its evidence: the table, figure or section of the paper it comes from.
4. Keep numbers exactly as printed, together with the conditions under which they were measured. Never invent or estimate values.
5. Link to other pages with [[Page name]].
6. The index lists, for every paper page, the method the paper proposes and its other names.
"""

PAGE_SYSTEM = "You maintain a research wiki from papers. Follow the wiki rules. Write only what the paper says."
PAGE_REQUEST = """Write the wiki page for the paper above in Markdown, with these sections.

## Summary
What the paper does, in a few sentences.

## Proposed method
The name of the method the paper proposes, other names or variants it uses, and how it works.

## Results
For every dataset the paper evaluates on, a Markdown table with the rows of the paper's own method: every setting, retrieval direction and metric it reports. Write a full header for each column. Under each table, give the evidence (table number).
Keep the measurement conditions exactly as the paper states them: the test split in the heading or a column (for example, copy the split named in the table caption), the retrieval direction written in words as text-to-video or video-to-text, and the training data. If the paper does not state a condition, leave it out; never guess it from the dataset name.

## Notes
Other facts a reader may need, each with evidence."""

ENTITY_SYSTEM = "You maintain a research wiki. Follow the wiki rules."
ENTITY_REQUEST = """First give the method this paper proposes: its name and the other names the page uses for it.
Then list the entities in this paper page that other papers may also mention.
Use the exact name of an existing page when it is the same thing. For each entity give its type, aliases that appear in the page, and up to 3 short facts that this paper states about it, each with evidence."""

TEXT = {"type": "string"}
PICK_SYSTEM = ("You look up a research wiki. Using the index, give the page of the paper that "
               "proposes the method. If no page proposes it, answer null.")
ENTITY_SCHEMA = {
    "type": "object",
    "properties": {"proposed_method": {
        "type": "object",
        "properties": {"name": TEXT, "aliases": {"type": "array", "items": TEXT, "maxItems": 5}},
        "required": ["name", "aliases"]},
        "entities": {"type": "array", "maxItems": 20, "items": {
        "type": "object",
        "properties": {
            "name": TEXT, "type": TEXT,
            "aliases": {"type": "array", "items": TEXT, "maxItems": 5},
            "facts": {"type": "array", "maxItems": 3, "items": {
                "type": "object", "properties": {"text": TEXT, "evidence": TEXT},
                "required": ["text", "evidence"]}},
        },
        "required": ["name", "type", "aliases", "facts"]}}},
    "required": ["proposed_method", "entities"],
}


def wiki_dir(stage: str, use_lint: bool = True):
    return ROOT / "wiki" / f'text_{stage}{"" if use_lint else "_nolint"}'


def key_of(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def is_generic(name: str) -> bool:
    """(Ours)처럼 괄호나 기호가 붙어도 일반 표현으로 봅니다."""
    return key_of(name) in {key_of(n) for n in NOT_NAMES}


def slug(name: str) -> str:
    result = re.sub(r"[^A-Za-z0-9._-]+", "-", name).strip("-.")[:60].strip("-.") or "entity"
    # CON.txt처럼 첫 점 앞이 예약어면 뒤에 무엇이 붙어도 안 되므로 앞에 붙입니다.
    return f"page-{result}" if result.split(".")[0].lower() in WINDOWS_RESERVED else result


def save(path, text: str) -> None:
    """OneDrive나 편집기가 파일을 잠깐 잡는 경우가 있어 몇 번 다시 씁니다."""
    for attempt in range(1, 6):
        try:
            path.write_text(text, encoding="utf-8", newline="\n")
            return
        except PermissionError:
            if attempt == 5:
                raise
            time.sleep(2 * attempt)


def merge(entities: dict, found: list, paper: dict) -> list:
    """이름이나 별칭이 같으면 같은 페이지에 합칩니다. 근거 없는 사실은 버립니다."""
    touched = []
    for item in found:
        name = item["name"].strip()
        aliases = [a.strip() for a in item["aliases"] if not is_generic(a)]
        if not key_of(name) or is_generic(name):
            continue
        # 대표 이름이 같은 페이지가 먼저, 그다음 이름이 별칭인 페이지, 마지막이 별칭이 대표 이름인 페이지.
        alias_keys = {key_of(a) for a in aliases if key_of(a)}
        target = (
            next((e for e in entities.values() if key_of(e["name"]) == key_of(name)), None)
            or next((e for e in entities.values()
                     if key_of(name) in {key_of(a) for a in e["aliases"]}), None)
            or next((e for e in entities.values() if key_of(e["name"]) in alias_keys), None))
        if target is None:
            base, number = slug(name), 2
            file = base
            while file.lower() in {k.lower() for k in entities}:
                file, number = f"{base}-{number}", number + 1
            target = entities[file] = {"name": name, "type": item["type"], "aliases": [], "facts": []}
        known = {key_of(target["name"])} | {key_of(a) for a in target["aliases"]}
        # 다른 페이지의 대표 이름이나 별칭은 별칭으로 받지 않습니다(다른 대상을 끌어오지 않도록).
        owned = {key_of(n) for e in entities.values() if e is not target for n in [e["name"]] + e["aliases"]}
        for alias in [name] + aliases:
            if key_of(alias) and key_of(alias) not in known | owned:
                target["aliases"].append(alias)
                known.add(key_of(alias))
        target["facts"] += [{**f, "paper": paper["title"]} for f in item["facts"] if f["evidence"].strip()]
        touched.append(target["name"])
    return touched


def write_entity_pages(folder, entities: dict, only: set) -> None:
    """이번에 바뀐 엔티티 페이지만 씁니다."""
    for file, e in entities.items():
        if e["name"] not in only:
            continue
        lines =[f'# {e["name"]}', "", f'Type: {e["type"]}',
                 f'Aliases: {", ".join(e["aliases"]) or "(none)"}', ""]
        for title in dict.fromkeys(f["paper"] for f in e["facts"]):
            lines.append(f"## From [[{title}]]")
            lines += [f'- {f["text"]} (evidence: {f["evidence"]})' for f in e["facts"] if f["paper"] == title]
            lines.append("")
        save(folder / f"{file}.md", "\n".join(lines))


def ingest_paper(folder, paper: dict, state: dict, use_lint: bool = True) -> dict:
    """논문 한 편을 위키에 반영합니다. 모델 호출이 모두 성공한 뒤에만 파일을 바꿉니다."""
    entities = state["entities"]
    text = (PARSED / f'{paper["arxiv_id"]}.md').read_text(encoding="utf-8")
    rules = (folder / "SCHEMA.md").read_text(encoding="utf-8")
    request = f"{rules}\n\n# Paper\n\n{text}\n\n# Task\n\n{PAGE_REQUEST}"
    if use_lint:
        page_text, report = lint.write_page(PAGE_SYSTEM, request, text, NUM_PREDICT)
    else:
        result = llm.chat(PAGE_SYSTEM, request, num_predict=NUM_PREDICT)
        page_text, report = result["text"], {"page_tokens": result["output_tokens"]}
    body = f'# {paper["title"]}\n\narXiv: {paper["arxiv_id"]}v{paper["version"]}\n\n{page_text.strip()}\n'

    existing = "\n".join(f'- {e["name"]} ({e["type"]}); aliases: {", ".join(e["aliases"])}'
                         for e in entities.values()) or "(no pages yet)"
    result = llm.chat(ENTITY_SYSTEM,
                      f"{rules}\n\n# Existing pages\n{existing}\n\n# Paper page\n\n{body}\n\n"
                      f"# Task\n\n{ENTITY_REQUEST}", schema=ENTITY_SCHEMA, num_predict=NUM_PREDICT)
    extracted = json.loads(result["text"])
    # 모델 출력 원본. 병합 규칙을 바꿔도 모델을 다시 돌리지 않고 확인할 수 있습니다.
    save(folder / "extracted" / f'{paper["arxiv_id"]}.json', json.dumps(extracted, ensure_ascii=False, indent=1))
    items, events = extracted["entities"], []
    if use_lint:
        try:
            items, events = lint.review_entities(rules, entities, items)
        except (RuntimeError, ValueError) as error:  # 심사가 실패해도 논문은 반영하고 기록합니다
            report["review_error"] = str(error)[:200]
    before = len(entities)
    touched = set(merge(entities, items, paper))
    method = extracted["proposed_method"]
    aliases = [a for a in method["aliases"] if not is_generic(a)]
    path = f'papers/{paper["arxiv_id"]}.md'
    state["listing"].append(f'- {path} | {paper["title"]} | proposes: {method["name"]}'
                            f' | other names: {", ".join(aliases) or "(none)"}')
    state["papers"][paper["title"]] = path

    links = "\n".join(f"- [[{name}]]" for name in sorted(touched))
    save(folder / path, f"{body}\n## Linked pages\n{links}\n")
    write_entity_pages(folder / "entities", entities, touched)
    save(folder / "index.md", "# Index\n\n" + "\n".join(state["listing"]) + "\n")
    state.setdefault("findings", []).extend(
        report.get("page_problems", []) + [lint.describe(e) for e in events])
    save(folder / "index.json", json.dumps(state, ensure_ascii=False, indent=1))
    return {**{k: v for k, v in report.items() if k != "page_problems"},
            "renamed": sum(e["event"] == "same_as" for e in events),
            "entities_in_paper": len(touched), "entities_new": len(entities) - before,
            "entities_total": len(entities), "proposes": method["name"],
            "events": events}


def revise_rules(folder, state: dict) -> list:
    """쌓인 점검 기록으로 규칙을 갱신하고, 바뀌었으면 기존 엔티티 페이지를 정리합니다."""
    old = (folder / "SCHEMA.md").read_text(encoding="utf-8")
    new, events = lint.update_rules(old, state["findings"], state["entities"])
    if new != old:
        save(folder / "SCHEMA.md", new)
        removed, changed, migration = lint.migrate(new, state["entities"])
        for file in removed:
            (folder / "entities" / f"{file}.md").unlink(missing_ok=True)
        write_entity_pages(folder / "entities", state["entities"], changed)
        events += migration
    state["findings"] = []
    save(folder / "index.json", json.dumps(state, ensure_ascii=False, indent=1))
    return events


def ingest(stage: str, resume: bool = False, use_lint: bool = True, rule_every: int = None) -> None:
    folder = wiki_dir(stage, use_lint)
    rule_every = rule_every or lint.RULE_EVERY
    for sub in ("", "papers", "entities", "extracted"):
        (folder / sub).mkdir(parents=True, exist_ok=True)
    fresh = not (resume and (folder / "index.json").exists())
    if fresh and stage in BASE:  # 앞 단계를 이어서 만듭니다
        copy_base(wiki_dir(BASE[stage], use_lint), folder)
    elif fresh:
        # wiki/text_<stage>/ 안의 파일만 지우고 다시 만듭니다.
        # 폴더 삭제는 OneDrive나 편집기가 잡고 있으면 실패해서 폴더는 남깁니다.
        for sub in ("", "papers", "entities", "extracted"):
            for old in (folder / sub).glob("*"):
                if old.is_file():
                    old.unlink()
        save(folder / "SCHEMA.md", SEED_RULES)
    if (folder / "index.json").exists():
        state = json.loads((folder / "index.json").read_text(encoding="utf-8"))
    else:
        state = {"papers": {}, "entities": {}, "listing": []}

    papers = papers_for(stage)
    inherited = len(papers_for(BASE[stage])) if stage in BASE else 0
    RUNS.mkdir(parents=True, exist_ok=True)
    suffix = stage if use_lint else f"{stage}_nolint"
    log = RUNS / f"ingest_text_{suffix}.jsonl"
    lint_log = RUNS / f"lint_text_{suffix}.log"
    if fresh:
        lint_log.write_text("", encoding="utf-8")

    def record(where: str, events: list) -> None:
        with lint_log.open("a", encoding="utf-8", newline="\n") as out:
            out.writelines(json.dumps({"at": where, **e}, ensure_ascii=False) + "\n" for e in events)

    failed, failures = [], 0
    with log.open("w" if fresh else "a", encoding="utf-8", newline="\n") as f:
        for number, paper in enumerate(papers, start=1):
            if paper["title"] in state["papers"]:
                continue
            began = time.time()
            used = dict(llm.USAGE)
            row = {"ingest": True, "id": paper["arxiv_id"], "total": len(papers) - inherited}
            try:
                row.update(ingest_paper(folder, paper, state, use_lint), ok=True)
                record(paper["arxiv_id"], row.pop("events"))
                failures = 0
            except llm.CONNECTION_ERRORS:
                raise
            except (RuntimeError, ValueError, OSError) as error:
                failures += 1
                if failures >= llm.MAX_CONSECUTIVE_FAILURES:
                    raise
                row.update(ok=False, error=str(error)[:300])
                failed.append(paper["arxiv_id"])
                if isinstance(error, llm.Truncated):
                    state.setdefault("findings", []).append(
                        "a paper was rejected because the output was cut off at the length limit")
            done = len(state["papers"])
            if use_lint and row["ok"] and done % rule_every == 0 and state.get("findings"):
                try:
                    events = revise_rules(folder, state)
                    record(f"rules after {done} papers", events)
                    row["rules_accepted"] = sum(e["event"] == "rule" and e["accepted"] for e in events)
                    row["entities_total"] = len(state["entities"])
                except (RuntimeError, ValueError, OSError) as error:
                    row["rule_error"] = str(error)[:300]  # 규칙 갱신 실패는 논문 처리를 막지 않습니다
            row["seconds"] = round(time.time() - began, 1)
            row["prompt_tokens"] = llm.USAGE["prompt"] - used["prompt"]
            row["output_tokens"] = llm.USAGE["output"] - used["output"]
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            print(f'{number}/{len(papers)} ' + json.dumps(row, ensure_ascii=False), flush=True)
    save(folder / "quarantine.json", json.dumps(failed))
    print(f'done: {len(state["papers"])}/{len(papers)} papers, {len(state["entities"])} entities, '
          f"quarantined {failed}", flush=True)


def pick_page(listing: str, name: str, pages: list) -> str:
    """index.md를 읽고 그 방법을 제안한 논문의 페이지를 고릅니다."""
    schema = {"type": "object", "properties": {"page": {"type": ["string", "null"], "enum": pages + [None]}},
              "required": ["page"]}
    result = llm.chat(PICK_SYSTEM, f"{listing}\n\nMethod: {name}", schema=schema, num_predict=128)
    return json.loads(result["text"])["page"]


def pages_for(folder, question: str, index: dict) -> list:
    quoted = re.findall(r'"([^"]+)"', question)
    if any(q in index for q in quoted):  # 제목 질문은 조건 1의 제목 필터와 같게 처리
        return [index[q] for q in quoted if q in index]
    listing = (folder / "index.md").read_text(encoding="utf-8")
    picked = [pick_page(listing, name, list(index.values())) for name in quoted]
    return list(dict.fromkeys(p for p in picked if p))


def page_body(page: str) -> str:
    """링크 목록에는 결과가 없고, 엔티티 처리에 따라 목록만 달라져도 답이 흔들려 답할 때는 넘기지 않습니다."""
    return page.split("\n## Linked pages\n")[0]


def query(stage: str, use_lint: bool = True, resume: bool = False) -> None:
    folder = wiki_dir(stage, use_lint)
    index = json.loads((folder / "index.json").read_text(encoding="utf-8"))["papers"]

    def answer_one(question: str) -> dict:
        pages = pages_for(folder, question, index)
        context = fit([page_body((folder / p).read_text(encoding="utf-8")) for p in pages])
        return {**answer(question, context or "(no page found)"), "pages": pages}

    out = RUNS / f'wiki_{stage}{"" if use_lint else "_nolint"}.jsonl'
    run_questions(out, questions_for(stage), answer_one, resume)
    print(f"saved {out.relative_to(ROOT)}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["ingest", "query"])
    parser.add_argument("--stage", choices=STAGES, required=True)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--no-lint", action="store_true", help="lint 없이 (wiki/text_<stage>_nolint)")
    parser.add_argument("--rule-every", type=int, help="규칙 갱신 간격 (점검용, 기본 5)")
    args = parser.parse_args()
    if args.command == "ingest":
        ingest(args.stage, args.resume, not args.no_lint, args.rule_every)
    else:
        query(args.stage, not args.no_lint, args.resume)


if __name__ == "__main__":
    main()
