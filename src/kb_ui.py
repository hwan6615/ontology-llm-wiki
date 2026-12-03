"""검색 시스템(얇은 버전)에 질문하고 근거를 확인하는 간단한 화면. 표준 라이브러리만 씁니다.

사용: python src/kb_ui.py [--port 8765]   그 뒤 브라우저에서 http://127.0.0.1:8765

- 답의 [3], [W1]을 누르면 그 근거가 보입니다. 표 근거는 원문(파싱 결과)의 그 표를 그대로 보여 줍니다.
- 답 아래에 질의 결과를 그래프로 그립니다(kb_graph.py). 선이나 노드를 눌러도 같은 근거가 보입니다.
- 이 컴퓨터에서만 열리도록 127.0.0.1에만 엽니다. 질문과 답은 eval/runs/kb_ui.jsonl에 한 줄씩 남깁니다.
"""
import argparse
import json
import re
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import kb_ask
import kb_graph
import tables
from wiki import PARSED, RUNS, page_body

ARXIV = re.compile(r"\d{4}\.\d{4,5}")
TABLE_REF = re.compile(r"(\d{4}\.\d{4,5}) Table\s*\.?\s*([\dIVX]+)")
KB = None  # 처음 질문할 때 읽습니다


def refs_of(source: str) -> list:
    """근거 한 줄에서 (논문, 표 번호) 목록. 같은 표는 한 번만."""
    return [{"paper": p, "table": n} for p, n in dict.fromkeys(TABLE_REF.findall(source))]


def answer(question: str) -> dict:
    global KB
    if KB is None:
        KB = kb_ask.KnowledgeBase()
    began = time.time()
    out = kb_ask.ask(KB, question)
    body = out["answer"].split("\n\nSources\n")[0]
    sources = out["citations"].pop("sources", {})
    given = out["rows"][:kb_ask.MAX_ROWS]
    # 그래프에는 답이 인용하지 않은 행도 나오므로, 모든 행의 근거를 함께 보냅니다(인용한 것은 답의 근거 그대로)
    every = {str(n): kb_ask.source_of(r) for n, r in enumerate(given, 1)}
    every.update(sources)
    # 원문 표에서 칠할 행을 찾을 단서: 결과 행은 수치, 관계 행은 논문에 쓰인 이름
    hints = {}
    for i in every:
        if i.isdigit() and int(i) <= len(out["rows"]):
            row = out["rows"][int(i) - 1]
            evidence = row.get("evidence")
            evidence = " ".join(evidence) if isinstance(evidence, list) else str(evidence or "")
            hints[i] = {"values": [f"{row[m]:g}" for m in kb_ask.METRICS if row.get(m) is not None],
                        "written": re.findall(r"written as ([^)]+)\)", evidence), "setting": row.get("setting", "")}
    result = {"question": question, "answer": body, "sources": sources, "every": every, "hints": hints,
              "refs": {i: refs_of(s) for i, s in every.items()},
              "graph": kb_graph.svg(kb_graph.answer_graph(KB, out["plan"], given, sources)),
              "wiki": {i: s.rsplit(" ", 1)[-1] for i, s in sources.items() if i.startswith("W")},
              "citations": out["citations"], "plan": out["plan"], "notes": out["notes"],
              "seconds": round(time.time() - began, 1)}
    with (RUNS / "kb_ui.jsonl").open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({"id": f"ui{int(began)}", "question": question, "answer": out["answer"],
                            "citations": out["citations"], "seconds": result["seconds"], "total": None},
                           ensure_ascii=False) + "\n")
        f.flush()
    return result


def table_of(paper: str, number: str) -> dict:
    """원문 파싱 결과에서 표 하나. 없으면 빈 행."""
    source = (PARSED / f"{paper}.md").read_text(encoding="utf-8")
    found = next((t for t in tables.tables(source) if t["number"] == number), None)
    return {"caption": found["caption"], "rows": found["rows"]} if found else {"caption": "", "rows": []}


def wiki_of(paper: str) -> str:
    path = kb_ask.WIKI / "papers" / f"{paper}.md"
    return page_body(path.read_text(encoding="utf-8")) if path.exists() else ""


class Handler(BaseHTTPRequestHandler):
    def send(self, status: int, body: str, kind: str = "application/json") -> None:
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlparse(self.path)
        query = {k: v[0] for k, v in parse_qs(url.query).items()}
        paper = query.get("paper", "")
        if url.path == "/":
            return self.send(200, PAGE, "text/html")
        # 파일 경로에 들어가는 값은 형식을 확인합니다.
        if url.path == "/table" and ARXIV.fullmatch(paper) and re.fullmatch(r"[\dIVX]+", query.get("number", "")):
            return self.send(200, json.dumps(table_of(paper, query["number"]), ensure_ascii=False))
        if url.path == "/wiki" and ARXIV.fullmatch(paper):
            return self.send(200, json.dumps({"text": wiki_of(paper)}, ensure_ascii=False))
        self.send(404, json.dumps({"error": "not found"}))

    def do_POST(self):
        if urlparse(self.path).path != "/ask":
            return self.send(404, json.dumps({"error": "not found"}))
        length = int(self.headers.get("Content-Length", 0))
        question = json.loads(self.rfile.read(length) or b"{}").get("question", "").strip()
        if not question:
            return self.send(400, json.dumps({"error": "empty question"}))
        try:
            self.send(200, json.dumps(answer(question), ensure_ascii=False))
        except (RuntimeError, ValueError, KeyError) as error:
            self.send(500, json.dumps({"error": str(error)[:300]}, ensure_ascii=False))

    def log_message(self, *args):  # 요청마다 찍히는 줄은 생략
        pass


PAGE = r"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><title>Video retrieval KB</title>
<style>
 body { font-family: "Segoe UI", "Malgun Gothic", sans-serif; margin: 0; color: #222; background: #fafafa; }
 header { padding: 14px 24px; background: #fff; border-bottom: 1px solid #ddd; }
 main { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; padding: 16px 24px; }
 form { display: flex; gap: 8px; margin-top: 8px; }
 input { flex: 1; padding: 8px 10px; font-size: 15px; border: 1px solid #bbb; border-radius: 6px; }
 button { padding: 8px 16px; font-size: 15px; border-radius: 6px; border: 1px solid #888; background: #fff; cursor: pointer; }
 section { background: #fff; border: 1px solid #ddd; border-radius: 8px; padding: 14px 16px; overflow: auto; max-height: calc(100vh - 150px); }
 h2 { font-size: 14px; color: #666; margin: 0 0 8px; font-weight: 600; }
 #answer { white-space: pre-wrap; line-height: 1.55; }
 .cite { color: #0b57d0; cursor: pointer; font-weight: 600; }
 .cite.on { background: #fde68a; }
 .src { padding: 6px 8px; margin: 4px 0; border-radius: 6px; cursor: pointer; font-size: 13px; }
 .src.on { background: #fef3c7; }
 .warn { color: #b45309; }
 table { border-collapse: collapse; font-size: 12px; margin-top: 6px; }
 td { border: 1px solid #ddd; padding: 2px 6px; white-space: nowrap; }
 tr.hit td { background: #fde68a; }
 .meta { font-size: 12px; color: #777; margin-top: 10px; white-space: pre-wrap; }
 #wiki { white-space: pre-wrap; font-size: 12px; }
 .kbgraph { width: 100%; height: auto; font-size: 12px; }
 .kbgraph .cap { fill: #666; font-weight: 600; }
 .kbgraph text { fill: #222; }
 .kbgraph .pid { fill: #888; font-size: 10px; }
 .kbgraph .elabel { fill: #555; font-size: 10px; paint-order: stroke; stroke: #fff; stroke-width: 3px; }
 .kbgraph .line { fill: none; stroke: #c9cdd3; stroke-width: 1; }
 .kbgraph .cited .line { stroke: #0b57d0; stroke-width: 2; }
 .kbgraph .cited .elabel { fill: #0b57d0; font-weight: 600; }
 .kbgraph .hit { fill: none; stroke: transparent; stroke-width: 10; }
 .kbgraph .edge, .kbgraph .node[data-id] { cursor: pointer; }
 .kbgraph .edge.on .line { stroke: #d97706; stroke-width: 3; }
 .kbgraph circle { fill: #fff; stroke: #555; stroke-width: 1.5; }
 .kbgraph .asked circle { fill: #d97706; stroke: #92400e; }
 .kbgraph .group circle { fill: #e5e7eb; }
 .kbgraph .node.on text { font-weight: 700; }
 .legend { font-size: 12px; color: #777; margin: 2px 0 6px; }
</style></head><body>
<header><b>Video retrieval 지식 베이스</b>
 <form id="f"><input id="q" placeholder="예: Which papers compare against Frozen in Time?" autofocus>
 <button>질문</button></form></header>
<main>
 <section><h2>답</h2><div id="answer">질문을 입력하세요. 답에 1~2개의 모델 호출이 들어 10~40초 걸립니다.</div>
  <h2 style="margin-top:14px">근거 그래프</h2>
  <div class="legend">파란 선: 답이 인용한 행, 회색 선: 질의에서 나왔지만 답에 쓰지 않은 행, 주황 노드: 질문의 방법. 선이나 노드를 누르면 원문이 보입니다.</div>
  <div id="graph"></div>
  <h2 style="margin-top:14px">근거</h2><div id="sources"></div><div class="meta" id="meta"></div></section>
 <section><h2>원문 확인</h2><div id="detail">답의 [번호]나 근거를 누르면 원문의 표나 위키 페이지가 여기에 보입니다.</div></section>
</main>
<script>
const esc = s => String(s).replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
let data = null;
document.getElementById("f").onsubmit = async e => {
  e.preventDefault();
  const q = document.getElementById("q").value.trim();
  if (!q) return;
  document.getElementById("answer").textContent = "찾는 중...";
  document.getElementById("sources").innerHTML = "";
  document.getElementById("graph").innerHTML = "";
  document.getElementById("meta").textContent = "";
  const r = await fetch("/ask", {method: "POST", body: JSON.stringify({question: q})});
  data = await r.json();
  if (data.error) { document.getElementById("answer").textContent = "오류: " + data.error; return; }
  // [3], [3, 5], [W1]을 누를 수 있게 바꿉니다
  document.getElementById("answer").innerHTML = esc(data.answer).replace(/\[((?:W?\d+\s*,\s*)*W?\d+)\]/g,
    (m, g) => "[" + g.split(",").map(x => x.trim()).map(x => `<span class="cite" data-id="${x}">${x}</span>`).join(", ") + "]");
  document.getElementById("sources").innerHTML = Object.entries(data.sources).map(([i, s]) =>
    `<div class="src" data-id="${i}"><b>[${i}]</b> ${esc(s).replace(/\(warning: (.*)\)$/, '<span class="warn">(경고: $1)</span>')}</div>`).join("")
    || "(근거 없음)";
  // 그래프는 서버가 escape해서 만든 SVG입니다
  document.getElementById("graph").innerHTML = data.graph || "(이 질의에는 그릴 행이 없습니다)";
  const c = data.citations;
  document.getElementById("meta").textContent =
    `${data.seconds}초 | 질의: ${data.plan.tool} ${data.plan.method || ""} ${data.plan.dataset || ""} | ` +
    `행 ${c.rows_given}개, 위키 ${c.pages_given}개 | 인용 ${c.cited}개, 없는 id ${c.unknown_ids.length}개, ` +
    `id 없는 목록 항목 ${c.uncited_items}개` + (c.retried ? " | 다시 쓰기 1회" : "") +
    (data.notes.length ? "\n메모: " + data.notes.join("; ") : "");
  const firstId = Object.keys(data.sources)[0];
  if (params.get("show") && firstId) await show(firstId);
};
// 주소에 ?q=질문이 있으면 바로 묻습니다(&show=1이면 첫 근거도 엽니다)
const params = new URLSearchParams(location.search);
if (params.get("q")) {
  document.getElementById("q").value = params.get("q");
  document.getElementById("f").requestSubmit();
}
document.addEventListener("click", e => {
  const el = e.target.closest("[data-id]");
  if (el && data) show(el.dataset.id);
});
async function show(id) {
  document.querySelectorAll(".on").forEach(x => x.classList.remove("on"));
  document.querySelectorAll(`[data-id="${id}"]`).forEach(x => x.classList.add("on"));
  const box = document.getElementById("detail");
  const source = data.sources[id] || (data.every[id] ? data.every[id] + " (답이 인용하지 않은 행)" : "(답에 없는 id)");
  let html = `<div><b>[${esc(id)}]</b> ${esc(source)}</div>`;
  if (data.wiki[id]) {
    const w = await (await fetch(`/wiki?paper=${data.wiki[id]}`)).json();
    box.innerHTML = html + `<div id="wiki">${esc(w.text)}</div>`;
    return;
  }
  const refs = data.refs[id] || [];
  if (!refs.length) html += `<p>표 근거가 아닙니다. 위의 인용 문장이 근거입니다.</p>`;
  for (const ref of refs) {
    const t = await (await fetch(`/table?paper=${ref.paper}&number=${ref.table}`)).json();
    html += `<h2 style="margin-top:12px">${esc(ref.paper)} Table ${esc(ref.table)}</h2><div>${esc(t.caption)}</div>`;
    if (!t.rows.length) { html += "<p>원문에서 이 표를 찾지 못했습니다.</p>"; continue; }
    const tidy = c => c.replace(/\\uparrow/g, "↑").replace(/\\downarrow/g, "↓");
    html += "<table>" + t.rows.map(r => `<tr>${r.map(c => `<td>${esc(tidy(c))}</td>`).join("")}</tr>`).join("") + "</table>";
  }
  box.innerHTML = html;
  highlight(id);
}
function highlight(id) {
  // 결과 행은 R@1/5/10 값이 모두 든 표 행을, 관계 행은 논문에 쓰인 이름으로 시작하는 표 행을 칠합니다
  const hint = data.hints[id] || {values: [], written: [], setting: ""};
  const written = hint.written.map(w => w.toLowerCase());
  const key = s => s.toLowerCase().replace(/[^a-z0-9]/g, "");
  const setting = key(hint.setting || "");
  const hits = [];
  document.querySelectorAll("#detail tr").forEach(tr => {
    const cells = [...tr.cells].map(c => c.textContent.replace(/_?\{?\\pm.*|±.*/, "").trim());
    const numbers = cells.map(c => { const m = c.match(/(?<![\w.])\d+(?:\.\d+)?/); return m ? parseFloat(m[0]) : null; });
    const first = (cells[0] || "").toLowerCase();
    const byValues = hint.values.length >= 2 && hint.values.every(v => numbers.includes(parseFloat(v)));
    const byName = written.some(w => first.startsWith(w));
    if (byValues || byName) hits.push([tr, key(cells[0] || "")]);
  });
  // 수치가 같은 행이 여럿이면(R@10이 비어 두 값만 맞는 경우) 행 이름이 설정과 같은 것만 남깁니다
  const named = hits.filter(([, name]) => name && setting && (setting.includes(name) || name.includes(setting)));
  (hits.length > 1 && named.length ? named : hits).forEach(([tr]) => tr.classList.add("hit"));
}
</script></body></html>"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"http://127.0.0.1:{args.port}  (Ctrl+C로 끝냅니다)", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
