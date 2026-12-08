"""Événements sur titres (traite RISQ-007).

Toute comparaison multi-dates de cours, BPA ou nombres d'actions passe par le
référentiel data/referential/corporate-events.json. Aucun ajustement implicite :
les fonctions retournent None (non évalué) plutôt que de deviner un facteur.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVENTS_PATH = ROOT / "data" / "referential" / "corporate-events.json"

UNIT_XOF_MULTIPLIERS = {
    "XOF": 1.0,
    "k XOF": 1e3,
    "M XOF": 1e6,
    "Md XOF": 1e9,
}


def load_events(path: Path = EVENTS_PATH) -> list[dict]:
    return json.loads(path.read_text())["events"]


def split_factor_between(events: list[dict], ticker: str, start_exclusive: str, end_inclusive: str) -> float:
    """Facteur cumulé des fractionnements de `ticker` dans la fenêtre (début exclu, fin incluse).

    Convertit une grandeur par action ancienne en grandeur par action nouvelle :
    facteur 10 = une action ancienne vaut 10 nouvelles (prix et BPA ÷10,
    nombre d'actions ×10).
    """
    factor = 1.0
    for event in events:
        if (
            event.get("ticker") == ticker
            and event.get("type") == "split"
            and start_exclusive < event.get("date", "") <= end_inclusive
        ):
            factor *= float(event.get("factorNewPerOld", 1))
    return factor


def to_xof(value, unit) -> float | None:
    """Convertit une valeur monétaire en XOF selon son unité ; None si non convertible.

    Les unités par action (« XOF/share ») sont déjà des XOF par action : elles
    sont converties telles quelles afin de servir au numérateur d'une division
    par action.
    """
    if value is None or unit is None:
        return None
    if unit in UNIT_XOF_MULTIPLIERS:
        return float(value) * UNIT_XOF_MULTIPLIERS[unit]
    per_share = unit.split("/", 1)[0].strip()
    if unit.endswith("/share") and per_share in UNIT_XOF_MULTIPLIERS:
        return float(value) * UNIT_XOF_MULTIPLIERS[per_share]
    return None


def value_confidence(value: dict) -> str | None:
    confidence = value.get("confidence")
    if isinstance(confidence, dict):
        return confidence.get("level")
    return None
