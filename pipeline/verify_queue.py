#!/usr/bin/env python3
"""File « à vérifier » : ce que la machine ne peut pas trancher seule (P4).

La machine vérifie la machine (crosscheck, checks R1, recoupement des nombres
d'actions) ; tout ce qui résiste à ces contrôles atterrit ici, avec sa preuve.
Rien n'est corrigé ni arbitré automatiquement : la règle « jamais deviné »
s'applique aussi aux décisions entre documents.

Sources des items :
- crosscheck    : écart inter-documents (statut MISMATCH de crosscheck.py) ;
- shares        : nombre d'actions douteux (share-verification.json, RISQ-008) ;
- new-document  : document officiel récent (FY >= MIN_YEAR) d'un émetteur connu
                  du moteur sans extraction publiée — nouveau document à
                  intégrer, ou extraction bloquée par le garde-fou de update.py ;
- cross-source  : écart ou illisibilité face au document officiel de l'émetteur
                  lui-même (2e source, crosssource.py) + couverture des
                  émetteurs dont le site n'est pas automatisé ;
- human-review  : récapitulatif par émetteur des extractions en réserve
                  (vérification humaine échantillonnée, phase P5).

Sortie : data/verification-queue.json + copie site/src/data/verify-queue.json
(ADR-001 static-first : le site lit un fichier committé, pas de fetch runtime).
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATEMENTS = ROOT / "data" / "statements"
DOCUMENTS = ROOT / "data" / "documents"
REPORTS = ROOT / "data" / "extraction-reports"
SHARES = ROOT / "data" / "referential" / "share-verification.json"
SECOND_SOURCES = ROOT / "data" / "referential" / "second-sources.json"
CROSS_SOURCE = ROOT / "data" / "cross-source"
SITE_OUT = ROOT / "site" / "src" / "data" / "verify-queue.json"
DATA_OUT = ROOT / "data" / "verification-queue.json"

# Profondeur d'historique validée par le propriétaire (P3) : FY2023 suffit.
MIN_YEAR = 2023
DOC_TYPES = {"etats_financiers_annuels", "etats_financiers_synthese"}

sys.path.insert(0, str(ROOT / "pipeline"))
from crosscheck import crosscheck_company, load_company  # noqa: E402
from geometry import SPECS  # noqa: E402

CONCEPT_LABELS = {
    "revenue": "Chiffre d'affaires",
    "nii": "Produit net bancaire",
    "non_interest": "Autres revenus",
    "operating_result": "Résultat d'exploitation",
    "profit_before_tax": "Résultat avant impôt",
    "income_tax": "Impôt sur le résultat",
    "tax": "Impôt sur le résultat",
    "net_income": "Résultat net",
    "net_income_consolidated": "Résultat net consolidé",
    "net_income_parent": "Résultat net (part du groupe)",
    "earnings_per_share_basic": "Bénéfice par action",
    "eps": "Bénéfice par action",
    "dps": "Dividende par action",
    "dps_gross": "Dividende brut par action",
    "dps_gross_proposed": "Dividende brut proposé par action",
    "dps_net_proposed": "Dividende net proposé par action",
    "total_assets": "Total actif",
    "total_liabilities": "Total passif",
    "equity_total": "Capitaux propres (total)",
    "equity_parent": "Capitaux propres (part du groupe)",
    "share_capital": "Capital social",
    "discontinued": "Opérations abandonnées",
}


def fmt(n) -> str:
    if n is None:
        return "—"
    if isinstance(n, int):
        return f"{n:,}".replace(",", " ")
    return str(n)


def concept_label(concept: str) -> str:
    return CONCEPT_LABELS.get(concept, concept)


def company_years(company: str) -> dict[int, dict]:
    out: dict[int, dict] = {}
    d = STATEMENTS / company
    if not d.is_dir():
        return out
    for p in sorted(d.glob("*.json")):
        try:
            out[int(p.stem)] = json.loads(p.read_text())
        except (ValueError, json.JSONDecodeError):
            continue
    return out


def doc_label(doc_id: str) -> str:
    p = DOCUMENTS / f"{doc_id}.json"
    if not p.exists():
        return doc_id
    d = json.loads(p.read_text())
    return f"rapport publié le {d.get('publishedAt') or 'date inconnue'}"


def crosscheck_items() -> list[dict]:
    items: list[dict] = []
    for company in sorted(SPECS):
        years = company_years(company)
        if len(years) < 2:
            continue
        for r in crosscheck_company(company, years):
            if r["status"] != "MISMATCH":
                continue
            label = concept_label(r["concept"])
            newer_doc = years[r["year"] + 1].get("document")
            older_doc = years[r["year"]].get("document")
            cur = " ($EU)" if r.get("currency") == "USD" else ""
            items.append({
                "id": f"xdoc-{company}-{r['year']}-{r['concept']}",
                "type": "crosscheck",
                "company": company,
                "title": "Deux documents officiels ne donnent pas le même chiffre",
                "detail": (
                    f"{label}, exercice {r['year']}{cur} : le {doc_label(newer_doc)} "
                    f"indique {fmt(r['prior'])} en comparatif, mais le {doc_label(older_doc)} "
                    f"imprime {fmt(r['older'])}. Reformulation, arrondi ou coquille : à trancher "
                    f"en comparant les deux PDF officiels."
                ),
                "evidence": {
                    "report": f"data/extraction-reports/crosscheck-{company}.md",
                    "documents": [d for d in (older_doc, newer_doc) if d],
                },
            })
    return items


def shares_items() -> list[dict]:
    if not SHARES.exists():
        return []
    data = json.loads(SHARES.read_text())
    items: list[dict] = []
    for ticker, row in data.get("issuers", {}).items():
        if not isinstance(row, dict):
            continue
        status = row.get("status")
        if status not in ("mismatch", "reserve"):
            continue
        reasons = " ; ".join(row.get("reasons", [])) or "raison non précisée"
        if status == "mismatch":
            title = "Nombre d'actions en écart avec le référentiel"
            detail = (
                f"Le nombre d'actions dérivé des états officiels de {ticker} ne correspond pas au "
                f"référentiel ({reasons}). Aucune valeur n'a été écrasée : à vérifier avant tout "
                f"calcul par action (valeur, dividende, P/E)."
            )
        else:
            title = "Nombre d'actions à recouper"
            detail = (
                f"Le nombre d'actions de {ticker} repose sur une hypothèse à confirmer ({reasons}). "
                f"À recouper avec une source officielle avant tout calcul par action."
            )
        items.append({
            "id": f"shares-{ticker}",
            "type": "shares",
            "company": ticker,
            "title": title,
            "detail": detail,
            "evidence": {"report": "data/referential/share-verification.json"},
        })
    return items


def new_document_items() -> list[dict]:
    """Documents FY récents d'émetteurs connus du moteur, sans extraction publiée."""
    have = set()
    for d in STATEMENTS.iterdir() if STATEMENTS.is_dir() else []:
        if d.is_dir():
            for p in d.glob("*.json"):
                try:
                    have.add((d.name, int(p.stem)))
                except ValueError:
                    continue
    items: list[dict] = []
    for p in sorted(DOCUMENTS.glob("*.json")) if DOCUMENTS.is_dir() else []:
        doc = json.loads(p.read_text())
        if doc.get("type") not in DOC_TYPES:
            continue
        company = doc.get("company")
        if company not in SPECS:
            continue
        period = doc.get("period") or {}
        if period.get("type") != "FY":
            continue
        year = period.get("end", "")[:4]
        if not year or int(year) < MIN_YEAR:
            continue
        if (company, int(year)) in have:
            continue
        items.append({
            "id": f"newdoc-{doc['id']}",
            "type": "new-document",
            "company": company,
            "title": "Nouveau document officiel pas encore intégré",
            "detail": (
                f"Un document officiel de {company} pour l'exercice {year} (publié le "
                f"{doc.get('publishedAt') or '?'}) n'a pas d'extraction publiée : soit il vient "
                f"d'apparaître, soit son extraction automatique a été bloquée par le garde-fou "
                f"de qualité (mise en page inattendue). Il faut le traiter avant de l'afficher."
            ),
            "evidence": {
                "document": doc["id"],
                "url": doc.get("url"),
                "sha256": doc.get("sha256"),
            },
        })
    return items


def cross_source_items() -> list[dict]:
    """2e source (site officiel de l'émetteur) : écarts, illisibles, couverture.

    La règle « jamais de correction silencieuse » s'applique : un écart entre
    notre valeur et le document de l'émetteur reste affiché tel quel, à trancher
    par un humain avec les deux PDF sous les yeux.
    """
    items: list[dict] = []
    if CROSS_SOURCE.is_dir():
        for p in sorted(CROSS_SOURCE.glob("*.json")):
            report = json.loads(p.read_text())
            ticker = report.get("issuer", p.stem)
            for y in report.get("years", []):
                year = y.get("year")
                url = (y.get("document") or {}).get("url")
                for c in y.get("concepts", []):
                    status = c.get("status")
                    label = c.get("label") or concept_label(c.get("concept", ""))
                    if status == "ecart":
                        items.append({
                            "id": f"xsrc-{ticker}-{year}-{c.get('concept')}",
                            "type": "cross-source",
                            "company": ticker,
                            "title": "Deux sources officielles ne sont pas d'accord",
                            "detail": (
                                f"{label}, exercice {year} : notre extraction du document BRVM "
                                f"indique {fmt(c.get('ours'))} {c.get('unit', '')}, mais ce chiffre "
                                f"ne figure pas dans le communiqué publié par {ticker} lui-même "
                                f"(montants lus : {c.get('theirs')}). Aucune valeur n'a été "
                                f"modifiée : à trancher en comparant les deux PDF officiels."
                            ),
                            "evidence": {
                                "report": f"data/cross-source/{ticker}.json",
                                "url": url,
                            },
                        })
                    elif status == "illisible":
                        items.append({
                            "id": f"xsrc-{ticker}-{year}-{c.get('concept')}-unreadable",
                            "type": "cross-source",
                            "company": ticker,
                            "title": "Le document de l'émetteur n'est pas lisible automatiquement",
                            "detail": (
                                f"{label}, exercice {year} : le libellé est présent dans le "
                                f"communiqué de {ticker} mais aucun montant lisible ne l'entoure "
                                f"(mise en page, image). Vérification manuelle nécessaire."
                            ),
                            "evidence": {
                                "report": f"data/cross-source/{ticker}.json",
                                "url": url,
                            },
                        })
    if SECOND_SOURCES.exists():
        ref = json.loads(SECOND_SOURCES.read_text())
        with_statements = set()
        if STATEMENTS.is_dir():
            with_statements = {d.name for d in STATEMENTS.iterdir() if d.is_dir()}
        manual = sorted(
            t for t, s in ref.get("issuers", {}).items()
            if s.get("status") == "manual" and t in with_statements
        )
        untracked = sorted(
            t for t, s in ref.get("issuers", {}).items()
            if s.get("status") == "untracked" and t in with_statements
        )
        if manual or untracked:
            parts = []
            if manual:
                parts.append(
                    "sites tracés mais non automatisables en l'état : "
                    + ", ".join(manual)
                )
            if untracked:
                parts.append(
                    "sites officiels pas encore identifiés : "
                    + ", ".join(untracked)
                )
            items.append({
                "id": "xsrc-coverage",
                "type": "cross-source",
                "company": None,
                "title": "Vérification sur le site de l'émetteur à faire à la main",
                "detail": (
                    "La 2e source (communiqué publié par l'émetteur lui-même) n'est pas "
                    "automatisée pour tous : "
                    + " ; ".join(parts)
                    + ". Un passage manuel ponctuel (comparer 2-3 chiffres sur le site "
                    "de la société) suffit à couvrir ces émetteurs."
                ),
                "evidence": {"report": "data/referential/second-sources.json"},
            })
    return items


def human_review_items() -> list[dict]:
    """Un item par émetteur extrait : l'état des réserves de vérification (P5)."""
    items: list[dict] = []
    for company in sorted(SPECS):
        years = company_years(company)
        if not years:
            continue
        total = sum(len(y.get("values", [])) for y in years.values())
        not_eval = sum(len(y.get("notEvaluated", [])) for y in years.values())
        verified = sum(
            1 for y in years.values()
            if isinstance(y.get("extraction", {}).get("verification"), dict)
            and y["extraction"]["verification"].get("status") == "human_verified"
        )
        years_str = ", ".join(str(y) for y in sorted(years))
        if verified == len(years):
            state = "toutes les extractions sont vérifiées humainement"
        elif verified:
            state = f"{verified}/{len(years)} exercices vérifiés humainement"
        else:
            state = "aucun exercice vérifié humainement — réserve « à vérifier avant de s'en servir »"
        items.append({
            "id": f"human-review-{company}",
            "type": "human-review",
            "company": company,
            "title": "Vérification humaine à échantillonner",
            "detail": (
                f"{company} — exercices {years_str} : {total} valeurs extraites "
                f"({not_eval} non évaluées, jamais devinées) ; {state}. "
                f"Une comparaison au hasard de quelques valeurs avec les PDF suffit à lever "
                f"le doute sur l'ensemble."
            ),
            "evidence": {
                "statements": f"data/statements/{company}/",
                "reports": f"data/extraction-reports/",
            },
        })
    return items


def build() -> dict:
    items = (
        crosscheck_items()
        + shares_items()
        + new_document_items()
        + cross_source_items()
        + human_review_items()
    )
    counts: dict[str, int] = {}
    for it in items:
        counts[it["type"]] = counts.get(it["type"], 0) + 1
    return {
        "generatedAt": datetime.now(timezone.utc).date().isoformat(),
        "counts": counts,
        "items": items,
    }


def write_if_changed(path: Path, payload: dict) -> bool:
    """Réécrit seulement si le contenu change (date de génération exclue) :
    la mise à jour quotidienne ne doit pas créer de commit de bruit."""
    payload = dict(payload)
    new_date = payload.pop("generatedAt", None)
    if path.exists():
        try:
            old = json.loads(path.read_text())
            old.pop("generatedAt", None)
            if old == payload:
                return False
        except json.JSONDecodeError:
            pass
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    return True


def main() -> None:
    queue = build()
    # Les deux copies sont toujours écrites (pas de court-circuit : si data/
    # change, la copie du site doit changer aussi).
    changed = write_if_changed(DATA_OUT, queue)
    changed = write_if_changed(SITE_OUT, queue) or changed
    total = len(queue["items"])
    state = "changée" if changed else "inchangée — pas de réécriture"
    print(f"file à vérifier : {total} items ({state} ; "
          f"{', '.join(f'{k}={v}' for k, v in sorted(queue['counts'].items())) or 'aucun'})")


if __name__ == "__main__":
    main()
