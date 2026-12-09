import argparse
import hashlib
import json
import re
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

UA = "SIGMA-private-analysis/0.1"
DEFAULT_TYPES = "etats_financiers_annuels,etats_financiers_synthese"

# Fin de période par type de période du catalogue (la catégorie du site BRVM
# n'est pas fiable : un rapport semestriel peut y être étiqueté « annuels »).
PERIOD_END = {"FY": "12-31", "H1": "06-30", "T1": "03-31", "T3": "09-30"}


def download(url: str, dest: Path) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    data = urllib.request.urlopen(req, timeout=120).read()
    dest.write_bytes(data)
    return data


def write_provenance(doc_id: str, pdf_type: str, company: str, period: dict,
                     url: str, data: bytes, published_at: str) -> Path:
    documents = ROOT / "data" / "documents"
    documents.mkdir(parents=True, exist_ok=True)
    provenance = {
        "id": doc_id,
        "type": pdf_type,
        "company": company,
        "period": period,
        "language": "fr",
        "format": "pdf",
        "url": url,
        "sha256": hashlib.sha256(data).hexdigest(),
        "sizeBytes": len(data),
        "publishedAt": published_at,
        "acquiredAt": datetime.now(timezone.utc).date().isoformat(),
        "rights": "usage privé d'analyse — redistribuer uniquement l'empreinte et l'URL, pas le contenu",
        "source": {"name": urllib.parse.urlsplit(url).netloc, "authority": "official"},
    }
    out = documents / f"{doc_id}.json"
    out.write_text(json.dumps(provenance, ensure_ascii=False, indent=2) + "\n")
    return out


def acquire_from_catalogue(path: Path, types: set[str]) -> None:
    catalogue = json.loads(path.read_text())
    ticker = catalogue["ticker"]
    originals = ROOT / "pipeline" / "originals"
    originals.mkdir(parents=True, exist_ok=True)
    done = skipped = failed = 0
    for row in catalogue["publications"]:
        if row["type"] not in types or not row["url"]:
            continue
        period = row["period"] or {}
        year = period.get("year")
        if year is None and row["publishedAt"]:
            year = int(row["publishedAt"][:4])
        if year is None:
            print(f"{ticker}: période indéterminée, ignoré — {row['title'][:60]}")
            skipped += 1
            continue
        part = re.search(r"partie\s*(\d+)", row["title"], re.I)
        # Type de période du catalogue, jamais une supposition : le site BRVM
        # classe parfois un rapport semestriel parmi les états annuels.
        ptype = (period.get("type") or "FY").upper()
        if ptype not in PERIOD_END:
            ptype = "FY"
        if ptype == "FY":
            base_id = f"{ticker}-FY{year}-FR" + (f"-P{part.group(1)}" if part else "")
        else:
            base_id = f"{ticker}-{ptype}-{year}-FR" + (f"-P{part.group(1)}" if part else "")
        doc_id = base_id
        suffix_idx = 0
        while True:
            existing = ROOT / "data" / "documents" / f"{doc_id}.json"
            if not existing.exists():
                break
            if json.loads(existing.read_text()).get("url") == row["url"]:
                doc_id = None
                break
            suffix_idx += 1
            doc_id = f"{base_id}-{chr(64 + suffix_idx)}"
        if doc_id is None:
            skipped += 1
            continue
        period_out = {"type": ptype,
                      "start": f"{year}-01-01",
                      "end": f"{year}-{PERIOD_END[ptype]}"}
        try:
            data = download(row["url"], originals / f"{doc_id}.pdf")
        except Exception as exc:
            print(f"{ticker}: ÉCHEC {doc_id} — {exc}")
            failed += 1
            time.sleep(1)
            continue
        write_provenance(doc_id, row["type"], ticker, period_out, row["url"],
                         data, row["publishedAt"] or "")
        done += 1
        print(f"{doc_id}: {len(data)} octets")
        time.sleep(0.3)
    print(f"{ticker}: {done} acquis, {skipped} déjà présents/ignorés, {failed} échec(s)")


def main() -> None:
    ap = argparse.ArgumentParser(description="Acquiert un document et écrit sa provenance.")
    ap.add_argument("--from-catalogue", help="acquiert en lot depuis un catalogue (data/publications/TICKER.json)")
    ap.add_argument("--types", default=DEFAULT_TYPES,
                    help=f"types de publications à acquérir (défaut : {DEFAULT_TYPES})")
    ap.add_argument("--url")
    ap.add_argument("--doc-id")
    ap.add_argument("--type")
    ap.add_argument("--company")
    ap.add_argument("--period-type", default="FY")
    ap.add_argument("--period-start")
    ap.add_argument("--period-end")
    ap.add_argument("--published-at")
    ap.add_argument("--language", default="fr")
    ap.add_argument("--suffix", default=".pdf")
    args = ap.parse_args()

    if args.from_catalogue:
        acquire_from_catalogue(Path(args.from_catalogue), set(args.types.split(",")))
        return

    if not args.url:
        ap.error("--url est requis (ou --from-catalogue)")

    originals = ROOT / "pipeline" / "originals"
    originals.mkdir(parents=True, exist_ok=True)
    dest = originals / f"{args.doc_id}{args.suffix}"
    data = download(args.url, dest)
    sha256 = hashlib.sha256(data).hexdigest()

    documents = ROOT / "data" / "documents"
    documents.mkdir(parents=True, exist_ok=True)
    provenance = {
        "id": args.doc_id,
        "type": args.type,
        "company": args.company,
        "period": {"start": args.period_start, "end": args.period_end, "type": args.period_type},
        "language": args.language,
        "format": args.suffix.lstrip("."),
        "url": args.url,
        "sha256": sha256,
        "sizeBytes": len(data),
        "publishedAt": args.published_at,
        "acquiredAt": datetime.now(timezone.utc).date().isoformat(),
        "rights": "usage privé d'analyse — redistribuer uniquement l'empreinte et l'URL, pas le contenu",
        "source": {"name": urllib.parse.urlsplit(args.url).netloc, "authority": "official"},
    }
    out = documents / f"{args.doc_id}.json"
    out.write_text(json.dumps(provenance, ensure_ascii=False, indent=2) + "\n")
    print(f"{dest} — {len(data)} octets — sha256 {sha256}")
    print(f"provenance : {out}")


if __name__ == "__main__":
    import urllib.parse

    main()
