"""처음 선정에서 제외한 후보 논문을 새 개발용 묶음(dev2)으로 받아 변환하고, 정답 수를 셉니다. 모델은 쓰지 않습니다.

사용: python src/dev2_papers.py   (src/select_papers.py를 먼저 실행해 raw/pwc가 있어야 합니다)

여러 논문을 가로지르는 질문을 개발하기 위한 묶음입니다. eval/papers.csv와 eval/questions.jsonl은 바꾸지 않습니다.
처음 만든 eval/papers_dev2.csv가 있으면 그 목록과 버전을 그대로 씁니다.
"""
import collections
import csv

import download_papers
import parse_papers
from build_questions import DATASETS, MIN_GAP, locate, normalize, pdf_numbers
from download_papers import ROOT, pdf_path, read_papers
from select_papers import MIN_VALUES, arxiv_metadata, load_values

OUT = ROOT / "eval" / "papers_dev2.csv"
MIN_CANDIDATES = 8  # 후보가 많은 질문의 최소 후보 수


def read_dev2() -> list:
    with OUT.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def select() -> list:
    """선정 규칙 1(PWC 값 4개 이상)은 통과했지만 규칙 2(retrieval 제목/초록)에서 제외한 논문."""
    if OUT.exists():
        return read_dev2()
    values = {k: v for k, v in load_values().items() if len(v) >= MIN_VALUES}
    used = {p["arxiv_id"] for p in read_papers()}
    rest = sorted(set(values) - used)
    meta = arxiv_metadata(rest)
    rows = [{"no": number, "arxiv_id": i, "version": meta[i]["version"], "published": meta[i]["published"],
             "title": meta[i]["title"], "split": "dev2", "pwc_values": len(values[i])}
            for number, i in enumerate(sorted(rest, key=lambda i: (meta[i]["published"], i)), start=1)]
    with OUT.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return rows


def wide_keys(gold: dict) -> list:
    """(데이터셋, 방향, 지표, 후보 수) 가운데 후보가 MIN_CANDIDATES편 이상이고 1, 2위 차이가 MIN_GAP 이상인 것."""
    found = collections.defaultdict(list)
    for values in gold.values():
        for key, item in values.items():
            if key[2] in ("R@1", "R@5", "R@10"):
                found[key].append(item["value"])
    result = []
    for key, values in sorted(found.items()):
        top = sorted(values, reverse=True)
        if len(top) >= MIN_CANDIDATES and top[0] - top[1] >= MIN_GAP:
            result.append((*key, len(top)))
    return result


def main() -> None:
    papers = select()
    print(f"dev2 papers: {len(papers)}")
    download_papers.main(papers)
    have = [p for p in papers if pdf_path(p).exists()]
    parse_papers.main(have)

    raw = load_values(set(DATASETS))
    gold = {p["arxiv_id"]: locate(normalize(raw[p["arxiv_id"]]), pdf_numbers(pdf_path(p))) for p in have}
    print(f"\n{'arxiv_id':12}{'keys':>6}{'gold':>6}{'chars':>8}  title")
    for p in have:
        i = p["arxiv_id"]
        chars = len((parse_papers.OUT / f"{i}.md").read_text(encoding="utf-8"))
        keys = {(d, n) for d, _m, n, _v in raw[i]}
        print(f"{i:12}{len(keys):6d}{len(gold[i]):6d}{chars:8d}  {p['title'][:70]}")

    print(f"\npapers downloaded {len(have)}, with gold {sum(bool(v) for v in gold.values())}, "
          f"gold values {sum(map(len, gold.values()))}")
    print("text-to-video R@1 gold by dataset:",
          {d: sum((d, "text-to-video", "R@1") in v for v in gold.values()) for d in DATASETS})
    keys = wide_keys(gold)
    print(f"keys with >= {MIN_CANDIDATES} candidates and gap >= {MIN_GAP}: {len(keys)}")
    for key in keys:
        print("  ", key)


if __name__ == "__main__":
    main()
