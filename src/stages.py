"""실험 단계. 세 조건이 같은 정의를 씁니다.

dev     개발 3편 (조건 설계와 튜닝)
all     33편 색인, 개발 질문 (개발 점검)
build   구축 20편, 구축 질문
after   구축 20편에 증분 10편을 이어 넣음, 구축+증분 질문
smoke_* 본 측정 코드를 짧게 점검 (개발 논문, 질문 8개)
"""
from pathlib import Path
import shutil

from download_papers import read_papers

STAGES = {
    "dev": ({"dev"}, {"dev"}),
    "all": ({"dev", "build", "incremental"}, {"dev"}),
    "build": ({"build"}, {"build"}),
    "after": ({"build", "incremental"}, {"build", "incremental"}),
    "smoke_build": ({"dev"}, {"dev"}),
    "smoke_after": ({"dev"}, {"dev"}),
}
BASE = {"after": "build", "smoke_after": "smoke_build"}  # 이어서 만드는 단계
SMOKE_PAPERS = 2
SMOKE_QUESTIONS = 8


def papers_for(stage: str) -> list:
    papers = [p for p in read_papers() if p["split"] in STAGES[stage][0]]
    return papers[:SMOKE_PAPERS] if stage == "smoke_build" else papers


def copy_base(source: Path, target: Path) -> None:
    """앞 단계의 결과를 복사해 이어서 만듭니다. 폴더는 지우지 않습니다(OneDrive 잠금)."""
    if not source.exists():
        raise SystemExit(f"앞 단계 결과가 없습니다: {source}")
    for old in target.rglob("*"):
        if old.is_file():
            old.unlink()
    shutil.copytree(source, target, dirs_exist_ok=True)
