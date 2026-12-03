"""개발 3편에서 방법 사이의 관계가 뽑히는지 점검합니다. 모델이 쓴 원본과 검증 결과의 개수를 함께 냅니다.

사용: relations_probe.py <프로젝트 폴더> <결과 폴더>
"""
import json
import re
import sys
from pathlib import Path

project, out = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(project / "src"))
import llm  # noqa: E402

PAPERS = ["2102.12443", "2203.07086", "2212.00986"]
TEXT = {"type": "string"}


def items(*props):
    return {"type": "array", "maxItems": 30, "items": {
        "type": "object", "properties": {p: TEXT for p in props}, "required": list(props)}}


SCHEMA = {"type": "object", "properties": {
    "proposed_method": {"type": "object", "properties": {"name": TEXT}, "required": ["name"]},
    "builds_on": items("name", "evidence"),
    "compared_with": items("name", "table"),
    "components": items("name", "evidence"),
    "datasets": items("name", "evidence")},
    "required": ["proposed_method", "builds_on", "compared_with", "components", "datasets"]}

SYSTEM = "You extract structured facts from a research paper. Write only what the paper says."
TASK = """Give:
1. proposed_method: the name of the method this paper proposes.
2. builds_on: methods, models or frameworks that the paper says its method is based on, extends or adapts. name, and evidence = one sentence copied exactly from the paper.
3. compared_with: other methods that appear as rows in the paper's results tables, for comparison with the proposed method. name, and the table number.
4. components: pretrained models or backbones that the proposed method uses. name, and evidence = one sentence copied exactly from the paper.
5. datasets: datasets the paper evaluates on. name, and evidence = one sentence copied exactly from the paper.
If the paper does not state something, leave the list empty. Never guess."""


def key(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


for paper in PAPERS:
    source = (project / "raw" / "parsed" / f"{paper}.md").read_text(encoding="utf-8")
    result = llm.chat(SYSTEM, f"# Paper\n\n{source}\n\n# Task\n\n{TASK}", schema=SCHEMA, num_predict=4096)
    data = json.loads(result["text"])
    flat, flat_source = source, key(source)
    report = {"paper": paper, "output_tokens": result["output_tokens"]}
    for section in ("builds_on", "compared_with", "components", "datasets"):
        rows = data[section]
        found = [r for r in rows if key(r["name"]) and key(r["name"]) in flat_source]
        proof = [r for r in rows if "evidence" in r and len(key(r["evidence"])) >= 20
                 and key(r["evidence"]) in flat_source]
        report[section] = {"raw": len(rows), "name_in_source": len(found),
                           "evidence_copied": len(proof) if rows and "evidence" in rows[0] else None}
    (out / f"{paper}.json").write_text(json.dumps({"report": report, "data": data}, ensure_ascii=False, indent=1),
                                       encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False), flush=True)
    print("  proposes:", data["proposed_method"]["name"])
    for section in ("builds_on", "compared_with", "components", "datasets"):
        print(f"  {section}:", "; ".join(r["name"] for r in data[section]) or "(none)")
