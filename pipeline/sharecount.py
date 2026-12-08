"""Vérification des nombres d'actions (traite RISQ-008).

Le champ sharesOutstanding du référentiel provient d'un agrégateur non vérifié.
Ce module le recoupe, émetteur par émetteur, avec une dérivation arithmétique
tracée depuis les états financiers extraits du moteur géométrique :

    actions (moyenne pondérée) = résultat net part du groupe / BPA de base

Les deux entrées sont des valeurs extraites (jamais devinées) ; la dérivation
est une division, pas une estimation. Les fractionnements postérieurs à la
clôture sont appliqués explicitement via le référentiel d'événements
(corporate_events.py, RISQ-007) avant comparaison au référentiel.

Statuts :
- consistent : écart ≤ 2 % avec le référentiel ;
- reserve    : écart ≤ 10 %, ou entrées sans confiance haute, ou statut
               human_crosscheck en attente sur un événement appliqué ;
- mismatch   : écart > 10 % — le référentiel est probablement obsolète ou faux,
               il n'est jamais écrasé silencieusement ;
- not_derivable : BPA ou résultat parent absent/non convertible — non évalué.

Sortie : data/referential/share-verification.json.
"""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))

from corporate_events import load_events, split_factor_between, to_xof, value_confidence  # noqa: E402

STATEMENTS = ROOT / "data" / "statements"
REFERENTIAL = ROOT / "data" / "referential" / "companies.json"
OUT = ROOT / "data" / "referential" / "share-verification.json"

EPS_CONCEPTS = ("earnings_per_share_basic", "eps")
NET_PARENT_CONCEPTS = ("net_income_parent",)
TODAY = datetime.now(timezone.utc).date().isoformat()


def find_value(values: list[dict], concepts: tuple[str, ...]) -> dict | None:
    for concept in concepts:
        for value in values:
            if value.get("concept") == concept:
                return value
    return None


def verify_ticker(ticker: str, ref_shares, events: list[dict]) -> dict:
    result: dict = {
        "ticker": ticker,
        "referentialShares": ref_shares,
        "status": "not_derivable",
        "reasons": [],
        "derivations": [],
    }
    if ref_shares is None:
        result["reasons"].append("référentiel sans nombre d'actions — non évalué")
        return result
    paths = sorted((STATEMENTS / ticker).glob("*.json")) if (STATEMENTS / ticker).is_dir() else []
    if not paths:
        result["reasons"].append("aucun état financier extrait — non évalué")
        return result

    for path in paths:
        stmt = json.loads(path.read_text())
        year = stmt["year"]
        period_end = stmt["period"]["end"]
        eps = find_value(stmt["values"], EPS_CONCEPTS)
        net_parent = find_value(stmt["values"], NET_PARENT_CONCEPTS)
        derivation: dict = {
            "year": year,
            "periodEnd": period_end,
            "document": stmt.get("document"),
            "epsValue": eps.get("value") if eps else None,
            "epsUnit": eps.get("unit") if eps else None,
            "netIncomeParentValue": net_parent.get("value") if net_parent else None,
            "netIncomeParentUnit": net_parent.get("unit") if net_parent else None,
            "inputConfidence": [value_confidence(v) if v else None for v in (eps, net_parent)],
            "derivedShares": None,
            "splitFactorApplied": None,
            "adjustedShares": None,
            "ratioVsReferential": None,
            "status": "not_derivable",
            "reasons": [],
        }

        if eps is None:
            derivation["reasons"].append("BPA absent des valeurs extraites — non évalué")
            result["derivations"].append(derivation)
            continue
        if net_parent is None:
            derivation["reasons"].append("résultat net part du groupe absent — non évalué")
            result["derivations"].append(derivation)
            continue

        eps_xof = to_xof(eps.get("value"), eps.get("unit"))
        net_xof = to_xof(net_parent.get("value"), net_parent.get("unit"))
        if eps_xof is None:
            derivation["reasons"].append(f"unité BPA non convertible : {eps.get('unit')}")
            result["derivations"].append(derivation)
            continue
        if net_xof is None:
            derivation["reasons"].append(f"unité résultat non convertible : {net_parent.get('unit')}")
            result["derivations"].append(derivation)
            continue
        if eps_xof <= 0:
            derivation["reasons"].append("BPA non positif — division non évaluée")
            result["derivations"].append(derivation)
            continue

        derived = net_xof / eps_xof
        derivation["derivedShares"] = derived

        factor = split_factor_between(events, ticker, period_end, TODAY)
        derivation["splitFactorApplied"] = factor if factor != 1.0 else None
        adjusted = derived * factor
        if factor != 1.0:
            derivation["adjustedShares"] = adjusted
            event_meta = json.loads((ROOT / "data" / "referential" / "corporate-events.json").read_text())
            if event_meta["meta"].get("status") == "pending_human_crosscheck":
                derivation["reasons"].append(
                    "fractionnement appliqué depuis un référentiel d'événements en attente de recoupement humain"
                )
        ratio = adjusted / float(ref_shares)
        derivation["ratioVsReferential"] = ratio
        deviation = abs(ratio - 1.0)
        if deviation <= 0.02:
            derivation["status"] = "consistent"
        elif deviation <= 0.10:
            derivation["status"] = "reserve"
            derivation["reasons"].append(f"écart {deviation:.1%} avec le référentiel (seuil réserve 10 %)")
        else:
            derivation["status"] = "mismatch"
            derivation["reasons"].append(
                f"écart {deviation:.1%} avec le référentiel — référentiel probablement obsolète ou faux, non écrasé"
            )
        if any(level != "high" for level in derivation["inputConfidence"] if level is not None) or any(
            level is None for level in derivation["inputConfidence"]
        ):
            if derivation["status"] == "consistent":
                derivation["status"] = "reserve"
            derivation["reasons"].append("entrées sans confiance haute (extraction ancienne ou réserve)")
        result["derivations"].append(derivation)

    derivations = [d for d in result["derivations"] if d["derivedShares"] is not None]
    if not derivations:
        if not result["reasons"]:
            result["reasons"].append("aucune paire BPA + résultat parent dérivable — non évalué")
        return result

    latest = max(derivations, key=lambda d: (d["year"], d["periodEnd"]))
    result["latest"] = {k: latest[k] for k in (
        "year", "periodEnd", "derivedShares", "splitFactorApplied", "adjustedShares",
        "ratioVsReferential", "status")}
    result["status"] = latest["status"]
    result["reasons"] = latest["reasons"] or [f"dérivation FY{latest['year']} cohérente avec le référentiel"]
    return result


def main() -> int:
    ap = argparse.ArgumentParser(description="Vérification des nombres d'actions (RISQ-008).")
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()

    referential = json.loads(REFERENTIAL.read_text())
    ref_by_ticker = {c["ticker"]: c.get("sharesOutstanding") for c in referential["companies"]}
    events = load_events()

    issuers = {
        ticker: verify_ticker(ticker, ref_shares, events) for ticker, ref_shares in sorted(ref_by_ticker.items())
    }
    with_derivations = [t for t, r in issuers.items() if r["derivations"]]
    counts: dict[str, int] = {}
    for r in issuers.values():
        counts[r["status"]] = counts.get(r["status"], 0) + 1

    payload = {
        "meta": {
            "date": TODAY,
            "method": "résultat net part du groupe ÷ BPA de base (valeurs extraites, jamais devinées), "
                      "fractionnements appliqués explicitement (corporate-events.json, RISQ-007)",
            "statuses": counts,
        },
        "issuers": issuers,
    }
    out_path = Path(args.out)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")

    print(f"vérification actions : {len(with_derivations)} émetteur(s) dérivable(s) sur {len(issuers)} — {counts}")
    for ticker, r in issuers.items():
        if r["status"] in ("mismatch", "reserve"):
            latest = r.get("latest", {})
            print(
                f"  {ticker} [{r['status']}] dérivé={latest.get('adjustedShares') or latest.get('derivedShares'):.3g}"
                f" vs référentiel={r['referentialShares']} — {' ; '.join(r['reasons'])}"
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
