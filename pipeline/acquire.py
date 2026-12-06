import argparse
import hashlib
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def download(url: str, dest: Path) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "SIGMA-private-analysis/0.1"})
    data = urllib.request.urlopen(req, timeout=120).read()
    dest.write_bytes(data)
    return data


def main() -> None:
    ap = argparse.ArgumentParser(description="Acquiert un document et écrit sa provenance.")
    ap.add_argument("--url", required=True)
    ap.add_argument("--doc-id", required=True)
    ap.add_argument("--type", required=True)
    ap.add_argument("--company", required=True)
    ap.add_argument("--period-type", default="FY")
    ap.add_argument("--period-start", required=True)
    ap.add_argument("--period-end", required=True)
    ap.add_argument("--published-at", required=True)
    ap.add_argument("--language", default="fr")
    ap.add_argument("--suffix", default=".pdf")
    args = ap.parse_args()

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
