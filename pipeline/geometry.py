"""Moteur d'extraction géométrique (pymupdf, repli pdfplumber) : lignes, colonnes,
exercices, cohérence, confiance.

Principe (ADR-004) :
- les valeurs sont repérées par la géométrie (alignement des colonnes), pas par des
  expressions régulières fragiles sur le texte brut ;
- chaque valeur porte un score de confiance et les checks de cohérence internes (niveau R1)
  qui l'ont validée ou invalidée ;
- toute absence est déclarée « non évalué » avec sa raison — jamais devinée.
"""

import argparse
import json
import re
import statistics
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import pdfplumber

ROOT = Path(__file__).resolve().parent.parent

NUM_TOKEN = re.compile(r"^[-(]?\d[\d.,\s]*\)?$")
DECIMAL_COMMA = re.compile(r"^\(?\d{1,3},\d{1,2}\)?$")
PURE_DIGITS = re.compile(r"^\d+$")
INT_THOUSANDS = re.compile(r"^[-(]?(\d{1,3}(,\d{3})+|\d{4,})\)?$")
DECIMAL = re.compile(r"^[-(]?(\d+)\.(\d{1,2})\)?$")
PARTIAL_THOUSANDS = re.compile(r"^[-(]?\d{1,3}( \d{3})*$")
DIGIT_GROUP = re.compile(r"^\d{3}\)?$")
UNIT_WORDS = {"milliers", "millions", "milliards"}
CURRENCY_WORDS = {"$EU", "FCFA", "FCFA)"}


def unit_word(text: str) -> str | None:
    """Caption d'échelle reconnue, casse indifférente (ex. « Milliards » ORAC p.4)."""
    low = text.lower()
    return low if low in UNIT_WORDS else None
YEAR_TOKEN = re.compile(r"^(19|20)\d{2}$")


class ParseError(ValueError):
    pass


class NotEvaluableError(ValueError):
    """Ligne trouvée mais aucune valeur exploitable dans une monnaie imprimée
    (ex. document en $EU seulement pour un concept défini en FCFA) — non évalué,
    jamais deviné."""


UNIT_SCALES = {"XOF": 1.0, "k XOF": 1e3, "M XOF": 1e6, "Md XOF": 1e9}
USD_SCALES = {"k USD": 1e3, "M USD": 1e6, "Md USD": 1e9}
CAPTION_SCALES = {"milliers": 1e3, "millions": 1e6, "milliards": 1e9}


def caption_scale(column: dict | None, spec_unit: str) -> float:
    """Facteur à appliquer quand la caption imprimée diffère de l'unité du concept.

    Ex. Sonatel FY2023 imprime « (en milliers FCFA) » : 1 620 700 751 milliers
    = 1 620 700,751 M XOF (le comparatif du FY2024 confirme 1 620 701). Sans
    ce facteur, la valeur serait enregistrée ×1000 — jamais devinée, lue.
    """
    caption = (column or {}).get("unit")
    target = UNIT_SCALES.get(spec_unit)
    if caption in CAPTION_SCALES and target:
        return CAPTION_SCALES[caption] / target
    return 1.0


def parse_number(token: str, comma_decimal: bool = False) -> float:
    s = token.strip()
    negative = s.startswith(("-", "(")) or s.endswith(")")
    body = s.strip("()-")
    digits = re.sub(r"[^\d.]", "", body)
    if comma_decimal and re.fullmatch(r"\d{1,3},\d{3}", body):
        value = float(body.replace(",", "."))
    elif comma_decimal and re.fullmatch(r"\d+,\d{1,2}", body):
        value = float(body.replace(",", "."))
    elif DECIMAL_COMMA.match(body):
        value = float(body.replace(",", "."))
    elif INT_THOUSANDS.match(body) or (digits.isdigit() and "." not in digits and "," not in body):
        value = float(int(digits.replace(".", "")))
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", body):
        value = float(body.replace(".", ""))
    elif DECIMAL.match(body):
        value = float(body.replace(",", ""))
    else:
        raise ParseError(f"nombre illisible : {token!r}")
    return -value if negative else value


def usable_number(token: str) -> bool:
    if not NUM_TOKEN.match(token):
        return False
    if YEAR_TOKEN.match(token):
        return False
    digits = re.sub(r"\D", "", token)
    return len(digits) >= 3


HEADER_YEAR = re.compile(r"^(?:dec|d[ée]c|31[./]12)[.\-/]*(\d{4}|\d{2})$", re.IGNORECASE)
NOTE_REF = re.compile(r"^\d{1,2}(\.\d{1,2}){2,}$")  # références de notes (10.1.1) — jamais des montants
MONTH_TOKEN = re.compile(r"^(?:janv?|f[eé]v|fv|mar?s|avr|mai|juin|juil|ao[uû]t|sep?t?|oct|nov|d[eé]c)$", re.IGNORECASE)
AMOUNT_PER_ACTION = re.compile(r"(\d[\d\s.]*)\s*(?:FCFA|XOF)\s+par\s+action", re.IGNORECASE)


def year_words_of(words: list[dict]) -> list[dict]:
    """Tokens d'années : années seules (2025), en-têtes de colonnes du type
    « déc-24 », « Dec.-25 » (millésimes sur deux chiffres), « 31.12.2025 »,
    et paires de millésimes coupées (« Déc | 202 | 4 » → 2024)."""
    out = [w for w in words if YEAR_TOKEN.match(w["text"])]
    for w in words:
        m = HEADER_YEAR.match(w["text"])
        if m:
            yy = m.group(1)
            out.append({"text": yy if len(yy) == 4 else f"20{yy}", "x0": w["x0"], "x1": w["x1"]})
    rows: list[list[dict]] = []
    for w in sorted(words, key=lambda w: (w["top"], w["x0"])):
        if rows and abs(rows[-1][0]["top"] - w["top"]) <= 2:
            rows[-1].append(w)
        else:
            rows.append([w])
    for row in rows:
        run: list[dict] = []
        anchor = False  # millésime coupé : accepté seulement ancré à un mois (« Déc | 202 | 4 »)
        row_prev: dict | None = None
        for w in row:
            if PURE_DIGITS.match(w["text"]) and (not run or w["x0"] - run[-1]["x1"] <= 8):
                if not run and row_prev is not None and MONTH_TOKEN.match(row_prev["text"]) and w["x0"] - row_prev["x1"] <= 30:
                    anchor = True
                run.append(w)
            else:
                if len(run) >= 2 and anchor:
                    concat = "".join(x["text"] for x in run)
                    if YEAR_TOKEN.match(concat):
                        out.append({"text": concat, "x0": run[0]["x0"], "x1": run[-1]["x1"]})
                run = [w] if PURE_DIGITS.match(w["text"]) else []
                anchor = False
            row_prev = w
        if len(run) >= 2 and anchor:
            concat = "".join(x["text"] for x in run)
            if YEAR_TOKEN.match(concat):
                out.append({"text": concat, "x0": run[0]["x0"], "x1": run[-1]["x1"]})
    # Filtre d'années plausibles : les artefacts OCR (ex. « 1905 » sur BOAS p.4)
    # passent YEAR_TOKEN (19xx) et empoisonnent detect_years par nearest.
    out = [w for w in out if 1980 <= int(w["text"]) <= 2099]
    return out


@dataclass
class Line:
    top: float
    label: str
    numbers: list[dict]  # [{token, x0, x1, cx}]
    minor_numbers: list[dict] = field(default_factory=list)  # décimales < 3 chiffres (8,2), per-share uniquement
    label_words: list[dict] = field(default_factory=list)  # mots du label avec positions (labels numériques orphelins de l'OCR)


@dataclass
class ConceptSpec:
    id: str
    concept: str
    label_pattern: str
    unit: str
    unit_usd: str | None = None
    kind: str = "statement"  # statement | eps
    check_only: bool = False
    min_cx: float | None = None  # région horizontale (tables jumelles côte à côte)
    page_half: str | None = None  # "left"/"right" : synthèses à tableaux juxtaposés (SDSC : CR|TFT, ACTIF|PASSIF)
    use_minors: bool = False  # inclure les décimales < 3 chiffres (montants en milliards : 6,0)
    sign: int = 1  # -1 : charge imprimée positive dans le document, concept signé négatif (impôts)


@dataclass
class PageGeometry:
    page_number: int  # 1-based, position visionneuse
    lines: list[Line]
    header_words: list[dict] = field(default_factory=list)
    columns: list[dict] = field(default_factory=list)  # [{cx, unit, currency}]
    year_words: list[dict] = field(default_factory=list)  # tokens d'années bruts
    years: dict[int, int] = field(default_factory=dict)  # index de colonne -> exercice
    comma_is_decimal: bool = False  # page à milliers espaçés => virgule = décimale (1,355 = 1.355)
    page_width: float = 0.0  # étendue horizontale approximative (max des x1 des mots)


NUM_FRAGMENT = re.compile(r"^[.,][\d,]+[.)]?$")
NUM_CONTINUATION = re.compile(r"^\d[\d.,]*[.)]?$")


def _extend_partial(prev_text: str, next_text: str) -> bool:
    if YEAR_TOKEN.match(next_text):
        return False
    if NUM_FRAGMENT.match(next_text):
        return True
    if PARTIAL_THOUSANDS.match(prev_text) and DIGIT_GROUP.match(next_text):
        return True
    if PURE_DIGITS.match(prev_text) and len(prev_text) == 1 and NUM_CONTINUATION.match(next_text):
        return True
    return False


def merge_number_tokens(words: list[dict]) -> list[dict]:
    """Repare les nombres coupes par l'extracteur : premier chiffre isole, milliers separees
    par une espace, ou signe moins detache a gauche du montant (convention SYSCOHADA)."""
    merged = []
    for w in sorted(words, key=lambda w: w["x0"]):
        if merged:
            prev = merged[-1]
            gap = w["x0"] - prev["x1"]
            if gap < 40 and prev["text"] == "-" and NUM_TOKEN.match(w["text"]):
                prev["text"] = "-" + w["text"]
                prev["x0"], prev["x1"] = w["x0"], w["x1"]
                continue
            fragment = (
                prev.get("frag", False)
                and PURE_DIGITS.match(prev["text"])
                and PURE_DIGITS.match(w["text"])
            )  # suite d'un montant déjà réparé (« 2 05 4 491 ») — jamais un début de fusion (n° de téléphone)
            if gap < 6 and (_extend_partial(prev["text"], w["text"]) or fragment):
                sep = " " if PARTIAL_THOUSANDS.match(prev["text"]) and DIGIT_GROUP.match(w["text"]) else ""
                prev["text"] = prev["text"] + sep + w["text"]
                prev["x1"] = w["x1"]
                prev["frag"] = True
                continue
        merged.append(dict(w))
    return merged


def build_lines(words: list[dict], tol: float = 2.5) -> list[Line]:
    rows: dict[float, list[dict]] = {}
    for w in words:
        key = min(rows, key=lambda k: abs(k - w["top"])) if rows else None
        if key is not None and abs(key - w["top"]) <= tol:
            rows[key].append(w)
        else:
            rows[w["top"]] = [w]
    lines = []
    for top in sorted(rows):
        ws = merge_number_tokens(sorted(rows[top], key=lambda w: w["x0"]))
        nums, minors, label_words = [], [], []
        for w in ws:
            if NUM_TOKEN.match(w["text"]) and usable_number(w["text"]) and not NOTE_REF.match(w["text"]):
                nums.append({"token": w["text"], "x0": w["x0"], "x1": w["x1"], "cx": (w["x0"] + w["x1"]) / 2})
            elif NUM_TOKEN.match(w["text"]) and DECIMAL_COMMA.match(w["text"]):
                minors.append({"token": w["text"], "x0": w["x0"], "x1": w["x1"], "cx": (w["x0"] + w["x1"]) / 2})
            else:
                label_words.append(w)
        lines.append(Line(top=top, label=" ".join(lw["text"] for lw in label_words).strip(), numbers=nums, minor_numbers=minors, label_words=label_words))
    return lines


def detect_columns(page: PageGeometry) -> None:
    stmt_tokens = [n for line in page.lines if len(line.numbers) >= 2 for n in line.numbers]
    xs = sorted(n["cx"] for n in stmt_tokens)
    if not xs:
        return
    currency_words = [w for w in page.header_words if w["text"] in CURRENCY_WORDS]
    unit_words = [w for w in page.header_words if unit_word(w["text"])]
    # Découpage par écarts entre centres de nombres : les captions de devise
    # d'en-tête (ex. « ...de FCFA » répétées dans des titres CIEC p.3 ou
    # empilées SIBC) ne fiabilisent pas un compte de colonnes — la branche qui
    # s'en servait produisait des fusions de colonnes 2025/2024.
    # Monnaie par défaut de la page : un document qui déclare « Montants en
    # milliers de Dollars EU » sans aucune colonne FCFA (ex. ETIT FY2023) ne
    # doit pas voir ses colonnes traitées comme des FCFA par défaut.
    page_default_currency = "XOF"
    if not currency_words:
        page_text = " ".join(l.label for l in page.lines)
        if re.search(r"montants? en .{0,40}dollars", page_text, re.I) and not re.search(
            r"francs?\s+cfa", page_text, re.I
        ):
            page_default_currency = "USD"

    median_gap = statistics.median((b - a for a, b in zip(xs, xs[1:]))) or 1.0
    bounds = [float("-inf")]
    for a, b in zip(xs, xs[1:]):
        if b - a > max(median_gap * 6, 20):
            bounds.append((a + b) / 2)
    bounds.append(float("inf"))
    for lo, hi in zip(bounds, bounds[1:]):
        members = [x for x in xs if lo <= x < hi]
        if not members:
            continue
        cx = statistics.median(members)
        currency, unit = page_default_currency, None
        # unit=None tant qu'aucune caption réelle n'est trouvée : le repli
        # « millions » historique est un placeholder, pas une lecture — le
        # caption_scale ne doit jamais s'appuyer dessus (SDSC/STBC n'impriment
        # aucune échelle ; les valeurs restent à l'unité du concept).
        if currency_words:
            nearest = min(currency_words, key=lambda w: abs((w["x0"] + w["x1"]) / 2 - cx))
            if abs((nearest["x0"] + nearest["x1"]) / 2 - cx) < 250:
                currency = "USD" if "$EU" in nearest["text"] else "XOF"
        if unit_words:
            nearest_u = min(unit_words, key=lambda w: abs((w["x0"] + w["x1"]) / 2 - cx))
            distinct_units = {unit_word(w["text"]) for w in unit_words}
            if abs((nearest_u["x0"] + nearest_u["x1"]) / 2 - cx) < 250:
                unit = unit_word(nearest_u["text"])
            elif len(distinct_units) == 1:
                # Caption unique à l'échelle de la page (ex. Sonatel FY2023 :
                # « (en milliers FCFA) » à gauche d'un tableau paysage) : elle
                # qualifie toutes les colonnes, pas seulement les proches.
                unit = unit_word(nearest_u["text"])
        page.columns.append({"cx": cx, "unit": unit, "currency": currency})


def column_index(page: PageGeometry, number: dict) -> int:
    return min(range(len(page.columns)), key=lambda i: abs(page.columns[i]["cx"] - number["cx"]))


YEAR_RADIUS = 150.0


def detect_years(page: PageGeometry) -> None:
    """Associe a chaque colonne l'exercice du token d'annee le plus proche en x.

    Gère l'ordre inverse des colonnes (ex. SLBC : 2024 | 2025) ; les colonnes sans
    token a proximite restent non assignees et retombent sur l'heuristique halves.
    """
    for i, col in enumerate(page.columns):
        near = [
            w for w in page.year_words
            if abs((w["x0"] + w["x1"]) / 2 - col["cx"]) <= YEAR_RADIUS
        ]
        if near:
            nearest = min(near, key=lambda w: abs((w["x0"] + w["x1"]) / 2 - col["cx"]))
            page.years[i] = int(nearest["text"])


def year_pair(page: PageGeometry) -> tuple[int | None, int | None]:
    """(exercice courant, exercice precedent) ; courant = annee max detectee."""
    if not page.years:
        return None, None
    found = set(page.years.values())
    current = max(found)
    smaller = [y for y in found if y < current]
    prior = current - 1 if current - 1 in found else (min(smaller) if smaller else None)
    return current, prior


def find_concept(page: PageGeometry, spec: ConceptSpec) -> dict | None:
    rx = re.compile(spec.label_pattern, re.IGNORECASE)
    per_share = "/share" in spec.unit
    best = None
    for li, line in enumerate(page.lines):
        if not rx.search(line.label):
            continue
        nums = (
            sorted(line.numbers + line.minor_numbers, key=lambda n: n["cx"])
            if per_share or spec.use_minors
            else line.numbers
        )
        if spec.min_cx is not None:
            nums = [n for n in nums if n["cx"] >= spec.min_cx]
        if per_share and not re.search(r"par action|per share", line.label, re.IGNORECASE):
            continue
        # Lignes éclatées par le scan/OCR (ex. BOAS FY2023 : libellé sur une
        # ligne, nombres sur la ligne collée ~5 px dessous, contre ~20 px
        # entre rangées) : fusion des nombres de la ligne suivante.
        # Synthèses à tableaux juxtaposés (SDSC : CR|TFT, ACTIF|PASSIF) : les
        # lignes des deux tableaux s'interpénètrent et les nombres du tableau
        # voisin polluent la ligne. On ne garde que le demi-plan déclaré.
        if spec.page_half and page.page_width > 0:
            half = page.page_width / 2
            keep = (lambda n: n["cx"] < half) if spec.page_half == "left" else (lambda n: n["cx"] >= half)
            nums = [n for n in nums if keep(n)]

        # Nombres purs restés dans le label (OCR : « Impots sur les benefices 1905 »
        # avec 2904 seul dans nums — BOAS FY2024 p.4) : ajoutés seulement si la
        # ligne est pauvre en nombres (même garde que la fusion ci-dessous).
        if not per_share and len(nums) < 2:
            label_nums = [
                {"token": lw["text"], "x0": lw["x0"], "x1": lw["x1"], "cx": (lw["x0"] + lw["x1"]) / 2}
                for lw in line.label_words
                if PURE_DIGITS.match(lw["text"]) and len(lw["text"]) >= 3 and not NOTE_REF.match(lw["text"])
            ]
            if label_nums:
                nums = sorted(nums + label_nums, key=lambda n: n["cx"])
        # Lignes éclatées par le scan/OCR ou interpénétrées (libellé sur une
        # ligne, nombres sur la ligne collée à ±12 px) : fusion des nombres de
        # la ligne voisine — en dessous (BOAS, documents scannés) comme au-
        # dessus (SDSC : CR|TFT juxtaposés, le label d'un tableau et les nombres
        # de l'autre alternent entre deux tops distants de ~4 px).
        if not per_share and len(nums) < 2:
            for j in (li - 1, li + 1):
                if not (0 <= j < len(page.lines)):
                    continue
                nb = page.lines[j]
                if not (0 < abs(nb.top - line.top) <= 12):
                    continue
                extra = list(nb.numbers)
                # L'OCR peut faire du montant le « label » d'une ligne de nombres
                # (BOAS FY2023 : « 1905 » seul, ligne collée ~5 px sous « Impôts
                # sur les bénéfices ») — nombre pur isolé => on le récupère.
                if len(nb.label_words) == 1 and PURE_DIGITS.match(nb.label_words[0]["text"]):
                    lw = nb.label_words[0]
                    extra.append({"token": lw["text"], "x0": lw["x0"], "x1": lw["x1"], "cx": (lw["x0"] + lw["x1"]) / 2})
                if spec.page_half and page.page_width > 0:
                    half = page.page_width / 2
                    keep = (lambda n: n["cx"] < half) if spec.page_half == "left" else (lambda n: n["cx"] >= half)
                    extra = [n for n in extra if keep(n)]
                nums = sorted(nums + extra, key=lambda n: n["cx"])
                if len(nums) >= 2:
                    break
        if len(nums) < (1 if per_share else 2):
            if per_share and not nums:
                m = AMOUNT_PER_ACTION.search(line.label)
                if m:
                    token = re.sub(r"\D", "", m.group(1))
                    try:
                        parse_number(token)
                    except ParseError:
                        token = None
                    if token:
                        candidate = {"line": line, "cols": {0: [{"token": token, "cx": 0.0}]}, "margin": 999.0}
                        if best is None or candidate["margin"] < best["margin"]:
                            best = candidate
            continue
        if per_share and not page.columns:
            if len(nums) != 1:
                continue
            candidate = {"line": line, "cols": {0: nums}, "margin": 999.0}
        else:
            cols: dict[int, list[dict]] = {}
            for n in nums:
                cols.setdefault(column_index(page, n), []).append(n)
            if len(cols) < (1 if per_share else 2):
                continue
            margin = max(
                (abs(page.columns[i]["cx"] - n["cx"]) for i, ns in cols.items() for n in ns),
                default=999.0,
            )
            candidate = {"line": line, "cols": cols, "margin": margin}
        if best is None or candidate["margin"] < best["margin"]:
            best = candidate
    return best


def value_from(candidate: dict, page: PageGeometry, spec: ConceptSpec) -> dict:
    ncols = len(page.columns)
    half = ncols // 2 if ncols >= 4 else 1
    cols = candidate["cols"]
    xof_cols = [i for i, c in enumerate(page.columns) if c["currency"] == "XOF"]
    usd_cols = [i for i, c in enumerate(page.columns) if c["currency"] == "USD"]
    cur_year, prior_year = year_pair(page)
    comma_decimal = page.comma_is_decimal

    def pick(col_ids, year, side):
        if year is not None:
            for i in sorted(col_ids):
                if page.years.get(i) == year and i in cols:
                    return i
            for i in sorted(col_ids):
                if page.years.get(i) == year:
                    return i
        for i in sorted(col_ids):
            if (i < half) == (side == "current"):
                return i
        return None

    xof_cur = pick(xof_cols, cur_year, "current")
    xof_prior = pick(xof_cols, prior_year, "prior")
    usd_cur = pick(usd_cols, cur_year, "current")
    usd_prior = pick(usd_cols, prior_year, "prior")

    def take(idx):
        if idx is None or idx not in cols:
            return None
        tokens = sorted(cols[idx], key=lambda n: n["cx"])
        return tokens[0]["token"] if tokens else None

    # Prose pages (per-share concepts) have empty page.columns while the
    # candidate may carry cols={0: [...]}. Never index page.columns out of
    # bounds: a column id without a matching entry gets no caption scale.
    def col_at(idx: int | None) -> dict | None:
        if idx is None or idx < 0 or idx >= ncols:
            return None
        return page.columns[idx]

    def usd_scale(column: dict | None, usd_unit: str) -> float:
        caption = (column or {}).get("unit")
        target = USD_SCALES.get(usd_unit)
        if caption in CAPTION_SCALES and target:
            return CAPTION_SCALES[caption] / target
        return 1.0

    def usd_take(idx: int | None):
        if idx is None or idx not in cols:
            return None
        tokens = sorted(cols[idx], key=lambda n: n["cx"])
        return tokens[0]["token"] if tokens else None

    def norm(x: float):
        return int(x) if float(x).is_integer() else round(x, 6)

    tok = take(xof_cur)
    if tok is None and xof_cols:
        # pick() a choisi une colonne sans nombre pour cette ligne (ex. SGBC
        # dps p.4, candidat en colonne 3) : repli sur la première colonne FCFA
        # porteuse du candidat — jamais sur une colonne d'une autre monnaie.
        xof_candidate = [i for i in sorted(cols) if i < ncols and page.columns[i]["currency"] == "XOF"]
        if xof_candidate:
            xof_cur = xof_candidate[0]
            tok = take(xof_cur)
    usd_tok = usd_take(usd_cur)

    if tok is None and ncols > 0:
        # Aucune colonne FCFA exploitable sur une page à colonnes. Si le
        # document imprime la valeur en dollars EU (ex. ETIT FY2023,
        # « Montants en milliers de Dollars EU »), on enregistre la valeur
        # imprimée avec SON unité — jamais une valeur FCFA devinée depuis une
        # colonne $EU, et jamais une unité M XOF arbitraire.
        if usd_tok is None:
            raise NotEvaluableError(
                f"ligne {spec.concept!r} trouvée mais nombre illisible après fusion des tokens"
            )
        if not spec.unit_usd:
            raise NotEvaluableError(
                f"ligne {spec.concept!r} trouvée mais imprimée en $EU seulement, "
                "sans équivalent FCFA dans le document"
            )
        out = {
            "value": norm(parse_number(usd_tok, comma_decimal=comma_decimal)
                          * usd_scale(col_at(usd_cur), spec.unit_usd)),
            "unit": spec.unit_usd,
        }
        usd_p = usd_take(usd_prior) if usd_prior is not None and usd_prior != usd_cur else None
        if usd_p:
            out["priorYear"] = norm(parse_number(usd_p, comma_decimal=comma_decimal)
                                    * usd_scale(col_at(usd_prior), spec.unit_usd))
        if spec.sign == -1:
            for k in ("value", "priorYear"):
                if out.get(k) is not None:
                    out[k] = -out[k]
        return out

    if tok is None:
        first_col = min(cols)
        tok = sorted(cols[first_col], key=lambda n: n["cx"])[0]["token"]
        xof_cur = first_col
    value = parse_number(tok, comma_decimal=comma_decimal) * caption_scale(
        col_at(xof_cur), spec.unit
    )
    value = int(value) if float(value).is_integer() else round(value, 6)
    # BPA/dividende imprimé « 0,0 » sur une page en milliards (ex. ORAC FY2024
    # p.7) : c'est un arrondi d'affichage de l'émetteur, pas une valeur par
    # action — stocker 0 XOF/share serait faux. Non évalué, jamais deviné.
    if "/share" in spec.unit and value == 0 and (col_at(xof_cur) or {}).get("unit") == "milliards":
        raise NotEvaluableError(
            f"{spec.concept!r} imprimé « 0,0 » sur une page en milliards : "
            "arrondi d'affichage, pas une valeur par action exploitable"
        )
    out = {"value": value, "unit": spec.unit}
    prior_tok = take(xof_prior) if xof_prior is not None and xof_prior != xof_cur else None
    if prior_tok:
        prior = parse_number(prior_tok, comma_decimal=comma_decimal) * caption_scale(
            col_at(xof_prior), spec.unit
        )
        out["priorYear"] = int(prior) if float(prior).is_integer() else round(prior, 6)
    if usd_cur is not None and usd_cur in cols:
        usd = parse_number(sorted(cols[usd_cur], key=lambda n: n["cx"])[0]["token"], comma_decimal=comma_decimal)
        out["valueUsd"] = int(usd) if float(usd).is_integer() else usd
        out["unitUsd"] = spec.unit_usd or "k USD"
        if usd_prior is not None and usd_prior in cols:
            usd_p = parse_number(sorted(cols[usd_prior], key=lambda n: n["cx"])[0]["token"], comma_decimal=comma_decimal)
            out["priorYearUsd"] = int(usd_p) if float(usd_p).is_integer() else usd_p
    if spec.sign == -1:
        # Convention de stockage : une charge est négative. Un document qui
        # imprime (5 209) donne déjà -5 209 (parenthèses) ; un autre imprime
        # 2 398 positif (publication simplifiée BICB FY2024) - on force le
        # signe négatif sans jamais inverser une valeur déjà négative.
        for k in ("value", "priorYear", "valueUsd", "priorYearUsd"):
            if out.get(k) is not None:
                out[k] = -abs(out[k])
    return out


def rate_check(spec: ConceptSpec, vals: dict) -> dict | None:
    if spec.kind == "eps" or "valueUsd" not in vals or not vals.get("valueUsd"):
        return None
    rate = vals["value"] / vals["valueUsd"] * 1000
    ok = 500 <= rate <= 700
    return {"id": "cross-currency-rate", "pass": ok, "detail": f"taux implicite ≈ {rate:.0f} FCFA/$EU"}


def label_unique_check(page: PageGeometry, spec: ConceptSpec) -> dict:
    per_share = "/share" in spec.unit
    min_nums = 1 if per_share else 2

    def line_numbers(l: Line) -> list[dict]:
        return (
            sorted(l.numbers + l.minor_numbers, key=lambda n: n["cx"])
            if per_share or spec.use_minors
            else l.numbers
        )

    candidates = [
        l for l in page.lines
        if len(line_numbers(l)) >= min_nums and re.search(spec.label_pattern, l.label, re.IGNORECASE)
        or (per_share and AMOUNT_PER_ACTION.search(l.label) and re.search(spec.label_pattern, l.label, re.IGNORECASE))
    ]
    hits = len(candidates)
    if hits > 1:
        signatures = {tuple(n["token"] for n in line_numbers(l)) for l in candidates}
        if len(signatures) == 1:
            return {"id": "label-unique", "pass": True,
                    "detail": f"{hits} lignes candidates, valeurs identiques (ex. actif/passif)"}
    return {"id": "label-unique", "pass": hits == 1, "detail": f"{hits} ligne(s) candidate(s) sur la page"}


def score_confidence(checks: list[dict], margin: float) -> dict:
    passed = sum(1 for c in checks if c["pass"])
    base = passed / len(checks) if checks else 0.0
    score = max(0.0, min(1.0, base - min(margin, 40) / 400))
    level = "high" if score >= 0.9 else ("medium" if score >= 0.7 else "low")
    reasons = [f"{c['id']}:{'pass' if c['pass'] else 'fail'}" for c in checks]
    return {"score": round(score, 2), "level": level, "reasons": reasons}


def identity_checks(results_by_concept: dict[str, dict]) -> dict[str, list[dict]]:
    extra: dict[str, list[dict]] = {}

    def get(concept, field_name="value"):
        r = results_by_concept.get(concept)
        return r.get(field_name) if r else None

    ta, tl, eq = get("total_assets"), get("total_liabilities"), get("equity_total")
    if ta is not None and tl is not None:
        if ta == tl:
            ok, detail = True, f"actif {ta} vs passif {tl}"
        elif eq is not None and ta == tl + eq:
            ok, detail = True, f"actif {ta} = passif {tl} + capitaux propres {eq}"
        elif abs(ta - tl) <= 2:
            ok = True
            detail = f"actif {ta} vs passif {tl} (écart d'arrondi de {abs(ta - tl)} unité(s) dans le document source)"
        else:
            ok, detail = False, f"actif {ta} vs passif {tl} + capitaux propres {eq}"
        extra.setdefault("total_assets", []).append(
            {"id": "balance-identity", "pass": ok, "detail": detail}
        )
    pbt, tax, disc, net = (
        get("profit_before_tax"), get("income_tax"),
        get("discontinued_operations"), get("net_income_consolidated"),
    )
    if None not in (pbt, tax, disc, net):
        recomputed = pbt + tax + disc
        extra.setdefault("net_income_consolidated", []).append(
            {"id": "pbt-to-net-identity", "pass": recomputed == net,
             "detail": f"{pbt} + ({tax}) + ({disc}) = {recomputed} vs {net}"}
        )
    nii, non_interest, revenue = get("net_interest_income"), get("non_interest_income"), get("revenue")
    if None not in (nii, non_interest, revenue):
        recomputed = nii + non_interest
        extra.setdefault("revenue", []).append(
            {"id": "pnb-identity", "pass": recomputed == revenue,
             "detail": f"{nii} + {non_interest} = {recomputed} vs {revenue}"}
        )
    return extra


ETIT_SPECS = [
    ConceptSpec("ETIT-revenue", "revenue", r"Produit net bancaire", "M XOF", "k USD"),
    ConceptSpec("ETIT-nii", "net_interest_income", r"Marge nette d['’]int[ée]r[êe]ts", "M XOF", "k USD", check_only=True),
    ConceptSpec("ETIT-non-interest", "non_interest_income", r"Revenus hors int[ée]r[êe]ts", "M XOF", "k USD", check_only=True),
    ConceptSpec("ETIT-operating-result", "operating_result", r"R[ée]sultat d['’]exploitation", "M XOF", "k USD"),
    ConceptSpec("ETIT-profit-before-tax", "profit_before_tax", r"R[ée]sultat avant imp[ôo]ts", "M XOF", "k USD"),
    ConceptSpec("ETIT-tax", "income_tax", r"Imp[ôo]ts? sur (le r[ée]sultat|les b[ée]n[ée]fices)", "M XOF", "k USD"),
    ConceptSpec("ETIT-discontinued", "discontinued_operations", r"Activit[ée]s arr[êe]t[ée]es", "M XOF", "k USD", check_only=True),
    ConceptSpec("ETIT-net-income-consolidated", "net_income_consolidated", r"R[ée]sultat net consolid[ée]", "M XOF", "k USD"),
    ConceptSpec("ETIT-net-income-parent", "net_income_parent", r"R[ée]sultat net, part du Groupe", "M XOF", "k USD"),
    ConceptSpec("ETIT-eps-basic", "earnings_per_share_basic", r"R[ée]sultat de base par action", "XOF/share", "cents USD/share", kind="eps"),
    ConceptSpec("ETIT-equity-parent", "equity_parent", r"Capitaux propres part du Groupe", "M XOF", "k USD"),
    # (?!, part) : la ligne « Total capitaux propres, part du Groupe » (ETIT
    # FY2023) ne doit pas capter le total incluant les intérêts minoritaires.
    ConceptSpec("ETIT-equity-total", "equity_total", r"Total capitaux propres(?!, part)", "M XOF", "k USD"),
    ConceptSpec("ETIT-total-assets", "total_assets", r"Total Actif", "M XOF", "k USD"),
    ConceptSpec("ETIT-total-liabilities", "total_liabilities", r"Total Passif", "M XOF", "k USD", check_only=True),
    ConceptSpec("ETIT-dps-gross-proposed", "dividend_per_share_gross_proposed", r"dividende", "XOF/share"),
]


SLBC_SPECS = [
    ConceptSpec("SLBC-revenue", "revenue", r"CHIFFRE D'AFFAIRES", "M XOF"),
    ConceptSpec("SLBC-operating-result", "operating_result", r"R[ée]SULTAT D'EXPLOITATION", "M XOF"),
    ConceptSpec("SLBC-tax", "income_tax", r"Imp[ôo]ts sur le r[ée]sultat", "M XOF"),
    ConceptSpec("SLBC-net-income", "net_income", r"BENEFICE NET", "M XOF"),
    ConceptSpec("SLBC-equity-total", "equity_total", r"^Capitaux propres", "M XOF"),
    ConceptSpec("SLBC-total-assets", "total_assets", r"Total Actif", "M XOF"),
    ConceptSpec("SLBC-total-liabilities", "total_liabilities", r"Total Passif", "M XOF", check_only=True),
    ConceptSpec("SLBC-eps-basic", "earnings_per_share_basic", r"(b[ée]n[ée]fice|r[ée]sultat) par action", "XOF/share", kind="eps"),
    ConceptSpec("SLBC-dps-gross-proposed", "dividend_per_share_gross_proposed", r"dividende", "XOF/share", kind="eps"),
]

SNTS_SPECS = [
    ConceptSpec("SNTS-revenue", "revenue", r"Chiffre d['’]affaires", "M XOF"),
    ConceptSpec("SNTS-operating-result", "operating_result", r"R[ée]sultat d['’]exploitation", "M XOF"),
    ConceptSpec("SNTS-net-income-consolidated", "net_income_consolidated", r"R[ée]sultat net de l['’]ensemble consolid[ée]", "M XOF"),
    ConceptSpec("SNTS-net-income-parent", "net_income_parent", r"maison m[èe]re|QP\s+Groupe", "M XOF"),
    ConceptSpec("SNTS-eps-basic", "earnings_per_share_basic", r"par actions", "XOF/share", kind="eps"),
    ConceptSpec("SNTS-equity-total", "equity_total", r"Total capitaux propres", "M XOF"),
    ConceptSpec("SNTS-equity-parent", "equity_parent", r"Capitaux propres attribuables aux propri[ée]taires de la soci[ée]t[ée] m[èe]re", "M XOF"),
    ConceptSpec("SNTS-total-assets", "total_assets", r"Total du passif et des capitaux propres", "M XOF"),
    ConceptSpec("SNTS-share-capital", "share_capital", r"^Capital social", "M XOF"),
    ConceptSpec("SNTS-dps-gross", "dividend_per_share_gross_proposed", r"dividende", "XOF/share", kind="eps"),
]

SGBC_SPECS = [
    ConceptSpec("SGBC-revenue", "revenue", r"produit net bancaire", "M XOF"),
    ConceptSpec("SGBC-operating-result", "operating_result", r"r[ée]sultat d['’]exploitation", "M XOF"),
    ConceptSpec("SGBC-profit-before-tax", "profit_before_tax", r"r[ée]sultat avant imp[ôo]t", "M XOF"),
    ConceptSpec("SGBC-tax", "income_tax", r"imp[ôo]ts? sur les b[ée]n[ée]fices", "M XOF"),
    ConceptSpec("SGBC-net-income", "net_income", r"r[ée]sultat net$", "M XOF"),
    ConceptSpec("SGBC-equity-total", "equity_total", r"capitaux propres et ressources assimil[ée]es", "M XOF"),
    ConceptSpec("SGBC-total-assets", "total_assets", r"^total\b", "M XOF"),
    ConceptSpec("SGBC-total-liabilities", "total_liabilities", r"^total\b", "M XOF", check_only=True),
    ConceptSpec("SGBC-share-capital", "share_capital", r"capital souscrit", "M XOF", min_cx=450),
    ConceptSpec("SGBC-dps-gross-proposed", "dividend_per_share_gross_proposed", r"dividende brut par action", "XOF/share", kind="eps"),
]

BOAC_SPECS = [
    ConceptSpec("BOAC-revenue", "revenue", r"produit net bancaire", "M XOF"),
    ConceptSpec("BOAC-operating-result", "operating_result", r"r[ée]sultat d['’]exploitation", "M XOF"),
    ConceptSpec("BOAC-profit-before-tax", "profit_before_tax", r"r[ée]sultat avant imp[ôo]t", "M XOF"),
    ConceptSpec("BOAC-tax", "income_tax", r"imp[ôo]ts? sur les b[ée]n[ée]fices", "M XOF"),
    ConceptSpec("BOAC-net-income", "net_income", r"r[ée]sultat net\b", "M XOF"),
    ConceptSpec("BOAC-equity-total", "equity_total", r"capitaux propres et ressources assimil[ée]es", "M XOF"),
    ConceptSpec("BOAC-total-assets", "total_assets", r"^total\b", "M XOF"),
    ConceptSpec("BOAC-total-liabilities", "total_liabilities", r"^total\b", "M XOF", check_only=True),
    ConceptSpec("BOAC-share-capital", "share_capital", r"capital souscrit", "M XOF"),
]

SIBC_SPECS = [
    ConceptSpec("SIBC-revenue", "revenue", r"produit net bancaire", "M XOF"),
    ConceptSpec("SIBC-operating-result", "operating_result", r"^(?!.*total).*r[ée]sultat d['’]exploitation", "M XOF"),
    ConceptSpec("SIBC-profit-before-tax", "profit_before_tax", r"r[ée]sultat avant imp[ôo]t", "M XOF"),
    ConceptSpec("SIBC-tax", "income_tax", r"imp[ôo]ts? sur les b[ée]n[ée]fices", "M XOF"),
    ConceptSpec("SIBC-net-income", "net_income", r"r[ée]sultat net\b", "M XOF"),
    ConceptSpec("SIBC-equity-total", "equity_total", r"capitaux propres et ressources assimil[ée]es", "M XOF"),
    ConceptSpec("SIBC-total-assets", "total_assets", r"^total actif", "M XOF"),
    ConceptSpec("SIBC-total-liabilities", "total_liabilities", r"^total passif", "M XOF", check_only=True),
    ConceptSpec("SIBC-share-capital", "share_capital", r"capital souscrit", "M XOF"),
    ConceptSpec("SIBC-dps-gross-proposed", "dividend_per_share_gross_proposed", r"dividende", "XOF/share", kind="eps"),
]

ORAC_SPECS = [
    ConceptSpec("ORAC-revenue", "revenue", r"chiffre d['’]affaires", "Md XOF"),
    ConceptSpec("ORAC-operating-result", "operating_result", r"r[ée]sultat d['’]exploitation", "Md XOF"),
    # FY2025 : « Impôt sur les sociétés 4.9 » (communiqué) ; FY2023 : « Impôts
    # sur le résultat -13,0% ». L'ancrage numérique est optionnel et les flux
    # « décaissés » du tableau de trésorerie sont exclus (jamais la charge).
    ConceptSpec("ORAC-tax", "income_tax", r"imp[ôo]ts? sur (le\s+r[ée]sultat|les\s+soci[ée]t[ée]s(?!\s+d[ée]caiss))(\s+\d+\.\d+)?", "Md XOF", sign=-1),
    ConceptSpec("ORAC-net-income-consolidated", "net_income_consolidated", r"r[ée]sultat net de l['’]ensemble consolid[ée]", "Md XOF"),
    ConceptSpec("ORAC-net-income-parent", "net_income_parent", r"r[ée]sultat net attribuable aux propri[ée]taires de la maison m[èe]re", "Md XOF"),
    ConceptSpec("ORAC-equity-parent", "equity_parent", r"capitaux propres attribuables aux propri[ée]taires de la soci[ée]t[ée] m[èe]re", "Md XOF"),
    ConceptSpec("ORAC-equity-total", "equity_total", r"^total capitaux propres", "Md XOF"),
    # FY2025 : « Total de l'actif » ; FY2023 : « Total Actif » (bilan p.9).
    ConceptSpec("ORAC-total-assets", "total_assets", r"^(?:total\s+de\s+l['’]actif(?!\s+(?:non\s+)?courant)|total\s+actif\b)", "Md XOF"),
    ConceptSpec("ORAC-total-liabilities", "total_liabilities", r"^total du passif", "Md XOF", check_only=True),
    ConceptSpec("ORAC-share-capital", "share_capital", r"^capital social", "Md XOF", use_minors=True),
    ConceptSpec("ORAC-eps-basic", "earnings_per_share_basic", r"r[ée]sultat net par actions?", "XOF/share", kind="eps", min_cx=540),
    ConceptSpec("ORAC-dps-gross-proposed", "dividend_per_share_gross_proposed", r"dividende brut par action", "XOF/share", kind="eps"),
]

BOAS_SPECS = [
    ConceptSpec("BOAS-revenue", "revenue", r"produit\s*net\s*bancaire", "M XOF"),
    ConceptSpec("BOAS-operating-result", "operating_result", r"r[ée]sultat\s*d['’]\s*exploitation", "M XOF"),
    ConceptSpec("BOAS-profit-before-tax", "profit_before_tax", r"r[ée]sultat\s*avant\s*imp[ôo]t", "M XOF"),
    ConceptSpec("BOAS-tax", "income_tax", r"imp[ôo]ts?\s*sur\s*les\s*b[ée]n[ée]fices", "M XOF", sign=-1),
    ConceptSpec("BOAS-net-income", "net_income", r"r[ée]sultat\s*net\b", "M XOF"),
    # \s* entre les groupes : les libellés OCR arrivent souvent sans espaces
    # (« Capitauxpropresetressourcesassimilees ») — \s+ exigeait au moins un blanc.
    ConceptSpec("BOAS-equity-total", "equity_total", r"capitaux\s*propres\s*et\s*ressources\s*assimil[ée]es", "M XOF"),
    ConceptSpec("BOAS-total-assets", "total_assets", r"total\s*de\s*l['’]\s*actif", "M XOF"),
    ConceptSpec("BOAS-total-liabilities", "total_liabilities", r"total\s*du\s*passif", "M XOF", check_only=True),
    ConceptSpec("BOAS-share-capital", "share_capital", r"capital\s*souscrit", "M XOF"),
]

NSBC_SPECS = [
    ConceptSpec("NSBC-revenue", "revenue", r"produit\s*net\s*bancaire", "M XOF"),
    ConceptSpec("NSBC-operating-result", "operating_result", r"r[ée]sultat\s*d['’]exploitation", "M XOF"),
    ConceptSpec("NSBC-profit-before-tax", "profit_before_tax", r"r[ée]sultat\s*avant\s*imp[ôo]t", "M XOF"),
    ConceptSpec("NSBC-tax", "income_tax", r"imp[ôo]ts?\s*sur\s*les\s*b[ée]n[ée]fices", "M XOF"),
    ConceptSpec("NSBC-net-income", "net_income", r"r[ée]sultat\s*net\b", "M XOF"),
    ConceptSpec("NSBC-equity-total", "equity_total", r"capitaux\s*propres\s+et\s*ressources\s+assimil[ée]es", "M XOF", min_cx=600),
    ConceptSpec("NSBC-total-assets", "total_assets", r"total\s*de\s*l['’]\s*actif", "M XOF"),
    ConceptSpec("NSBC-total-liabilities", "total_liabilities", r"total\s*passif", "M XOF", check_only=True),
    ConceptSpec("NSBC-share-capital", "share_capital", r"capital\s*souscrit", "M XOF", min_cx=600),
]

SDSC_SPECS = [
    ConceptSpec("SDSC-revenue", "revenue", r"chiffre\s*d['’]\s*affaires", "k XOF", page_half="left"),
    ConceptSpec("SDSC-operating-result", "operating_result", r"r[ée]sultat\s*d['’]\s*exploitation", "k XOF", page_half="left"),
    ConceptSpec("SDSC-tax", "income_tax", r"imp[ôo]ts?\s*sur\s*le\s*r[ée]sultat", "k XOF", sign=-1, page_half="left"),
    ConceptSpec("SDSC-net-income", "net_income", r"r[ée]sultat\s*net\b", "k XOF", page_half="left"),
    ConceptSpec("SDSC-equity-total", "equity_total", r"situation\s*nette", "k XOF", min_cx=600, page_half="right"),
    ConceptSpec("SDSC-total-assets", "total_assets", r"^total\s+total$", "k XOF", page_half="left"),
    ConceptSpec("SDSC-total-liabilities", "total_liabilities", r"^total\s+total$", "k XOF", check_only=True, min_cx=600, page_half="right"),
    ConceptSpec("SDSC-share-capital", "share_capital", r"incorporelles\s+capital\b", "k XOF", min_cx=600, page_half="right"),
]

BICB_SPECS = [
    ConceptSpec("BICB-revenue", "revenue", r"produit\s*net\s*bancaire", "M XOF"),
    ConceptSpec("BICB-operating-result", "operating_result", r"r[ée]sultat\s*d['’]\s*exploitation", "M XOF"),
    ConceptSpec("BICB-profit-before-tax", "profit_before_tax", r"r[ée]sultat\s*avant\s*imp[oô]t", "M XOF"),
    ConceptSpec("BICB-tax", "income_tax", r"imp[oô]ts?\s*sur\s*les\s*b[ée]n[ée]fices", "M XOF", sign=-1),
    # Ancre souple : préfixe numérique OCR optionnel (« 20 RESULTATNET »), mais
    # ni suffixe (« Résultat net 2024 » p.21) ni « par action ».
    ConceptSpec("BICB-net-income", "net_income", r"^(?:\d{1,2}\s+)?r[ée]sultat\s*net$", "M XOF"),
    ConceptSpec("BICB-eps", "eps", r"r[ée]sultat\s+net\s+par\s+action", "XOF/share", kind="eps"),
    ConceptSpec("BICB-total-assets", "total_assets", r"^(?:\d{1,2}\s+)?total\s*actif\b", "M XOF", min_cx=450),
    ConceptSpec("BICB-total-liabilities", "total_liabilities", r"^(?:\d{1,2}\s+)?total\s*passif\b", "M XOF", min_cx=450),
    # Publication BIIC : « Capitaux propre et ressources assimilees » (OCR sans
    # espaces, singulier « propre »).
    ConceptSpec("BICB-equity-total", "equity_total", r"total\s+des\s+capitaux\s+propres|capitaux\s*propres?\s*et\s*ressources\s*assimil[ée]es", "M XOF", min_cx=450),
    ConceptSpec("BICB-share-capital", "share_capital", r"capital\s+social\b|capital\s*souscrit", "M XOF", min_cx=450),
]

ECOC_SPECS = [
    ConceptSpec("ECOC-revenue", "revenue", r"produit\s+net\s+bancaire", "M XOF"),
    ConceptSpec("ECOC-profit-before-tax", "profit_before_tax", r"r[ée]sultat\s+avant\s+imp[oô]t", "M XOF"),
    ConceptSpec("ECOC-tax", "income_tax", r"imp[oô]ts?\s+(?:sur|dur)\s+les\s+b[ée]n[ée]fices", "M XOF"),
    ConceptSpec("ECOC-net-income", "net_income", r"^r[ée]sultat\s+net$", "M XOF"),
    ConceptSpec("ECOC-dps", "dps", r"dividende", "XOF/share", kind="eps"),
    ConceptSpec("ECOC-total-assets", "total_assets", r"^total\s+de\s+l['’]actif\b", "M XOF"),
    ConceptSpec("ECOC-total-liabilities", "total_liabilities", r"^total\s+du\s+passif\b", "M XOF"),
    ConceptSpec("ECOC-equity-total", "equity_total", r"capitaux\s+propres\s+et\s+ressources\s+assimil[ée]es", "M XOF"),
    ConceptSpec("ECOC-share-capital", "share_capital", r"^capital\s+souscrit\b", "M XOF"),
]

STBC_SPECS = [
    ConceptSpec("STBC-revenue", "revenue", r"ventes\s+de\s+marchandises", "XOF"),
    ConceptSpec("STBC-operating-result", "operating_result", r"r[ée]sultat\s+d['’]exploitation", "XOF"),
    ConceptSpec("STBC-tax", "income_tax", r"imp[oô]ts\s+sur\s+le\s+r[ée]sultat", "XOF", sign=-1),
    ConceptSpec("STBC-net-income", "net_income", r"^b[ée]n[ée]fice\s+net$", "XOF"),
    ConceptSpec("STBC-dps", "dps", r"dividende\s+brut", "XOF/share", kind="eps"),
    ConceptSpec("STBC-total-assets", "total_assets", r"total\s+actif", "XOF"),
    ConceptSpec("STBC-total-liabilities", "total_liabilities", r"total\s+passif", "XOF"),
    ConceptSpec("STBC-share-capital", "share_capital", r"\bcapital$", "XOF", min_cx=400),
]

CIEC_SPECS = [
    ConceptSpec("CIEC-revenue", "revenue", r"^produits\s+des\s+activit[ée]s\s+ordinaires\b", "M XOF"),
    ConceptSpec("CIEC-operating-result", "operating_result", r"^r[ée]sultat\s+op[ée]rationnel\s+\.", "M XOF"),
    ConceptSpec("CIEC-profit-before-tax", "profit_before_tax", r"^r[ée]sultat\s+avant\s+imp[oô]t\b", "M XOF"),
    ConceptSpec("CIEC-tax", "income_tax", r"^imp[oô]t\s+sur\s+les\s+b[ée]n[ée]fices\b", "M XOF"),
    ConceptSpec("CIEC-net-income-consolidated", "net_income_consolidated", r"^r[ée]sultat\s+net\s+de\s+l['’]exercice\s+en\b", "M XOF"),
    ConceptSpec("CIEC-net-income-parent", "net_income_parent", r"^r[ée]sultat\s+net\s+-\s+part\s+du\s+groupe\b", "M XOF"),
    ConceptSpec("CIEC-eps-basic", "earnings_per_share_basic", r"^r[ée]sultat\s+par\s+action\s+en\s+fcfa\b", "XOF/share", kind="eps"),
    ConceptSpec("CIEC-total-assets", "total_assets", r"^total\s+actif\b", "M XOF"),
    ConceptSpec("CIEC-total-liabilities", "total_liabilities", r"\btotal\s+passif\b", "M XOF"),
    ConceptSpec("CIEC-equity-total", "equity_total", r"total\s+des\s+capitaux\s+propres\b", "M XOF", min_cx=400),
    ConceptSpec("CIEC-share-capital", "share_capital", r"^capital$", "M XOF"),
]

SPECS = {"ETIT": ETIT_SPECS, "SLBC": SLBC_SPECS, "SNTS": SNTS_SPECS, "SGBC": SGBC_SPECS, "BOAC": BOAC_SPECS, "SIBC": SIBC_SPECS, "ORAC": ORAC_SPECS, "BOAS": BOAS_SPECS, "NSBC": NSBC_SPECS, "SDSC": SDSC_SPECS, "BICB": BICB_SPECS, "ECOC": ECOC_SPECS, "STBC": STBC_SPECS, "CIEC": CIEC_SPECS}


OCR_DPI = 200
_OCR_ENGINE = None


def _ocr_engine():
    global _OCR_ENGINE
    if _OCR_ENGINE is None:
        from rapidocr_onnxruntime import RapidOCR

        _OCR_ENGINE = RapidOCR()
    return _OCR_ENGINE


def _ocr_words(pdf_path: Path, page_number: int) -> list[dict]:
    """Pages scannées : rastérisation + OCR (RapidOCR), coordonnées converties en points PDF."""
    try:
        import numpy
        import pymupdf

        engine = _ocr_engine()
    except Exception:
        return []
    with pymupdf.open(pdf_path) as doc:
        pix = doc[page_number - 1].get_pixmap(dpi=OCR_DPI)
    img = numpy.frombuffer(pix.samples, dtype=numpy.uint8).reshape(pix.height, pix.width, pix.n)
    if pix.n == 4:
        import cv2

        img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
    result, _ = engine(img)
    scale = 72.0 / OCR_DPI
    words = []
    for box, text, _conf in result or []:
        xs = [p[0] for p in box]
        ys = [p[1] for p in box]
        words.append({"text": text, "x0": min(xs) * scale, "x1": max(xs) * scale, "top": min(ys) * scale})
    return words


def iter_pages(pdf_path: Path, backend: str = "pymupdf"):
    """Yield (page_number, words, ocr_used) ; page sans texte (ou hybride : en-tête vectoriel + tableaux en image) => repli OCR."""
    if backend == "pymupdf":
        try:
            import pymupdf
        except ImportError:
            backend = "pdfplumber"
        else:
            with pymupdf.open(pdf_path) as doc:
                for i, page in enumerate(doc):
                    words = [
                        {"text": w[4], "x0": w[0], "x1": w[2], "top": w[1]}
                        for w in page.get_text("words")
                    ]
                    ocr_used = False
                    if len(words) < 25:
                        ocr_words = _ocr_words(pdf_path, i + 1)
                        if ocr_words:
                            words, ocr_used = ocr_words, True
                    yield i + 1, words, ocr_used
            return
    import pdfplumber
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            words = page.extract_words()
            ocr_used = False
            if len(words) < 25:
                ocr_words = _ocr_words(pdf_path, i + 1)
                if ocr_words:
                    words, ocr_used = ocr_words, True
            yield i + 1, words, ocr_used


def extract(pdf_path: Path, specs: list[ConceptSpec], backend: str = "pymupdf") -> tuple[list[dict], list[dict], list[int]]:
    pages: list[PageGeometry] = []
    prose_pages: list[PageGeometry] = []  # sans colonnes : dividendes annoncés en texte (p. affectation du résultat)
    ocr_pages: list[int] = []
    for page_number, words, ocr_used in iter_pages(pdf_path, backend):
        if ocr_used:
            ocr_pages.append(page_number)
        geo_lines = build_lines(words, tol=4.0 if ocr_used else 2.5)
        geo = PageGeometry(
            page_number=page_number,
            page_width=max((w["x1"] for w in words), default=0.0) + 10.0,
            lines=geo_lines,
            header_words=[w for w in words if unit_word(w["text"]) or w["text"] in CURRENCY_WORDS],
            year_words=year_words_of(words),
            comma_is_decimal=any(
                re.fullmatch(r"\(?\d{1,3}( \d{3})+\)?", n["token"])
                or re.fullmatch(r"\(?\d{4,},\d{1,2}\)?", n["token"])
                for line in geo_lines for n in line.numbers
            ),
        )
        detect_columns(geo)
        detect_years(geo)
        if geo.columns:
            pages.append(geo)
        else:
            prose_pages.append(geo)

    def attempt(spec: ConceptSpec, page: PageGeometry):
        candidate = find_concept(page, spec)
        if not candidate:
            return None, False
        try:
            vals = value_from(candidate, page, spec)
        except NotEvaluableError as e:
            return None, str(e)
        except ParseError:
            return None, True
        checks = [label_unique_check(page, spec)]
        rc = rate_check(spec, vals)
        if rc:
            checks.append(rc)
        return {"id": spec.id, "concept": spec.concept, **vals,
                "sourceRef": {"page": page.page_number},
                "checks": checks, "margin": candidate["margin"]}, False

    results_by_concept: dict[str, dict] = {}
    ordered: list[tuple[ConceptSpec, dict | None]] = []
    for spec in specs:
        found = None
        unreadable = False
        for page in pages:
            res, bad = attempt(spec, page)
            if res:
                found = res
            elif bad:
                unreadable = True
        if found is None and "/share" in spec.unit:
            for page in prose_pages:
                res, bad = attempt(spec, page)
                if res:
                    found = res
                elif bad:
                    unreadable = True
        ordered.append((spec, found, unreadable))
        if found:
            results_by_concept[spec.concept] = found

    if ocr_pages:
        print(f"OCR (RapidOCR) sur pages scannées : {', '.join(map(str, ocr_pages))}")

    extras = identity_checks(results_by_concept)
    values, missing = [], []
    for spec, found, unreadable in ordered:
        if found is None:
            if not spec.check_only:
                reason = (
                    unreadable
                    if isinstance(unreadable, str)
                    else (
                        f"ligne {spec.concept!r} trouvée mais nombre illisible après fusion des tokens"
                        if unreadable
                        else f"libellé {spec.concept!r} absent des états du document"
                    )
                )
                missing.append({"id": spec.id, "concept": spec.concept, "status": "non évalué",
                                "reason": reason})
            continue
        if spec.check_only:
            continue
        checks = found.pop("checks") + extras.get(spec.concept, [])
        found["confidence"] = score_confidence(checks, found.pop("margin"))
        found["checks"] = checks
        values.append(found)
    return values, missing, ocr_pages


def main() -> None:
    ap = argparse.ArgumentParser(description="Extraction géométrique avec confiance et checks R1 (ADR-004).")
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--doc-id", required=True)
    ap.add_argument("--company", required=True)
    ap.add_argument("--year", type=int, required=True)
    ap.add_argument("--backend", default="pymupdf", choices=["pymupdf", "pdfplumber"])
    args = ap.parse_args()

    if args.company not in SPECS:
        ap.error(f"société inconnue : {args.company} (connues : {', '.join(sorted(SPECS))})")
    values, missing, ocr_pages = extract(Path(args.pdf), SPECS[args.company], backend=args.backend)
    for r in values + missing:
        r["id"] = f"{r['id']}-{args.year}"

    found = len(values)
    total = found + len(missing)
    rate = found / total * 100 if total else 0.0
    now = datetime.now(timezone.utc).date().isoformat()

    record = {
        "company": args.company,
        "year": args.year,
        "period": {"start": f"{args.year}-01-01", "end": f"{args.year}-12-31", "type": "FY"},
        "document": args.doc_id,
        "extraction": {
            "tool": "pipeline/geometry.py",
            "engine": "geometry (pymupdf/pdfplumber) + exercices par tokens d'années + décimales à virgule per-share + checks R1 + confiance",
            "date": now,
            "rate": f"{rate:.0f}%",
            "found": found,
            "total": total,
            "verification": "agent_extracted — réserve : vérification humaine contre le PDF requise (ADR-003)",
        },
        "values": values,
        "notEvaluated": missing,
        "notes": [
            "Convention de page : sourceRef.page = position dans la visionneuse PDF (base 1) ; le numéro imprimé du document peut différer.",
            "Valeur principale en millions FCFA (= M XOF) ; valueUsd en milliers $EU quand le document fournit les deux monnaies.",
            "Exercices attribués aux colonnes par les tokens d'années de la page (ordre 2024|2025 ou 2025|2024 géré) ; repli sur la position des colonnes si aucune année détectée.",
        ],
    }

    out_dir = ROOT / "data" / "statements" / args.company
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{args.year}.json"

    if ocr_pages:
        record["extraction"]["engine"] += " + OCR RapidOCR (pages scannées)"
        record["notes"].append(
            "Pages scannées : texte reconstitué par OCR (RapidOCR) ; libellés parfois privés d'espaces — vérification humaine renforcée requise."
        )

    existing = None
    if out_path.exists():
        try:
            existing = json.loads(out_path.read_text())
        except json.JSONDecodeError:
            existing = None

    if existing:
        prev = existing.get("extraction", {}).get("verification")
        if isinstance(prev, dict) and prev.get("status") == "human_verified":
            def core(v):
                return {k: v.get(k) for k in ("concept", "value", "priorYear", "valueUsd", "priorYearUsd", "unit")}
            prev_cores = [core(v) for v in existing.get("values", [])]
            if prev_cores == [core(v) for v in values]:
                record["extraction"]["verification"] = prev
        prev_notes = existing.get("notes", [])
        record["notes"] = prev_notes + [n for n in record["notes"] if n not in prev_notes]

    out_path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n")

    lines = [
        f"# Rapport d'extraction géométrique — {args.doc_id}",
        "",
        f"Date : {now} — outil : `pipeline/geometry.py` — **taux : {rate:.0f}% ({found}/{total})**",
        "",
        "| Concept | Valeur | Unité | USD | Page | Confiance | Checks |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in values:
        usd = f"`{r['valueUsd']}`" if "valueUsd" in r else "—"
        checks = ", ".join(f"{c['id']}:{'✓' if c['pass'] else '✗'}" for c in r["checks"])
        lines.append(
            f"| {r['concept']} | `{r['value']}` | {r['unit']} | {usd} | p.{r['sourceRef']['page']} "
            f"| {r['confidence']['level']} ({r['confidence']['score']}) | {checks} |"
        )
    lines += ["", "## Non évalués (jamais devinés)", ""]
    if missing:
        for m in missing:
            lines.append(f"- {m['concept']} — {m['reason']}")
    else:
        lines.append("- aucun")
    lines += [
        "",
        "## Vérification humaine",
        "",
        f"Ouvrir le PDF original ({args.doc_id}, empreinte dans `data/documents/{args.doc_id}.json`) et vérifier les valeurs ci-dessus. Toute valeur vérifiée peut être requalifiée en enlevant la réserve.",
        "",
        "Convention : « Page » = position dans la visionneuse PDF (base 1) ; le numéro imprimé du document peut différer (couverture non numérotée).",
    ]
    if isinstance(record["extraction"]["verification"], dict):
        v = record["extraction"]["verification"]
        lines += [
            "",
            f"> Vérification humaine effectuée par {v.get('verifier', 'propriétaire')} le {v.get('date', now)} : {v.get('method', 'valeurs conformes')}, réserve `agent_extracted` levée (`human_verified`).",
        ]
    report = ROOT / "data" / "extraction-reports" / f"{args.doc_id}.md"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text("\n".join(lines) + "\n")
    print(f"extraction géométrique : {found}/{total} ({rate:.0f}%) ; non évalués : {len(missing)}")


if __name__ == "__main__":
    main()
