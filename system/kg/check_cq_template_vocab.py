# -*- coding: utf-8 -*-
"""CQ 템플릿 어휘 대조 검사 — 템플릿의 도메인 IRI 가 전부 온톨로지에 정의됐는가.

6차 재심 필수 1(2026-08-05)의 자동 검사. SPARQL 은 미정의 IRI 를 오류 없이
처리하므로 구문 실행만으로는 어휘 명세가 검증되지 않는다. 본 검사는:
  1. cq_templates.TEMPLATES 의 모든 core:/intl:/gvc:/bridge: IRI 를 추출하고
  2. 병합 온톨로지(ontology.ttl)의 정의 집합과 대조하며
  3. rdf:/rdfs:/owl:/xsd: 표준 어휘만 예외로 허용하고
  4. 결과를 기계 판독 산출물(out/cq_template_vocab.json)로 남긴다.
미정의 IRI 가 하나라도 있으면 종료코드 1 — verify_all 의 PASS 조건에 포함된다.

실행: python check_cq_template_vocab.py
"""
from __future__ import annotations

import sys as _sys
if hasattr(_sys.stdout, "reconfigure"):
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import json
import re
from pathlib import Path

from rdflib import Graph, URIRef

HERE = Path(__file__).resolve().parent
ONT = HERE.parent / "ontology" / "ontology.ttl"
OUT = HERE / "out" / "cq_template_vocab.json"
BASE = "https://w3id.org/ssk-gain/ontology/"
PREFIX = {"core": BASE + "core#", "intl": BASE + "intl#",
          "gvc": BASE + "gvc#", "bridge": BASE + "bridge#"}
ALLOWED_STD = ("rdf", "rdfs", "owl", "xsd")

_sys.path.insert(0, str(HERE))
from cq_templates import TEMPLATES  # noqa: E402

TERM_RE = re.compile(r"\b(core|intl|gvc|bridge|rdf|rdfs|owl|xsd):([A-Za-z][A-Za-z0-9_]*)")

VAR_RE = re.compile(r"[?$]([A-Za-z_][A-Za-z0-9_]*)")
OPT_RE = re.compile(r"OPTIONAL\s*\{((?:[^{}]|\{[^{}]*\})*)\}", re.S)


def unbound_optionals(sparql: str) -> list:
    """바깥 패턴과 변수를 공유하지 않는 OPTIONAL 블록을 찾는다.

    어휘가 전부 실재해도 이런 블록은 카테시안 곱을 만들어 질의를 무의미하게
    한다. 실측(2026-08-05): 어휘 검사만 두었더니 CQ12·CQ13·CQ16 이 이 상태로
    v0.1.12 에 실렸다. 어휘 층과 의미 층은 서로를 대신하지 못한다.
    """
    body = sparql[sparql.find("WHERE"):]
    out_vars = set(VAR_RE.findall(OPT_RE.sub("", body)))
    return [" ".join(m.group(1).split())[:60] for m in OPT_RE.finditer(body)
            if not (set(VAR_RE.findall(m.group(1))) & out_vars)]



def main() -> int:
    g = Graph().parse(str(ONT), format="turtle")
    defined = {str(s) for s in g.subjects(None, None)
               if isinstance(s, URIRef) and str(s).startswith(BASE)}

    rows, n_defect = [], 0
    for cq, (title, sparql, need, shape) in TEMPLATES.items():
        used, undefined = [], []
        for pfx, local in TERM_RE.findall(sparql):
            token = f"{pfx}:{local}"
            if pfx in ALLOWED_STD:
                continue
            if token in used:
                continue
            used.append(token)
            if PREFIX[pfx] + local not in defined:
                undefined.append(token)
        unbound = unbound_optionals(sparql)
        n_defect += len(undefined) + len(unbound)
        ok = not undefined and not unbound
        rows.append({"cq": cq, "terms_used": used, "undefined": undefined,
                     "unbound_optionals": unbound,
                     "defined_in": "ontology.ttl (merged)",
                     "status": "ok" if ok else "DEFECTIVE"})
        print(f"  [{'PASS' if ok else 'FAIL'}] {cq}: {len(used)} 도메인 용어, "
              f"미정의 {len(undefined)}"
              + (f" -> {undefined}" if undefined else "")
              + (f" | 미결합 OPTIONAL {len(unbound)} -> {unbound}" if unbound else ""))

    # 비공허성 자가 증명. 일부러 망가뜨린 표본을 통과시키면 이 검사는 공허하다.
    fake = "SELECT * WHERE { ?a gvc:noSuchProperty ?b }"
    detects_fake = any(PREFIX[p] + l not in defined
                       for p, l in TERM_RE.findall(fake) if p not in ALLOWED_STD)
    detects_cart = bool(unbound_optionals(
        "SELECT * WHERE { ?a gvc:supplier ?b OPTIONAL { ?x gvc:customer ?y } }"))
    no_false_pos = not unbound_optionals(
        "SELECT * WHERE { ?a gvc:supplier ?b OPTIONAL { ?a gvc:customer ?y } }")
    print(f"  [자가검증] 가짜 IRI 탐지 {detects_fake} · 미결합 탐지 {detects_cart} "
          f"· 정상 표본 오탐 없음 {no_false_pos}")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"ontology": "ontology.ttl", "templates": rows,
                               "defect_total": n_defect,
                               "self_test": {"detects_fake_iri": detects_fake,
                                             "detects_unbound_optional": detects_cart,
                                             "no_false_positive": no_false_pos}},
                              ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"산출 -> {OUT.name} · 결함 합계 {n_defect}")
    if not (detects_fake and detects_cart and no_false_pos):
        print("FAIL: 검사 자체가 공허하다(주입 결함을 잡지 못하거나 오탐).")
        return 1
    if n_defect:
        print("FAIL: 템플릿에 미정의 어휘 또는 미결합 OPTIONAL 이 있다.")
        return 1
    print("PASS: 정의된 어휘만 사용하고 모든 OPTIONAL 이 결합돼 있다(검사 비공허 확인).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
