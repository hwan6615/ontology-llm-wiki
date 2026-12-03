"""질문별 근거 그래프. 답에 쓰인 질의 결과(행)를 노드와 선으로 그립니다. 표준 라이브러리만 씁니다.

- 관계 질문: 질문의 방법과 관계로 이어진 방법들. 선 하나가 행 하나이고, 논문에 다른 이름으로 쓰였으면
  그 이름을 선에 적습니다(SSB로 쓰인 것을 Support-set Bottleneck에 이은 경우).
- 결과 질문: 결과 행과 그 행의 시험 분할. 같은 분할끼리만 비교한다는 것이 그림으로 보입니다.
- 선과 노드에 행 번호(data-id)를 달아, 화면에서 누르면 그 행의 원문 표를 보여 줍니다.
- 답이 인용한 행은 진하게, 인용하지 않은 행은 흐리게 그립니다.
"""
import re
from html import escape

import names
from kb_ask import METRICS, RELATIONS

WRITTEN = re.compile(r"written as ([^)]+)\)")
PAPER = re.compile(r"\((\d{4}\.\d{4,5})\)$")
REFERENCE = "the asked method (reference)"


def short(label: str) -> tuple:
    """'X-Pool (2203.15086)' -> ('X-Pool', '2203.15086')."""
    m = PAPER.search(label)
    return (label[:m.start()].strip(), m.group(1)) if m else (label, "")


def relation_graph(kb, plan: dict, rows: list, cited: set):
    mid = kb.method(plan.get("method"))
    if not mid:
        return None
    relation, incoming = RELATIONS[plan["tool"]]
    name, paper = short(kb.label(mid))
    center = {"id": "c", "label": name, "paper": paper, "role": "asked",
              "title": "aliases: " + ", ".join(kb.kb["methods"][mid]["aliases"] or [name])}
    others, edges = [], []
    for n, row in enumerate(rows, 1):
        label, pid = short(row["method"])
        evidence = row.get("evidence") or []
        written = list(dict.fromkeys(w.strip() for e in evidence for w in WRITTEN.findall(e)))
        # 'written as'는 관계의 받는 쪽이 논문에 쓰인 이름입니다: 들어오는 관계면 질문의 방법, 나가는 관계면 행의 방법
        named = name if incoming else label
        other_names = [w for w in written if names.key(w) != names.key(named)]
        node = {"id": f"n{n}", "label": label, "paper": row.get("paper") or pid, "row": str(n),
                "title": "\n".join(evidence)}
        others.append(node)
        edges.append({"from": node["id"] if incoming else "c", "to": "c" if incoming else node["id"],
                      "row": str(n), "cited": str(n) in cited,
                      "label": f"[{n}]" + (f" as {', '.join(other_names)}" if other_names else "")})
    # 논문 번호(arXiv id) 순으로 놓으면 위에서 아래로 시간 순이 됩니다
    others.sort(key=lambda x: x["paper"] or "9999")
    verb = relation.replace("_", " ")
    left, right = (others, [center]) if incoming else ([center], others)
    return {"left": left, "right": right, "edges": edges,
            "caption": f"{'others' if incoming else name} {verb} {name if incoming else 'others'}"}


def result_graph(plan: dict, rows: list, cited: set):
    metric = plan.get("metric") or "R@1"
    left, groups, edges = [], {}, []
    for n, row in enumerate(rows, 1):
        label, pid = short(row["method"])
        value = row.get(metric)
        shown = metric if value is not None else next((m for m in METRICS if row.get(m) is not None), metric)
        value = row.get(shown)
        group = f'{row.get("dataset", "")}: {row.get("split_group") or "split as reported"}'
        groups.setdefault(group, {"id": f"g{len(groups) + 1}", "label": group, "paper": "", "role": "group",
                                  "title": "test split group"})
        left.append({"id": f"n{n}", "label": label, "paper": row.get("paper") or pid, "row": str(n),
                     "role": "asked" if row.get("role") == REFERENCE else "",
                     "title": " | ".join(str(row[k]) for k in ("split", "setting", "evidence") if row.get(k))})
        edges.append({"from": f"n{n}", "to": groups[group]["id"], "row": str(n), "cited": str(n) in cited,
                      "label": f"[{n}] {shown} {value:g}" if value is not None else f"[{n}]"})
    if not left:
        return None
    # 분할 묶음 순으로 모으면(묶음 안에서는 질의 순서 그대로) 선이 엇갈리지 않습니다
    order = {g["id"]: i for i, g in enumerate(groups.values())}
    to = {e["from"]: e["to"] for e in edges}
    left.sort(key=lambda node: order[to[node["id"]]])
    return {"left": left, "right": list(groups.values()), "edges": edges,
            "caption": f"{metric} results by test split"}


def answer_graph(kb, plan: dict, rows: list, cited) -> dict:
    """답의 질의 결과로 그래프를 만듭니다. 그릴 것이 없으면 None."""
    cited = set(cited)
    if not rows:
        return None
    if plan.get("tool") in RELATIONS:
        return relation_graph(kb, plan, rows, cited)
    return result_graph(plan, rows, cited)


STEP, TOP, LX, RX, WIDTH, MAX_LABEL = 24, 30, 300, 580, 900, 38


def svg(graph) -> str:
    """두 열 그래프. 많은 쪽 열은 한 줄에 하나, 적은 쪽 열은 가운데로 모읍니다."""
    if not graph:
        return ""
    left, right = graph["left"], graph["right"]
    n = max(len(left), len(right))
    height = TOP + n * STEP + 10

    def place(nodes, x):
        span = n * STEP
        return {node["id"]: (x, TOP + span * (i + 0.5) / len(nodes)) for i, node in enumerate(nodes)}
    at = {**place(left, LX), **place(right, RX)}
    many_left = len(left) >= len(right)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" class="kbgraph" '
           f'role="img" aria-label="{escape(graph["caption"])}">',
           f'<text x="10" y="16" class="cap">{escape(graph["caption"])}</text>']
    # 선, 선의 글자, 노드 순으로 그려 글자가 다른 선에 가리지 않게 합니다. 인용한 선은 흐린 선 위에 그립니다.
    labels = []
    for e in sorted(graph["edges"], key=lambda e: e["cited"]):
        (x1, y1), (x2, y2) = at[e["from"]], at[e["to"]]
        if x1 > x2:  # 오른쪽에서 왼쪽으로 가는 선도 왼쪽 끝에서 시작해 그립니다
            (x1, y1), (x2, y2) = (x2, y2), (x1, y1)
        mid = (x1 + x2) / 2
        path = f"M{x1:.0f} {y1:.1f} C{mid:.0f} {y1:.1f} {mid:.0f} {y2:.1f} {x2:.0f} {y2:.1f}"
        lx, ly, anchor = (x1 + 10, y1 - 4, "start") if many_left else (x2 - 10, y2 - 4, "end")
        head = (f'<g class="edge{" cited" if e["cited"] else ""}" data-id="{escape(e["row"])}">'
                f'<title>row [{escape(e["row"])}]{"" if e["cited"] else " (not cited in the answer)"}</title>')
        out.append(f'{head}<path class="hit" d="{path}"/><path class="line" d="{path}"/></g>')
        labels.append(f'{head}<text x="{lx:.0f}" y="{ly:.1f}" text-anchor="{anchor}" class="elabel">'
                      f'{escape(e["label"])}</text></g>')
    out += labels
    for nodes, side in ((left, "left"), (right, "right")):
        for node in nodes:
            x, y = at[node["id"]]
            label = node["label"] if len(node["label"]) <= MAX_LABEL else node["label"][:MAX_LABEL - 1] + "…"
            tx, anchor = (x - 10, "end") if side == "left" else (x + 10, "start")
            paper = f' <tspan class="pid">{escape(node["paper"])}</tspan>' if node.get("paper") else ""
            if side == "left":  # 왼쪽 열은 오른쪽 끝을 맞추므로 논문 번호를 앞에 둡니다
                text = (f'<tspan class="pid">{escape(node["paper"])}</tspan> ' if node.get("paper") else "") + escape(label)
            else:
                text = escape(label) + paper
            row = f' data-id="{escape(node["row"])}"' if node.get("row") else ""
            out.append(f'<g class="node {escape(node.get("role", ""))}"{row}><title>{escape(node.get("title", ""))}</title>'
                       f'<circle cx="{x}" cy="{y:.1f}" r="5"/>'
                       f'<text x="{tx}" y="{y + 4:.1f}" text-anchor="{anchor}">{text}</text></g>')
    out.append("</svg>")
    return "\n".join(out)


# ---------- README용 개요 그림: 코퍼스 논문 사이의 비교 관계 ----------
O_STEP, O_TOP, O_X, O_LABEL = 22, 56, 330, 40


def overview_edges(kb: dict) -> list:
    """코퍼스 논문의 방법끼리 이어진 비교 관계 (비교한 논문, 비교 대상 논문). 같은 쌍은 한 번만.
    인용 없는 행(경고)은 논문 자신의 변형일 수 있어 뺍니다. 답에서 빼는 것과 같은 규칙입니다."""
    papers = set(kb["papers"])
    pairs = []
    for e in kb["edges"]:
        a, b = e["from"].removeprefix("paper:"), e["to"].removeprefix("paper:")
        if (e["relation"] == "compared_with" and not e.get("warning") and a != b
                and e["from"].startswith("paper:") and e["to"].startswith("paper:") and a in papers and b in papers):
            pairs.append((a, b))
    return sorted(dict.fromkeys(pairs))


def overview_svg(kb: dict) -> str:
    """세로 호 그림. 논문을 위에서 아래로 arXiv 번호(시간) 순으로 놓고, 비교 관계를 오른쪽 호로 잇습니다.
    노드 크기는 다른 코퍼스 논문이 비교 대상으로 삼은 수입니다. README에서 <img>로 보이도록 글꼴과 색을 SVG 안에 둡니다."""
    order = sorted(kb["papers"])
    y = {p: O_TOP + i * O_STEP for i, p in enumerate(order)}
    pairs = overview_edges(kb)
    used = {}
    for _, b in pairs:
        used[b] = used.get(b, 0) + 1
    reach = max((abs(y[a] - y[b]) / 2 for a, b in pairs), default=0)
    width, height = int(O_X + reach + 30), O_TOP + len(order) * O_STEP + 10
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
           f'font-family="Segoe UI, Helvetica, Arial, sans-serif" font-size="12">',
           "<style>.pid{fill:#888;font-size:10px}.arc{fill:none;stroke:#0b57d0;stroke-opacity:.35;stroke-width:1.2}"
           ".n{fill:#0b57d0;stroke:#fff;stroke-width:1}.yr{fill:#999;font-size:11px;font-weight:600}</style>",
           f'<rect width="{width}" height="{height}" fill="#fff"/>',
           f'<text x="10" y="20" font-weight="600" fill="#222">Comparisons between the {len(order)} papers '
           f'({len(pairs)} pairs, extracted by the pipeline)</text>',
           '<text x="10" y="38" fill="#666" font-size="11">Each arc: one paper reports the other as a baseline '
           '(papers in arXiv order). Node size: how many papers compare against it.</text>']
    for a, b in pairs:  # 아래(나중 논문)에서 위(먼저 논문)로, 오른쪽으로 부푼 반원
        top, bottom = sorted((y[a], y[b]))
        r = (bottom - top) / 2
        out.append(f'<path class="arc" d="M{O_X} {bottom} A{r:.0f} {r:.0f} 0 0 0 {O_X} {top}">'
                   f'<title>{escape(a)} compared with {escape(b)}</title></path>')
    year = None
    for p in order:
        if p[:2] != year:  # arXiv 번호 앞 두 자리가 연도입니다
            year = p[:2]
            out.append(f'<text x="10" y="{y[p] + 4}" class="yr">20{escape(year)}</text>')
        m = kb["methods"].get(kb["papers"][p].get("method", ""), {})
        label = m.get("label") or kb["papers"][p].get("title", p)
        label = label if len(label) <= O_LABEL else label[:O_LABEL - 1] + "…"
        count = used.get(p, 0)
        r = 3 + 1.6 * count ** 0.5
        out.append(f'<text x="{O_X - 12 - r:.0f}" y="{y[p] + 4}" text-anchor="end" fill="#222">{escape(label)} '
                   f'<tspan class="pid">{escape(p)}{f" ({count})" if count else ""}</tspan></text>'
                   f'<circle class="n" cx="{O_X}" cy="{y[p]}" r="{r:.1f}"><title>{escape(p)}: compared against by '
                   f'{count} papers</title></circle>')
    out.append("</svg>")
    return "\n".join(out)


def main() -> None:
    import json
    from kb_ask import KB
    target = KB.parent / "docs" / "kb_overview.svg"
    kb = json.loads((KB / "kb.json").read_text(encoding="utf-8"))
    target.write_text(overview_svg(kb) + "\n", encoding="utf-8", newline="\n")
    print(f"{target}  ({len(overview_edges(kb))} pairs)")


if __name__ == "__main__":
    main()
