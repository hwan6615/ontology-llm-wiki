"""조건 3의 T-box, A-box, SHACL. 모델 호출 없이 코드만 있습니다.

사람은 근거(evidence)가 있어야 한다는 것만 정합니다. 클래스(kind)와 속성(field)은 추출 결과에서 생기며,
MIN_SUPPORT편 이상의 논문에 나온 것만 T-box에 올립니다. SHACL 제약은 쌓인 A-box에서 만듭니다.
"""
import collections
import re

from pyshacl import validate
from rdflib import Graph, Literal, Namespace, RDF, RDFS, OWL, XSD, BNode
from rdflib.namespace import SH

from lint import key_of

PWA = Namespace("https://hwan6615.github.io/ontology-llm-wiki/auto#")
MIN_SUPPORT = 2        # T-box에 올리기 위한 최소 논문 수
SHAPE_MIN = 20         # SHACL 제약을 만들기 위한 최소 기록 수
REQUIRED_RATIO = 0.9   # 한 kind의 기록 중 이 비율 이상에 있는 속성은 필수
NUMERIC_RATIO = 0.95   # 값의 이 비율 이상이 숫자인 속성은 숫자
NUMBER = re.compile(r"-?\d+(?:\.\d+)?")


# ---------- 기록 ----------

def split_fields(text: str) -> tuple:
    """(필드, 필드로 남기지 못한 조각 수).

    모델이 지표를 'metric=R@1=11.3'이나 'metric=R@1; value=11.3'처럼 감싸 쓰면 안쪽 이름을 필드 이름으로 씁니다.
    같은 이름이 다른 값으로 다시 나오면 '이름 (2)'로 남겨 버리지 않습니다.
    """
    parts = [tuple(s.strip() for s in part.partition("=")) for part in text.split(";")]
    fields, lost, i = {}, 0, 0
    while i < len(parts):
        name, sep, value = parts[i]
        i += 1
        if key_of(name) in ("metric", "metrics"):
            inner, inner_sep, inner_value = (s.strip() for s in value.partition("="))
            if inner_sep and key_of(inner) and inner_value:
                name, value = inner, inner_value
            elif key_of(value) and i < len(parts) and key_of(parts[i][0]) == "value" and parts[i][2]:
                name, value = value, parts[i][2]
                i += 1
        if not (sep and key_of(name) and value):
            lost += bool(value if sep else name)  # 'name='처럼 값이 없는 것은 잃은 것이 아닙니다
            continue
        taken = {key_of(n): v for n, v in fields.items()}
        label, number = name, 2
        while key_of(label) in taken and taken[key_of(label)] != value:
            label, number = f"{name} ({number})", number + 1
        if key_of(label) not in taken:
            fields[label] = value
    return fields, lost


def parse_fields(text: str) -> dict:
    """'dataset=SetOne; R@1=11.3' -> {'dataset': 'SetOne', 'R@1': '11.3'}"""
    return split_fields(text)[0]


def is_number(value: str) -> bool:
    return NUMBER.fullmatch(value.strip().rstrip("%")) is not None


# ---------- 스키마 (T-box) ----------

def empty_schema() -> dict:
    return {"kinds": {}, "fields": {}}


def resolve(table: dict, name: str):
    """이름이나 별칭이 같은 항목의 키."""
    key = key_of(name)
    if key in table:
        return key
    return next((k for k, e in table.items() if key in {key_of(a) for a in e["aliases"]}), None)


def allowed_mapping(new: str, target: str, records: list) -> bool:
    """모델이 제안한 '같은 뜻'을 받아들일 수 있는지. R@1과 R@5처럼 숫자가 다르거나,
    한 기록에 함께 나온 두 속성은 서로 다른 것입니다."""
    if re.findall(r"\d+", new) != re.findall(r"\d+", target):
        return False
    a, b = key_of(new), key_of(target)
    return not any({a, b} <= {key_of(f) for f in r["fields"]} for r in records)


def canonicalize(schema: dict, records: list, kind_map: dict, field_map: dict, history: list) -> tuple:
    """새 이름을 스키마의 대표 이름으로 바꿉니다. (기록, 사건). 스키마는 바꾸지 않습니다."""
    events, decided = [], {}

    def name_for(table_name: str, name: str, mapping: dict) -> str:
        table = schema[table_name]
        found = resolve(table, name)
        if found:
            return table[found]["name"]
        if (table_name, key_of(name)) not in decided:
            result, target = name, mapping.get(name)
            found = resolve(table, target) if target else None
            if found:
                canonical = table[found]["name"]
                if table_name == "kinds" or allowed_mapping(name, canonical, history + records):
                    result = canonical
                    events.append({"event": "mapped", "what": table_name, "name": name, "into": canonical})
                else:
                    events.append({"event": "mapping_rejected", "what": table_name, "name": name,
                                   "into": canonical})
            decided[(table_name, key_of(name))] = result
        return decided[(table_name, key_of(name))]

    result = []
    for record in records:
        fields = {}
        for name, value in record["fields"].items():
            canonical = name_for("fields", name, field_map)
            fields[canonical if canonical not in fields else name] = value
        result.append({**record, "kind": name_for("kinds", record["kind"], kind_map), "fields": fields})
    return result, events


def register(schema: dict, records: list, paper_id: str, aliases: list) -> list:
    """반영한 기록의 이름을 스키마에 세고, 여러 논문에 나온 것을 올립니다. 승격 사건을 돌려줍니다."""
    events = []
    names = {"kinds": [r["kind"] for r in records], "fields": [f for r in records for f in r["fields"]]}
    for table_name, found_names in names.items():
        table = schema[table_name]
        for name in dict.fromkeys(found_names):
            key = resolve(table, name)
            if key is None:
                key = key_of(name)
                if not key:
                    continue
                table[key] = {"name": name, "aliases": [], "papers": [], "promoted": False}
            entry = table[key]
            if paper_id not in entry["papers"]:
                entry["papers"].append(paper_id)
            if not entry["promoted"] and len(entry["papers"]) >= MIN_SUPPORT:
                entry["promoted"] = True
                events.append({"event": "promoted", "what": table_name, "name": entry["name"]})
    for event in aliases:  # 합친 이름은 별칭으로 남겨 다음에는 모델에게 묻지 않습니다.
        key = resolve(schema[event["what"]], event["into"])
        if key and resolve(schema[event["what"]], event["name"]) is None:
            schema[event["what"]][key]["aliases"].append(event["name"])
    return events


# ---------- SHACL ----------

def constraints(history: list) -> dict:
    """쌓인 기록에서 제약을 만듭니다. {'numeric': {속성}, 'required': {kind: {속성}}}

    기록이 SHAPE_MIN개 이상이고 MIN_SUPPORT편 이상의 논문에서 온 것만 제약이 됩니다.
    한 논문의 표기 방식이 다른 논문에 강요되지 않게 하기 위해서입니다.
    """
    values, by_kind = collections.defaultdict(list), collections.defaultdict(list)
    papers = collections.defaultdict(set)
    for record in history:
        by_kind[record["kind"]].append(record)
        for name, value in record["fields"].items():
            values[name].append(value)
            papers[name].add(record.get("paper"))
    numeric = {n for n, v in values.items()
               if len(v) >= SHAPE_MIN and len(papers[n]) >= MIN_SUPPORT
               and sum(map(is_number, v)) >= NUMERIC_RATIO * len(v)}
    required = {}
    for kind, records in by_kind.items():
        if len(records) >= SHAPE_MIN and len({r.get("paper") for r in records}) >= MIN_SUPPORT:
            count = collections.Counter(f for r in records for f in r["fields"])
            required[kind] = {f for f, c in count.items() if c >= REQUIRED_RATIO * len(records)}
    return {"numeric": numeric, "required": {k: v for k, v in required.items() if v}}


def uri(prefix: str, name: str):
    return PWA[f"{prefix}_{key_of(name)}"]


def shapes_graph(found: dict) -> Graph:
    graph = Graph()
    graph.bind("pwa", PWA)
    graph.bind("sh", SH)

    def add_shape(shape, target, properties, severity=SH.Violation):
        graph.add((shape, RDF.type, SH.NodeShape))
        graph.add((shape, SH.targetClass, target))
        for path, constraint, value, message in properties:
            node = BNode()
            graph.add((shape, SH.property, node))
            graph.add((node, SH.path, path))
            graph.add((node, constraint, value))
            graph.add((node, SH.message, Literal(message)))
            graph.add((node, SH.severity, severity))

    base = [(PWA.evidence, SH.minCount, Literal(1), "evidence is missing")]
    base += [(uri("p", n), SH.datatype, XSD.decimal, f'"{n}" must be a plain number')
             for n in sorted(found["numeric"])]
    add_shape(PWA.RecordShape, PWA.Record, base)
    # 속성이 없는 것은 틀렸다는 뜻이 아니므로 경고로만 둡니다.
    for kind, fields in sorted(found["required"].items()):
        add_shape(uri("shape", kind), uri("k", kind),
                  [(uri("p", f), SH.minCount, Literal(1), f'"{f}" is missing') for f in sorted(fields)],
                  SH.Warning)
    return graph


def record_graph(records: list, prefix: str = "r") -> Graph:
    graph = Graph()
    graph.bind("pwa", PWA)
    for number, record in enumerate(records):
        node = PWA[f"{prefix}{number}"]
        graph.add((node, RDF.type, PWA.Record))
        if key_of(record["kind"]):
            graph.add((node, RDF.type, uri("k", record["kind"])))
        if record["evidence"].strip():
            graph.add((node, PWA.evidence, Literal(record["evidence"])))
        for name, value in record["fields"].items():
            number_text = value.strip().rstrip("%")
            literal = Literal(number_text, datatype=XSD.decimal) if is_number(value) else Literal(value)
            graph.add((node, uri("p", name), literal))
    return graph


def violations(records: list, history: list) -> dict:
    """기록 번호 -> (오류 메시지 목록, 경고 메시지 목록)."""
    if not records:
        return {}
    _, report, _ = validate(record_graph(records), shacl_graph=shapes_graph(constraints(history)),
                            inference="none")
    found = collections.defaultdict(lambda: (set(), set()))
    for result in report.subjects(RDF.type, SH.ValidationResult):
        node = int(str(report.value(result, SH.focusNode)).rsplit("#r", 1)[1])
        warning = report.value(result, SH.resultSeverity) == SH.Warning
        found[node][warning].add(str(report.value(result, SH.resultMessage)))
    return {k: (sorted(errors), sorted(warnings)) for k, (errors, warnings) in found.items()}


# ---------- 내보내기 ----------

def paper_graph(arxiv_id: str, title: str, method: str, records: list) -> Graph:
    graph = record_graph(records, prefix=f"r{key_of(arxiv_id)}_")
    paper = PWA[f"paper_{key_of(arxiv_id)}"]
    graph.add((paper, RDF.type, PWA.Paper))
    graph.add((paper, RDFS.label, Literal(title)))
    graph.add((paper, PWA.proposes, Literal(method)))
    for node in list(graph.subjects(RDF.type, PWA.Record)):
        graph.add((paper, PWA.reports, node))
    for number, record in enumerate(records):
        for message in record.get("warnings", []):
            graph.add((PWA[f"r{key_of(arxiv_id)}_{number}"], PWA.warning, Literal(message)))
    return graph


def schema_graph(schema: dict) -> Graph:
    """T-box: 올라간 kind는 owl:Class, field는 owl:DatatypeProperty."""
    graph = Graph()
    graph.bind("pwa", PWA)
    graph.bind("owl", OWL)
    graph.add((PWA.Record, RDF.type, OWL.Class))
    for table, prefix, kind in (("kinds", "k", OWL.Class), ("fields", "p", OWL.DatatypeProperty)):
        for entry in schema[table].values():
            if entry["promoted"]:
                node = uri(prefix, entry["name"])
                graph.add((node, RDF.type, kind))
                graph.add((node, RDFS.label, Literal(entry["name"])))
                if table == "kinds":
                    graph.add((node, RDFS.subClassOf, PWA.Record))
                for alias in entry["aliases"]:
                    graph.add((node, PWA.alias, Literal(alias)))
    return graph


def render(title: str, arxiv: str, method: str, aliases: list, records: list) -> str:
    """A-box의 한 논문 분량을 글로 씁니다. 답할 때 이 글만 봅니다."""
    lines = [f"# {title}", "", f"arXiv: {arxiv}",
             f"Proposed method: {method} (other names: {', '.join(aliases) or 'none'})", "", "## Records"]
    lines += [record_line(r) for r in records]
    return "\n".join(lines) + "\n"


def record_line(record: dict) -> str:
    fields = "; ".join(f"{n}={v}" for n, v in record["fields"].items())
    return f'- {record["kind"]}: {fields} [evidence: {record["evidence"]}]'
