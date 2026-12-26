"""검색 시스템(얇은 버전)의 지식 베이스를 만듭니다: 논문별 추출 -> 이름 묶기 -> RDF 그래프.

사용: python src/kb_build.py [--papers dev|all] [--resume]
  dev  개발 3편, all  eval/papers.csv의 33편 (기본)

논문마다 모델을 한 번 부릅니다. 위키 페이지는 이미 만든 wiki/text_all/을 씁니다.
결과: kb/extracted/<arxiv>.json (모델 원본 포함), kb/kb.json, kb/graph.ttl
원문과 대조해 정한 결과 수정은 kb/corrections.json에 있고, 만들 때 마지막에 적용합니다.
"""
import argparse
import json
import re
import time

from rdflib import Graph, Literal, Namespace, RDF, RDFS, XSD

import lint
import llm
import names
import tables
from download_papers import ROOT, read_papers
from wiki import NUM_PREDICT, PARSED, RUNS, is_generic, save

KB = ROOT / "kb"
KBN = Namespace("https://hwan6615.github.io/ontology-llm-wiki/kb#")
TEXT = {"type": "string"}
METRICS = ("R@1", "R@5", "R@10")


def items(props, limit=40):
    return {"type": "array", "maxItems": limit, "items": {
        "type": "object", "properties": {p: TEXT for p in props}, "required": list(props)}}


SCHEMA = {"type": "object", "properties": {
    "proposed_method": {"type": "object", "properties": {
        "name": TEXT, "aliases": {"type": "array", "items": TEXT, "maxItems": 5}}, "required": ["name", "aliases"]},
    "builds_on": items(("name", "evidence"), 15),
    "compared_with": items(("name", "where")),
    "components": items(("name", "evidence"), 15),
    # 수치를 문자열로 받으면 표 번호 칸에 JSON 조각이 들어가는 일이 있어 숫자로 받고, 표 번호를 앞에 둡니다.
    "results": {"type": "array", "maxItems": 40, "items": {"type": "object", "properties": {
        "where": TEXT, "dataset": TEXT, "split": TEXT, "direction": TEXT, "setting": TEXT,
        **{m: {"type": ["number", "null"]} for m in METRICS}},
        "required": ["where", "dataset", "split", "direction", "setting", *METRICS]}}},
    "required": ["proposed_method", "builds_on", "compared_with", "components", "results"]}

SYSTEM = "You extract structured facts from a research paper. Write only what the paper says."
TASK = """Give:
1. proposed_method: the name of the method this paper proposes, and other names the paper uses for it.
2. builds_on: methods, models or frameworks that the paper says its method is based on, extends or adapts. name, and evidence = one sentence copied exactly from the paper.
3. compared_with: other methods that appear as rows in the paper's results tables, for comparison with the proposed method. name exactly as written in the table (without the citation number), and where = the table number such as Table 2.
4. components: pretrained models or backbones that the proposed method uses. name, and evidence = one sentence copied exactly from the paper.
5. results: the proposed method's own results in the main comparison tables (not ablation tables). One item per dataset, test split and retrieval direction: where = the table number such as Table 2, the dataset, split as the paper names it (empty if not stated), direction as text-to-video or video-to-text, setting = what distinguishes this row from other rows of the proposed method in the same table, such as the backbone or post-processing (empty if there is one row), and R@1, R@5, R@10 as printed (null if not reported).
If the paper does not state something, leave the list or field empty. Never guess."""


def has_recall_tables(source: str) -> bool:
    """원문에 R@1 열이 있는 표(또는 줄)가 있는지. 결과가 비었을 때 다시 뽑을 만한 논문인지 가립니다."""
    return any("R@1" in line for line in source.splitlines())


def reread_empty(source: str) -> list:
    """모델이 결과를 하나도 뽑지 않았는데 원문에 R@1 표가 있을 때, 결과만 한 번 더 뽑게 합니다(모델 원본 그대로)."""
    feedback = (f"# Task\n\n{TASK}\n\n# Check result\nYour previous answer had no results, but this paper has result "
                "tables with R@1, R@5 and R@10 columns. Give all five items again. For item 5, list the proposed "
                "method's own rows in the main comparison tables; do not leave it empty.")
    again = llm.chat(SYSTEM, f"# Paper\n\n{source}\n\n{feedback}", schema=SCHEMA, num_predict=NUM_PREDICT)
    return json.loads(again["text"])["results"]


def blank_unfound(results: list, source: str) -> list:
    """원문에 없는 수치를 비우고, 비운 값 목록을 돌려줍니다."""
    numbers = {r[m] for r in results for m in METRICS if r[m]}
    bad = set(lint.not_in_source(numbers, source))
    for r in results:
        for m in METRICS:
            if r[m] in bad:
                r[m] = ""
    return sorted(bad)


def to_text(results: list) -> None:
    """31.2 -> '31.2', 37.0 -> '37', null -> ''"""
    for r in results:
        for m in METRICS:
            if not isinstance(r[m], str):  # 이미 바꾼 값은 그대로
                r[m] = "" if r[m] is None else f"{r[m]:g}"


def html_of(paper: dict):
    return ROOT / "raw" / f'{paper["arxiv_id"]}v{paper["version"]}' / f'{paper["arxiv_id"]}v{paper["version"]}.html'


def extract(paper: dict) -> dict:
    """모델 한 번. 원문에 없는 수치는 비우고, 몇 개를 비웠는지 남깁니다."""
    source = (PARSED / f'{paper["arxiv_id"]}.md').read_text(encoding="utf-8")
    request, retries = f"# Paper\n\n{source}\n\n# Task\n\n{TASK}", 0
    for retries in range(lint.LINT_RETRIES + 1):
        try:
            result = llm.chat(SYSTEM, request, schema=SCHEMA, num_predict=NUM_PREDICT)
            break
        except llm.Truncated:
            if retries == lint.LINT_RETRIES:
                raise
            request = (f"# Paper\n\n{source}\n\n# Task\n\n{TASK}\n\n# Check result\nYour previous output was cut "
                       "off at the output length limit. Write it again compactly: list each method once, keep "
                       "evidence sentences short, and never repeat an item.")
    raw = json.loads(result["text"])
    data = json.loads(result["text"])
    # 결과가 비었는데 원문에 R@1 표가 있으면 한 번 더 뽑습니다(CenterCLIP은 표 14개가 있는데 결과 0행이었음).
    raw_empty = None
    if not data["results"] and has_recall_tables(source):
        try:
            raw_empty = reread_empty(source)
            data["results"] = json.loads(json.dumps(raw_empty))
        except (RuntimeError, ValueError):
            pass  # 실패하면 빈 결과를 둡니다
    to_text(data["results"])
    # 표 오독 점검에 걸린 행이 있으면, 무엇이 문제인지 알려 주고 결과만 한 번 더 뽑게 합니다.
    rows = line_numbers(source)
    flagged = [r for r in data["results"] if row_problem(
        [float(r[m]) if r[m] else None for m in METRICS], rows)]
    reread = None
    if flagged:
        listing = "\n".join(f'- {r["where"]} | {r["dataset"]} | {r["setting"]} | R@1={r["R@1"] or "null"}, '
                            f'R@5={r["R@5"] or "null"}, R@10={r["R@10"] or "null"}' for r in flagged)
        feedback = (f"# Task\n\n{TASK}\n\n# Check result\nThese results could not be found as adjacent R@1, R@5, "
                    f"R@10 cells in one row of the paper:\n{listing}\nRead those table rows again. Take R@1, R@5 "
                    "and R@10 from their own columns of the same row; an average, sum or other metric column is not "
                    "R@1. Leave out rows that are not text-video retrieval recall results (for example "
                    "classification or question answering accuracy). Give all results again.")
        try:
            again = llm.chat(SYSTEM, f"# Paper\n\n{source}\n\n{feedback}", schema=SCHEMA, num_predict=NUM_PREDICT)
            reread = json.loads(again["text"])["results"]
            data["results"] = merge_reread(data["results"], json.loads(json.dumps(reread)), rows)
        except (RuntimeError, ValueError):
            pass  # 다시 뽑기가 실패하면 처음 결과를 두고, build에서 점검에 걸린 행은 제외됩니다
    bad = blank_unfound(data["results"], source)
    bib = names.bibliography(html_of(paper))
    for section in ("builds_on", "compared_with"):
        for r in data[section]:
            r.update(names.link(r["name"], source, bib))
    return {"data": data, "raw": raw, "raw_reread": reread, "raw_empty_reread": raw_empty,
            "flagged_first": len(flagged), "blanked": bad, "bib_entries": len(bib), "retries": retries,
            "output_tokens": result["output_tokens"]}


def fill_empty(papers: list) -> list:
    """저장된 추출 중 결과가 빈 논문만 결과를 다시 뽑아 그 논문의 결과 칸만 채웁니다(다른 칸과 다른 논문은 그대로).
    돌려주는 것은 채운 논문의 (id, 행 수)입니다."""
    done = []
    for paper in papers:
        path = KB / "extracted" / f'{paper["arxiv_id"]}.json'
        if not path.exists():
            continue
        saved = json.loads(path.read_text(encoding="utf-8"))
        source = (PARSED / f'{paper["arxiv_id"]}.md').read_text(encoding="utf-8")
        if saved["data"]["results"] or not has_recall_tables(source):
            continue
        raw = reread_empty(source)
        results = json.loads(json.dumps(raw))
        to_text(results)
        saved["data"]["results"] = results
        saved["raw_empty_reread"] = raw
        saved["blanked"] = sorted(set(saved.get("blanked", [])) | set(blank_unfound(results, source)))
        save(path, json.dumps(saved, ensure_ascii=False, indent=1))
        done.append((paper["arxiv_id"], len(results)))
    return done


def merge_reread(first: list, reread: list, rows: list) -> list:
    """처음 결과(문자열로 바꾼 것) 중 점검을 통과한 행은 그대로 두고, 다시 뽑은 결과(모델 원본)에서는
    점검을 통과하고 (데이터셋, 분할, 방향, 설정)이 새로운 행만 더합니다. 다시 뽑기가 맞던 행을 잃지 않게 합니다.
    점검에 걸린 처음 행도 남겨, build에서 제외 사유와 함께 기록되게 합니다."""
    to_text(reread)

    def passes(r):
        return row_problem([float(r[m]) if r[m] else None for m in METRICS], rows) is None

    def ident(r):
        return (names.key(r["dataset"]), names.key(r["split"]), direction_of(r["direction"]), names.key(r["setting"]))
    kept = {ident(r) for r in first if passes(r)}
    added = [r for r in reread if passes(r) and ident(r) not in kept]
    return first + added


def line_numbers(source: str) -> list:
    """줄마다 숫자 목록. ± 편차는 제외합니다. PDF에서 온 표는 | 없이 한 줄 글이라 모든 줄을 봅니다."""
    rows = []
    for line in source.split("\n"):
        line = re.sub(r"_?\{?\\pm\s*\d+(\.\d+)?\}?|±\s*\d+(\.\d+)?", " ", line)
        found = [float(x) for x in re.findall(r"(?<![\w.])\d+(?:\.\d+)?", line)]
        if len(found) >= 2:
            rows.append(found)
    return rows


def row_problem(values: list, rows: list):
    """결과 한 행의 표 오독 점검. 문제가 없으면 None.

    R@1, R@5, R@10 가운데 두 개 이상이 있어야 하고, 원문의 한 줄에 이 순서로 연달아 있어야 합니다
    (빈 값은 아무 숫자나 허용). VindLU 표 4의 평균 열을 R@1로 읽은 것처럼 값이 하나뿐이면 확인할 수 없습니다.
    """
    if sum(v is not None for v in values) < 2:
        return "only one metric"
    pattern = values[:max(i for i, v in enumerate(values) if v is not None) + 1]
    for row in rows:
        for i in range(len(row) - len(pattern) + 1):
            if all(p is None or row[i + j] == p for j, p in enumerate(pattern)):
                return None
    return "metrics are not adjacent in one row of the paper"


def moved_table(found: list, claimed, values: dict):
    """모델이 적은 표 번호의 표에 값이 없고, 같은 논문의 다른 표 한 곳에만 있으면 그 표를 돌려줍니다. 아니면 None.

    표 제목이 표 아래에 있는 논문(QB-Norm)에서 모델이 제목을 표 위의 것으로 읽어, ActivityNet 표(표 19)의 값을
    LSMDC 표 18의 것으로 적었습니다. R@1과 R@5가 연달아 있는 행이 있는 표를 원문의 표에서 찾아 대조합니다
    (머리 해석에 기대지 않고 칸의 숫자만 봅니다). 표가 둘 이상이거나 적은 표에도 있으면 판단하지 않습니다.
    found: tables.tables(source)의 표 목록."""
    if not values.get("R@1") or not values.get("R@5"):
        return None
    r1, r5 = float(values["R@1"]), float(values["R@5"])
    holding = [t for t in found if t["number"] and any(
        tables.value(a) == r1 and tables.value(b) == r5 for row in t["rows"] for a, b in zip(row, row[1:]))]
    if not holding or any(t["number"] == claimed for t in holding):
        return None
    return holding[0] if len({t["number"] for t in holding}) == 1 else None


def caption_dataset(caption: str) -> str:
    """'Table 19: ActivityNet: Comparison to state of the art methods.' -> 'ActivityNet'"""
    found = re.match(r"Table\s*\.?\s*[\dIVX]+\s*[:.]\s*([^:.]+)", caption or "")
    return found.group(1).strip() if found else ""


def dataset_key(name: str) -> str:
    """괄호 안은 길이나 설정이라 떼어 냅니다. DiDeMo(28s) -> didemo"""
    return names.key(re.sub(r"\(.*?\)", "", name))


def canonical_dataset(k: str, known: set) -> str:
    """더 짧은 데이터셋 이름이 앞부분과 같으면 그것으로 묶습니다. msrvtt1ka -> msrvtt (split은 행에 남음)"""
    # 나머지가 분할 표시(1ka, 7k, full, test, val)나 검색 과제 이름일 때만 묶습니다.
    # MSRVTT-QA나 MSRVTT->DiDeMo(옮겨 평가)는 다른 과제라 따로 둡니다.
    shorter = [s for s in known if len(s) >= 4 and s != k and k.startswith(s)
               and re.match(r"(\d|full|test|val|retrieval|captions)", k[len(s):])]
    return min(shorter, key=len) if shorter else k


def direction_of(text: str) -> str:
    t = text.lower().replace(" ", "")
    return "video-to-text" if ("video-to-text" in t or "v2t" in t or "videototext" in t) else "text-to-video"


def build(papers: list) -> None:
    """추출 결과를 모아 대상(방법, 데이터셋)과 관계를 만들고 kb.json, graph.ttl로 저장합니다."""
    loaded = {p["arxiv_id"]: json.loads((KB / "extracted" / f'{p["arxiv_id"]}.json').read_text(encoding="utf-8"))
              for p in papers if (KB / "extracted" / f'{p["arxiv_id"]}.json').exists()}
    by_id = {p["arxiv_id"]: p for p in papers}
    # 이름 잇기는 모델 출력과 원문만 쓰므로, 규칙을 고치면 다시 뽑지 않고 여기서 다시 계산합니다.
    for arxiv, e in loaded.items():
        source = (PARSED / f"{arxiv}.md").read_text(encoding="utf-8")
        bib = names.bibliography(html_of(by_id[arxiv]))
        e["bib_entries"] = len(bib)
        for section in ("builds_on", "compared_with"):
            for r in e["data"][section]:
                r.update(names.link(r["name"], source, bib))
    corpus = {"titles": {names.title_key(names.clean(p["title"])): p["arxiv_id"] for p in read_papers()},
              "heads": {names.title_head(p["title"]): p["arxiv_id"] for p in read_papers()
                        if names.title_head(p["title"])},
              "names": {}}
    for arxiv, e in loaded.items():
        name = e["data"]["proposed_method"]["name"]
        if not is_generic(name):
            corpus["names"][names.key(name)] = arxiv
    for p in read_papers():  # 판이 바뀌어 제목이 달라진 경우를 위해 제목의 콜론 앞 이름
        if ":" in p["title"]:
            corpus["names"].setdefault(names.key(p["title"].split(":")[0]), p["arxiv_id"])

    # 같은 논문의 같은 이름은 한 번만, 데이터셋 이름이 비교 방법에 섞인 것은 제외합니다.
    dataset_keys = {names.key(r["dataset"]) for e in loaded.values() for r in e["data"]["results"]}
    dataset_keys |= {"msrvtt", "msvd", "lsmdc", "didemo", "activitynet", "vatex", "youcook2"}
    mentions, seen = [], {}
    for a, e in loaded.items():
        for s in ("builds_on", "compared_with"):
            for r in e["data"][s]:
                # 이름에 붙은 저자-연도 인용은 떼고 잇습니다(CLIP4Clip (Luo et al., 2021)). 논문의 표기는 근거로 남깁니다.
                name = r.get("base") or r["name"]
                k = names.key(name)
                if not k or any(k.startswith(d) for d in dataset_keys if d):
                    continue
                mention = {"paper": a, "section": s, **r, "name": name, "written": r["name"]}
                if (a, s, k) in seen:
                    # 같은 이름이 두 번이면 앞의 것을 두되, 앞의 것에 인용이 없고 뒤의 것에 있으면 바꿉니다
                    # (2103.05457의 MM과 MM (Liu et al., 2019)).
                    i = seen[(a, s, k)]
                    if not mentions[i].get("cites") and mention.get("cites"):
                        mentions[i] = mention
                    continue
                seen[(a, s, k)] = len(mentions)
                mentions.append(mention)
    # 다른 문헌을 가리키는 데 쓰인 이름(2203.07086의 CLIP [39])은 이름만으로 코퍼스 논문에 잇지 않습니다.
    for m in mentions:
        if m.get("title") and not any(names.same_title(names.title_key(m["title"]), c) for c in corpus["titles"]):
            corpus["names"].pop(names.key(m["name"]), None)
    target = names.resolve(mentions, corpus)

    methods = {}  # id -> {label, aliases, paper, reference}

    def method(mid: str, name: str, reference: str = None):
        m = methods.setdefault(mid, {"id": mid, "label": name, "aliases": [], "paper": None, "reference": reference})
        if names.key(name) not in {names.key(a) for a in m["aliases"]}:
            m["aliases"].append(name)
        return m

    for arxiv, e in loaded.items():
        pm = e["data"]["proposed_method"]
        m = method(f"paper:{arxiv}", pm["name"])
        m["label"], m["paper"] = pm["name"], arxiv
        for alias in pm["aliases"]:
            method(m["id"], alias)
    edges = []
    for mention in mentions:
        mid = target[(mention["paper"], mention["name"])]
        method(mid, mention["name"], mention.get("title"))
        if mid == f'paper:{mention["paper"]}':
            continue  # 자기 방법을 비교 대상으로 적은 것
        edges.append({"from": f'paper:{mention["paper"]}', "relation": mention["section"], "to": mid,
                      "name_in_paper": mention["written"], "paper": mention["paper"],
                      "evidence": (f'sentence: "{mention["evidence"]}"' if mention.get("evidence")
                                   else mention.get("where", "")),
                      "cites": mention.get("cites", [])})
    edges, dropped_edges = filter_comparisons(edges, methods)
    path = KB / "corrections.json"
    corrections = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    edges = correct_edges(edges, corrections.get("edges", []), methods,
                          lambda a: (PARSED / f"{a}.md").read_text(encoding="utf-8"))
    used = {e["to"] for e in edges}
    methods = {k: m for k, m in methods.items() if m["paper"] or k in used}  # 제외한 행만 가리키던 대상은 지웁니다
    results, rejected = [], []
    raw_keys = {dataset_key(r["dataset"]) for e in loaded.values() for r in e["data"]["results"]} - {""}
    read_cache, warned, relabeled = {}, {}, []
    for arxiv, e in loaded.items():
        source = (PARSED / f"{arxiv}.md").read_text(encoding="utf-8")
        rows = line_numbers(source)
        found_tables = tables.tables(source)
        for r in e["data"]["results"]:
            values = {m: r[m] for m in METRICS if re.fullmatch(r"\d+(\.\d+)?", r[m])}
            k = canonical_dataset(dataset_key(r["dataset"]), raw_keys)
            if not values or not k:
                rejected.append({"paper": arxiv, **r, "problem": "no metric or dataset"})
                continue
            problem = row_problem([float(values[m]) if m in values else None for m in METRICS], rows)
            if problem:  # 틀린 값으로 답하는 것보다 모르는 편이 낫습니다
                rejected.append({"paper": arxiv, **r, "problem": problem})
                continue
            # 모델이 적은 표 번호의 표에 값이 없고 다른 표 한 곳에만 있으면 표 번호와 데이터셋을 그 표의 것으로 바로잡습니다.
            warning, claimed_number = None, re.search(r"([\dIVX]+)", r["where"] or "")
            moved = moved_table(found_tables, claimed_number.group(1) if claimed_number else None, values)
            if moved:
                name = caption_dataset(moved["caption"])
                if not dataset_key(name) or dataset_key(name) not in raw_keys | {"msrvtt", "msvd", "lsmdc", "didemo",
                                                                                  "activitynet", "vatex"}:
                    rejected.append({"paper": arxiv, **r, "problem": f"values are in Table {moved['number']}, not in "
                                     f"the claimed {r['where']}, and its dataset name is unclear"})
                    continue
                warning = (f'table relabeled by code: the model wrote {r["where"]} ({r["dataset"]}), the values are '
                           f'in Table {moved["number"]} ({name})')
                r = {**r, "where": f'Table {moved["number"]}', "dataset": name}
                k = canonical_dataset(dataset_key(name), raw_keys)
            # R@10을 코드 표 읽기와 대조합니다. 머리에 R@10이 없으면(R@50) 비우고, 다르면 경고만 붙입니다.
            notes = [warning] if warning else []
            number = re.search(r"([\dIVX]+)", r["where"] or "")
            if number:
                if (arxiv, number.group(1)) not in read_cache:
                    read_cache[(arxiv, number.group(1))] = tables.read(source, number.group(1), raw_keys)
                column = column_problem(values, read_cache[(arxiv, number.group(1))])
                if column and column[0] == "no R@10 column":
                    notes.append(f'R@10 removed: the table has no R@10 column there (the model read {values.pop("R@10")})')
                elif column:
                    notes.append(f'R@10 may be misread: the code table reader reads {column[1]:g}')
                if column:
                    warned[column[0]] = warned.get(column[0], 0) + 1
            row = {"method": f"paper:{arxiv}", "paper": arxiv, "dataset": r["dataset"].strip(),
                   "dataset_key": k, "split": r["split"].strip(), "setting": r.get("setting", "").strip(),
                   "direction": direction_of(r["direction"]), **values, "table": r["where"].strip(),
                   **({"warning": "; ".join(notes)} if notes else {})}
            results.append(row)
            if moved:
                relabeled.append((row, r))
    # 바로잡은 행이 올바른 표의 행과 같은 값이면(QB-Norm의 TT-CE+ 행이 표 18과 19에 모두 있음) 중복이라 뺍니다.
    for row, r in relabeled:
        same = [x for x in results if x is not row and x["paper"] == row["paper"] and x["dataset_key"] == row["dataset_key"]
                and x["direction"] == row["direction"] and x.get("R@1") == row.get("R@1") and x.get("R@5") == row.get("R@5")
                and names.key(x["setting"]) == names.key(row["setting"])]
        if same:
            results.remove(row)
            rejected.append({"paper": row["paper"], **r, "problem": "duplicate of a row already read from the correct table"})
    print(f"R@10 column check: {warned or 'no problem'}; table relabeled by code: "
          f"{sum(any(x is row for x in results) for row, _ in relabeled)} kept, "
          f"{sum(not any(x is row for x in results) for row, _ in relabeled)} dropped as duplicates")

    results += from_table_reader(loaded, rejected, methods, results, raw_keys)
    if corrections:
        results = apply_corrections(results, corrections,
                                    lambda a: line_numbers((PARSED / f"{a}.md").read_text(encoding="utf-8")))
    kb = {"papers": {a: {"title": by_id[a]["title"], "method": f"paper:{a}"} for a in loaded},
          "methods": methods, "edges": edges, "results": results,
          "datasets": {k: sorted({r["dataset"] for r in results if r["dataset_key"] == k}, key=lambda d: (len(d), d))
                       for k in sorted({r["dataset_key"] for r in results})}}  # 다시 만들어도 파일이 같게 정렬
    save(KB / "kb.json", json.dumps(kb, ensure_ascii=False, indent=1))
    save(KB / "rejected_results.json", json.dumps(rejected, ensure_ascii=False, indent=1))
    save(KB / "dropped_edges.json", json.dumps(dropped_edges, ensure_ascii=False, indent=1))
    graph(kb).serialize(KB / "graph.ttl", format="turtle")
    extracted = sum(len(e["data"]["results"]) for e in loaded.values())
    reasons = {p: sum(r["problem"] == p for r in rejected) for p in dict.fromkeys(r["problem"] for r in rejected)}
    print(f'kb: papers {len(loaded)}, methods {len(methods)}, edges {len(edges)}, '
          f'results {len(results)} of {extracted} extracted, rejected {reasons}')


def correct_edges(edges: list, corrections: list, methods: dict, source_of=None) -> list:
    """원문과 대조해 정한 관계 수정(kb/corrections.json의 edges)을 적용한 새 목록. 셋 중 하나입니다.

    match + set: 관계 하나를 고침, match + drop: 관계 하나를 제외, add: 관계를 더함. match는 정확히 한 관계여야 합니다.
    대상은 methods에 있어야 하고, 처음 나오는 문헌이면 "method"에 {label, reference}를 적어 methods에 더합니다.
    "alias"를 적으면 대상이 그 이름으로도 찾아집니다. 바꾸거나 더한 근거의 문장과 이름은 원문(source_of(arxiv))에 있어야 합니다.
    아니면 멈춥니다. 아무 관계도 가리키지 않게 된 대상은 build가 지웁니다."""
    edges = [dict(e) for e in edges]

    def known(c, mid):
        if "method" in c:
            if mid in methods:
                raise ValueError(f"correction defines an existing method: {mid}")
            methods[mid] = {"id": mid, "label": c["method"]["label"], "aliases": [c["method"]["label"]], "paper": None,
                            "reference": c["method"].get("reference")}
        if mid not in methods:
            raise ValueError(f"correction points to an unknown method: {mid}")
        if c.get("alias") and names.key(c["alias"]) not in {names.key(a) for a in methods[mid]["aliases"]}:
            methods[mid]["aliases"].append(c["alias"])

    def in_paper(e):
        if source_of is None:
            return
        source = names.key(source_of(e["paper"]))
        quote = re.fullmatch(r'sentence: "(.+)"', e["evidence"])
        for part in ([quote.group(1)] if quote else [e["name_in_paper"], e["evidence"]]):
            if names.key(part) not in source:
                raise ValueError(f"correction not in the paper: {part}")

    for c in corrections:
        if "add" in c:
            e = {"from": f'paper:{c["add"]["paper"]}', "cites": [], **c["add"]}
            known(c, e["to"])
            if any((x["from"], x["relation"], x["to"]) == (e["from"], e["relation"], e["to"]) for x in edges):
                raise ValueError(f"correction adds an existing edge: {e}")
            in_paper(e)
            edges.append(e)
            continue
        found = [e for e in edges if all(e.get(k) == v for k, v in c["match"].items())]
        if len(found) != 1:
            raise ValueError(f'correction matches {len(found)} edges: {c["match"]}')
        if c.get("drop"):
            edges = [e for e in edges if e is not found[0]]
            continue
        found[0].update(c["set"])
        if "to" in c["set"]:
            known(c, c["set"]["to"])
            if not c["set"]["to"].startswith("name:"):
                found[0].pop("warning", None)  # 문헌에 이었으므로 '인용 없음' 경고는 맞지 않습니다
        if "evidence" in c["set"]:
            in_paper(found[0])
    return edges


def apply_corrections(results: list, corrections: dict, source_rows) -> list:
    """원문과 대조해 정한 수정(kb/corrections.json)을 결과에 적용한 새 목록. 다시 추출하거나 다시 만들어도 수정이 남게 합니다.

    fix: match와 맞는 행의 칸을 set으로 바꿈(None이면 지움), drop: 제외, add: 더함. match는 정확히 한 행이어야 하고,
    고치거나 더한 수치는 원문의 한 줄에 연달아 있어야 합니다. 아니면 멈춥니다(추출이 바뀌어 수정이 낡은 경우).
    source_rows(arxiv): 그 논문의 line_numbers."""
    results = [dict(r) for r in results]
    known = {r["dataset_key"] for r in results}

    def one(match):
        found = [r for r in results if all(r.get(k) == v for k, v in match.items())]
        if len(found) != 1:
            raise ValueError(f"correction matches {len(found)} results: {match}")
        return found[0]

    def finish(r):
        r["dataset_key"] = canonical_dataset(dataset_key(r["dataset"]), known)
        problem = row_problem([float(r[m]) if m in r else None for m in METRICS], source_rows(r["paper"]))
        if problem:
            raise ValueError(f"correction not in the paper ({problem}): {r}")

    # 고친 행이 다른 수정의 match와 겹치지 않게, 행을 모두 찾은 뒤에 바꿉니다.
    fixes = [(one(c["match"]), c["set"]) for c in corrections.get("fix", [])]
    drops = [one(c["match"]) for c in corrections.get("drop", [])]
    if len({id(r) for r in [*(r for r, _ in fixes), *drops]}) != len(fixes) + len(drops):
        raise ValueError("two corrections match the same result")
    for r, new in fixes:
        r.update(new)
        for k in [k for k, v in r.items() if v is None]:
            del r[k]
        finish(r)
    results = [r for r in results if not any(r is d for d in drops)]
    for new in corrections.get("add", []):
        r = {"method": f'paper:{new["paper"]}', "paper": new["paper"], "dataset": new["dataset"], "dataset_key": "", **new}
        finish(r)
        results.append(r)
    print(f"corrections: fixed {len(fixes)}, dropped {len(drops)}, added {len(corrections.get('add', []))}")
    return results


GENERIC_ROWS = {"baseline", "randombaseline", "random", "ours"}
CITE_IN_NAME = re.compile(r"\[\d+|\(\s*[A-Z][^()]*?(?:19|20)\d{2}[a-z]?\s*\)")
UNCITED = "no citation found for this name; it may be the paper's own variant (ablation row)"


def table_of(edge: dict):
    found = re.search(r"Table\s*([\dIVX]+)", edge.get("evidence") or "", re.I)
    return found.group(1) if found else None


def filter_comparisons(edges: list, methods: dict) -> tuple:
    """비교 관계에서 논문 자신의 변형(ablation 행)을 거릅니다. (남은 관계, 제외한 관계와 이유).

    외부 방법이라는 신호: 인용을 찾음, 참고문헌이나 코퍼스 논문에 이어짐, 이름에 인용 표시(CE[73], (Liu et al., 2019)),
    다른 논문도 같은 대상과 비교함. Baseline, Ours 같은 일반 표현은 신호로 치지 않습니다.
    - 제외: 외부 방법이 하나도 없는 표의 행, 이름이 그 논문의 방법 이름이나 Ours로 시작하는 행, 일반 표현.
    - 경고만: 나머지 중 신호가 없는 행. 정당한 비교 대상(인용을 못 이은 것)도 섞여 있어 지우지 않습니다."""
    comparisons = [e for e in edges if e["relation"] == "compared_with"]
    citers = {}
    for e in comparisons:
        citers.setdefault(e["to"], set()).add(e["paper"])

    def generic(e):
        return is_generic(e["name_in_paper"]) or names.key(e["name_in_paper"]) in GENERIC_ROWS

    def external(e):
        return not generic(e) and (bool(e.get("cites")) or e["to"].split(":")[0] in ("ref", "paper")
                                   or bool(CITE_IN_NAME.search(e["name_in_paper"])) or len(citers[e["to"]]) >= 2)

    own = {}
    for mid, m in methods.items():
        if m["paper"] and mid == f'paper:{m["paper"]}':
            own[m["paper"]] = [names.key(a) for a in [m["label"]] + m["aliases"]
                               if len(names.key(a)) >= 3 and not is_generic(a)] + ["ours"]
    tables_ = {}
    for e in comparisons:
        tables_.setdefault((e["paper"], table_of(e)), []).append(e)
    ablation = {k for k, v in tables_.items() if k[1] and not any(external(e) for e in v)}
    kept, dropped = [], []
    for e in edges:
        reason = None
        if e["relation"] == "compared_with":
            k = names.key(e["name_in_paper"])
            if generic(e):
                reason = "generic name"
            elif any(k.startswith(o) for o in own.get(e["paper"], [])):
                reason = "the paper's own method or variant"
            elif (e["paper"], table_of(e)) in ablation:
                reason = "table without any external method (ablation table)"
            elif not external(e):
                e = {**e, "warning": UNCITED}
        if reason:
            dropped.append({**e, "reason": reason})
        else:
            kept.append(e)
    counts = {}
    for d in dropped:
        counts[d["reason"]] = counts.get(d["reason"], 0) + 1
    print(f"comparison filter: dropped {counts}, warned {sum(bool(e.get('warning')) for e in kept)}")
    return kept, dropped


def column_problem(values: dict, read_rows: list):
    """모델이 읽은 R@10을 코드 표 읽기(src/tables.py)와 대조합니다. (문제 종류, 코드가 읽은 R@10) 또는 None.

    R@1과 R@5가 같은 행을 표 읽기에서 찾고, 그 행들의 R@10과 비교합니다.
    - 'no R@10 column': 같은 행은 있는데 그 자리의 머리에 R@10이 없음(CLIP4Clip 표 4의 R@50). 값을 비웁니다.
    - 'R@10 differs': 코드가 읽은 R@10과 다름. 코드도 틀릴 수 있어 값은 두고 경고만 붙입니다.
    같은 행이 없거나 R@10이 없으면 판단하지 않습니다."""
    if not values.get("R@10") or not values.get("R@1") or not values.get("R@5"):
        return None
    r1, r5, r10 = (float(values[m]) for m in METRICS)
    same = [r for r in read_rows if r["R@1"] == r1 and r["R@5"] == r5]
    if not same or any(r["R@10"] == r10 for r in same):
        return None
    if all(r["R@10"] is None for r in same):
        return "no R@10 column", None
    return "R@10 differs", next(r["R@10"] for r in same if r["R@10"] is not None)


def own_row(label: str, method: dict) -> bool:
    """표의 행 이름이 그 논문의 제안 방법인지: 'Ours'이거나 제안 방법 이름(또는 다른 이름)으로 시작."""
    k = names.key(label)
    return bool(k) and ("ours" in k or any(names.key(a) and k.startswith(names.key(a))
                                           for a in [method["label"]] + method["aliases"] if len(names.key(a)) >= 3))


def from_table_reader(loaded: dict, rejected: list, methods: dict, results: list, known: set) -> list:
    """모델이 읽은 행이 표 오독 점검에 걸린 표에서만, 제안 방법의 행을 코드로 읽어 더합니다(src/tables.py).
    묶음이 데이터셋이면 그 이름을, 방향이면 모델이 그 표에 적은 데이터셋을 씁니다."""
    added, have = [], {(r["paper"], r["dataset_key"], r["direction"], r.get("R@1"), r.get("R@5")) for r in results}
    targets = {}
    for r in rejected:
        number = re.search(r"([\dIVX]+)", r.get("where") or "")
        if number and r["problem"] != "no metric or dataset":
            targets.setdefault((r["paper"], number.group(1)), set()).add(r["dataset"])
    for (arxiv, number), model_datasets in targets.items():
        source = (PARSED / f"{arxiv}.md").read_text(encoding="utf-8")
        method = methods[f"paper:{arxiv}"]
        for row in tables.read(source, number, known):
            if not own_row(row["label"], method) or not row["group"]:
                continue
            if row["group"] in ("text-to-video", "video-to-text"):
                if len(model_datasets) != 1:
                    continue
                dataset, direction = next(iter(model_datasets)), row["group"]
            else:
                dataset, direction = row["group"], "text-to-video"
            k = canonical_dataset(dataset_key(dataset), known | {dataset_key(dataset)})
            values = {m: f"{row[m]:g}" for m in METRICS if row[m] is not None}
            ident = (arxiv, k, direction, values.get("R@1"), values.get("R@5"))
            if not k or ident in have:
                continue
            have.add(ident)
            added.append({"method": f"paper:{arxiv}", "paper": arxiv, "dataset": dataset, "dataset_key": k,
                          "split": "", "setting": ": ".join(x for x in (row["label"], row["setting"]) if x), "direction": direction,
                          **values, "table": f"Table {number} (read by code)"})
    print(f"table reader: added {len(added)} results from {len(targets)} tables")
    return added


def node(mid: str):
    return KBN["m_" + re.sub(r"[^A-Za-z0-9_]", "_", mid)[:120]]


def dataset_node(k: str):
    return KBN["d_" + k.replace("+", "plus")]


def graph(kb: dict) -> Graph:
    g = Graph()
    g.bind("kb", KBN)
    relation = {"builds_on": KBN.buildsOn, "compared_with": KBN.comparedWith}
    for mid, m in kb["methods"].items():
        g.add((node(mid), RDF.type, KBN.Method))
        g.add((node(mid), RDFS.label, Literal(m["label"])))
        for alias in m["aliases"]:
            g.add((node(mid), KBN.alias, Literal(alias)))
        if m["reference"]:
            g.add((node(mid), KBN.reference, Literal(m["reference"])))
    for arxiv, p in kb["papers"].items():
        paper = KBN[f"p_{arxiv.replace('.', '_')}"]
        g.add((paper, RDF.type, KBN.Paper))
        g.add((paper, RDFS.label, Literal(p["title"])))
        g.add((paper, KBN.arxiv, Literal(arxiv)))
        g.add((paper, KBN.proposes, node(p["method"])))
    for e in kb["edges"]:
        g.add((node(e["from"]), relation[e["relation"]], node(e["to"])))
    for i, r in enumerate(kb["results"]):
        res = KBN[f"r{i}"]
        dataset = dataset_node(r["dataset_key"])
        g.add((dataset, RDF.type, KBN.Dataset))
        g.add((dataset, RDFS.label, Literal(r["dataset"])))
        g.add((res, RDF.type, KBN.Result))
        g.add((res, KBN.ofMethod, node(r["method"])))
        g.add((res, KBN.onDataset, dataset))
        g.add((res, KBN["split"], Literal(r["split"])))  # KBN.split은 문자열 메서드라 이렇게 씁니다
        g.add((res, KBN.datasetName, Literal(r["dataset"])))  # 논문에 적힌 이름(MSR-VTT full split처럼 분할이 든 경우)
        g.add((res, KBN["direction"], Literal(r["direction"])))
        g.add((res, KBN.setting, Literal(r["setting"])))
        g.add((res, KBN.evidence, Literal(f'{r["paper"]} {r["table"]}')))
        if r.get("warning"):
            g.add((res, KBN.warning, Literal(r["warning"])))
        for m in METRICS:
            if m in r:
                g.add((res, KBN[m.replace("@", "at")], Literal(r[m], datatype=XSD.decimal)))
    return g


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--papers", choices=["dev", "all"], default="all")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--build-only", action="store_true", help="모델 없이 저장된 추출 결과로 그래프만 다시 만듦")
    parser.add_argument("--fill-empty", action="store_true",
                        help="저장된 추출 중 결과가 빈 논문만 결과를 다시 뽑아 채우고(다른 논문은 그대로) 그래프를 다시 만듦")
    args = parser.parse_args()
    papers = [p for p in read_papers() if args.papers == "all" or p["split"] == "dev"]
    (KB / "extracted").mkdir(parents=True, exist_ok=True)
    if args.fill_empty:
        print("filled:", fill_empty(papers))
    elif not args.build_only:
        RUNS.mkdir(parents=True, exist_ok=True)
        log = RUNS / f"kb_build_{args.papers}.jsonl"
        with log.open("a" if args.resume else "w", encoding="utf-8", newline="\n") as f:
            for number, paper in enumerate(papers, start=1):
                path = KB / "extracted" / f'{paper["arxiv_id"]}.json'
                if args.resume and path.exists():
                    continue
                began, row = time.time(), {"id": paper["arxiv_id"], "total": len(papers)}
                try:
                    found = extract(paper)
                    save(path, json.dumps(found, ensure_ascii=False, indent=1))
                    d = found["data"]
                    row["answer"] = {s: len(d[s]) for s in ("builds_on", "compared_with", "components", "results")}
                    row.update(blanked=len(found["blanked"]), bib_entries=found["bib_entries"],
                               linked=sum(bool(r.get("title")) for s in ("builds_on", "compared_with") for r in d[s]),
                               output_tokens=found["output_tokens"])
                except llm.CONNECTION_ERRORS:
                    raise
                except (RuntimeError, ValueError) as error:
                    row.update(answer=None, error=str(error)[:300])
                row["seconds"] = round(time.time() - began, 1)
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
                f.flush()
                print(f"{number}/{len(papers)} " + json.dumps(row, ensure_ascii=False), flush=True)
    build(papers)


if __name__ == "__main__":
    main()
