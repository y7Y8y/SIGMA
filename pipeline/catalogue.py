"""Catalogue typé des publications BRVM par émetteur (pages officielles
`brvm.org/fr/rapports-societe-cotes/{slug}`).

Principe (ADR-003, ADR-001) :
- seules les pages officielles BRVM sont utilisées (aucun agrégateur, aucun scraping
  de tiers) ; chaque entrée conserve le titre brut du site, l'URL du PDF et la date
  de publication encodée dans le nom de fichier ;
- le type et la période sont déduits du titre publié par la BRVM ; un intitulé non
  reconnu est classé « autre » — jamais deviné ;
- les incohérences du site (titre d'un autre émetteur, fichier erratum) sont
  signalées dans `anomalies`, pas corrigées silencieusement.

Le catalogue est la brique du flux permanent : toute nouvelle publication
(semestrielle, trimestrielle, annuelle, dividende) apparaît ici typée.
"""

import argparse
import html
import json
import re
import time
import unicodedata
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

BASE = "https://www.brvm.org"
UA = "SIGMA-private-analysis/0.1"

CORE_SLUGS = {
    "SNTS": "sonatel",
    "ETIT": "ecobank-tg",
    "SLBC": "solibra",
}

# Désignations officielles de l'émetteur qui n'apparaissent ni dans le sigle du
# H1 ni dans le ticker : renommage (SDSC : Bolloré TL CI → Africa Global
# Logistics) ou dénomination sociale sans lien lexical avec le sigle
# (NSBC : NSIA Banque, SGBC : Société Générale). Sources : désignation publiée
# par bfin.brvm.org et libellé dominant des pages officielles BRVM.
ISSUER_ALIASES = {
    "SDSC": ["AFRICA GLOBAL LOGISTICS"],
    "NSBC": ["NSIA BANQUE"],
    "SGBC": ["SOCIETE GENERALE"],
    "BICB": ["BANQUE INTERNATIONALE POUR L'INDUSTRIE ET LE COMMERCE DU BENIN"],
    "ETIT": ["ECOBANK TRANSNATIONAL"],
}

RIGHTS = "usage privé d'analyse — référencer l'URL publique ; ne pas redistribuer le contenu des fichiers"

ROW_TITLE = re.compile(r"views-field-nothing[^>]*>\s*<strong>(.*?)</strong>", re.S)
ROW_PDF = re.compile(r'href="(https://www\.brvm\.org/sites/default/files/[^" ]+\.pdf)"', re.I)
FILE_DATE = re.compile(r"(\d{8})_-_", re.IGNORECASE)
PAGER_NEXT = 'class="pager-next"'
H1 = re.compile(r"<h1[^>]*>(.*?)</h1>", re.S)
TYPE_FACET = re.compile(r'field_type_rapport_tid=(\d+)">([^<]+)<')

ORDINALS = {"1": 1, "2": 2, "3": 3, "4": 4}

COUNTRY_CODES = {
    "bj": "benin", "bf": "burkina", "ci": "cote", "gn": "guinee",
    "ml": "mali", "ne": "niger", "sn": "senegal", "tg": "togo",
}


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", "replace")


def clean(text: str) -> str:
    text = html.unescape(text)
    text = re.sub(r"<[^>]+>", "", text)
    return re.sub(r"[\xa0\s]+", " ", text).strip()


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    return text.encode("ascii", "ignore").decode()


def _compact(text: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", text.upper())


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", _norm(text))


def _token_matches(ref: str, tokens: list[str]) -> bool:
    for tt in tokens:
        if tt.startswith(ref) or (len(tt) >= 2 and ref.startswith(tt)):
            return True
        if ref in COUNTRY_CODES and tt.startswith(COUNTRY_CODES[ref]):
            return True
    return False


def _alias_token_in(alias_token: str, tokens: list[str]) -> bool:
    for tt in tokens:
        if tt.startswith(alias_token) or alias_token in tt:
            return True
        if len(tt) >= 3 and alias_token.startswith(tt):
            return True
    return False


def matches_issuer(title: str, h1: str, ticker: str, aliases: list[str] = ()) -> bool:
    """Accepte les variantes de dénomination de l'émetteur : sigle court
    (ETI TOGO ≈ ticker ETIT), code pays (TG → TOGO), suffixes et graphies,
    dénominations officielles référencées (ISSUER_ALIASES).
    Un libellé d'un autre émetteur (ECOBANK CI, ECOBANK GROUP) reste une anomalie."""
    refs = [t for t in _tokens(h1) if len(t) >= 2]
    title_tokens = _tokens(title)
    if refs and all(_token_matches(rt, title_tokens) for rt in refs):
        return True
    ticker_compact = _compact(ticker)
    if len(ticker_compact) >= 4 and ticker_compact in _compact(title):
        return True
    for alias in aliases:
        alias_tokens = [t for t in _tokens(alias) if len(t) >= 3 and t not in COUNTRY_CODES.values()]
        if alias_tokens and all(_alias_token_in(at, title_tokens) for at in alias_tokens):
            return True
    return False


def body_of(title: str) -> str:
    """Titre sans le préfixe émetteur (« SOLIBRA CI : … » → « … »)."""
    return title.split(":", 1)[1].strip() if ":" in title else title


def classify(title: str) -> str:
    t = _norm(body_of(title))
    if "etats financiers de synth" in t:
        return "etats_financiers_synthese"
    if re.search(r"examen limit", t):
        return "rapport_audit"
    if t.startswith("rapport") and ("commissaires aux comptes" in t or "auditeurs" in t or "cac" in t):
        return "rapport_audit"
    if re.match(r"attest", t) and ("commissaires" in t or "cac" in t):
        return "rapport_audit"
    if re.search(r"^etats? financier", t) and ("trimestre" in t or "semestre" in t):
        return "etats_financiers_intermediaires"
    if "interm" in t and "financi" in t:
        return "etats_financiers_intermediaires"
    if "etats financiers" in t or re.search(r"^etats? financier", t) or "informations financi" in t or "financial statements" in t:
        return "etats_financiers_annuels"
    if re.search(r"resultat|financial results?", t):
        return "resultats_financiers"
    if "rapport rse" in t:
        return "rapport_rse"
    if "de gestion" in t and "rapport" in t:
        return "rapport_de_gestion"
    if re.search(r"trimestre|quarter", t) and ("activit" in t or t.startswith("rapport")):
        return "rapport_activites_trimestriel"
    if "semestr" in t and ("activit" in t or t.startswith("rapport") or re.match(r"\d\s*er\b", t)):
        return "rapport_activites_semestriel"
    if "rapport annuel" in t or ("activit" in t and ("exercice" in t or "annuel" in t)):
        return "rapport_activites_annuel"
    if re.search(r"^rapport financi", t):
        return "etats_financiers_annuels"
    return "autre"


def period_of(title: str) -> dict | None:
    t = title.lower()
    m = re.search(r"exercice\s+(\d{4})", t)
    if m:
        return {"type": "FY", "year": int(m.group(1))}
    m = re.search(r"(\d)(?:er|e|ème|eme)?\s*trimestre\s+(\d{4})", t)
    if m:
        return {"type": f"Q{ORDINALS[m.group(1)]}", "year": int(m.group(2))}
    m = re.search(r"(\d)(?:st|nd|rd|th)\s+quarter\s+(\d{4})", t)
    if m:
        return {"type": f"Q{ORDINALS[m.group(1)]}", "year": int(m.group(2))}
    m = re.search(r"(\d)(?:er|e|ème|eme)?\s*semestre\s+(\d{4})", t)
    if m:
        return {"type": f"H{ORDINALS[m.group(1)]}", "year": int(m.group(2))}
    return None


def parse_rows(html_page: str) -> list[dict]:
    rows = []
    for chunk in re.split(r"<tr[\s>]", html_page)[1:]:
        chunk = chunk.split("</tr>")[0]
        tm = ROW_TITLE.search(chunk)
        if not tm:
            continue
        fm = ROW_PDF.search(chunk)
        title = clean(tm.group(1))
        url = fm.group(1) if fm else None
        m = FILE_DATE.search(url or "")
        rows.append(
            {
                "title": title,
                "url": url,
                "publishedAt": (
                    f"{m.group(1)[:4]}-{m.group(1)[4:6]}-{m.group(1)[6:]}" if m else None
                ),
            }
        )
    return rows


def catalogue_slug(slug: str, ticker: str) -> dict:
    aliases = ISSUER_ALIASES.get(ticker, [])
    rows: list[dict] = []
    facets: dict[str, str] = {}
    seen_urls: set[str | None] = set()
    page = 0
    while True:
        html_page = fetch(f"{BASE}/fr/rapports-societe-cotes/{slug}?page={page}")
        if page == 0:
            facets = {tid: clean(label) for tid, label in TYPE_FACET.findall(html_page)}
        for row in parse_rows(html_page):
            key = (row["title"], row["url"])
            if key in seen_urls:
                continue
            seen_urls.add(key)
            row["type"] = classify(row["title"])
            row["period"] = period_of(row["title"])
            rows.append(row)
        if f'href="/fr/rapports-societe-cotes/{slug}?page={page + 1}"' not in html_page:
            break
        page += 1
        time.sleep(0.5)

    h1 = clean(H1.search(html_page).group(1)) if H1.search(html_page) else slug
    anomalies = []
    for row in rows:
        if not matches_issuer(row["title"], h1, ticker, aliases):
            prefix = re.split(r"\s*:\s*", row["title"], maxsplit=1)[0]
            anomalies.append(
                {"title": row["title"], "url": row["url"],
                 "issue": f"libellé « {prefix} » hors émetteur de la page ({h1})"}
            )
        if row["type"] == "autre":
            anomalies.append({"title": row["title"], "url": row["url"],
                              "issue": "type non reconnu — classé « autre » (titre brut conservé)"})

    return {
        "ticker": ticker,
        "slug": slug,
        "source": {"name": "www.brvm.org", "authority": "official",
                   "url": f"{BASE}/fr/rapports-societe-cotes/{slug}"},
        "fetchedAt": datetime.now(timezone.utc).date().isoformat(),
        "rights": RIGHTS,
        "typeFacets": facets,
        "issuerAliases": aliases,
        "count": len(rows),
        "anomalies": anomalies,
        # Ordre canonique : le site renvoie les lignes dans un ordre variable,
        # ce qui créerait un diff (et un commit) à chaque rafraîchissement.
        "publications": sorted(rows, key=lambda r: (r.get("publishedAt") or "", r.get("url") or "", r.get("title") or "")),
    }


def list_directory() -> list[dict]:
    emetteurs = []
    page = 0
    while True:
        html_page = fetch(f"{BASE}/fr/rapports-societes-cotees?page={page}")
        for code, slug, name in re.findall(
            r'field-code-emetteur[^>]*>\s*(\d+)\s*</td>.*?'
            r'href="/fr/rapports-societe-cotes/([^"]+)">([^<]+)</a>',
            html_page, re.S,
        ):
            emetteurs.append({"code": code, "slug": slug, "name": clean(name)})
        if f'href="/fr/rapports-societes-cotees?page={page + 1}"' not in html_page:
            break
        page += 1
        time.sleep(0.5)
    return emetteurs


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Catalogue typé des publications BRVM d'un émetteur (pages officielles)."
    )
    ap.add_argument("--company", help="ticker du registre core (ex. SNTS, ETIT, SLBC)")
    ap.add_argument("--slug", help="slug BRVM arbitraire (avec --ticker)")
    ap.add_argument("--ticker", help="étiquette ticker associée à --slug")
    ap.add_argument("--list", action="store_true",
                    help="lister l'annuaire officiel des émetteurs (code, slug, nom)")
    args = ap.parse_args()

    if args.list:
        for e in list_directory():
            print(f"{e['code']}\t{e['slug']}\t{e['name']}")
        return

    if args.slug and args.ticker:
        slug, ticker = args.slug, args.ticker
    elif args.company in CORE_SLUGS:
        ticker, slug = args.company, CORE_SLUGS[args.company]
    else:
        ap.error(f"société inconnue : {args.company!r} (connues : {', '.join(sorted(CORE_SLUGS))}) ou --slug/--ticker")

    data = catalogue_slug(slug, ticker)
    out = ROOT / "data" / "publications" / f"{ticker}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    # Pas de réécriture si seul fetchedAt change : la date seule ne justifie
    # pas un commit (mise à jour automatisée quotidienne, P4).
    try:
        old = json.loads(out.read_text())
        old_fetched = old.pop("fetchedAt", None)
        new = json.loads(json.dumps(data, ensure_ascii=False))
        new.pop("fetchedAt", None)
        if old == new:
            data["fetchedAt"] = old_fetched
    except (FileNotFoundError, json.JSONDecodeError):
        pass
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")

    types = {}
    for p in data["publications"]:
        types[p["type"]] = types.get(p["type"], 0) + 1
    print(
        f"catalogue {ticker} ({slug}) : {data['count']} publications — "
        + ", ".join(f"{k} {v}" for k, v in sorted(types.items()))
        + (f" ; {len(data['anomalies'])} anomalie(s)" if data["anomalies"] else "")
    )


if __name__ == "__main__":
    main()
