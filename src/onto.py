"""조건 3: 온톨로지를 자동으로 만들고, A-box에서 답하는 LLM Wiki.

사용
  python src/onto.py ingest --stage dev|all|build|after [--resume]
  python src/onto.py query  --stage dev|all|build|after [--resume] [--exclude-flagged]

흐름: 기록 추출 -> 새 이름을 스키마에 맞춤 -> SHACL 검증, 오류는 재추출 -> 경고가 남은 기록은 표시해 보존,
      근거가 없는 기록만 격리 -> 반영하고 여러 논문에 나온 이름을 T-box에 올림. 사람의 승인 단계는 없습니다.
조건 2와 같은 것: 시작 규칙, 재시도 횟수(lint.LINT_RETRIES), 출력 예산(wiki.NUM_PREDICT),
수치 점검, 페이지 고르기, 답 생성(answer.py).
"""
import argparse
import json
import re
import time

import lint
import llm
import ontology
from answer import answer, fit, questions_for, run_questions
from download_papers import ROOT
from stages import BASE, STAGES, copy_base, papers_for
from wiki import NUM_PREDICT, PARSED, RUNS, SEED_RULES, is_generic, pages_for, save

EXTRACT_SYSTEM = ("You turn research papers into structured records for a knowledge base. "
                  "Follow the rules. Write only what the paper says.")
EXTRACT_REQUEST = """First give the method this paper proposes: its name and other names.

Then give records. Each record has a kind (what sort of fact it is), fields written as name=value pairs separated by semicolons, and evidence (table number or section).
For every dataset the paper evaluates on, record every result of the paper's own method: every setting, retrieval direction and metric it reports, one record per setting and direction with the metrics as fields.
Shape of the fields of one result record, with names of your choice: <condition name>=<condition>; <another condition name>=<condition>; <first metric name>=<number>; <second metric name>=<number>; <third metric name>=<number>
Each metric is its own field, named after the metric. All metrics of one setting go into that one record; never write one record per metric.
Keep the measurement conditions exactly as the paper states them: the test split (for example, copy the split named in the table caption), the retrieval direction written in words as text-to-video or video-to-text, and the training data. If the paper does not state a condition, leave it out; never guess it from the dataset name.
Add other facts a reader may need as records too."""

REPAIR_BATCH = 40  # 한 번에 다시 뽑게 하는 위반 기록 수
TEXT = {"type": "string"}
RECORDS = lint.array_of({"kind": TEXT, "fields": TEXT, "evidence": TEXT}, 150)
EXTRACT_SCHEMA = lint.object_of({
    "proposed_method": lint.object_of({"name": TEXT, "aliases": {"type": "array", "items": TEXT, "maxItems": 5}}),
    "records": RECORDS})


def onto_dir(stage: str):
    return ROOT / "wiki" / f"onto_{stage}"


def abox_dir(stage: str):
    return ROOT / "abox" / f"onto_{stage}"


def schema_listing(schema: dict) -> str:
    kinds = ", ".join(e["name"] for e in schema["kinds"].values()) or "(none yet)"
    fields = ", ".join(e["name"] for e in schema["fields"].values()) or "(none yet)"
    return f"# Current schema\nKinds: {kinds}\nFields: {fields}"


def history_of(state: dict) -> list:
    """제약을 배우는 데 쓰는 기록: 경고 없이 통과한 것. 어느 논문의 것인지 붙여 근거 논문 수를 셉니다."""
    return [{**r, "paper": paper} for paper, records in state["records"].items()
            for r in records if not r.get("warnings")]


def to_records(raw: list) -> list:
    records = [{"kind": r["kind"].strip() or "Fact", "fields": ontology.parse_fields(r["fields"]),
                "evidence": r["evidence"].strip()} for r in raw]
    return [r for r in records if r["fields"]]


def unparsed_fields(raw: list) -> int:
    """모델이 쓴 것 가운데 파서가 필드로 남기지 못한 조각 수. 0이 아니면 확인해야 합니다."""
    return sum(ontology.split_fields(r["fields"])[1] for r in raw)


def decimals(records: list) -> set:
    return {n for r in records for v in r["fields"].values()
            for n in re.findall(r"(?<![A-Za-z0-9.])\d+\.\d+(?![A-Za-z0-9])", v)}


def drop_unverified(records: list, bad: set) -> None:
    """원문에 없는 수치가 든 필드를 비웁니다. 82.9%처럼 단위가 붙은 값도 걸립니다."""
    for record in records:
        record["fields"] = {n: v for n, v in record["fields"].items()
                            if not bad & decimals([{"fields": {n: v}}])}


def extract(request: str, source: str) -> tuple:
    """(제안 방법, 기록, 점검 기록). 출력이 잘리거나 원문에 없는 수치가 있으면 다시 뽑게 합니다."""
    feedback, parsed = "", None
    for attempt in range(lint.LINT_RETRIES + 1):
        try:
            result = llm.chat(EXTRACT_SYSTEM, request + feedback, schema=EXTRACT_SCHEMA,
                              num_predict=NUM_PREDICT)
        except llm.Truncated:
            feedback = ("\n\n# Check result\nYour previous output was cut off at the output length limit. "
                        "Write it again more compactly: one record per setting, with every metric of that "
                        "setting as its own field named after the metric (never one record per metric), "
                        "and keep the main results only.")
            continue
        parsed = json.loads(result["text"])
        records = to_records(parsed["records"])
        bad = lint.not_in_source(decimals(records), source)
        if not bad:
            break
        feedback = ("\n\n# Check result\nThese numbers do not appear in the paper: "
                    f"{', '.join(bad[:20])}. Write the records again with only numbers printed in the paper.")
    if parsed is None:
        raise llm.Truncated(f"{lint.LINT_RETRIES + 1}번 모두 출력이 잘렸습니다")
    bad = set(lint.not_in_source(decimals(records), source))
    drop_unverified(records, bad)  # 원문에서 확인하지 못한 수치는 비웁니다.
    return parsed["proposed_method"], records, {"page_retries": attempt, "blanked": len(bad),
                                                "blanked_values": sorted(bad)[:30],
                                                "output_tokens_extract": result["output_tokens"],
                                                "unparsed_fields": unparsed_fields(parsed["records"]),
                                                "raw": parsed["records"]}


def map_terms(schema: dict, records: list) -> tuple:
    """처음 보는 kind/field가 기존 이름과 같은 뜻인지 모델에게 묻습니다. (kind 대응, field 대응)."""
    new_kinds, new_fields = {}, {}
    for record in records:
        if ontology.resolve(schema["kinds"], record["kind"]) is None:
            new_kinds.setdefault(record["kind"], "; ".join(record["fields"])[:100])
        for name, value in record["fields"].items():
            if ontology.resolve(schema["fields"], name) is None:
                new_fields.setdefault(name, value[:60])
    if not schema["fields"] or not (new_kinds or new_fields):
        return {}, {}

    def listed(items: dict) -> str:
        return "\n".join(f"- {n} (example: {v})" for n, v in list(items.items())[:80]) or "(none)"

    pair = {"term": TEXT, "same_as": lint.MAYBE_TEXT}
    reply = lint.ask(
        "You align names in a knowledge base schema. Two names are the same only when they mean exactly "
        "the same thing; when unsure, answer null.",
        f"{schema_listing(schema)}\n\n# New kinds\n{listed(new_kinds)}\n\n# New fields\n{listed(new_fields)}\n\n"
        "# Task\nFor each new name give same_as: the existing name with the same meaning, or null.",
        lint.object_of({"kinds": lint.array_of(pair, 30), "fields": lint.array_of(pair, 80)}), 4096)
    return tuple({m["term"]: m["same_as"] for m in reply[table] if m["same_as"]}
                 for table in ("kinds", "fields"))


NO_EVIDENCE = "evidence is missing"


def check(records: list, history: list) -> tuple:
    """(통과하거나 경고만 있는 기록, 오류가 있는 (기록, 메시지))."""
    found = ontology.violations(records, history)
    passed, failed = [], []
    for i, record in enumerate(records):
        errors, warnings = found.get(i, ([], []))
        record = {k: v for k, v in record.items() if k != "warnings"}
        if errors:
            failed.append((record, errors + warnings))
        else:
            passed.append({**record, "warnings": warnings} if warnings else record)
    return passed, failed


def repair(records: list, history: list, rules: str, source: str) -> tuple:
    """SHACL 오류가 있는 기록을 최대 LINT_RETRIES번 고치게 합니다.

    경고(필수 속성 없음)는 고치게 하지 않고 표시만 해 보존합니다. 끝까지 오류인 기록도 근거가 있으면
    경고를 붙여 보존하고, 근거가 없는 기록만 격리합니다. (보존 기록, 격리 기록, 처음 오류 수).
    """
    good, pending = check(records, history)
    initial, dropped = len(pending), []
    for _ in range(lint.LINT_RETRIES):
        if not pending:
            break
        sent, waiting = pending[:REPAIR_BATCH], pending[REPAIR_BATCH:]
        listing = "\n".join(
            f'- kind={r["kind"]}; fields: {"; ".join(f"{n}={v}" for n, v in r["fields"].items())}; '
            f'evidence: {r["evidence"] or "(none)"} -> problems: {", ".join(m)}' for r, m in sent)
        try:
            reply = lint.ask(
                EXTRACT_SYSTEM,
                f"{rules}\n\n# Paper\n\n{source}\n\n# Records that failed validation\n{listing}\n\n# Task\n"
                "Read the paper again and give corrected versions of these records only. Leave out a record "
                "if the paper does not support it.", lint.object_of({"records": RECORDS}), NUM_PREDICT)
        except (RuntimeError, ValueError):  # 잘림, 문맥 초과 등. 기록은 pending에 남습니다
            continue
        fixed = to_records(reply["records"])[:len(sent)]
        drop_unverified(fixed, set(lint.not_in_source(decimals(fixed), source)))
        passed, still = check(fixed, history)
        good += passed
        if len(fixed) < len(sent):  # 어느 것이 빠졌는지 알 수 없어, 모자란 수만큼 원래 기록을 남깁니다
            dropped += [(r, m + ["not returned by repair"]) for r, m in sent[len(fixed):]]
        pending = still + waiting
    rejected = []
    for record, messages in pending + dropped:
        if record["evidence"].strip():
            good.append({**record, "warnings": messages})
        else:
            rejected.append({**record, "problems": messages if NO_EVIDENCE in messages
                             else messages + [NO_EVIDENCE]})
    return good, rejected, initial


def ingest_paper(stage: str, paper: dict, state: dict) -> tuple:
    folder = onto_dir(stage)
    rules = (folder / "SCHEMA.md").read_text(encoding="utf-8")
    source = (PARSED / f'{paper["arxiv_id"]}.md').read_text(encoding="utf-8")
    schema = state["schema"]
    history = history_of(state)

    # 추출에는 현재 스키마를 주지 않습니다. 주면 먼저 들어온 논문의 모델링이 뒤 논문의 추출을 끌고 갑니다.
    request = f"{rules}\n\n# Paper\n\n{source}\n\n# Task\n\n{EXTRACT_REQUEST}"
    method, records, report = extract(request, source)
    # 파서가 놓친 것을 나중에 확인할 수 있도록 모델이 쓴 원본(raw)도 남깁니다.
    save(folder / "extracted" / f'{paper["arxiv_id"]}.json',
         json.dumps({"proposed_method": method, "records": records, "raw": report.pop("raw")},
                    ensure_ascii=False, indent=1))
    try:
        kind_map, field_map = map_terms(schema, records)
    except (RuntimeError, ValueError) as error:  # 맞추기가 실패해도 기록은 원래 이름으로 반영합니다
        kind_map, field_map, report["mapping_error"] = {}, {}, str(error)[:200]
    records, events = ontology.canonicalize(schema, records, kind_map, field_map, history)
    good, rejected, initial = repair(records, history, rules, source)
    # 재추출한 기록에 새 이름이 있으면 같은 방식으로 맞춥니다.
    good, more = ontology.canonicalize(schema, good, kind_map, field_map, history)
    events += [e for e in more if e not in events]

    mapped = [e for e in events if e["event"] == "mapped"]
    events += ontology.register(schema, good, paper["arxiv_id"], mapped)
    events += [{"event": "record_quarantined", **r} for r in rejected]

    aliases = [a for a in method["aliases"] if not is_generic(a)]
    path = f'papers/{paper["arxiv_id"]}.md'
    state["records"][paper["arxiv_id"]] = good
    state["papers"][paper["title"]] = path
    state["listing"].append(f'- {path} | {paper["title"]} | proposes: {method["name"]}'
                            f' | other names: {", ".join(aliases) or "(none)"}')

    abox_dir(stage).mkdir(parents=True, exist_ok=True)
    save(abox_dir(stage) / f'{paper["arxiv_id"]}.ttl',
         ontology.paper_graph(paper["arxiv_id"], paper["title"], method["name"], good).serialize(format="turtle"))
    save(folder / path, ontology.render(paper["title"], paper["arxiv_id"], method["name"], aliases, good))
    # 경고가 붙은 기록을 제외한 글. 자동 SHACL로 지웠다면 어땠을지 비교할 때 씁니다.
    save(folder / strict_path(path), ontology.render(paper["title"], paper["arxiv_id"], method["name"], aliases,
                                                     [r for r in good if not r.get("warnings")]))
    save(folder / "tbox.ttl", ontology.schema_graph(schema).serialize(format="turtle"))
    save(folder / "shapes.ttl",
         ontology.shapes_graph(ontology.constraints(history_of(state))).serialize(format="turtle"))
    save(folder / "index.md", "# Index\n\n" + "\n".join(state["listing"]) + "\n")
    save(folder / "index.json", json.dumps(state, ensure_ascii=False, indent=1))

    promoted = {t: sum(e["promoted"] for e in schema[t].values()) for t in ("kinds", "fields")}
    return {**report, "records": len(good), "violations": initial, "quarantined_records": len(rejected),
            "flagged": sum(bool(r.get("warnings")) for r in good),
            "mapped": len(mapped), "kinds": promoted["kinds"], "fields": promoted["fields"],
            "pending_names": sum(not e["promoted"] for t in schema.values() for e in t.values()),
            "proposes": method["name"]}, events


def strict_path(path: str) -> str:
    return path.replace("papers/", "papers_strict/", 1)


def ingest(stage: str, resume: bool = False) -> None:
    folder = onto_dir(stage)
    subfolders = ("", "papers", "papers_strict", "extracted")
    for sub in subfolders:
        (folder / sub).mkdir(parents=True, exist_ok=True)
    fresh = not (resume and (folder / "index.json").exists())
    if fresh and stage in BASE:  # 앞 단계를 이어서 만듭니다
        copy_base(onto_dir(BASE[stage]), folder)
        abox_dir(stage).mkdir(parents=True, exist_ok=True)
        copy_base(abox_dir(BASE[stage]), abox_dir(stage))
    elif fresh:
        for directory in [folder / sub for sub in subfolders] + [abox_dir(stage)]:
            for old in directory.glob("*"):
                if old.is_file():
                    old.unlink()
        save(folder / "SCHEMA.md", SEED_RULES)
    if (folder / "index.json").exists():
        state = json.loads((folder / "index.json").read_text(encoding="utf-8"))
    else:
        state = {"papers": {}, "listing": [], "schema": ontology.empty_schema(), "records": {}}

    papers = papers_for(stage)
    inherited = len(papers_for(BASE[stage])) if stage in BASE else 0
    RUNS.mkdir(parents=True, exist_ok=True)
    log, event_log = RUNS / f"ingest_onto_{stage}.jsonl", RUNS / f"onto_{stage}.log"
    if fresh:
        event_log.write_text("", encoding="utf-8")
    failed, failures = [], 0
    with log.open("w" if fresh else "a", encoding="utf-8", newline="\n") as f:
        for number, paper in enumerate(papers, start=1):
            if paper["title"] in state["papers"]:
                continue
            began, used = time.time(), dict(llm.USAGE)
            row = {"ingest": True, "id": paper["arxiv_id"], "total": len(papers) - inherited}
            try:
                result, events = ingest_paper(stage, paper, state)
                row.update(result, ok=True)
                with event_log.open("a", encoding="utf-8", newline="\n") as out:
                    out.writelines(json.dumps({"at": paper["arxiv_id"], **e}, ensure_ascii=False) + "\n"
                                   for e in events)
                failures = 0
            except llm.CONNECTION_ERRORS:
                raise
            except (RuntimeError, ValueError, OSError) as error:
                failures += 1
                if failures >= llm.MAX_CONSECUTIVE_FAILURES:
                    raise
                row.update(ok=False, error=str(error)[:300])
                failed.append(paper["arxiv_id"])
            row["seconds"] = round(time.time() - began, 1)
            row["prompt_tokens"] = llm.USAGE["prompt"] - used["prompt"]
            row["output_tokens"] = llm.USAGE["output"] - used["output"]
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            print(f"{number}/{len(papers)} " + json.dumps(row, ensure_ascii=False), flush=True)
    save(folder / "quarantine.json", json.dumps(failed))
    print(f'done: {len(state["papers"])}/{len(papers)} papers, quarantined {failed}', flush=True)


def query(stage: str, exclude_flagged: bool = False, resume: bool = False) -> None:
    folder = onto_dir(stage)
    index = json.loads((folder / "index.json").read_text(encoding="utf-8"))["papers"]

    def answer_one(question: str) -> dict:
        pages = pages_for(folder, question, index)
        if exclude_flagged:
            pages = [strict_path(p) for p in pages]
        context = fit([(folder / p).read_text(encoding="utf-8") for p in pages])
        return {**answer(question, context or "(no record found)"), "pages": pages}

    out = RUNS / f'onto_{stage}{"_strict" if exclude_flagged else ""}.jsonl'
    run_questions(out, questions_for(stage), answer_one, resume)
    print(f"saved {out.relative_to(ROOT)}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["ingest", "query"])
    parser.add_argument("--stage", choices=STAGES, required=True)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--exclude-flagged", action="store_true",
                        help="SHACL 경고가 붙은 기록을 제외하고 답함 (onto_<stage>_strict.jsonl)")
    args = parser.parse_args()
    if args.command == "ingest":
        ingest(args.stage, args.resume)
    else:
        query(args.stage, args.exclude_flagged, args.resume)


if __name__ == "__main__":
    main()
