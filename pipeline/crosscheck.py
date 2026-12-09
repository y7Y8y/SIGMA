"""Recoupement inter-documents (niveau R1, ADR-004) : la machine vérifie la machine.

Principe : la valeur de l'exercice N imprimée dans le document FY(N) doit égaler le
comparatif (priorYear) publié dans le document FY(N+1). Deux documents indépendants
qui concordent rendent la revue humaine exhaustive inutile ; l'humain ne vérifie plus
que les écarts signalés et un échantillon.

Statuts produits :
- match      : les deux documents concordent ;
- rounded    : concordance à l'arrondi près (les deux documents impriment des
               précisions différentes, ex. ORAC « 1 016,5 » vs « 1 016,532 ») ;
- MISMATCH   : écart détecté — vérification humaine ciblée requise ;
- missing    : le concept est absent du document le plus ancien (non évalué y compris).
"""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATEMENTS = ROOT / "data" / "statements"


def load_company(company: str) -> dict[int, dict]:
    years: dict[int, dict] = {}
    for path in sorted((STATEMENTS / company).glob("*.json")):
        try:
            year = int(path.stem)
        except ValueError:
            continue
        years[year] = json.loads(path.read_text())
    return years


def rounding_status(older: float, prior: float) -> str:
    """Concordance à l'arrondi près : les deux documents n'impriment pas la
    même précision (0, 1, 2 ou 3 décimales). Renvoie 'rounded' si un arrondi
    commun existe, 'MISMATCH' sinon."""
    for p in (0, 1, 2, 3, 6):
        if round(older, p) == round(prior, p):
            return "rounded"
    return "MISMATCH"


def crosscheck_company(company: str, years: dict[int, dict]) -> list[dict]:
    rows: list[dict] = []
    for older_year in sorted(years):
        newer_year = older_year + 1
        newer = years.get(newer_year)
        if newer is None:
            continue
        older_values = {v["concept"]: v for v in years[older_year].get("values", [])}
        for v in newer.get("values", []):
            concept = v["concept"]
            older = older_values.get(concept)
            # Comparaison consciente de la monnaie : un document plus ancien
            # imprimé en $EU (ex. ETIT FY2023) se recoupe sur priorYearUsd,
            # pas sur le comparatif FCFA.
            if older is not None and "USD" in (older.get("unit") or ""):
                prior = v.get("priorYearUsd")
                if prior is None:
                    continue
                rows.append({
                    "year": older_year,
                    "concept": concept,
                    "status": "match" if older.get("value") == prior else "MISMATCH",
                    "prior": prior,
                    "older": older.get("value"),
                    "currency": "USD",
                })
                continue
            prior = v.get("priorYear")
            if prior is None:
                continue
            if older is None:
                rows.append({"year": older_year, "concept": concept, "status": "missing",
                             "prior": prior, "older": None})
                continue
            rows.append({
                "year": older_year,
                "concept": concept,
                "status": ("match" if older["value"] == prior
                           else rounding_status(older["value"], prior)),
                "prior": prior,
                "older": older["value"],
            })
    return rows


def write_report(company: str, rows: list[dict]) -> tuple[int, int]:
    matches = sum(1 for r in rows if r["status"] in ("match", "rounded"))
    mismatches = [r for r in rows if r["status"] == "MISMATCH"]
    now = datetime.now(timezone.utc).date().isoformat()
    lines = [
        f"# Recoupement inter-documents — {company}",
        "",
        f"Date : {now} — outil : `pipeline/crosscheck.py` — **{matches} concordances, "
        f"{len(mismatches)} écart(s)** sur {len(rows)} comparaisons.",
        "",
        "| Exercice | Concept | Comparatif FY(N+1) | Valeur FY(N) | Statut |",
        "|---|---|---|---|---|",
    ]
    for r in rows:
        icon = {
            "match": "✓",
            "rounded": "✓ (arrondi)",
            "MISMATCH": "✗ ÉCART",
            "missing": "— absent",
        }[r["status"]]
        if r.get("currency") == "USD":
            icon += " ($EU)"
        older = f"`{r['older']:,}`".replace(",", " ") if r["older"] is not None else "—"
        prior = f"{r['prior']:,}".replace(",", " ")
        lines.append(f"| {r['year']} | {r['concept']} | {prior} | {older} | {icon} |")
    if mismatches:
        lines += [
            "",
            "## Écarts à vérifier humainement",
            "",
        ]
        for r in mismatches:
            lines.append(
                f"- {r['concept']} exercice {r['year']} : le document FY({r['year'] + 1}) "
                f"indique {r['prior']:,} en comparatif, le document FY({r['year']}) imprime "
                f"{r['older']:,} — reformulation, arrondi ou coquille à trancher sur le PDF original.".replace(",", " ")
            )
    lines += [
        "",
        "Convention : un écart n'invalide pas les documents — chaque JSON enregistre ce que",
        "son document imprime ; c'est la décision d'usage (quel document retenir) qui doit",
        "être explicite et tracée.",
        "",
    ]
    out = ROOT / "data" / "extraction-reports" / f"crosscheck-{company}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines))
    return matches, len(mismatches)


def main() -> None:
    ap = argparse.ArgumentParser(description="Recoupement inter-documents des états extraits.")
    ap.add_argument("--company", required=True)
    args = ap.parse_args()

    years = load_company(args.company)
    if not years:
        ap.error(f"aucun état extrait pour {args.company}")
    rows = crosscheck_company(args.company, years)
    matches, mismatches = write_report(args.company, rows)
    print(f"recoupement {args.company} : {matches} concordances, {mismatches} écart(s) "
          f"sur {len(rows)} comparaisons → {out_rel if (out_rel := 'data/extraction-reports/crosscheck-' + args.company + '.md') else ''}")


if __name__ == "__main__":
    main()
