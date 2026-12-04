"""논문 단위 재현율 민감도 분석 (LLM 판정, 합친 19문제, 2026-12-04, 결과를 본 뒤에 더한 분석).

항목 합치기의 키는 논문 id와 값(예: 2301.00184|52.0)이라, 값 없이 논문만 적은 항목(2301.00184|)은 같은 논문을
값과 함께 적은 항목과 합쳐지지 않습니다. 합쳐지지 않은 중복은 재현율의 분모(맞는 항목의 합집합)를 부풀립니다.
여기서는 같은 질문에서 같은 논문을 가리키는 맞는 항목을 하나로 세어 재현율이 얼마나 달라지는지만 봅니다.
정밀도는 원래 항목 단위 그대로이고, 판정은 새로 하지 않습니다.

실행: python src/paper_level.py   (결과는 eval/llm_judge/report_by_paper.json)
"""
import json
import re
import sys
from collections import defaultdict

import human_eval as h
import llm_judge as lj

CONDITIONS = ("kb", "rag", "wiki")
PAPER = re.compile(r"^(\d{4}\.\d{4,5})\|")
DIGITS = 4  # 이미 3자리로 줄인 값을 문서에서 다시 반올림하는 일을 피하려고 넉넉히 둡니다


def paper_units(items: list, verdict: dict) -> tuple:
    """(질문, 논문) 단위로 합칩니다. 논문 id가 없는 항목은 그대로 한 단위입니다.
    그 단위에서 맞는 항목이 하나라도 있으면 맞는 단위이고, 그 항목을 낸 조건들이 그 단위를 찾은 것으로 셉니다."""
    groups = defaultdict(list)
    for item in items:
        found = PAPER.match(item["key"])
        groups[(item["question_id"], found.group(1) if found else item["id"])].append(item)
    units, judged = [], {}
    for (question, paper), group in groups.items():
        right = [i for i in group if verdict[i["id"]] == "correct"]
        if right:
            unit = {"id": f"{question}:{paper}", "question_id": question,
                    "conditions": sorted({c for i in right for c in i["conditions"]})}
            units.append(unit)
            judged[unit["id"]] = "correct"
    return units, judged


def summary(items: list, verdict: dict) -> dict:
    units, judged = paper_units(items, verdict)
    pool_items = sum(verdict[i["id"]] == "correct" for i in items)
    out = {"pool_items": pool_items, "pool_papers": len(units), "conditions": {}, "intervals": {}}
    for c in CONDITIONS:
        by_item = sum(verdict[i["id"]] == "correct" and c in i["conditions"] for i in items)
        by_paper = sum(c in u["conditions"] for u in units)
        out["conditions"][c] = {"recall_by_item": round(by_item / pool_items, DIGITS) if pool_items else None,
                                "recall_by_paper": round(by_paper / len(units), DIGITS) if units else None,
                                "found_papers": by_paper}
    for a, b in (("kb", "rag"), ("kb", "wiki"), ("wiki", "rag")):
        out["intervals"][f"{a} - {b}"] = {
            "by_item": h.interval(items, verdict, a, b, digits=DIGITS)["recall"],
            "by_paper": h.interval(units, judged, a, b, digits=DIGITS)["recall"]}
    return out


def main() -> None:
    rows = json.loads((lj.OUT / "verdicts.json").read_text(encoding="utf-8"))
    accepted = {u: r for u, r in rows.items() if r.get("verdict")}
    items, verdict, types = lj.pooled_items(accepted, CONDITIONS)
    result = {"questions": len({i["question_id"] for i in items}), "overall": summary(items, verdict), "by_type": {}}
    for kind in sorted(set(types.values())):
        subset = [i for i in items if types[i["question_id"]] == kind]
        result["by_type"][kind] = summary(subset, verdict)
    (lj.OUT / "report_by_paper.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    sys.exit(main())
