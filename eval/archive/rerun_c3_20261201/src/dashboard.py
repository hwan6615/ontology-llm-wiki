"""실행 현황 대시보드: 모델 상태, GPU, Ollama 요청, 문제별 정답 여부를 한 화면에 보여 줍니다.

사용: python src/dashboard.py  (브라우저가 열립니다. 종료는 Ctrl+C)

eval/runs/*.jsonl의 각 줄({"id", "answer", 선택: "seconds", "total"})을 읽어 채점합니다.
표준 라이브러리만 쓰며 127.0.0.1에서만 접속할 수 있습니다. 읽기만 하고 아무것도 바꾸지 않습니다.
"""
import argparse
import json
import os
import re
import subprocess
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from download_papers import ROOT
from score import QUESTIONS, is_correct, read_jsonl

RUNS = ROOT / "eval" / "runs"
SERVER_LOG = Path(os.environ.get("LOCALAPPDATA", "")) / "Ollama" / "server.log"
OLLAMA_PS = "http://127.0.0.1:11434/api/ps"
REQUEST_LINE = re.compile(
    r"\[GIN\] (\S+) - (\S+) \|\s*(\d{3}) \|\s*(\S+) \|.*?\"(/api/(?:chat|generate|embed))\"")


def model_state() -> dict:
    try:
        with urllib.request.urlopen(OLLAMA_PS, timeout=2) as response:
            models = json.load(response).get("models", [])
    except OSError:
        return {"server": False, "models": []}
    return {"server": True, "models": [{
        "name": m["name"],
        "gpu_percent": round(100 * m.get("size_vram", 0) / m["size"]) if m.get("size") else 0,
        "context": m.get("context_length"),
    } for m in models]}


def gpu_state() -> dict:
    fields = "utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw"
    try:
        out = subprocess.run(
            ["nvidia-smi", f"--query-gpu={fields}", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=5, check=True).stdout
        use, used, total, temp, power = (x.strip() for x in out.splitlines()[0].split(","))
        return {"use": float(use), "used": float(used), "total": float(total),
                "temp": float(temp), "power": power}
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        return {}


def recent_requests(limit: int = 8) -> list:
    """서버 로그 끝부분에서 모델 요청만 최신순으로 뽑습니다."""
    try:
        with SERVER_LOG.open("rb") as f:
            f.seek(0, os.SEEK_END)
            f.seek(max(0, f.tell() - 400_000))
            text = f.read().decode("utf-8", errors="replace")
    except OSError:
        return []
    found = REQUEST_LINE.findall(text)[-limit:]
    return [{"time": t, "status": int(s), "duration": d.replace("µ", "u"), "path": p}
            for _date, t, s, d, p in reversed(found)]


def run_state(name: str) -> dict:
    files = sorted(RUNS.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not files:
        return {"names": [], "rows": []}
    names = [p.name for p in files]
    path = files[names.index(name)] if name in names else files[0]
    questions = {q["id"]: q for q in read_jsonl(QUESTIONS)}
    rows, total = [], None
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue  # 쓰는 중인 줄
        if item.get("ingest"):  # 위키를 만드는 실행: 문제 대신 논문별 진행
            total = item.get("total", total)
            note = f'엔티티 새 {item.get("entities_new")}개, 누적 {item.get("entities_total")}개' \
                if item.get("ok") else item.get("error", "")
            if "renamed" in item:
                note += f', 병합 {item["renamed"]}, 다시 쓰기 {item.get("page_retries", 0)}'
            if item.get("rules_accepted") is not None:
                note += f', 새 규칙 {item["rules_accepted"]}'
            if "records" in item:  # 조건 3
                note = (f'기록 {item["records"]}, 클래스 {item.get("kinds")}, 속성 {item.get("fields")}, '
                        f'오류 {item.get("violations")}, 경고 {item.get("flagged", 0)}, '
                        f'격리 기록 {item.get("quarantined_records")}')
            rows.append({"id": item["id"], "type": "ingest", "paper": item.get("proposes", ""),
                         "asked": note, "gold": "",
                         "answer": item.get("page_tokens", item.get("output_tokens_extract", "")),
                         "seconds": item.get("seconds"), "correct": bool(item.get("ok")),
                         "label": "완료" if item.get("ok") else "격리"})
            continue
        q = questions.get(item.get("id"))
        if not q:
            continue
        total = item.get("total", total)
        asked = q["question"].split(", what ", 1)[-1].split(" is reported", 1)[0] \
            if q["type"] == "lookup" else q["question"].split("?", 1)[0]
        rows.append({
            "id": q["id"], "type": ("name-" if q.get("reference") == "name" else "") + q["type"],
            "paper": ", ".join(q["papers"]), "asked": asked,
            "gold": q["answer"], "answer": item.get("answer"), "seconds": item.get("seconds"),
            "correct": is_correct(q, item.get("answer")),
        })
    return {"names": names, "name": path.name, "total": total or len(rows), "rows": rows}


PAGE = """<!doctype html>
<html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>실행 현황</title>
<style>
:root { color-scheme: light dark; --plane:#f9f9f9; --surface:#fff; --ink:#191919; --ink2:#666;
  --line:#e7e7e7; --accent:#257de0; --track:#cce3fd; --good:#0aac23; --bad:#dc3c3d; }
@media (prefers-color-scheme: dark) { :root { --plane:#0b0b0b; --surface:#191919; --ink:#efefef;
  --ink2:#9c9c9c; --line:#303030; --accent:#338ced; --track:#0e3d7e; } }
body { margin:0; padding:20px; background:var(--plane); color:var(--ink);
  font:14px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif; }
h1 { font-size:20px; margin:0 0 4px; } h2 { font-size:15px; margin:0 0 10px; }
.sub, .label { color:var(--ink2); } .label { font-size:12px; }
.tiles { display:grid; grid-template-columns:repeat(auto-fit, minmax(190px, 1fr)); gap:12px; margin:14px 0; }
.card { background:var(--surface); border:1px solid var(--line); border-radius:8px; padding:14px; }
.value { font-size:24px; font-weight:600; }
.meter { height:8px; border-radius:4px; background:var(--track); margin-top:8px; overflow:hidden; }
.meter i { display:block; height:100%; width:0; background:var(--accent); border-radius:4px; }
section.card { margin-bottom:12px; overflow-x:auto; }
table { border-collapse:collapse; width:100%; font-variant-numeric:tabular-nums; }
th, td { text-align:left; padding:6px 10px 6px 0; border-bottom:1px solid var(--line); white-space:nowrap; }
th { color:var(--ink2); font-weight:500; font-size:12px; }
.mark { font-weight:700; margin-right:4px; } .ok .mark { color:var(--good); } .no .mark { color:var(--bad); }
select { font:inherit; background:var(--surface); color:var(--ink); border:1px solid var(--line);
  border-radius:4px; padding:3px 6px; }
</style></head><body>
<h1>실행 현황</h1>
<div class="sub" id="updated">불러오는 중</div>
<div class="tiles">
  <div class="card"><div class="label">모델</div><div class="value" id="model">-</div><div class="label" id="modelNote"></div></div>
  <div class="card"><div class="label">GPU 사용률</div><div class="value" id="gpuUse">-</div><div class="meter"><i id="gpuUseBar"></i></div></div>
  <div class="card"><div class="label">GPU 메모리</div><div class="value" id="gpuMem">-</div><div class="meter"><i id="gpuMemBar"></i></div></div>
  <div class="card"><div class="label">GPU 온도 / 전력</div><div class="value" id="gpuTemp">-</div><div class="label" id="gpuPower"></div></div>
</div>
<section class="card">
  <h2>문제별 정답 여부</h2>
  <label class="label">실행 파일 <select id="run"></select></label>
  <div class="tiles">
    <div><div class="label">진행</div><div class="value" id="progress">-</div><div class="meter"><i id="progressBar"></i></div></div>
    <div><div class="label" id="correctLabel">정답</div><div class="value" id="correct">-</div></div>
    <div><div class="label" id="accuracyLabel">정확도 (푼 문제 중)</div><div class="value" id="accuracy">-</div></div>
  </div>
  <div class="label" id="tableNote"></div>
  <table><thead><tr><th>판정</th><th>번호</th><th>유형</th><th>논문</th><th>묻는 것</th><th>정답</th><th>모델 답</th><th>시간(초)</th></tr></thead>
  <tbody id="rows"></tbody></table>
</section>
<section class="card">
  <h2>최근 Ollama 요청</h2>
  <table><thead><tr><th>시각</th><th>결과</th><th>걸린 시간</th><th>경로</th></tr></thead><tbody id="requests"></tbody></table>
</section>
<script>
const $ = id => document.getElementById(id);
const text = (id, value) => { $(id).textContent = value; };
const bar = (id, part, whole) => { $(id).style.width = (whole ? Math.min(100, 100 * part / whole) : 0) + "%"; };
let selected = "";  // 빈 값이면 가장 최근 파일
function cell(row, value, title) {
  const td = row.insertCell(); td.textContent = value === null || value === undefined ? "-" : value;
  if (title) td.title = title; return td;
}
function verdict(row, ok, label) {
  const td = row.insertCell(); td.className = ok ? "ok" : "no";
  const mark = document.createElement("span"); mark.className = "mark"; mark.textContent = ok ? "\\u2713" : "\\u2717";
  td.append(mark, label);
}
function render(d) {
  const m = d.model.models[0];
  text("model", !d.model.server ? "서버 꺼짐" : m ? m.name : "대기");
  text("modelNote", !d.model.server ? "Ollama 앱을 실행하세요" : m ? `GPU ${m.gpu_percent}%, 문맥 ${m.context} 토큰` : "요청이 오면 GPU에 올라갑니다");
  const g = d.gpu, has = g.total !== undefined;
  text("gpuUse", has ? g.use + "%" : "-"); bar("gpuUseBar", g.use, 100);
  text("gpuMem", has ? `${(g.used / 1024).toFixed(1)} / ${(g.total / 1024).toFixed(1)} GB` : "-"); bar("gpuMemBar", g.used, g.total);
  text("gpuTemp", has ? g.temp + "\\u00b0C" : "-"); text("gpuPower", has ? g.power + " W" : "");
  const run = d.run, select = $("run");
  const options = ["", ...run.names];
  if (select.dataset.names !== options.join("|")) {
    select.replaceChildren(...options.map(n => new Option(n || "가장 최근", n)));
    select.dataset.names = options.join("|"); select.value = selected;
  }
  const done = run.rows.length, right = run.rows.filter(r => r.correct).length;
  text("progress", !run.name ? "실행 기록 없음" : done ? `${done} / ${run.total}` : "첫 결과 대기"); bar("progressBar", done, run.total);
  const building = run.rows.some(r => r.type === "ingest");
  text("correctLabel", building ? "완료한 논문" : "정답");
  text("accuracyLabel", building ? "성공 비율" : "정확도 (푼 문제 중)");
  text("tableNote", building ? "위키 생성 실행: 논문 칸은 제안 방법 이름, 묻는 것 칸은 엔티티 수, 모델 답 칸은 페이지 토큰 수입니다." : "");
  text("correct", right); text("accuracy", done ? (100 * right / done).toFixed(1) + "%" : "-");
  $("rows").replaceChildren();
  for (const r of [...run.rows].reverse()) {
    const row = $("rows").insertRow();
    verdict(row, r.correct, r.label || (r.correct ? "정답" : "오답"));
    cell(row, r.id); cell(row, r.type); cell(row, r.paper);
    cell(row, String(r.asked).slice(0, 80), r.asked);
    cell(row, String(r.gold).slice(0, 40), String(r.gold));
    cell(row, r.answer === null ? "null" : String(r.answer).slice(0, 40), String(r.answer));
    cell(row, r.seconds);
  }
  $("requests").replaceChildren();
  for (const q of d.requests) {
    const row = $("requests").insertRow();
    cell(row, q.time); verdict(row, q.status < 400, String(q.status)); cell(row, q.duration); cell(row, q.path);
  }
}
async function tick() {
  try {
    const response = await fetch("/data?run=" + encodeURIComponent(selected));
    render(await response.json());
    text("updated", "마지막 갱신 " + new Date().toLocaleTimeString() + " (2초마다)");
  } catch (e) {
    text("updated", "대시보드 서버에 연결할 수 없습니다");
  }
}
$("run").addEventListener("change", e => { selected = e.target.value; tick(); });
(async function loop() { await tick(); setTimeout(loop, 2000); })();
</script></body></html>
"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/":
            body, kind = PAGE.encode("utf-8"), "text/html"
        elif url.path == "/data":
            name = parse_qs(url.query).get("run", [""])[0]
            data = {"model": model_state(), "gpu": gpu_state(),
                    "requests": recent_requests(), "run": run_state(name)}
            body, kind = json.dumps(data, ensure_ascii=False).encode("utf-8"), "application/json"
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass  # 2초마다 오는 요청은 터미널에 찍지 않습니다


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-open", action="store_true")
    args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    url = f"http://127.0.0.1:{args.port}/"
    print(f"{url}  (종료: Ctrl+C)")
    if not args.no_open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
