"""eval/papers.csv의 논문 PDF를 고정된 버전으로 raw/에 받습니다.

사용: python src/download_papers.py
"""
import csv
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
USER_AGENT = "paper-fetch-script"


def read_papers() -> list:
    with (ROOT / "eval" / "papers.csv").open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def pdf_path(paper: dict) -> Path:
    name = f'{paper["arxiv_id"]}v{paper["version"]}'
    return ROOT / "raw" / name / f"{name}.pdf"


def main(papers: list = None) -> None:
    failed = []
    for paper in read_papers() if papers is None else papers:
        path = pdf_path(paper)
        if path.exists():
            continue
        url = f"https://arxiv.org/pdf/{path.stem}"
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(request, timeout=300) as response:
                data = response.read()
            if not data.startswith(b"%PDF-"):
                raise ValueError("PDF가 아닙니다")
        except Exception as error:  # 한 편이 실패해도 나머지는 받습니다.
            failed.append((path.stem, str(error)))
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            print("saved", path.stem, len(data))
        time.sleep(3)  # arXiv 요청 간격
    print("failed:", failed)


if __name__ == "__main__":
    main()
