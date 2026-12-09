#!/usr/bin/env python3
"""Construit le jeu de donnees statique du site (ADR-001 static-first).

Lit data/statements/, data/referential/ et data/documents/ pour produire
site/src/data/dataset.json : companies du coeur, extractions par exercice,
valeurs avec confiance et checks, non evalues, provenance documentaire.
Le site applique ensuite la qualification D1 (ADR-002) a l'affichage.
Aucune valeur n'est inventee : ce qui manque reste explicitement non evalue.
"""

import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site" / "src" / "data" / "dataset.json"
MARKET = ROOT / "data" / "market" / "bfin"
SHARES = ROOT / "data" / "referential" / "share-verification.json"

sys.path.insert(0, str(ROOT / "pipeline"))
from corporate_events import load_events, split_factor_between, to_xof  # noqa: E402

EPS_CONCEPTS = ("earnings_per_share_basic", "eps")


def load_market(events: list[dict]) -> tuple[dict, dict]:
    """Cours officiels B-FIN ajustés des fractionnements (base actuelle) + indices.

    Le portail publie des cours nominaux : une séance antérieure à un
    fractionnement est divisée par le facteur pour être comparable à la base
    d'actions actuelle (RISQ-007). Aucun ajustement sans événement référencé.
    """
    courses: dict[str, list[dict]] = {}
    with (MARKET / "courses.csv").open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            courses.setdefault(row["ticker"], []).append(row)

    market_by_ticker: dict[str, dict] = {}
    for ticker, rows in courses.items():
        rows.sort(key=lambda r: r["date"])
        adjusted: list[float] = []
        for row in rows:
            close = float(row["cours_cloture"])
            factor = split_factor_between(events, ticker, row["date"], "9999-12-31")
            adjusted.append(close / factor if factor else close)
        prev = adjusted[-2] if len(adjusted) >= 2 else None
        market_by_ticker[ticker] = {
            "lastClose": adjusted[-1],
            "lastDate": rows[-1]["date"],
            "prevClose": prev,
            "changePct": (adjusted[-1] / prev - 1.0) * 100.0 if prev else None,
            "windowHigh": max(adjusted),
            "windowLow": min(adjusted),
            "windowSessions": len({r["date"] for r in rows}),
        }

    indices_rows: list[dict] = []
    with (MARKET / "indices.csv").open(newline="", encoding="utf-8") as f:
        indices_rows = list(csv.DictReader(f))
    latest: dict[str, dict] = {}
    for row in sorted(indices_rows, key=lambda r: r["date"]):
        latest[row["indice"]] = {
            "indice": row["indice"],
            "fermeture": float(row["fermeture"]),
            "variationPct": float(row["variation_pct"]) if row["variation_pct"] else None,
            "date": row["date"],
        }
    meta = json.loads((MARKET / "meta.json").read_text())["meta"]
    market_meta = {
        "window": {"first": meta["firstDate"], "last": meta["lastDate"]},
        "indices": [latest[k] for k in sorted(latest)],
        "source": {"name": meta["source"]["name"], "url": meta["source"]["url"],
                   "authority": meta["source"]["authority"]},
        "rights": meta["rights"],
    }
    return market_by_ticker, market_meta


def build_valuation(ticker: str, eps_candidates: list[dict], market: dict | None, events: list[dict]) -> dict:
    """P/E indicatif : dernier cours officiel ÷ BPA publié ajusté des fractionnements.

    Dérivation explicite (division, pas estimation) ; non évalué avec raison
    si une entrée manque. Le BPA publié est ajusté en base d'actions actuelle
    avant division (RISQ-007) — sinon un fractionnement fausserait le P/E d'un
    facteur 10, comme le montrent les 40 écarts de recoupement SNTS.
    """
    if not eps_candidates:
        return {"epsYear": None, "epsPublished": None, "epsAdjusted": None,
                "indicativePER": None, "reason": "BPA non extrait pour cet émetteur — non évalué"}
    latest = max(eps_candidates, key=lambda e: (e["year"], e["periodEnd"]))
    eps_xof = to_xof(latest["value"], latest["unit"])
    if eps_xof is None or eps_xof <= 0:
        return {"epsYear": latest["year"], "epsPublished": latest["value"], "epsAdjusted": None,
                "indicativePER": None, "reason": f"BPA non convertible ou non positif ({latest['unit']})"}
    if market is None or market.get("lastClose") is None:
        return {"epsYear": latest["year"], "epsPublished": latest["value"], "epsAdjusted": None,
                "indicativePER": None, "reason": "aucun cours officiel acquis — non évalué"}
    factor = split_factor_between(events, ticker, latest["periodEnd"], market["lastDate"])
    eps_adjusted = eps_xof / factor
    return {"epsYear": latest["year"], "epsPublished": latest["value"], "epsAdjusted": eps_adjusted,
            "indicativePER": market["lastClose"] / eps_adjusted, "reason": None}


def main() -> int:
    referential = json.loads((ROOT / "data" / "referential" / "companies.json").read_text())
    universe = json.loads((ROOT / "data" / "referential" / "universe-classification.json").read_text())
    share_verification = json.loads(SHARES.read_text())["issuers"] if SHARES.exists() else {}
    events = load_events()
    market_by_ticker, market_meta = load_market(events)
    tiers = universe["tiers"]
    tier_of = {item["ticker"]: tier for tier, items in tiers.items() for item in items}
    ref_by_ticker = {c["ticker"]: c for c in referential["companies"]}

    companies = []
    for ticker in sorted(tier_of):
        ref = ref_by_ticker.get(ticker, {})
        statements_dir = ROOT / "data" / "statements" / ticker
        records = []
        eps_candidates: list[dict] = []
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
                for v in stmt["values"]:
                    if v.get("concept") in EPS_CONCEPTS:
                        eps_candidates.append({
                            "year": stmt["year"],
                            "periodEnd": stmt["period"]["end"],
                            "value": v.get("value"),
                            "unit": v.get("unit"),
                        })
        companies.append({
            "ticker": ticker,
            "tier": tier_of[ticker],
            "name": ref.get("name"),
            "medianDailyTradedValueXOF": ref.get("liquidity", {}).get("medianDailyTradedValueXOF"),
            "records": records,
            "market": market_by_ticker.get(ticker),
            "shares": share_verification.get(ticker),
            "valuation": build_valuation(ticker, eps_candidates, market_by_ticker.get(ticker), events),
        })

    dataset = {
        "generatedAt": datetime.now(timezone.utc).date().isoformat(),
        "source": {
            "rule": "statements extraits par pipeline/geometry.py, referentiel data/referential",
            "universeDate": universe["meta"]["date"],
        },
        "marketMeta": market_meta,
        "companies": companies,
    }

    n_records = sum(len(c["records"]) for c in companies)
    n_values = sum(len(r["values"]) for c in companies for r in c["records"])
    n_missing = sum(len(r["notEvaluated"]) for c in companies for r in c["records"])
    with_statements = sum(1 for c in companies if c["records"])
    OUT.parent.mkdir(parents=True, exist_ok=True)

    # Pas de réécriture (ni de commit) si le contenu est inchangé :
    # la date de génération seule ne justifie pas un commit.
    new_payload = json.loads(json.dumps(dataset, ensure_ascii=False))
    new_date = new_payload.pop("generatedAt", None)
    if OUT.exists():
        try:
            old = json.loads(OUT.read_text())
            old.pop("generatedAt", None)
            if old == new_payload:
                print("dataset : inchangé — pas de réécriture")
                return 0
        except json.JSONDecodeError:
            pass
    dataset["generatedAt"] = new_date
    OUT.write_text(json.dumps(dataset, ensure_ascii=False, indent=2) + "\n")

    if with_statements == 0 or n_values == 0:
        print("ERREUR : dataset vide — statements manquants ?", file=sys.stderr)
        return 1
    n_market = sum(1 for c in companies if c["market"])
    n_per = sum(1 for c in companies if c["valuation"]["indicativePER"])
    print(f"dataset : {len(companies)} companies ({with_statements} avec extractions), "
          f"{n_records} exercices, {n_values} valeurs, {n_missing} non évalués, "
          f"{n_market} avec cours officiels, {n_per} P/E indicatif -> {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
