"""조건 2의 lint와 규칙 자동 갱신. 사람의 승인 단계는 없습니다.

조건 3과 같이 쓰는 것: LINT_RETRIES, RULE_EVERY, MAX_LEARNED_RULES, MAX_REMOVE_RATIO, 수치 점검.
조건 2만의 것: 텍스트 규칙에 비춘 LLM 심사(조건 3에서는 온톨로지와 SHACL이 맡습니다).
"""
import json
import re

import llm

LINT_RETRIES = 2          # 페이지를 다시 쓰게 하는 최대 횟수
RULE_EVERY = 5            # 논문 몇 편마다 규칙 갱신을 시도할지
MAX_LEARNED_RULES = 8     # 시스템이 더한 규칙의 상한 (규칙이 끝없이 늘지 않도록)
MAX_REMOVE_RATIO = 0.3    # 한 번의 정리에서 지울 수 있는 페이지 비율
MAX_RULE_CHARS = 300
MIGRATE_BATCH = 60
LEARNED_HEADING = "## Learned rules"

TEXT = {"type": "string"}
MAYBE_TEXT = {"type": ["string", "null"]}


def key_of(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def ask(system: str, user: str, schema: dict, num_predict: int = 3072) -> dict:
    return json.loads(llm.chat(system, user, schema=schema, num_predict=num_predict)["text"])


def array_of(properties: dict, limit: int) -> dict:
    return {"type": "array", "maxItems": limit,
            "items": {"type": "object", "properties": properties, "required": list(properties)}}


def object_of(properties: dict) -> dict:
    return {"type": "object", "properties": properties, "required": list(properties)}


# ---------- 페이지 점검과 수정 ----------

def table_numbers(page: str) -> set:
    rows = "\n".join(line for line in page.split("\n") if line.startswith("|"))
    return set(re.findall(r"(?<![A-Za-z0-9.])\d+\.\d+(?![A-Za-z0-9])", rows))


def unsupported(page: str, source: str) -> list:
    """페이지의 표에 있는 소수 가운데 원문에 없는 것.

    원문에서는 숫자열을 모두 인정합니다. 15.8_{±0.0}이나 R38.5처럼 다른 글자에 붙은 값을
    놓치면 원문에 있는 값을 지우게 되기 때문입니다.
    """
    return not_in_source(table_numbers(page), source)


def not_in_source(numbers: set, source: str) -> list:
    """원문에 없는 수치. 조건 2와 3이 같이 씁니다."""
    known = {float(x) for x in re.findall(r"\d+(?:\.\d+)?", source)}
    return sorted(n for n in numbers if float(n) not in known)


def blank(page: str, numbers: list) -> str:
    """원문에서 확인하지 못한 수치는 비웁니다."""
    lines = page.split("\n")
    for i, line in enumerate(lines):
        if line.startswith("|"):
            for n in numbers:
                line = re.sub(rf"(?<![\w.]){re.escape(n)}(?![\w.])", "", line)
            lines[i] = line
    return "\n".join(lines)


def write_page(system: str, user: str, source: str, num_predict: int) -> tuple:
    """문제를 알려 주며 최대 LINT_RETRIES번 다시 쓰게 합니다. (페이지, 점검 기록)을 돌려줍니다."""
    feedback, problems, text = "", [], None
    for attempt in range(LINT_RETRIES + 1):
        try:
            result = llm.chat(system, user + feedback, num_predict=num_predict)
        except llm.Truncated:
            problems.append("a paper page was cut off at the output length limit")
            feedback = ("\n\n# Check result\nYour previous page was cut off at the output length limit. "
                        "Write it again more compactly: all metrics of one setting go on one table row, "
                        "and keep the main results only.")
            continue
        text, tokens = result["text"], result["output_tokens"]
        bad = unsupported(text, source)
        if not bad:
            break
        problems.append("a paper page had numbers that do not appear in the paper")
        feedback = ("\n\n# Check result\nThese numbers in your tables do not appear in the paper: "
                    f"{', '.join(bad[:20])}. Write the page again with only numbers printed in the paper.")
    if text is None:
        raise llm.Truncated(f"{LINT_RETRIES + 1}번 모두 출력이 잘렸습니다")
    remaining = unsupported(text, source)
    return blank(text, remaining), {"page_retries": attempt, "page_problems": problems,
                                    "blanked": len(remaining), "page_tokens": tokens}


# ---------- 엔티티 심사 (병합 전) ----------

REVIEW_SYSTEM = ("You check wiki entries against the wiki rules. Remove a page only when the "
                 "rules clearly say that this kind of thing should not have a page; when unsure, keep it. "
                 "Two entries are the same only when they name exactly the same thing.")


def review_entities(rules: str, entities: dict, items: list) -> tuple:
    """새 항목이 기존 페이지와 같은 대상인지 심사합니다. (항목, 점검 기록).

    여기서는 항목도 별칭도 지우지 않습니다. 개발 점검에서 모델의 삭제 판단이 맞은 적이 없었기 때문입니다.
    페이지 삭제는 규칙이 바뀐 뒤의 migrate만 합니다.
    """
    if not items:
        return [], []
    canonical = {key_of(e["name"]): e["name"] for e in entities.values()}
    aliased = {key_of(a): e["name"] for e in entities.values() for a in e["aliases"]}
    matched = [canonical.get(key_of(x["name"])) or aliased.get(key_of(x["name"])) for x in items]
    existing = "\n".join(f'- {e["name"]} ({e["type"]})' for e in entities.values()) or "(no pages yet)"
    proposed = "\n".join(
        f'{i}. {x["name"]} ({x["type"]}); aliases: {", ".join(x["aliases"]) or "(none)"}; '
        f'fact: {x["facts"][0]["text"][:150] if x["facts"] else "(none)"}'
        + (f" [adds facts to existing page: {matched[i]}]" if matched[i] else " [new page]")
        for i, x in enumerate(items))
    schema = object_of({"reviews": array_of({"index": {"type": "integer"}, "same_as": MAYBE_TEXT}, 20)})
    answer = ask(REVIEW_SYSTEM,
                 f"{rules}\n\n# Existing pages\n{existing}\n\n# Proposed entries\n{proposed}\n\n# Task\n\n"
                 "Review every proposed entry. same_as: for a new page, the name of an existing page if the "
                 "entry is that same thing under another name, otherwise null.", schema, 4096)
    reviews = {r["index"]: r for r in answer["reviews"]}

    kept, events = [], []
    for i, item in enumerate(items):
        review = reviews.get(i)
        if review is None:
            kept.append(item)
            continue
        same = None if matched[i] else canonical.get(key_of(review["same_as"] or ""))
        if same and key_of(same) != key_of(item["name"]):
            events.append({"event": "same_as", "name": item["name"], "into": same})
            item = {**item, "name": same, "aliases": item["aliases"] + [item["name"]]}
        kept.append(item)
    return kept, events


def describe(event: dict) -> str:
    """규칙 갱신에 쓸 한 줄 설명."""
    return f'"{event["name"]}" was the same thing as the existing page "{event["into"]}"'


# ---------- 규칙 갱신 ----------

def split_rules(schema_text: str) -> tuple:
    seed, _, rest = schema_text.partition(LEARNED_HEADING)
    return seed.rstrip() + "\n", [line[2:].strip() for line in rest.split("\n") if line.startswith("- ")]


def join_rules(seed: str, learned: list) -> str:
    if not learned:
        return seed
    return f"{seed}\n{LEARNED_HEADING}\n\n" + "".join(f"- {rule}\n" for rule in learned)


def apply_change(learned: list, change: dict) -> list:
    """허용되는 변경이면 새 목록을, 아니면 None. 시작 규칙은 바꿀 수 없습니다."""
    rule = " ".join((change.get("rule") or "").split())
    number, action = change.get("number"), change.get("action")
    valid_number = isinstance(number, int) and 1 <= number <= len(learned)
    if action == "remove":
        return learned[:number - 1] + learned[number:] if valid_number else None
    if not rule or len(rule) > MAX_RULE_CHARS or key_of(rule) in {key_of(r) for r in learned}:
        return None
    if action == "replace":
        return learned[:number - 1] + [rule] + learned[number:] if valid_number else None
    if action == "add" and len(learned) < MAX_LEARNED_RULES:
        return learned + [rule]
    return None


def update_rules(schema_text: str, findings: list, entities: dict) -> tuple:
    """점검 기록을 보고 규칙 변경을 제안하고 심사합니다. (새 규칙 글, 기록)."""
    seed, learned = split_rules(schema_text)
    pages = sorted(entities.values(), key=lambda e: -len({f["paper"] for f in e["facts"]}))[:40]
    overview = "\n".join(f'- {e["name"]} ({e["type"]}), {len({f["paper"] for f in e["facts"]})} papers'
                         for e in pages)
    numbered = "".join(f"{i}. {rule}\n" for i, rule in enumerate(learned, 1)) or "(none)\n"
    schema = object_of({"changes": array_of({
        "action": {"type": "string", "enum": ["add", "replace", "remove"]},
        "number": {"type": ["integer", "null"]}, "rule": TEXT, "reason": TEXT}, 2)})
    proposal = ask(
        "You maintain the rules of a research wiki that has no human editor.",
        f"{seed}\n# Learned rules so far\n{numbered}\n# Problems found since the last update\n"
        + "\n".join(f"- {f}" for f in findings[-60:])
        + f"\n\n# Largest entity pages\n{overview}\n\n# Task\n\nPropose at most 2 changes to the learned "
          "rules that would prevent problems like these in future papers. Rules must be general, not about "
          "one paper. Each rule is one short sentence of at most 200 characters. Propose no change if the "
          "rules are already enough.", schema)

    events = []
    for change in proposal["changes"]:
        updated = apply_change(learned, change)
        event = {"event": "rule", **change, "accepted": False}
        if updated is None:
            event["rejected_by"] = "guard"
        else:
            verdict = ask(
                "You review a proposed change to wiki rules. Accept only if it is general, does not "
                "contradict the other rules, and cannot cause reported results or their evidence to be lost.",
                f"{join_rules(seed, learned)}\n# Proposed change\n{json.dumps(change, ensure_ascii=False)}",
                object_of({"accept": {"type": "boolean"}, "reason": TEXT}), 1536)
            if verdict["accept"]:
                learned, event["accepted"] = updated, True
            else:
                event["rejected_by"] = f'review: {verdict["reason"][:200]}'
        events.append(event)
    return join_rules(seed, learned), events


# ---------- 기존 페이지 정리 (규칙이 바뀐 뒤) ----------

def migrate(rules: str, entities: dict) -> tuple:
    """바뀐 규칙에 비춰 기존 엔티티를 정리합니다. entities를 고치고 (지운 파일, 바뀐 이름, 기록)."""
    removed_files, changed, events = [], set(), []
    files = list(entities)
    for start in range(0, len(files), MIGRATE_BATCH):
        batch = [f for f in files[start:start + MIGRATE_BATCH] if f in entities]
        by_name = {key_of(entities[f]["name"]): f for f in batch}
        listing = "\n".join(
            f'- {entities[f]["name"]} ({entities[f]["type"]}); aliases: '
            f'{", ".join(entities[f]["aliases"]) or "(none)"}' for f in batch)
        schema = object_of({
            "remove": {"type": "array", "items": TEXT, "maxItems": MIGRATE_BATCH},
            "merge": array_of({"from": TEXT, "into": TEXT}, 15)})
        answer = ask(REVIEW_SYSTEM,
                     f"{rules}\n\n# Entity pages\n{listing}\n\n# Task\n\nCheck these existing pages against "
                     "the rules. remove: pages that the rules say should not exist. merge: pairs that are "
                     "the same thing.", schema, 4096)

        for pair in answer["merge"]:
            source, target = by_name.get(key_of(pair["from"])), by_name.get(key_of(pair["into"]))
            if source in entities and target in entities and source != target:
                old, new = entities.pop(source), entities[target]
                new["facts"] += old["facts"]
                known = {key_of(n) for n in [new["name"]] + new["aliases"]}
                new["aliases"] += [n for n in [old["name"]] + old["aliases"] if key_of(n) not in known]
                removed_files.append(source)
                changed.add(new["name"])
                events.append({"event": "merge", "name": old["name"], "into": new["name"]})

        doomed = [by_name[key_of(n)] for n in dict.fromkeys(answer["remove"])
                  if by_name.get(key_of(n)) in entities]
        if len(doomed) > MAX_REMOVE_RATIO * len(batch):
            events.append({"event": "removal_rejected", "asked": len(doomed), "of": len(batch)})
            continue
        for file in doomed:
            events.append({"event": "remove", "name": entities.pop(file)["name"]})
            removed_files.append(file)
    return removed_files, changed, events
