"""Papers with Code 아카이브에서 Video Retrieval 논문 목록을 뽑아 eval/papers.csv를 만듭니다.

사용: python src/select_papers.py

선정 규칙
1. PWC task가 Video Retrieval이고 핵심 데이터셋 5개의 값이 4개 이상인 2021~2025년 arXiv 논문
2. 제목에 retrieval 계열 단어가 있거나, 초록에 retrieval과 CLIP이 함께 나오는 논문
3. arXiv 최초 공개일 순으로 세운 뒤, 1/12/23번째는 개발용(dev),
   남은 논문의 앞 20편은 구축(build), 다음 10편은 증분(incremental)
"""
import collections
import csv
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
PWC_DIR = ROOT / "raw" / "pwc"
OUT = ROOT / "eval" / "papers.csv"

# 데이터 버전 고정 (pwc-archive/evaluation-tables, cc-by-sa-4.0)
REVISION = "7dd607a42427a2c27fcedc689a7415df58788c50"
BASE_URL = f"https://huggingface.co/datasets/pwc-archive/evaluation-tables/resolve/{REVISION}/data"
FILES = [f"train-{i:05d}-of-00004.parquet" for i in range(4)]
USER_AGENT = "paper-list-script"

TASK = "Video Retrieval"
CORE_DATASETS = {"MSR-VTT-1kA", "DiDeMo", "MSR-VTT", "LSMDC", "ActivityNet"}
MIN_VALUES = 4
DEV_POSITIONS = {1, 12, 23}
N_BUILD, N_INCREMENTAL = 20, 10
# 최신 버전에서 PWC 값의 절반 넘게 찾지 못하고, 이전 버전에는 있는 경우에만 고정합니다.
VERSION_OVERRIDES = {"2111.05610": 1}


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=300) as response:
        return response.read()


def download_pwc() -> None:
    PWC_DIR.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        path = PWC_DIR / name
        if not path.exists():
            path.write_bytes(fetch(f"{BASE_URL}/{name}"))


def walk(node, task, dataset, out, datasets):
    """task > subtasks > datasets > subdatasets > sota.rows 중첩 구조를 훑습니다."""
    if isinstance(node, list):
        for child in node:
            walk(child, task, dataset, out, datasets)
        return
    if not isinstance(node, dict):
        return
    task = node.get("task") or task
    dataset = node.get("dataset") or dataset
    for row in (node.get("sota") or {}).get("rows") or []:
        if task != TASK or dataset not in datasets:
            continue
        match = re.search(r"arxiv\.org/(?:abs|pdf)/(\d{4}\.\d{4,5})", row.get("paper_url") or "")
        if not match or not "2021" <= str(row.get("paper_date"))[:4] <= "2025":
            continue
        for metric, value in (row.get("metrics") or {}).items():
            if value not in (None, ""):
                out[match.group(1)].add((dataset, row.get("model_name"), metric, str(value)))
    for key, child in node.items():
        if key != "sota" and isinstance(child, (list, dict)):
            walk(child, task, dataset, out, datasets)


def load_values(datasets=CORE_DATASETS) -> dict:
    """arXiv ID별 (데이터셋, 모델, 지표, 값) 집합을 돌려줍니다."""
    values = collections.defaultdict(set)
    for name in FILES:
        for batch in pq.ParquetFile(PWC_DIR / name).iter_batches(batch_size=4):
            for row in batch.to_pylist():
                walk(row, None, None, values, datasets)
    return values


def arxiv_metadata(ids: list) -> dict:
    url = "https://export.arxiv.org/api/query?max_results=200&id_list=" + ",".join(ids)
    ns = {"a": "http://www.w3.org/2005/Atom"}
    meta = {}
    for entry in ET.fromstring(fetch(url)).findall("a:entry", ns):
        arxiv_id, version = entry.find("a:id", ns).text.split("/abs/")[-1].rsplit("v", 1)
        meta[arxiv_id] = {
            "title": " ".join(entry.find("a:title", ns).text.split()),
            "summary": " ".join(entry.find("a:summary", ns).text.split()),
            "published": entry.find("a:published", ns).text[:10],
            "version": int(version),
        }
    missing = sorted(set(ids) - set(meta))
    if missing:
        raise SystemExit(f"arXiv 정보를 받지 못했습니다: {missing}")
    return meta


def main() -> None:
    download_pwc()
    values = {k: v for k, v in load_values().items() if len(v) >= MIN_VALUES}
    meta = arxiv_metadata(sorted(values))

    selected = []
    for arxiv_id in values:
        m = meta[arxiv_id]
        in_title = "retriev" in m["title"].lower()
        in_abstract = "retriev" in m["summary"].lower()
        # 대문자만 인정합니다. video clip 같은 일반 단어를 제외하기 위해서입니다.
        clip = bool(re.search(r"CLIP|Contrastive Language", m["title"] + " " + m["summary"]))
        if in_title or (in_abstract and clip):
            selected.append((m["published"], arxiv_id, clip))
    selected.sort()

    rows, rest = [], 0
    for position, (published, arxiv_id, clip) in enumerate(selected, start=1):
        if position in DEV_POSITIONS:
            split = "dev"
        else:
            rest += 1
            if rest <= N_BUILD:
                split = "build"
            elif rest <= N_BUILD + N_INCREMENTAL:
                split = "incremental"
            else:
                split = "reserve"
        rows.append({
            "no": position,
            "arxiv_id": arxiv_id,
            "version": VERSION_OVERRIDES.get(arxiv_id, meta[arxiv_id]["version"]),
            "published": published,
            "title": meta[arxiv_id]["title"],
            "split": split,
            "pwc_values": len(values[arxiv_id]),
            "mentions_clip": "Y" if clip else "N",
        })

    with OUT.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    summary = collections.Counter(r["split"] for r in rows)
    print(f"PWC candidates: {len(values)}, selected: {len(rows)}")
    for split in ("dev", "build", "incremental", "reserve"):
        part = [r for r in rows if r["split"] == split]
        if part:
            print(json.dumps({
                "split": split,
                "papers": summary[split],
                "values": sum(r["pwc_values"] for r in part),
                "clip": sum(r["mentions_clip"] == "Y" for r in part),
                "from": part[0]["published"],
                "to": part[-1]["published"],
            }))


if __name__ == "__main__":
    main()
