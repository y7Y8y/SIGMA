"""Acquisition officielle des cours BRVM depuis bfin.brvm.org (portail B-FIN).

Recoupement prévu par RISQ-006 : le portail officiel publie, pour chaque journée
de cotation, la table des titres (cours précédent, cours de clôture, volume,
nombre de transactions, valeur échangée) et les indices. La navigation par date
est un postback ASP.NET (champ `ctl00$Main$DropDownList1`) — aucun scraping de
tiers, aucune API non officielle.

Sorties :
- data/market/bfin/courses.csv   (date, ticker, designation, pays, cours_precedent,
  cours_cloture, volume, transactions, valeur_echangee) — un upsert par (date, ticker) ;
- data/market/bfin/indices.csv   (date, indice, fermeture, variation, variation_pct) ;
- data/market/bfin/meta.json     (provenance, fenêtre couverte, empreintes, recoupement).

Usage :
  python3 pipeline/market.py --last 70          # les 70 dernières séances
  python3 pipeline/market.py --last 70 --crosscheck  # + recoupement brvm-data
"""

import argparse
import csv
import html
import hashlib
import json
import re
import time
import urllib.parse
import urllib.request
import http.cookiejar
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "market" / "bfin"
PRICES_ORIGINALS = ROOT / "pipeline" / "originals" / "prices"

BASE = "https://bfin.brvm.org/Activites_marche.aspx"
UA = "SIGMA-private-analysis/0.1"
SLEEP_S = 0.3
COLUMNS = ["date", "ticker", "designation", "pays", "cours_precedent",
           "cours_cloture", "volume", "transactions", "valeur_echangee"]


def _opener():
    cj = http.cookiejar.CookieJar()
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))


def _get(opener, url, data=None, tries=3):
    for attempt in range(tries):
        try:
            req = urllib.request.Request(
                url, data=data, headers={"User-Agent": UA}
            )
            return opener.open(req, timeout=90).read().decode("utf-8", "replace")
        except Exception:
            if attempt == tries - 1:
                raise
            time.sleep(3)
    raise RuntimeError("unreachable")


def _form_fields(html_page: str) -> dict:
    data = {}
    for tag in re.findall(r"<input[^>]*>", html_page):
        name = re.search(r'name="([^"]*)"', tag)
        if not name:
            continue
        val = re.search(r'value="([^"]*)"', tag)
        if val or ('type="image"' not in tag and 'type="submit"' not in tag):
            data[name.group(1)] = val.group(1) if val else ""
    return data


def _cells(row_html: str) -> list[str]:
    raw = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row_html, re.S)
    cells = []
    for c in raw:
        c = html.unescape(re.sub(r"<[^>]+>", "", c))
        c = c.replace("\xa0", " ").strip()
        cells.append(c)
    return cells


def _num(text: str):
    t = (text or "").replace("\xa0", " ").strip()
    if not t:
        return None
    return int(t.replace(" ", ""))


def _fnum(text: str):
    t = (text or "").replace("\xa0", " ").strip()
    if not t:
        return None
    return float(t.replace(" ", "").replace(",", "."))


def parse_page(html_page: str) -> tuple[str, list[dict], list[dict]]:
    """Retourne (date_séance AAAA-MM-JJ, lignes titres, lignes indices)."""
    date_m = re.search(
        r'<option selected="selected" value="(\d{4})(\d{2})(\d{2})"',
        html_page,
    )
    if not date_m:
        raise ValueError("date de séance introuvable")
    date = f"{date_m.group(1)}-{date_m.group(2)}-{date_m.group(3)}"

    body = re.sub(r"<script.*?</script>", "", html_page, flags=re.S)
    stocks, indices = [], []
    for chunk in re.split(r"<tr[\s>]", body)[1:]:
        chunk = chunk.split("</tr>")[0]
        cells = _cells(chunk)
        second = cells[1] if len(cells) > 1 else ""
        if re.match(r"^BRVM", second) and len(cells) >= 5:
            indices.append({
                "date": date, "indice": second,
                "fermeture": _fnum(cells[2]),
                "variation": _fnum(cells[3]),
                "variation_pct": _fnum(cells[4]),
            })
            continue
        if len(cells) >= 9 and re.fullmatch(r"[A-Z0-9]{3,6}", cells[1] or ""):
            stocks.append({
                "date": date, "ticker": cells[1],
                "designation": cells[2] or None,
                "pays": cells[3] or None,
                "cours_precedent": _num(cells[4]),
                "cours_cloture": _num(cells[5]),
                "volume": _num(cells[6]) or 0,
                "transactions": _num(cells[7]) or 0,
                "valeur_echangee": _num(cells[8]) or 0,
            })
    return date, stocks, indices


def fetch_dates(opener) -> list[str]:
    html_page = _get(opener, BASE)
    dates = re.findall(r'<option[^>]*value="(\d{8})"', html_page)
    return [f"{d[:4]}-{d[4:6]}-{d[6:]}" for d in dates]


def fetch_seance(opener, date: str, fields: dict) -> tuple[list[dict], list[dict]]:
    data = dict(fields)
    data["ctl00$Main$DropDownList1"] = date.replace("-", "")
    data["__EVENTTARGET"] = "ctl00$Main$DropDownList1"
    data["__EVENTARGUMENT"] = ""
    html_page = _get(opener, BASE, urllib.parse.urlencode(data).encode())
    _seance_date, stocks, indices = parse_page(html_page)
    return stocks, indices


def csv_rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: list[dict], columns: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def crosscheck(rows: list[dict]) -> dict:
    """Compare les clôtures officielles aux CSV brvm-data sur les dates communes."""
    by_ticker = {}
    for r in rows:
        by_ticker.setdefault(r["ticker"], []).append(r)
    checked, matches, mismatches, missing_local = 0, 0, [], 0
    for ticker, trs in sorted(by_ticker.items()):
        path = PRICES_ORIGINALS / f"{ticker}.daily.csv"
        if not path.exists():
            missing_local += len(trs)
            continue
        local = {}
        for line in path.read_text().splitlines()[1:]:
            parts = line.split(",")
            if len(parts) >= 6:
                local[parts[0]] = parts[4]
        for r in trs:
            local_close = local.get(r["date"])
            if local_close is None:
                missing_local += 1
                continue
            checked += 1
            bfin_close = float(r["cours_cloture"])
            if abs(float(local_close) - bfin_close) < 1e-9:
                matches += 1
            else:
                mismatches.append({
                    "ticker": ticker, "date": r["date"],
                    "bfin": bfin_close, "brvm_data": float(local_close),
                })
    return {"checked": checked, "matches": matches,
            "mismatches": mismatches[:50], "mismatchCount": len(mismatches),
            "missingLocalCsv": missing_local}


def main() -> None:
    ap = argparse.ArgumentParser(description="Acquisition officielle bfin.brvm.org.")
    ap.add_argument("--last", type=int, default=70,
                    help="nombre de séances récentes à acquérir (0 = toutes)")
    ap.add_argument("--crosscheck", action="store_true",
                    help="recouper les clôtures avec les CSV brvm-data locaux")
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    opener = _opener()

    dates = fetch_dates(opener)
    wanted = dates if args.last == 0 else dates[: args.last]

    fields = _form_fields(_get(opener, BASE))
    existing = {(r["date"], r["ticker"]): r for r in csv_rows(OUT / "courses.csv")}
    existing_idx = {(r["date"], r["indice"]): r for r in csv_rows(OUT / "indices.csv")}
    meta_path = OUT / "meta.json"
    meta = json.loads(meta_path.read_text())["meta"] if meta_path.exists() else {}

    def flush():
        courses = sorted(existing.values(), key=lambda r: (r["date"], r["ticker"]))
        idx_rows = sorted(existing_idx.values(), key=lambda r: (r["date"], r["indice"]))
        write_csv(OUT / "courses.csv", courses, COLUMNS)
        write_csv(OUT / "indices.csv", idx_rows,
                  ["date", "indice", "fermeture", "variation", "variation_pct"])
        return courses, idx_rows

    have_courses = {r["date"] for r in existing.values()}
    have_indices = {r["date"] for r in existing_idx.values()}
    done = have_courses & have_indices
    fetched = 0
    for date in wanted:
        if date in done:
            continue
        t0 = time.time()
        try:
            stocks, indices = fetch_seance(opener, date, fields)
        except Exception as e:  # noqa: BLE001
            print(f"séance {date} : ÉCHEC {type(e).__name__}: {e}")
            time.sleep(SLEEP_S)
            continue
        print(f"séance {date} : {len(stocks)} titres, {len(indices)} indices "
              f"({time.time() - t0:.1f} s)")
        for s in stocks:
            existing[(s["date"], s["ticker"])] = s
        for i in indices:
            existing_idx[(i["date"], i["indice"])] = i
        done.add(date)
        fetched += 1
        have_courses.add(date)
        have_indices.add(date)
        if fetched % 10 == 0:
            flush()
        time.sleep(SLEEP_S)

    courses, idx_rows = flush()

    result = {
        "meta": {
            "date": datetime.now(timezone.utc).date().isoformat(),
            "sessionsDone": sorted(done),
            "source": {"name": "bfin.brvm.org (portail B-FIN, BRVM)", "authority": "official",
                       "url": BASE},
            "rights": "usage privé d'analyse — référencer la source ; ne pas redistribuer",
            "sessionsFetched": fetched,
            "sessionsCovered": len({r['date'] for r in courses}),
            "firstDate": min(r["date"] for r in courses) if courses else None,
            "lastDate": max(r["date"] for r in courses) if courses else None,
            "coursesSha256": hashlib.sha256((OUT / "courses.csv").read_bytes()).hexdigest(),
            "rows": len(courses),
        }
    }
    if args.crosscheck:
        result["meta"]["crosscheckVsBrvmData"] = crosscheck(courses)
    (OUT / "meta.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")

    print(
        f"bfin.brvm.org : {fetched} séance(s) acquise(s), {len(courses)} lignes titres "
        f"({result['meta']['firstDate']} → {result['meta']['lastDate']})"
    )
    cc = result["meta"].get("crosscheckVsBrvmData")
    if cc:
        print(f"recoupement clôtures vs brvm-data : {cc['matches']}/{cc['checked']} identiques"
              f" ({cc['mismatchCount']} écarts, {cc['missingLocalCsv']} sans CSV local)")


if __name__ == "__main__":
    main()
