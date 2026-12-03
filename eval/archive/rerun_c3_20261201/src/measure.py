"""본 측정을 처음부터 끝까지 사람 없이 실행합니다.

구축 20편 -> 질문 -> 증분 10편 이어 넣기 -> 질문, 세 조건 순서로 돌립니다.

사용
  python src/measure.py             처음이면 시작, 중단됐으면 이어서
  python src/measure.py --restart   기록을 버리고 처음부터
  python src/measure.py --smoke     개발 논문과 질문 8개로 전체 절차 점검
  python src/measure.py --status    진행 상황
  python src/measure.py --wait      조건 하나가 끝나거나, 실패/정지/완료까지 기다림
  python src/measure.py --condition 3   한 조건만. 기록은 measure_c3*에 따로 남깁니다 (--status, --wait도 같이 씀)

시작할 때 코드, 질문, 원문, 모델의 해시를 기록합니다. 이어서 할 때 달라졌으면 멈춥니다(설정 고정).
한 단계가 실패하면 3번까지 이어서 다시 하고, 그래도 안 되면 그 조건의 남은 단계를 건너뛰고 다음 조건으로 갑니다.
"""
import argparse
import ctypes
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from download_papers import ROOT
from score import QUESTIONS, accuracy, broken, grade, read_jsonl

SRC = ROOT / "src"
RUNS = ROOT / "eval" / "runs"
ATTEMPTS = 3
STALL_MINUTES = 30


def steps(build: str, after: str) -> list:
    """(조건, 이름, 명령, 예측 파일 또는 None)."""
    result = []
    for flag, suffix in (([], ""), (["--no-title-filter"], "_nofilter"), (["--plain-names"], "_plainnames")):
        for stage in (build, after):
            result.append(("1", f"rag_{stage}{suffix}", ["rag.py", "--stage", stage] + flag,
                           f"rag_{stage}{suffix}"))
    for condition, script, name, strict in (("2", "wiki.py", "wiki", False), ("3", "onto.py", "onto", True)):
        for stage in (build, after):
            result.append((condition, f"{name}_ingest_{stage}", [script, "ingest", "--stage", stage], None))
            result.append((condition, f"{name}_{stage}", [script, "query", "--stage", stage], f"{name}_{stage}"))
            if strict:
                result.append((condition, f"{name}_{stage}_strict",
                               [script, "query", "--stage", stage, "--exclude-flagged"], f"{name}_{stage}_strict"))
    return result


def plan_for(smoke: bool, only: str = None) -> list:
    plan = steps("smoke_build", "smoke_after") if smoke else steps("build", "after")
    return [step for step in plan if only is None or step[0] == only]


def paths(smoke: bool, only: str = None) -> dict:
    suffix = ("_smoke" if smoke else "") + (f"_c{only}" if only else "")
    return {k: RUNS / f"measure{suffix}{ext}" for k, ext in
            (("state", "_state.json"), ("log", ".log"), ("report", "_report.txt"), ("pid", ".pid"))}


def config() -> dict:
    """측정에 영향을 주는 것의 해시."""
    def digest(files) -> str:
        h = hashlib.sha256()
        for f in sorted(files):
            h.update(f.name.encode() + f.read_bytes())
        return h.hexdigest()[:16]

    with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=30) as response:
        models = {m["name"]: m["digest"][:12] for m in json.load(response)["models"]}
    code = [f for f in SRC.glob("*.py") if f.name not in ("measure.py", "dashboard.py", "watch.py")]
    return {"code": digest(code), "questions": digest([QUESTIONS]),
            "papers": digest([ROOT / "eval" / "papers.csv"]),
            "parsed": digest((ROOT / "raw" / "parsed").glob("*.md")), "models": models}


def load_state(p: dict) -> dict:
    return json.loads(p["state"].read_text(encoding="utf-8")) if p["state"].exists() else {}


def save_state(p: dict, state: dict) -> None:
    for attempt in range(5):
        try:
            p["state"].write_text(json.dumps(state, indent=1), encoding="utf-8")
            return
        except PermissionError:
            time.sleep(2)


def note(p: dict, message: str) -> None:
    line = f"{time.strftime('%m-%d %H:%M:%S')} {message}"
    print(line, flush=True)
    with p["log"].open("a", encoding="utf-8", newline="\n") as f:
        f.write(line + "\n")


def run(smoke: bool, restart: bool, force: bool, only: str = None) -> None:
    p = paths(smoke, only)
    plan = plan_for(smoke, only)
    RUNS.mkdir(parents=True, exist_ok=True)
    state = {} if restart else load_state(p)
    current = config()
    if not state:
        state = {"config": current, "started": [], "done": [], "failed": [], "skipped": []}
        p["log"].write_text("", encoding="utf-8")
    elif state["config"] != current and not force:
        changed = [k for k in current if current[k] != state["config"].get(k)]
        raise SystemExit(f"설정이 시작할 때와 다릅니다: {changed}. 새로 재려면 --restart, 무시하려면 --force")
    p["pid"].write_text(str(os.getpid()), encoding="ascii")
    if os.name == "nt":  # 실행 중에는 PC가 절전되지 않게 합니다
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)

    state["failed"], state["skipped"] = [], []
    for condition, name, command, _ in plan:
        if name in state["done"]:
            continue
        if any(c == condition and n in state["failed"] for c, n, _, _ in plan):
            state["skipped"].append(name)
            save_state(p, state)
            continue
        for attempt in range(1, ATTEMPTS + 1):
            extra = ["--resume"] if name in state["started"] else []
            if name not in state["started"]:
                state["started"].append(name)
                save_state(p, state)
            note(p, f"start {name} (attempt {attempt})")
            began = time.time()
            with p["log"].open("a", encoding="utf-8") as log:
                code = subprocess.run([sys.executable, "-B", "-u", str(SRC / command[0])] + command[1:] + extra,
                                      cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                                      env={**os.environ, "PYTHONUTF8": "1"}).returncode
            note(p, f"end {name} exit={code} {(time.time() - began) / 60:.1f}min")
            if code == 0:
                state["done"].append(name)
                break
            if attempt == ATTEMPTS:
                state["failed"].append(name)
            else:
                time.sleep(120)
        save_state(p, state)

    report = make_report(plan, state)
    p["report"].write_text(report, encoding="utf-8")
    note(p, f"finished: done {len(state['done'])}/{len(plan)}, failed {state['failed']}, skipped {state['skipped']}")


def make_report(plan: list, state: dict) -> str:
    """끝난 단계의 정확도와, 증분 투입 뒤 깨진 답."""
    questions = read_jsonl(QUESTIONS)
    lines, graded = [], {}
    for _, name, _, output in plan:
        if not output or name not in state["done"]:
            continue
        predictions = read_jsonl(RUNS / f"{output}.jsonl")
        ids = {row["id"] for row in predictions}
        asked = [q for q in questions if q["id"] in ids]
        graded[output] = (asked, grade(asked, predictions))
        errors = sum("error" in row for row in predictions)
        lines.append(f"\n== {output}  (questions {len(asked)}, errors {errors})")
        for key, (right, answered, total) in sorted(accuracy(asked, graded[output][1]).items()):
            lines.append(f"{key[0]:12}{key[1]:16}{total:4d}{right / total:8.3f}  answered {answered / total:.3f}")
    lines.append("\n== broken after incremental (build questions right before, wrong after)")
    for before in sorted(graded):
        after = before.replace("smoke_build", "smoke_after").replace("_build", "_after")
        if "build" in before and after in graded and after != before:
            shared = [q for q in graded[before][0] if q["id"] in graded[after][1]]
            lost, right = broken(shared, graded[before][1], graded[after][1])
            lines.append(f"{before} -> {after}: {len(lost)} / {right}")
    return "\n".join(lines) + "\n"


def alive(pid_file: Path) -> bool:
    if not pid_file.exists():
        return False
    out = subprocess.run(["tasklist", "/FI", f"PID eq {pid_file.read_text().strip()}", "/NH"],
                         capture_output=True, text=True, errors="replace").stdout
    return "python" in out.lower()


def status(smoke: bool, only: str = None) -> str:
    p = paths(smoke, only)
    plan = plan_for(smoke, only)
    state = load_state(p)
    if not state:
        return "시작하지 않았습니다"
    running = [n for n in state["started"] if n not in state["done"] and n not in state["failed"]]
    text = f"done {len(state['done'])}/{len(plan)}, running {running[-1:] }, failed {state['failed']}, " \
           f"process {'alive' if alive(p['pid']) else 'not running'}"
    latest = max(RUNS.glob("*.jsonl"), key=lambda f: f.stat().st_mtime, default=None)
    if latest:
        rows = latest.read_text(encoding="utf-8").splitlines()
        if rows:
            text += f", {latest.name} {len(rows)}/{json.loads(rows[-1]).get('total', '?')}"
    return text


def wait(smoke: bool, only: str = None) -> None:
    p = paths(smoke, only)
    plan = plan_for(smoke, only)

    def finished_conditions(state: dict) -> set:
        return {c for c, _, _, _ in plan
                if all(n in state.get("done", []) for cc, n, _, _ in plan if cc == c)}

    before = finished_conditions(load_state(p))
    failed = set(load_state(p).get("failed", []))
    while True:
        time.sleep(60)
        state = load_state(p)
        newest = max((f.stat().st_mtime for f in RUNS.glob("*")), default=time.time())
        if not alive(p["pid"]):
            reason = "실행이 끝났거나 멈춤"
        elif set(state.get("failed", [])) - failed:
            reason = "실패한 단계 발생"
        elif finished_conditions(state) - before:
            reason = f"조건 {sorted(finished_conditions(state) - before)} 완료"
        elif time.time() - newest > STALL_MINUTES * 60:
            reason = f"{STALL_MINUTES}분 넘게 진행 없음"
        else:
            continue
        print(f"[{reason}] {status(smoke, only)}")
        return


def main() -> None:
    parser = argparse.ArgumentParser()
    for flag in ("--smoke", "--restart", "--force", "--status", "--wait"):
        parser.add_argument(flag, action="store_true")
    parser.add_argument("--condition", choices=["1", "2", "3"])
    args = parser.parse_args()
    if args.status:
        print(status(args.smoke, args.condition))
    elif args.wait:
        wait(args.smoke, args.condition)
    else:
        run(args.smoke, args.restart, args.force, args.condition)


if __name__ == "__main__":
    main()
