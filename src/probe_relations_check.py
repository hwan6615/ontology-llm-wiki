import json, re, sys
from pathlib import Path
project, out = Path(sys.argv[1]), Path(sys.argv[2])
key = lambda t: re.sub(r"[^a-z0-9]", "", t.lower())
for paper in ["2102.12443", "2203.07086", "2212.00986"]:
    src = (project / "raw" / "parsed" / f"{paper}.md").read_text(encoding="utf-8")
    data = json.loads((out / f"{paper}.json").read_text(encoding="utf-8"))["data"]
    rows = [l for l in src.split("\n") if l.startswith("|")]
    first = []
    for l in rows:
        cells = [c.strip() for c in l.strip("|").split("|")]
        if cells and cells[0] and not set(cells[0]) <= set("-: ") and any(re.search(r"\d+\.\d", c) for c in cells[1:]):
            first.append(cells[0])
    labels = {key(x): x for x in first if key(x)}
    got = {key(r["name"]) for r in data["compared_with"]}
    in_table = [r["name"] for r in data["compared_with"] if any(key(r["name"]) in key(c) or key(c) in key(r["name"]) for c in labels)]
    missed = [v for k, v in labels.items() if not any(k in g or g in k for g in got)]
    print(paper, "| table row labels (with numbers):", len(labels), "| extracted compared_with:", len(data["compared_with"]),
          "| of those matching a table row label:", len(in_table))
    print("  not extracted (first 25):", "; ".join(missed[:25]))
    print("  builds_on evidence:")
    for r in data["builds_on"]:
        print("   -", r["name"], "|", r["evidence"][:200])
