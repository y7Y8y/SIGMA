import argparse
import csv
import hashlib
import json
import statistics
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORIGINALS = ROOT / "pipeline" / "originals" / "prices"
RAW = "https://raw.githubusercontent.com/balletyanick/brvm-data/main/scraper/actions.json"
CSV = "https://raw.githubusercontent.com/balletyanick/brvm-data/main/data/{t}/{t}.daily.csv"
WINDOW_SESSIONS = 63


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "SIGMA-private-analysis/0.1"})
    return urllib.request.urlopen(req, timeout=60).read()


def metrics_from_csv(text: str) -> dict:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    rows = []
    for line in lines[1:]:
        parts = line.split(",")
        if len(parts) < 6:
            continue
        date, _o, _h, _l, close, volume = parts[0], parts[1], parts[2], parts[3], parts[4], parts[5]
        try:
            rows.append((date, float(close), float(volume)))
        except ValueError:
            continue
    window = rows[-WINDOW_SESSIONS:]
    traded = [c * v for _d, c, v in window]
    zero_vol = sum(1 for v in (v for _d, _c, v in window) if v == 0)
    avg = statistics.mean(traded) if traded else 0.0
    median = statistics.median(traded) if traded else 0.0
    return {
        "lastSession": rows[-1][0] if rows else None,
        "sessions": len(rows),
        "windowSessions": len(window),
        "zeroVolumeSessions": zero_vol,
        "avgDailyTradedValueXOF": round(avg),
        "medianDailyTradedValueXOF": round(median),
    }


def metrics_from_bfin(courses: list[dict], seance_dates: list[str], tickers: list[tuple[str, int | None]]) -> list[dict]:
    """Mesure depuis la table officielle bfin.brvm.org (valeur échangée publiée
    par la cote, non recalculée — insensible aux ajustements de fractionnement)."""
    traded_by_ticker = {t: {} for t, _s in tickers}
    for r in courses:
        if r["ticker"] in traded_by_ticker:
            traded_by_ticker[r["ticker"]][r["date"]] = (
                int(r["volume"] or 0), int(r["valeur_echangee"] or 0),
            )
    window = seance_dates[-WINDOW_SESSIONS:]
    out = []
    for ticker, shares in tickers:
        rows = traded_by_ticker[ticker]
        traded = [rows.get(d, (0, 0))[1] for d in window]
        zero = sum(1 for d in window if rows.get(d, (0, 0))[0] == 0)
        present = [d for d in window if d in rows]
        out.append({
            "ticker": ticker,
            "sharesOutstanding": shares,
            "lastSession": present[-1] if present else None,
            "sessions": len(present),
            "windowSessions": len(window),
            "zeroVolumeSessions": zero,
            "avgDailyTradedValueXOF": round(statistics.mean(traded)) if traded else 0,
            "medianDailyTradedValueXOF": round(statistics.median(traded)) if traded else 0,
        })
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="Mesure de liquidité des titres BRVM.")
    ap.add_argument("--source", choices=["brvm-data", "bfin"], default="brvm-data",
                    help="brvm-data (agrégateur) ou bfin (officiel, data/market/bfin/courses.csv)")
    args = ap.parse_args()

    referential = json.loads((ROOT / "data" / "referential" / "companies.json").read_text())
    tickers = [(c["ticker"], c.get("sharesOutstanding")) for c in referential["companies"]]

    failures = []
    if args.source == "bfin":
        courses_path = ROOT / "data" / "market" / "bfin" / "courses.csv"
        with courses_path.open(newline="", encoding="utf-8") as f:
            courses = list(csv.DictReader(f))
        seance_dates = sorted({r["date"] for r in courses})
        out = metrics_from_bfin(courses, seance_dates, tickers)
        meta_source = {"name": "bfin.brvm.org (portail B-FIN, BRVM)", "authority": "official",
                       "url": "https://bfin.brvm.org/Activites_marche.aspx"}
        notes = [
            "Valeur échangée = donnée publiée par la cote (non recalculée Close × Volume) — insensible aux ajustements de fractionnement.",
            "Volume nul ou titre absent de la séance = séance sans transaction.",
            "Titres absents de toutes les séances de la fenêtre (SEMC, SICC, SVOC…) : dernière séance conservée, classement inactive attendu.",
            "Recoupement vs brvm-data : 1940/1980 clôtures identiques ; 40 écarts = SNTS avant le fractionnement 1→10 du 26/10/2026 (brvm-data ajuste l'historique, bfin publie les cours bruts).",
        ]
    else:
        actions = json.loads(fetch(RAW))["actions"]
        out, failures = [], []
        for ticker, shares in tickers:
            try:
                raw = fetch(CSV.format(t=ticker))
                (ORIGINALS / f"{ticker}.daily.csv").write_bytes(raw)
                m = metrics_from_csv(raw.decode("utf-8"))
            except Exception as e:  # noqa: BLE001
                failures.append({"ticker": ticker, "error": type(e).__name__})
                continue
            m["ticker"] = ticker
            m["sharesOutstanding"] = shares
            out.append(m)
        meta_source = {"name": "github.com/balletyanick/brvm-data (richbourse.com)", "authority": "aggregator"}
        notes = [
            "Moyenne et médiane sur les 63 dernières séances de valeur échangée (Close × Volume).",
            "Volume nul = séance sans transaction : la moyenne seule masque l'illiquidité.",
            "Réserves : source secondaire ; Split Sonatel 1→10 effectif 26/10/2026 (100 000 000 → 1 000 000 000 titres).",
        ]

    result = {
        "meta": {
            "date": datetime.now(timezone.utc).date().isoformat(),
            "source": meta_source,
            "windowSessions": WINDOW_SESSIONS,
            "tickers": len(out),
            "failures": failures,
            "notes": notes,
        },
        "stocks": out,
    }
    if args.source == "bfin":
        result["meta"]["coursesSha256"] = hashlib.sha256(courses_path.read_bytes()).hexdigest()

    dest = ROOT / "data" / "market" / "liquidity.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(f"{len(out)} titres mesurés ({args.source}), {len(failures)} échecs → {dest}")
    for s in sorted(out, key=lambda x: -x["medianDailyTradedValueXOF"])[:15]:
        print(f"  {s['ticker']:6s} médiane {s['medianDailyTradedValueXOF']:>15,.0f} XOF/jour (zéro-vol {s['zeroVolumeSessions']}/{s['windowSessions']}, dernière séance {s['lastSession']})")


if __name__ == "__main__":
    main()
