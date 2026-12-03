"""T-box 파싱 확인 + SHACL 검증.

사용: python src/validate.py eval/fixtures/valid.ttl
"""
import sys
from pathlib import Path

from rdflib import Graph, RDF, OWL
from pyshacl import validate

ROOT = Path(__file__).resolve().parent.parent
TBOX = ROOT / "schema" / "tbox.ttl"
SHAPES = ROOT / "schema" / "shapes.ttl"


def main(abox_path: str) -> int:
    tbox = Graph().parse(str(TBOX))
    shapes = Graph().parse(str(SHAPES))
    abox = Graph().parse(abox_path)

    n_cls = len(set(tbox.subjects(RDF.type, OWL.Class)))
    n_op = len(set(tbox.subjects(RDF.type, OWL.ObjectProperty)))
    n_dp = len(set(tbox.subjects(RDF.type, OWL.DatatypeProperty)))
    print(f"T-box: class {n_cls}, object property {n_op}, datatype property {n_dp}")
    print(f"A-box: {len(abox)} triples ({abox_path})")

    # allow_warnings=True: Warning(중복 후보 등)은 conforms를 깨지 않고 리포트에만 남김
    conforms, _, report_text = validate(
        abox, shacl_graph=shapes, ont_graph=tbox, inference="none",
        advanced=True, abort_on_first=False, allow_warnings=True,
    )
    print("conforms:", conforms)
    print(report_text)
    return 0 if conforms else 1


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: python src/validate.py <abox.ttl>")
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
