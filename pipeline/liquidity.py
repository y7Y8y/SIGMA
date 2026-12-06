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


def main() -> None:
    actions = json.loads(fetch(RAW))["actions"]
    tickers = sorted(actions)
    ORIGINALS.mkdir(parents=True, exist_ok=True)
    out = []
    failures = []
    for ticker in tickers:
        try:
            raw = fetch(CSV.format(t=ticker))
            (ORIGINALS / f"{ticker}.daily.csv").write_bytes(raw)
            m = metrics_from_csv(raw.decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            failures.append({"ticker": ticker, "error": type(e).__name__})
            continue
        out.append({"ticker": ticker, "sharesOutstanding": actions[ticker], **m})

    now = datetime.now(timezone.utc).date().isoformat()
    result = {
        "meta": {
            "date": now,
            "source": {"name": "github.com/balletyanick/brvm-data (richbourse.com)", "authority": "aggregator"},
            "windowSessions": WINDOW_SESSIONS,
            "tickers": len(out),
            "failures": failures,
            "notes": [
                "Moyenne et médiane sur les 63 dernières séances de valeur échangée (Close × Volume).",
                "Volume nul = séance sans transaction : la moyenne seule masque l'illiquidité.",
                "Réserve : source secondaire — recoupement officiel bfin.brvm.org à planifier (RISQ-006).",
                "Split Sonatel 1→10 effectif 26/10/2026 : 100 000 000 → 1 000 000 000 titres.",
            ],
        },
        "stocks": out,
    }
    dest = ROOT / "data" / "market" / "liquidity.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(f"{len(out)} titres mesurés, {len(failures)} échecs → {dest}")
    for s in sorted(out, key=lambda x: -x["avgDailyTradedValueXOF"])[:15]:
        print(f"  {s['ticker']:6s} {s['avgDailyTradedValueXOF']:>15,.0f} XOF/jour (médiane {s['medianDailyTradedValueXOF']:>14,.0f}, zéro-vol {s['zeroVolumeSessions']}/{s['windowSessions']})")


if __name__ == "__main__":
    main()
