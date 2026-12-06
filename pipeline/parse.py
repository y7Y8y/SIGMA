import re
from dataclasses import dataclass
from typing import Optional


class ParseError(ValueError):
    pass


def parse_statement_column(raw: str) -> int:
    s = raw.strip()
    negative = s.startswith("(") and s.endswith(")")
    body = s[1:-1] if negative else s
    digits = body.replace(" ", "").replace("\u202f", "").replace("\xa0", "")
    if not digits.isdigit():
        raise ParseError(f"nombre d'état financier illisible : {raw!r}")
    value = int(digits)
    return -value if negative else value


def split_statement_columns(tail: str) -> tuple[int, int]:
    tokens = re.findall(r"\(\s*[\d\s]+?\s*\)|\d+", tail)
    if len(tokens) % 2 != 0 or len(tokens) == 0:
        raise ParseError(f"colonnes d'années non reconnaissables : {tail!r}")
    half = len(tokens) // 2
    current = parse_statement_column(" ".join(tokens[:half]))
    prior = parse_statement_column(" ".join(tokens[half:]))
    return current, prior


def parse_prose_number(raw: str) -> int:
    s = raw.strip()
    digits = s.replace(".", "").replace(",", "").replace(" ", "")
    if not digits.isdigit():
        raise ParseError(f"nombre en prose illisible : {raw!r}")
    return int(digits)


@dataclass
class ConceptSpec:
    id: str
    concept: str
    kind: str
    pattern: str
    unit: str
    flags: int = re.MULTILINE

    def extract(self, pages_text: list[tuple[int, str]]) -> Optional[dict]:
        rx = re.compile(self.pattern, self.flags)
        for page_number, text in pages_text:
            match = rx.search(text)
            if match:
                try:
                    raw = match.group(1)
                    if self.kind == "prose":
                        value, prior = parse_prose_number(raw), None
                    else:
                        value, prior = split_statement_columns(raw)
                except ParseError:
                    continue
                result = {
                    "id": self.id,
                    "concept": self.concept,
                    "value": value,
                    "unit": self.unit,
                    "sourceRef": {"page": page_number + 1},
                    "raw": raw.strip(),
                }
                if prior is not None:
                    result["priorYear"] = prior
                return result
        return None
