import csv, re, sys
from pathlib import Path
project = Path(sys.argv[1])
rows = []
for name in ("papers.csv", "papers_dev2.csv"):
    path = project / "eval" / name
    if path.exists():
        rows += [(r["arxiv_id"], name) for r in csv.DictReader(path.open(encoding="utf-8"))]
stats = {"numeric": 0, "author_year_or_none": 0, "no_html": 0}
low = []
for arxiv, src in rows:
    folders = list((project / "raw").glob(f"{arxiv}v*"))
    htmls = [f / f"{f.name}.html" for f in folders if (f / f"{f.name}.html").exists()]
    md = project / "raw" / "parsed" / f"{arxiv}.md"
    if not htmls or not md.exists():
        stats["no_html"] += 1
        low.append((arxiv, "no html"))
        continue
    bib = htmls[-1].read_text(encoding="utf-8").count('class="ltx_bibitem"')
    text = md.read_text(encoding="utf-8")
    firsts = [l.strip("|").split("|")[0] for l in text.split("\n") if l.startswith("|")]
    cited = sum(bool(re.search(r"\[\d+(?:,\s*\d+)*\]", c)) for c in firsts)
    authyear = sum(bool(re.search(r"et al\.|\(\d{4}\)|\d{4}[a-z]?\)", c)) for c in firsts)
    kind = "numeric" if cited >= 5 and bib else "author_year_or_none"
    stats[kind] += 1
    if kind != "numeric":
        low.append((arxiv, f"bib {bib}, numeric-cited rows {cited}, author-year rows {authyear}"))
print(len(rows), "papers:", stats)
for a, why in low:
    print("-", a, why)
