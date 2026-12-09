#!/usr/bin/env python3
"""Orchestrateur de mise à jour automatisée (P4, ADR-001 static-first).

Une commande, sans intervention humaine :
1. rafraîchit les catalogues officiels des émetteurs extraits (brvm.org) ;
2. acquiert les nouveaux documents (PDF locaux gitignorés + provenance sha256) ;
3. extrait les nouveaux exercices (FY >= MIN_YEAR) avec les specs existantes ;
4. applique le garde-fou de qualité : un exercice n'est publié que si chaque
   valeur est extraite en confiance « high » avec tous ses checks passés et un
   taux de concepts >= MIN_RATE — sinon il est retiré et atterrit dans la file
   « à vérifier » (aucune donnée douteuse n'atteint le site, jamais en silence) ;
5. recoupe inter-documents les émetteurs modifiés ;
6. vérifie les valeurs auprès des sites officiels des émetteurs (2e source —
   confirmation uniquement, jamais de correction silencieuse) ;
7. reconstruit la file « à vérifier » et le dataset du site.

Les fichiers de sortie ne sont réécrits que s'ils changent réellement
(la date de génération seule ne crée pas de commit).

Conçu pour GitHub Actions (update.yml) : échec réseau = échec du job (visible),
échec d'extraction = item dans la file (traité par un humain ou un agent).
"""

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATEMENTS = ROOT / "data" / "statements"
DOCUMENTS = ROOT / "data" / "documents"
PUBLICATIONS = ROOT / "data" / "publications"
ORIGINALS = ROOT / "pipeline" / "originals"

MIN_YEAR = 2023          # profondeur validée par le propriétaire (P3)
MIN_RATE = 0.6           # garde-fou : au moins 60 % des concepts extraits
DOC_TYPES = {"etats_financiers_annuels", "etats_financiers_synthese"}

sys.path.insert(0, str(ROOT / "pipeline"))
from acquire import acquire_from_catalogue, download  # noqa: E402
from geometry import SPECS  # noqa: E402


def log(msg: str) -> None:
    print(f"[update] {msg}", flush=True)


def write_if_changed(path: Path, payload: dict) -> bool:
    """Réécrit seulement si le contenu change (date de génération exclue)."""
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


def refresh_catalogue(company: str) -> None:
    """Seuls les 3 émetteurs core historiques sont dans CORE_SLUGS (--company) ;
    pour les autres, on réutilise le slug officiel du catalogue existant."""
    from catalogue import CORE_SLUGS

    if company in CORE_SLUGS:
        args = ["--company", company]
    else:
        slug = None
        catalogue = PUBLICATIONS / f"{company}.json"
        if catalogue.exists():
            try:
                slug = json.loads(catalogue.read_text()).get("slug")
            except json.JSONDecodeError:
                pass
        if not slug:
            log(f"catalogue {company} : slug officiel inconnu, rafraîchissement ignoré")
            return
        args = ["--slug", slug, "--ticker", company]
    r = subprocess.run(
        [sys.executable, str(ROOT / "pipeline" / "catalogue.py"), *args],
        capture_output=True, text=True, timeout=300,
    )
    if r.returncode != 0:
        log(f"catalogue {company} : ÉCHEC — {r.stderr.strip()[-200:]}")
    else:
        log(f"catalogue {company} : ok")


def statement_path(company: str, year: int) -> Path:
    return STATEMENTS / company / f"{year}.json"


def quality_gate(record: dict) -> tuple[bool, str]:
    """Garde-fou : n'autorise la publication que d'une extraction impeccable."""
    values = record.get("values", [])
    total = len(values) + len(record.get("notEvaluated", []))
    if not values or total == 0:
        return False, "aucune valeur extraite"
    if len(values) / total < MIN_RATE:
        return False, f"taux {len(values)}/{total} < {MIN_RATE:.0%}"
    low = [v["concept"] for v in values if (v.get("confidence") or {}).get("level") != "high"]
    if low:
        return False, f"confiance non « high » : {', '.join(low)}"
    failed = [
        f"{v['concept']}:{c['id']}"
        for v in values for c in v.get("checks", []) if not c.get("pass")
    ]
    if failed:
        return False, f"checks en échec : {', '.join(failed)}"
    return True, f"{len(values)}/{total} valeurs, confiance high, checks OK"


def extract_candidates() -> tuple[int, int]:
    """Extrait les documents FY récents sans extraction publiée. → (publiés, bloqués)."""
    published = blocked = 0
    for p in sorted(DOCUMENTS.glob("*.json")):
        doc = json.loads(p.read_text())
        company = doc.get("company")
        if company not in SPECS or doc.get("type") not in DOC_TYPES:
            continue
        period = doc.get("period") or {}
        if period.get("type") != "FY":
            continue
        year_str = period.get("end", "")[:4]
        if not year_str or int(year_str) < MIN_YEAR:
            continue
        year = int(year_str)
        if statement_path(company, year).exists():
            continue
        pdf = ORIGINALS / f"{doc['id']}.pdf"
        if not pdf.exists():
            # Téléchargement à la demande : la provenance (URL + sha256) suffit
            # à retélécharger le document sans état local.
            try:
                download(doc["url"], pdf)
                log(f"extraction {doc['id']} : PDF téléchargé")
            except Exception as exc:
                blocked += 1
                log(f"extraction {doc['id']} : téléchargement impossible — {exc}")
                continue
            import hashlib
            digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
            if digest != doc.get("sha256"):
                # Le document côté serveur diffère de la provenance committée :
                # on n'extrait pas un inconnu, l'écart reste dans la file.
                pdf.unlink()
                blocked += 1
                log(f"extraction {doc['id']} : SHA256 DIFFÉRENT du document acquis — "
                    f"le site a modifié le fichier, vérification humaine requise")
                continue
        r = subprocess.run(
            [sys.executable, str(ROOT / "pipeline" / "geometry.py"),
             "--pdf", str(pdf), "--doc-id", doc["id"],
             "--company", company, "--year", str(year)],
            capture_output=True, text=True, timeout=1800,
        )
        if r.returncode != 0:
            blocked += 1
            log(f"extraction {doc['id']} : ÉCHEC moteur — {r.stderr.strip()[-200:]}")
            continue
        record = json.loads(statement_path(company, year).read_text())
        ok, reason = quality_gate(record)
        if ok:
            published += 1
            log(f"extraction {doc['id']} : PUBLIÉE ({reason})")
        else:
            # Retirée avant publication : le rapport d'extraction et la
            # provenance restent ; la file « à vérifier » reprend le document.
            statement_path(company, year).unlink()
            blocked += 1
            log(f"extraction {doc['id']} : BLOQUÉE par le garde-fou ({reason})")
    return published, blocked


def run_crosschecks(companies: list[str]) -> None:
    from crosscheck import crosscheck_company, write_report
    for company in companies:
        years = {}
        for p in sorted((STATEMENTS / company).glob("*.json")):
            try:
                years[int(p.stem)] = json.loads(p.read_text())
            except (ValueError, json.JSONDecodeError):
                continue
        if len(years) < 2:
            continue
        matches, mismatches = write_report(company, crosscheck_company(company, years))
        log(f"crosscheck {company} : {matches} concordances, {mismatches} écart(s)")


def main() -> int:
    now = datetime.now(timezone.utc).date().isoformat()
    log(f"mise à jour automatisée — {now}")

    companies = sorted(d.name for d in STATEMENTS.iterdir() if d.is_dir()) if STATEMENTS.is_dir() else []
    if not companies:
        log("aucun émetteur extrait — rien à faire")
        return 1

    # 1. Catalogues officiels
    for company in companies:
        refresh_catalogue(company)

    # 2. Acquisition des nouveaux documents (idempotent : ne télécharge que le manquant)
    for company in companies:
        catalogue = PUBLICATIONS / f"{company}.json"
        if catalogue.exists():
            acquire_from_catalogue(catalogue, DOC_TYPES)

    # 3+4. Extraction des nouveaux exercices sous garde-fou
    published, blocked = extract_candidates()

    # 5. Recoupement inter-documents des émetteurs nouvellement extraits
    changed = sorted({
        json.loads(p.read_text())["company"]
        for p in STATEMENTS.glob("*/*.json")
        if json.loads(p.read_text()).get("extraction", {}).get("date") == now
    })
    if changed:
        run_crosschecks(changed)

    # 6. Vérification multi-sources (sites officiels des émetteurs) :
    # un échec réseau sur un site secondaire est journalisé, pas bloquant.
    import crosssource
    crosssource.run()

    # 7. File « à vérifier » + dataset (réécriture uniquement si changement réel)
    import verify_queue
    queue = verify_queue.build()
    q_changed = write_if_changed(ROOT / "data" / "verification-queue.json", queue)
    site_q_changed = write_if_changed(ROOT / "site" / "src" / "data" / "verify-queue.json", queue)
    log(f"file à vérifier : {len(queue['items'])} items ({'changée' if q_changed or site_q_changed else 'inchangée'})")

    r = subprocess.run([sys.executable, str(ROOT / "pipeline" / "build_dataset.py")])
    if r.returncode != 0:
        return r.returncode

    log(f"terminé : {published} exercice(s) publié(s), {blocked} bloqué(s) → file à vérifier")
    return 0


if __name__ == "__main__":
    sys.exit(main())
