"""방법 이름을 인용 번호 -> 참고문헌 제목으로 묶어 봅니다. 모델 호출은 없습니다.

사용: names_probe.py <프로젝트 폴더> <관계 추출 결과 폴더>
"""
import csv
import html
import json
import re
import sys
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path

project, extracted = Path(sys.argv[1]), Path(sys.argv[2])
PAPERS = ["2102.12443", "2203.07086", "2212.00986"]


def key(text: str) -> str:
    """VSE와 VSE++처럼 +로만 갈리는 이름이 있어 +는 남깁니다."""
    return re.sub(r"[^a-z0-9+]", "", text.lower())


class Bib(HTMLParser):
    """ltx_bibitem마다 (번호, 칸 목록)."""

    def __init__(self):
        super().__init__()
        self.items, self.depth, self.cur, self.block, self.tag = [], 0, None, None, False

    def handle_starttag(self, tag, attrs):
        cls = (dict(attrs).get("class") or "").split()
        if self.cur is not None:
            self.depth += 1
            if "ltx_bibblock" in cls:
                self.block = []
                self.block_depth = self.depth
            if "ltx_tag_bibitem" in cls:
                self.tag, self.tag_depth, self.tag_text = True, self.depth, ""
        elif tag == "li" and "ltx_bibitem" in cls:
            self.cur, self.depth = {"num": None, "blocks": []}, 0

    def handle_endtag(self, tag):
        if self.cur is None:
            return
        if self.tag and self.depth == self.tag_depth:
            self.tag = False
            m = re.search(r"\d+", self.tag_text)
            self.cur["num"] = m.group() if m else self.tag_text.strip()
        if self.block is not None and self.depth == self.block_depth:
            self.cur["blocks"].append(" ".join("".join(self.block).split()))
            self.block = None
        if self.depth == 0:
            self.items.append(self.cur)
            self.cur = None
        else:
            self.depth -= 1

    def handle_data(self, data):
        if self.tag:
            self.tag_text += data
        if self.block is not None:
            self.block.append(data)


def clean(title: str) -> str:
    """따옴표와 끝의 연도를 떼어 냅니다. “Title”, 2020 -> Title"""
    title = re.sub(r"[“”\"']", "", title).strip()
    return re.sub(r"[,.]?\s*\(?(19|20)\d{2}\)?\.?$", "", title).strip(" .,")


def title_of(blocks: list) -> str:
    return clean(raw_title(blocks))


def raw_title(blocks: list) -> str:
    if len(blocks) >= 2:
        return blocks[1].rstrip(". ")
    text = blocks[0] if blocks else ""
    # 한 칸 형식 'Authors: Title. In: ...' 또는 'Authors. Title. Venue'
    if ": " in text:
        return re.split(r"\.\s", text.split(": ", 1)[1], 1)[0]
    parts = re.split(r"\.\s", text)
    return parts[1] if len(parts) > 1 else text


def bibliography(paper: str) -> dict:
    folder = next((project / "raw").glob(f"{paper}v*"))
    parser = Bib()
    parser.feed((folder / f"{folder.name}.html").read_text(encoding="utf-8"))
    return {i["num"]: title_of(i["blocks"]) for i in parser.items if i["num"]}


def corpus_titles() -> dict:
    titles = {}
    for name in ("papers.csv", "papers_dev2.csv"):
        path = project / "eval" / name
        if path.exists():
            for row in csv.DictReader(path.open(encoding="utf-8")):
                titles[key(row["title"])] = row["arxiv_id"]
    return titles


def citations(name: str, source: str) -> list:
    """이름 바로 뒤의 [n] 또는 [n, m]. 표의 첫 칸을 먼저 봅니다."""
    # 이름 뒤에는 BERT-wwm처럼 붙은 꼬리만 허용하고, 띄어쓰기 하나 뒤에 번호가 와야 합니다.
    pattern = r"(?<![A-Za-z0-9])" + re.escape(name) + r"[\w\-+./]{0,12}\s?\[([\d,\s]+)\]"
    for line in source.split("\n"):
        if line.startswith("|"):
            first = line.strip("|").split("|")[0]
            m = re.match(r"\s*" + pattern, first, re.I)
            if m:
                return [n.strip() for n in m.group(1).split(",") if n.strip()]
    m = re.search(pattern, source, re.I)
    return [n.strip() for n in m.group(1).split(",") if n.strip()] if m else []


corpus = corpus_titles()
corpus_heads = {}
for name in ("papers.csv", "papers_dev2.csv"):
    path = project / "eval" / name
    if path.exists():
        for row in csv.DictReader(path.open(encoding="utf-8")):
            if ":" in row["title"]:
                corpus_heads[key(row["title"].split(":")[0])] = row["arxiv_id"]
groups, rows = defaultdict(list), []
for paper in PAPERS:
    source = (project / "raw" / "parsed" / f"{paper}.md").read_text(encoding="utf-8")
    bib = bibliography(paper)
    data = json.loads((extracted / f"{paper}.json").read_text(encoding="utf-8"))["data"]
    names = list(dict.fromkeys(r["name"] for s in ("builds_on", "compared_with") for r in data[s]))
    for name in names:
        nums = citations(name, source)
        titles = [bib[n] for n in nums if n in bib]
        # 번호가 여럿이면 이름이 제목에 낱말로 들어 있는 것만 고릅니다(ViT가 ViViT에 걸리지 않게).
        word = re.compile(r"(?<![a-z0-9])" + re.escape(name.lower()) + r"(?![a-z0-9])")
        picked = titles if len(titles) == 1 else [t for t in titles if word.search(t.lower())]
        title = picked[0] if len(picked) == 1 else None
        row = {"paper": paper, "name": name, "cites": nums, "title": title,
               "status": "linked" if title else ("ambiguous" if titles else ("no_bib_entry" if nums else "no_cite"))}
        if title:
            k = key(title)
            # 우리 코퍼스의 논문: 제목이 같거나, 판이 바뀌어 제목이 달라졌어도 콜론 앞 이름이 같으면
            row["corpus"] = corpus.get(k) or corpus_heads.get(key(name))
            groups[k].append(row)
        rows.append(row)
    print(f"{paper}: bib entries {len(bib)}, names {len(names)}")

print("\nstatus:", {s: sum(r["status"] == s for r in rows) for s in ("linked", "ambiguous", "no_bib_entry", "no_cite")},
      "of", len(rows))
# 대상 묶기: 같은 참고문헌 안에서 (가) 이름 키가 같거나 (나) 둘 다 자기 논문에서 그 번호를 혼자 쓰는 이름이면 같은 대상.
# 한 논문에서 여러 이름이 같은 번호를 쓰면 그 문헌에서 수치를 가져온 서로 다른 방법으로 봅니다.
parent = {}


def find(x):
    while parent.setdefault(x, x) != x:
        x = parent[x]
    return x


entities = []
for k, g in groups.items():
    per_paper = defaultdict(list)
    for r in g:
        per_paper[r["paper"]].append(r)
    ids = [(r["paper"], r["name"]) for r in g]
    for a in g:
        for b in g:
            if a is b or a["paper"] == b["paper"] and key(a["name"]) != key(b["name"]):
                continue
            sole = len(per_paper[a["paper"]]) == 1 and len(per_paper[b["paper"]]) == 1
            if key(a["name"]) == key(b["name"]) or sole:
                parent[find((a["paper"], a["name"]))] = find((b["paper"], b["name"]))
    clusters = defaultdict(list)
    for r, i in zip(g, ids):
        clusters[find(i)].append(r)
    entities += [(g[0]["title"], c) for c in clusters.values()]

print("\nentities:", len(entities), "from", sum(len(c) for _, c in entities), "linked names")
print("\n== merged: different spelling or several papers ==")
for title, c in entities:
    if len({key(r["name"]) for r in c}) > 1 or len({r["paper"] for r in c}) > 1:
        print(f'- {title[:60]} | corpus={c[0].get("corpus")} | '
              + "; ".join(f'{r["name"]} ({r["paper"]})' for r in c))
print("\n== same reference, kept apart ==")
for k, g in groups.items():
    parts = [c for t, c in entities if key(t) == k]
    if len(parts) > 1:
        print(f'- {g[0]["title"][:60]} | ' + " / ".join(", ".join(f'{r["name"]} ({r["paper"]})' for r in c)
                                                   for c in parts))
print("\n== in our corpus ==")
for k, g in groups.items():
    if g[0].get("corpus"):
        print(f'- {g[0]["corpus"]} <- ' + "; ".join(f'{r["name"]} ({r["paper"]})' for r in g))
print("\n== not linked ==")
for r in rows:
    if r["status"] != "linked":
        print(f'- {r["paper"]} {r["name"]}: {r["status"]} {r["cites"]}')
print("\n== titles for a sanity check (first 12) ==")
for r in [r for r in rows if r["title"]][:12]:
    print(f'- {r["name"]} [{",".join(r["cites"])}] -> {r["title"][:90]}')
