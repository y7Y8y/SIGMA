import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from pypdf import PdfReader

from parse import ConceptSpec

ROOT = Path(__file__).resolve().parent.parent

CONCEPTS = [
    ConceptSpec(
        id="SNTS-revenue-2025",
        concept="revenue",
        kind="statement",
        pattern=r"^Chiffre d'affaires\s+([\d ()]+)$",
        unit="M XOF",
    ),
    ConceptSpec(
        id="SNTS-operating-result-2025",
        concept="operating_result",
        kind="statement",
        pattern=r"^Résultat d'exploitation\s+([\d ()]+)$",
        unit="M XOF",
    ),
    ConceptSpec(
        id="SNTS-net-income-consolidated-2025",
        concept="net_income_consolidated",
        kind="statement",
        pattern=r"^Résultat net de l'ensemble consolidé\s+([\d ()]+)$",
        unit="M XOF",
    ),
    ConceptSpec(
        id="SNTS-net-income-parent-2025",
        concept="net_income_parent",
        kind="statement",
        pattern=r"^Résultat net attribuable aux propriétaires de la maison mère\s+([\d ()]+)$",
        unit="M XOF",
    ),
    ConceptSpec(
        id="SNTS-eps-basic-2025",
        concept="earnings_per_share_basic",
        kind="statement",
        pattern=r"-\s*de base\s+([\d ()]+)",
        unit="XOF/share",
    ),
    ConceptSpec(
        id="SNTS-equity-total-2025",
        concept="equity_total",
        kind="statement",
        pattern=r"^Total capitaux propres\s+([\d ()]+)$",
        unit="M XOF",
    ),
    ConceptSpec(
        id="SNTS-equity-parent-2025",
        concept="equity_parent",
        kind="statement",
        pattern=r"^Capitaux propres attribuables aux propriétaires de la société mère\s+([\d ()]+)$",
        unit="M XOF",
    ),
    ConceptSpec(
        id="SNTS-total-assets-2025",
        concept="total_assets",
        kind="statement",
        pattern=r"^Total du passif et des capitaux propres\s+([\d ()]+)$",
        unit="M XOF",
    ),
    ConceptSpec(
        id="SNTS-capital-2025",
        concept="share_capital",
        kind="statement",
        pattern=r"^Capital social\s+([\d ()]+)",
        unit="M XOF",
    ),
    ConceptSpec(
        id="SNTS-dps-gross-proposed-2025",
        concept="dividend_per_share_gross_proposed",
        kind="prose",
        pattern=r"fixer à ([\d.]+) FCFA le dividende brut",
        unit="XOF/share",
    ),
    ConceptSpec(
        id="SNTS-dps-net-proposed-2025",
        concept="dividend_per_share_net_proposed",
        kind="prose",
        pattern=r"dividende net\s+de ([\d.]+) FCFA",
        unit="XOF/share",
    ),
]


def main() -> None:
    ap = argparse.ArgumentParser(description="Extrait les concepts définis d'un PDF et mesure le taux d'extraction.")
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--doc-id", required=True)
    ap.add_argument("--company", required=True)
    ap.add_argument("--year", type=int, required=True)
    ap.add_argument("--source-name", required=True)
    ap.add_argument("--published-at", required=True)
    args = ap.parse_args()

    reader = PdfReader(args.pdf)
    pages_text = [(i, page.extract_text() or "") for i, page in enumerate(reader.pages)]

    extracted = []
    for spec in CONCEPTS:
        result = spec.extract(pages_text)
        if result:
            extracted.append(result)

    found = len(extracted)
    total = len(CONCEPTS)
    rate = found / total * 100

    now = datetime.now(timezone.utc).date().isoformat()
    record = {
        "company": args.company,
        "year": args.year,
        "period": {"start": f"{args.year}-01-01", "end": f"{args.year}-12-31", "type": "FY"},
        "document": args.doc_id,
        "extraction": {
            "tool": "pipeline/extract.py",
            "date": now,
            "rate": f"{rate:.0f}%",
            "found": found,
            "total": total,
            "verification": "agent_extracted — réserve : vérification humaine contre le PDF requise (ADR-003)",
        },
        "values": extracted,
    }
    out_dir = ROOT / "data" / "statements" / args.company
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{args.year}.json"
    out.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n")

    report = ROOT / "data" / "extraction-reports" / f"{args.doc_id}.md"
    report.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        f"# Rapport d'extraction — {args.doc_id}",
        "",
        f"Date : {now} — outil : `pipeline/extract.py` — **taux : {rate:.0f}% ({found}/{total})**",
        "",
        "| Concept | Valeur extraite | Unité | Page | Verdict |",
        "|---|---|---|---|---|",
    ]
    for spec in CONCEPTS:
        hit = next((e for e in extracted if e["id"] == spec.id), None)
        if hit:
            lines.append(f"| {spec.concept} | `{hit['value']}` | {hit['unit']} | p.{hit['sourceRef']['page']} | ✅ |")
        else:
            lines.append(f"| {spec.concept} | — | {spec.unit} | ? | ❌ non trouvé |")
    lines += [
        "",
        "## Vérification humaine",
        "",
        f"Ouvrir le PDF original ({args.doc_id}, empreinte dans `data/documents/{args.doc_id}.json`) et vérifier les valeurs ci-dessus. Toute valeur vérifiée peut être requalifiée en enlevant la réserve.",
        "",
        "Convention : « Page » = position dans la visionneuse PDF (base 1) ; le numéro imprimé du document peut différer (couverture non numérotée).",
    ]
    report.write_text("\n".join(lines) + "\n")

    print(f"taux d'extraction : {rate:.0f}% ({found}/{total})")
    print(f"valeurs : {out}")
    print(f"rapport : {report}")


if __name__ == "__main__":
    main()
