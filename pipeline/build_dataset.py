#!/usr/bin/env python3
"""Construit le jeu de donnees statique du site (ADR-001 static-first).

Lit data/statements/, data/referential/ et data/documents/ pour produire
site/src/data/dataset.json : companies du coeur, extractions par exercice,
valeurs avec confiance et checks, non evalues, provenance documentaire.
Le site applique ensuite la qualification D1 (ADR-002) a l'affichage.
Aucune valeur n'est inventee : ce qui manque reste explicitement non evalue.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site" / "src" / "data" / "dataset.json"


def main() -> int:
    referential = json.loads((ROOT / "data" / "referential" / "companies.json").read_text())
    universe = json.loads((ROOT / "data" / "referential" / "universe-classification.json").read_text())
    tiers = universe["tiers"]
    tier_of = {item["ticker"]: tier for tier, items in tiers.items() for item in items}
    ref_by_ticker = {c["ticker"]: c for c in referential["companies"]}

    companies = []
    for ticker in sorted(tier_of):
        ref = ref_by_ticker.get(ticker, {})
        statements_dir = ROOT / "data" / "statements" / ticker
        records = []
        if statements_dir.is_dir():
            for path in sorted(statements_dir.glob("*.json")):
                stmt = json.loads(path.read_text())
                doc = stmt.get("document")
                doc_path = ROOT / "data" / "documents" / f"{doc}.json"
                provenance = {}
                if doc_path.exists():
                    d = json.loads(doc_path.read_text())
                    provenance = {"url": d.get("url"), "sha256": d.get("sha256"),
                                  "publishedAt": d.get("publishedAt"), "acquiredAt": d.get("acquiredAt")}
                records.append({
                    "year": stmt["year"],
                    "periodEnd": stmt["period"]["end"],
                    "document": doc,
                    "provenance": provenance,
                    "extraction": {
                        "found": stmt["extraction"]["found"],
                        "total": stmt["extraction"]["total"],
                        "rate": stmt["extraction"]["rate"],
                        "date": stmt["extraction"]["date"],
                    },
                    "verification": stmt["extraction"]["verification"],
                    "values": [
                        {k: v.get(k) for k in
                         ("id", "concept", "value", "priorYear", "unit", "unitUsd", "valueUsd",
                          "priorYearUsd", "sourceRef", "confidence", "checks")}
                        for v in stmt["values"]
                    ],
                    "notEvaluated": [
                        {k: m.get(k) for k in ("id", "concept", "status", "reason")}
                        for m in stmt.get("notEvaluated", [])
                    ],
                })
        companies.append({
            "ticker": ticker,
            "tier": tier_of[ticker],
            "name": ref.get("name"),
            "medianDailyTradedValueXOF": ref.get("liquidity", {}).get("medianDailyTradedValueXOF"),
            "records": records,
        })

    dataset = {
        "generatedAt": datetime.now(timezone.utc).date().isoformat(),
        "source": {
            "rule": "statements extraits par pipeline/geometry.py, referentiel data/referential",
            "universeDate": universe["meta"]["date"],
        },
        "companies": companies,
    }

    n_records = sum(len(c["records"]) for c in companies)
    n_values = sum(len(r["values"]) for c in companies for r in c["records"])
    n_missing = sum(len(r["notEvaluated"]) for c in companies for r in c["records"])
    with_statements = sum(1 for c in companies if c["records"])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(dataset, ensure_ascii=False, indent=2) + "\n")

    if with_statements == 0 or n_values == 0:
        print("ERREUR : dataset vide — statements manquants ?", file=sys.stderr)
        return 1
    print(f"dataset : {len(companies)} companies ({with_statements} avec extractions), "
          f"{n_records} exercices, {n_values} valeurs, {n_missing} non évalués -> {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
