# -*- coding: utf-8 -*-
"""CQ9~CQ17 SPARQL 템플릿 — 정의된 어휘만 사용한다.

6차 재심 필수 1(2026-08-05): 종전 템플릿이 온톨로지에 없는 IRI 를 썼고,
SPARQL 은 미정의 IRI 를 오류 없이 삼키므로 「구문 유효」 판정은 어휘 검증이
아니었다. 본 모듈의 모든 도메인 IRI 는 check_cq_template_vocab.py 가 병합
온톨로지와 대조하며, 미정의가 하나라도 있으면 배포 검증(verify_all)이
실패한다. 템플릿을 고치면 그 검사부터 통과해야 한다.

각 항목: (제목, SPARQL, 필요 입력, 기대 산출형).
"""

TEMPLATES = {
 "CQ9": ("Firm input-sourcing concentration on suppliers",
         """SELECT ?firm ?supplier ?hhi WHERE {
  ?dep a gvc:Dependency ; gvc:dependentActor ?firm ;
       gvc:dependsOnSupplier ?supplier .
  OPTIONAL { ?dep gvc:hhi ?hhi }
} ORDER BY ?firm DESC(?hhi)""",
         "firm-level dependency records carrying dependsOnSupplier (and hhi "
         "where computed)",
         "rows of (firm, supplier, concentration); sourcing concentration read "
         "off the dependency records per firm"),
 "CQ10": ("Downstream customer-network sanctions exposure",
          """SELECT ?firm ?customer ?sanctioned WHERE {
  ?edge a gvc:SupplyEdge ; gvc:supplier ?firm ; gvc:customer ?customer .
  { ?sanctioned bridge:affects ?edge } UNION { ?sanctioned bridge:affects ?customer }
  ?sanctioned a intl:SanctionedEntity .
}""",
          "supply edges reified for the downstream network plus affects markings "
          "on edges or customers",
          "rows of (firm, customer, sanctioned entity) along the traversal"),
 "CQ11": ("Alternative suppliers of a cut-off product",
          """SELECT ?product ?alt ?share WHERE {
  ?alt gvc:producesProduct ?product .
  OPTIONAL { ?alt gvc:marketShare ?share }
} ORDER BY ?product DESC(?share)""",
          "producesProduct coverage across producers with market shares",
          "rows of (product, alternative producer, share)"),
 "CQ12": ("Event-affected policies, flows and firms",
          """SELECT ?event ?policy ?flow ?target WHERE {
  ?event a intl:GeopoliticalEvent .
  OPTIONAL { ?event core:associatedWith ?policy }
  OPTIONAL { ?event bridge:disrupts ?flow }
  OPTIONAL {
    ?event core:associatedWith ?policy2 .
    ?policy2 intl:listsEntity ?s .
    ?s bridge:affects ?target .
  }
}""",
          "event records joined to associated policies, disrupted flows and "
          "affected targets (production-facility locations via "
          "intl:hasProductionFacility once populated)",
          "rows of (event, associated policy, disrupted flow, affected target)"),
 "CQ13": ("Existence and activation of third-country rerouting",
          """SELECT ?origin ?via ?flowValue WHERE {
  ?origin gvc:reroutedSupplies ?via .
  OPTIONAL {
    ?via intl:headquarteredIn ?viaCountry .
    ?f a gvc:TradeFlow ; gvc:flowOrigin ?viaCountry ;
       gvc:tradeValueUSD ?flowValue .
  }
}""",
          "reroutedSupplies assertions between firms plus trade flows whose "
          "mirror-statistics anomalies evidence activation",
          "rows of (origin firm, via firm, evidencing flow value)"),
 "CQ14": ("Sanctions and controls in force at time t",
          """SELECT ?measure ?cls ?from ?to ?d WHERE {
  VALUES ?cls { core:Policy intl:ExportControl intl:Sanction
                intl:FinancialSanction intl:TechTransferBan
                intl:InvestmentRestriction intl:TradeMeasure }
  ?measure a ?cls .
  OPTIONAL { ?measure core:validFrom ?from }
  OPTIONAL { ?measure core:validTo ?to }
  OPTIONAL { ?measure intl:sanctionDate ?d }
  FILTER(!BOUND(?from) || ?from <= "2024-01-01"^^xsd:date)
  FILTER(!BOUND(?to)   || ?to   >= "2024-01-01"^^xsd:date)
}""",
          "validity intervals or designation dates populated on the policy "
          "layer (t = 2024-01-01 in the template)",
          "rows of policies in force at t"),
 "CQ15": ("Exposure change between low- and high-intervention phases",
          """SELECT ?phase (COUNT(?s) AS ?n) WHERE {
  ?s a intl:Sanction ; intl:sanctionDate ?d .
  BIND(IF(?d >= "2018-01-01"^^xsd:date, "high", "low") AS ?phase)
} GROUP BY ?phase""",
          "designation dates spanning both phases under declared collection "
          "windows",
          "counts per phase; interpretation bounded by SourceCoverage "
          "declarations (declared non-observation, Section 3.5)"),
 "CQ16": ("Alternative routes and recovery inputs after severance",
          """SELECT ?flow ?mag ?lag ?altVia WHERE {
  ?st rdf:subject ?ev ; rdf:predicate bridge:disrupts ; rdf:object ?flow .
  OPTIONAL { ?st bridge:magnitude ?mag }
  OPTIONAL { ?st bridge:lag ?lag }
  OPTIONAL {
    ?flow gvc:flowOrigin ?origCountry .
    ?firm intl:headquarteredIn ?origCountry ;
          gvc:reroutedSupplies ?altVia .
  }
}""",
          "reified disruption magnitudes and lags plus rerouting assertions "
          "(SD input)",
          "rows of (severed flow, magnitude, lag, alternative route via)"),
 "CQ17": ("Price-index level around a policy event or shock",
          """SELECT ?idx ?product ?from ?v WHERE {
  ?idx a gvc:PriceIndex ; gvc:priceOf ?product ; gvc:indexValue ?v .
  OPTIONAL { ?idx core:validFrom ?from }
} ORDER BY ?product ?from""",
          "price index individuals aligned to event dates through their "
          "validity interval",
          "rows of (index, product, period start, value) forming the SD price "
          "input"),
}
