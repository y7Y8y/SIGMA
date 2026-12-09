#!/usr/bin/env python3
"""Vérification multi-sources : la 2e source est le site officiel de l'émetteur.

Pour chaque émetteur marqué « automated » dans data/referential/second-sources.json :
1. lit la page listant les publications de l'émetteur ;
2. sélectionne les documents de résultats annuels (année >= MIN_YEAR dans le nom
   de fichier, périodes intermédiaires S1/T1/T3 exclues) ;
3. télécharge le PDF (avec empreinte sha256 enregistrée — ADR-003) ;
4. cherche dans le texte nos concepts étiquetés (ex. « chiffre d'affaires
   consolidé ») et les montants monétaires qui les entourent ;
5. CONFIRME ou non nos valeurs extraites du document BRVM.

La 2e source sert à confirmer, jamais à corriger : aucune valeur du site
n'est modifiée ici. Un écart atterrit dans la file « à vérifier » (règle
« jamais deviné », registre RISQ-002).

Sortie : data/cross-source/{TICKER}.json (réécrit seulement si changement réel).

Recherche de valeur : on collecte TOUS les montants monétaires autour du
libellé (fenêtre de texte) et on teste si NOTRE valeur en fait partie (à la
tolérance près). Cela évite de « choisir » le mauvais nombre quand une phrase
contient plusieurs montants (ex. « s'établit à 97,8 contre 91,0 ») : la
question posée au document de l'émetteur est « notre chiffre s'y trouve-t-il ? »,
pas « quel est le bon chiffre ? ».

Échec réseau sur un site secondaire : journalisé, ne bloque pas la mise à jour
(le site principal brvm.org reste la voie d'acquisition).
"""

import argparse
import hashlib
import json
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
REFERENTIAL = ROOT / "data" / "referential" / "second-sources.json"
STATEMENTS = ROOT / "data" / "statements"
OUT_DIR = ROOT / "data" / "cross-source"

# Profondeur d'historique validée par le propriétaire (P3) : FY2023 suffit.
MIN_YEAR = 2023

# Unité commune de comparaison : milliards de FCFA (Md XOF).
UNIT = "Md XOF"
# Tolérance : demi-précision imprimée (0,05 Md) ou 0,05 % de la valeur,
# afin d'absorber l'arrondi « 2 514 » pour 2 514,388.
TOL_ABS = 0.05
TOL_REL = 0.0005

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")
TIMEOUT = 60

# Montants monétaires : « 1 084,1 Milliards FCFA », « 2 514 milliards de FCFA »,
# « 38,1 milliards XOF » — séparateur de milliers espace/insécable, virgule décimale.
AMOUNT_RE = re.compile(
    r"(\d{1,3}(?:[ \u00a0\u202f]\d{3})*(?:[.,]\d+)?)\s*"
    r"(milliards?|millions?|Md|mn)\s*(?:de\s+)?(?:FCFA|XOF|f\s?cfa)",
    re.I,
)
# Périodes intermédiaires à exclure de la sélection de documents.
PERIOD_EXCLUDE_RE = re.compile(r"S1|T1|T3|trimestre|semestre|notation", re.I)

# Checks automatisés, par émetteur. concept = clé des valeurs de nos statements ;
# keyword = libellé cherché dans le texte de l'émetteur ; ours_scale convertit
# notre valeur en Md XOF ; label = libellé humain (file « à vérifier », site).
CHECKS = {
    "ORAC": {
        "listing": "https://groupe.orange.ci/fr/investisseurs.html",
        "label": "Orange Côte d'Ivoire",
        "concepts": [
            {"concept": "revenue",
             "keyword": r"chiffre\s+d['’']affaires\s+consolid[eé]",
             "ours_scale": 1.0,
             "label": "Chiffre d'affaires consolidé"},
            {"concept": "net_income_consolidated",
             "keyword": r"r[ée]sultat\s+net\s+consolid[eé]",
             "ours_scale": 1.0,
             "label": "Résultat net consolidé"},
        ],
    },
    "NSBC": {
        "listing": "https://www.nsiabanque.ci/investisseurs/nos-publications/resultats/",
        "label": "NSIA Banque Côte d'Ivoire",
        # Documents annuels : résultats / états financiers / communiqué financier,
        # avec l'exercice dans le nom de fichier ; S1/T1/T3 exclus ci-dessus.
        "include": re.compile(r"r[ée]sultat|[ée]tats|communiqu", re.I),
        "concepts": [
            {"concept": "revenue",  # PNB stocké sous « revenue » dans nos statements
             "keyword": r"produit\s+net\s+bancaire",
             "ours_scale": 0.001,  # nos valeurs en M XOF -> Md
             "label": "Produit net bancaire"},
            {"concept": "net_income",
             "keyword": r"r[ée]sultat\s+net",
             "ours_scale": 0.001,
             "label": "Résultat net"},
            {"concept": "total_assets",
             "keyword": r"bilan",
             "ours_scale": 0.001,
             "label": "Total bilan"},
        ],
    },
}


def log(msg: str) -> None:
    print(f"[crosssource] {msg}", flush=True)


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return r.read()


def to_md(amount: str, unit_word: str) -> float:
    """« 1 084,1 » + « milliards » -> 1084.1 Md XOF ; « millions » -> / 1000."""
    val = float(amount.replace("\u00a0", " ").replace("\u202f", " ")
                .replace(" ", "").replace(",", "."))
    if unit_word.lower().startswith("millions"):
        return val / 1000.0
    return val  # milliards


def amounts_near(text: str, keyword: re.Pattern, span: int = 250) -> list[float]:
    """Tous les montants monétaires dans une fenêtre autour de chaque occurrence
    du libellé (avant : 120 caractères, après : `span`)."""
    out: list[float] = []
    for m in keyword.finditer(text):
        window = text[max(0, m.start() - 120): m.end() + span]
        for a in AMOUNT_RE.finditer(window):
            try:
                out.append(to_md(a.group(1), a.group(2)))
            except ValueError:
                continue
    return out


def comparable(ours: float, theirs: list[float]) -> tuple[bool, float | None]:
    """Notre valeur figure-t-elle (à tolérance près) parmi les montants lus ?"""
    tol = max(TOL_ABS, abs(ours) * TOL_REL)
    for t in theirs:
        if abs(ours - t) <= tol:
            return True, t
    return False, None


def select_documents(html: str, base_url: str, cfg: dict) -> dict[int, dict]:
    """PDFs de résultats annuels par exercice (premier lien par année)."""
    years: dict[int, dict] = {}
    for href in re.findall(r'href="([^"]+\.pdf)"', html, re.I):
        name = urllib.parse.unquote(href.rsplit("/", 1)[-1])
        found = re.findall(r"(?:19|20)\d{2}", name)
        if not found:
            continue
        year = int(found[0])
        if year < MIN_YEAR or PERIOD_EXCLUDE_RE.search(name):
            continue
        if "include" in cfg and not cfg["include"].search(name):
            continue
        url = urllib.parse.urljoin(base_url, href)
        years.setdefault(year, {"url": url, "name": name})
    return years


def ours_values(ticker: str, year: int) -> dict[str, tuple[float, str]]:
    path = STATEMENTS / ticker / f"{year}.json"
    if not path.exists():
        return {}
    try:
        record = json.loads(path.read_text())
    except json.JSONDecodeError:
        return {}
    return {
        v["concept"]: (float(v["value"]), v.get("unit") or UNIT)
        for v in record.get("values", [])
        if isinstance(v.get("value"), (int, float))
    }


def check_ticker(ticker: str, cfg: dict) -> dict:
    now = datetime.now(timezone.utc).date().isoformat()
    out: dict = {
        "generatedAt": now,
        "issuer": ticker,
        "source": {
            "name": cfg["label"],
            "listing": cfg["listing"],
            "method": "confirmation dans les communiqués officiels de l'émetteur",
        },
        "years": [],
        "uncoveredYears": [],
    }
    html = fetch(cfg["listing"]).decode("utf-8", "replace")
    docs = select_documents(html, cfg["listing"], cfg)
    log(f"{ticker} : {len(docs)} document(s) annuel(s) candidat(s) >= {MIN_YEAR}")

    stmt_dir = STATEMENTS / ticker
    for path in sorted(stmt_dir.glob("*.json")) if stmt_dir.is_dir() else []:
        try:
            year = int(path.stem)
        except ValueError:
            continue
        if year < MIN_YEAR:
            continue
        if year not in docs:
            out["uncoveredYears"].append(year)
            continue
        doc = docs[year]
        pdf = fetch(doc["url"])
        sha = hashlib.sha256(pdf).hexdigest()
        text = "\n".join(page.get_text() for page in pymupdf.open(stream=pdf, filetype="pdf"))
        values = ours_values(ticker, year)
        concepts = []
        for spec in cfg["concepts"]:
            concept = spec["concept"]
            if concept not in values:
                continue  # pas extrait chez nous : rien à confirmer
            ours = values[concept][0]
            ours_md = ours * spec["ours_scale"]
            keyword = re.compile(spec["keyword"], re.I)
            if not keyword.search(text):
                concepts.append({
                    "concept": concept, "label": spec["label"],
                    "status": "absent",
                    "detail": "libellé introuvable dans le document de l'émetteur",
                })
                continue
            theirs = amounts_near(text, keyword)
            ok, matched = comparable(ours_md, theirs)
            if ok:
                concepts.append({
                    "concept": concept, "label": spec["label"],
                    "ours": round(ours_md, 3), "theirs": round(matched, 3),
                    "unit": UNIT, "status": "confirm",
                })
            elif not theirs:
                concepts.append({
                    "concept": concept, "label": spec["label"],
                    "status": "illisible",
                    "detail": "libellé présent mais aucun montant monétaire lisible autour",
                })
            else:
                concepts.append({
                    "concept": concept, "label": spec["label"],
                    "ours": round(ours_md, 3), "theirs": [round(t, 3) for t in theirs],
                    "unit": UNIT, "status": "ecart",
                    "detail": "notre valeur ne figure pas parmi les montants du document",
                })
        out["years"].append({
            "year": year,
            "document": {"url": doc["url"], "name": doc["name"], "sha256": sha},
            "concepts": concepts,
        })
    out["uncoveredYears"].sort()
    return out


def write_if_changed(path: Path, payload: dict) -> bool:
    payload = dict(payload)
    payload.pop("generatedAt", None)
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


def run(tickers: list[str] | None = None) -> None:
    if not REFERENTIAL.exists():
        log("référentiel second-sources.json absent — rien à faire")
        return
    ref = json.loads(REFERENTIAL.read_text())
    targets = tickers or [t for t, s in ref["issuers"].items() if s.get("status") == "automated"]
    for ticker in sorted(targets):
        cfg = CHECKS.get(ticker)
        if not cfg:
            log(f"{ticker} : marqué « automated » sans configuration de check — ignoré")
            continue
        try:
            report = check_ticker(ticker, cfg)
        except Exception as exc:  # site secondaire indisponible : visible, non bloquant
            log(f"{ticker} : ÉCHEC ({type(exc).__name__}: {exc}) — vérification reportée")
            continue
        changed = write_if_changed(OUT_DIR / f"{ticker}.json", report)
        counts: dict[str, int] = {}
        for y in report["years"]:
            for c in y["concepts"]:
                counts[c["status"]] = counts.get(c["status"], 0) + 1
        summary = ", ".join(f"{k}={v}" for k, v in sorted(counts.items())) or "aucun concept comparable"
        log(f"{ticker} : {summary} ({'mis à jour' if changed else 'inchangé'})")


def main() -> int:
    ap = argparse.ArgumentParser(description="Vérification multi-sources (site de l'émetteur)")
    ap.add_argument("--ticker", action="append", help="émetteur précis (répétable)")
    args = ap.parse_args()
    run(args.ticker)
    return 0


if __name__ == "__main__":
    sys.exit(main())
