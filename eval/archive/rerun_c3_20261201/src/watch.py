"""긴 위키 생성 실행의 이상 신호를 감시합니다. 읽기만 하며 실행에는 손대지 않습니다.

사용
  python src/watch.py --stage all          이상 신호, 10편 단위 중간 지점, 정지, 완료 중 하나에서 끝납니다
  python src/watch.py --stage all --once   지금 상태를 한 번 출력합니다
"""
import argparse
import collections
import json
import time

from download_papers import ROOT
from wiki import is_generic, key_of, wiki_dir

MILESTONE = 10
STALL_MINUTES = 12
MAX_ALIASES = 5


def row_alerts(row: dict) -> list:
    """논문 한 편의 처리 기록에서 확인이 필요한 것."""
    where = row.get("id")
    if not row.get("ok"):
        return [f"{where}: 격리 ({row.get('error', '')[:120]})"]
    alerts = []
    if row.get("blanked", 0):
        alerts.append(f"{where}: 수치 {row['blanked']}개를 비움 (원문에 없는 값인지 오판인지 확인)")
    if row.get("page_retries", 0) >= 2:
        alerts.append(f"{where}: 페이지를 {row['page_retries']}번 다시 씀")
    lost = row.get("quarantined_records", 0)
    if lost and lost > 0.2 * (row.get("records", 0) + lost):  # 조건 3
        alerts.append(f"{where}: 기록 {lost}개 격리 (남은 {row.get('records')}개)")
    if row.get("records", 10) < 5:
        alerts.append(f"{where}: 기록이 {row.get('records')}개뿐")
    if row.get("unparsed_fields", 0):  # 조건 3
        alerts.append(f"{where}: 파서가 필드 {row['unparsed_fields']}개를 남기지 못함")
    for field in ("review_error", "rule_error", "mapping_error"):
        if row.get(field):
            alerts.append(f"{where}: {field} {row[field][:120]}")
    if row.get("page_tokens", 10**6) < 300:
        alerts.append(f"{where}: 페이지가 너무 짧음 ({row['page_tokens']} 토큰)")
    if row.get("rules_accepted"):
        alerts.append(f"{where}: 새 규칙 {row['rules_accepted']}개 반영 (내용 확인)")
    return alerts


def entity_alerts(entities: dict) -> list:
    """엔티티가 섞였을 때 나타나는 모양."""
    owners = collections.defaultdict(set)
    alerts = []
    for e in entities.values():
        for name in [e["name"]] + e["aliases"]:
            owners[key_of(name)].add(e["name"])
        if len(e["aliases"]) > MAX_ALIASES:
            alerts.append(f"{e['name']}: 별칭 {len(e['aliases'])}개 {e['aliases'][:8]}")
        if any(is_generic(a) for a in e["aliases"]):
            alerts.append(f"{e['name']}: 일반 표현 별칭 {e['aliases']}")
    alerts += [f"같은 이름이 두 페이지에: {sorted(v)}" for v in owners.values() if len(v) > 1]
    return sorted(set(alerts))


def read_state(stage: str, kind: str = "text") -> tuple:
    log = ROOT / "eval" / "runs" / f"ingest_{kind}_{stage}.jsonl"
    rows = []
    for line in (log.read_text(encoding="utf-8").splitlines() if log.exists() else []):
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            pass  # 쓰는 중인 줄
    index = wiki_dir(stage) / "index.json"
    try:
        # 엔티티 점검은 조건 2(text)에만 있습니다.
        entities = json.loads(index.read_text(encoding="utf-8"))["entities"] \
            if kind == "text" and index.exists() else {}
    except (json.JSONDecodeError, OSError):
        entities = None  # 쓰는 중
    return rows, entities, log.stat().st_mtime if log.exists() else time.time()


def summary(rows: list, entities: dict) -> str:
    total = rows[-1]["total"] if rows else "?"
    seconds = [r["seconds"] for r in rows]
    average = sum(seconds) / len(seconds) if seconds else 0
    return (f"{len(rows)}/{total}편, 격리 {sum(not r.get('ok') for r in rows)}, 편당 {average:.0f}초, "
            f"엔티티 {len(entities or {})}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", default="all")
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--kind", choices=["text", "onto"], default="text", help="조건 2는 text, 조건 3은 onto")
    parser.add_argument("--known-record-loss", action="store_true",
                        help="조건 3의 기록 격리를 이미 확인했을 때 그 알림을 끕니다")
    args = parser.parse_args()

    def kept(alert: str) -> bool:
        return not (args.known_record_loss and ("격리 (남은" in alert or "기록이 " in alert))

    rows, entities, _ = read_state(args.stage, args.kind)
    if args.once:
        print(summary(rows, entities))
        for alert in [a for r in rows for a in row_alerts(r)] + entity_alerts(entities or {}):
            print(" -", alert)
        return

    seen_rows, known = len(rows), set(entity_alerts(entities or {}))
    next_milestone = (seen_rows // MILESTONE + 1) * MILESTONE
    while True:
        time.sleep(60)
        rows, entities, changed = read_state(args.stage, args.kind)
        alerts = [a for r in rows[seen_rows:] for a in row_alerts(r) if kept(a)]
        seen_rows = len(rows)
        if entities is not None:
            alerts += [a for a in entity_alerts(entities) if a not in known]
        if rows and len(rows) >= rows[-1]["total"]:
            reason = "완료"
        elif alerts:
            reason = "이상 신호"
        elif time.time() - changed > STALL_MINUTES * 60:
            reason = f"{STALL_MINUTES}분 넘게 진행 없음 (멈췄거나 끝남)"
        elif len(rows) >= next_milestone:
            reason = "중간 지점"
        else:
            continue
        print(f"[{reason}] {summary(rows, entities)}")
        for alert in alerts:
            print(" -", alert)
        return


if __name__ == "__main__":
    main()
