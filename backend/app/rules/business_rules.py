"""
Moteur de règles métier pour la cohérence.
Chaque règle est une fonction (row) -> Optional[str] :
  - retourne None si la règle est respectée
  - retourne un message d'erreur si elle est violée
Cette forme déclarative permet d'ajouter/désactiver des règles facilement.
"""
from datetime import datetime
from typing import Callable, Dict, Optional

import pandas as pd

from app.core.config import settings


def _parse_date(value) -> Optional[datetime]:
    if value is None or (isinstance(value, float) and pd.isna(value)) or str(value).strip() == "":
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(str(value).strip(), fmt)
        except ValueError:
            continue
    return None


def rule_start_before_end(row) -> Optional[str]:
    """start_date <= end_date"""
    start = _parse_date(row.get("start_date"))
    end = _parse_date(row.get("end_date"))
    if start and end and start > end:
        return f"start_date ({row.get('start_date')}) postérieure à end_date ({row.get('end_date')})"
    return None


def rule_completed_has_end_date(row) -> Optional[str]:
    """Un projet Completed doit avoir une end_date renseignée."""
    status = str(row.get("status", "") or "").strip()
    end = row.get("end_date")
    if status == "Completed" and (end is None or (isinstance(end, float) and pd.isna(end)) or str(end).strip() == ""):
        return "Statut 'Completed' sans end_date renseignée"
    return None


def rule_planned_not_past_end_date(row) -> Optional[str]:
    """Un projet Planned ne devrait pas avoir une end_date déjà passée."""
    status = str(row.get("status", "") or "").strip()
    end = _parse_date(row.get("end_date"))
    if status == "Planned" and end and end < datetime.now():
        return f"Statut 'Planned' avec end_date déjà passée ({row.get('end_date')})"
    return None


def rule_postal_code_matches_country(row) -> Optional[str]:
    """Le postal_code doit avoir une longueur compatible avec le country."""
    country = str(row.get("country", "") or "").strip()
    postal = str(row.get("postal_code", "") or "").strip()
    expected_len = settings.POSTAL_CODE_LENGTH.get(country)
    if expected_len and postal and len(postal) != expected_len:
        return f"Code postal '{postal}' incompatible avec le pays '{country}' (longueur attendue: {expected_len})"
    return None


def rule_positive_budget(row) -> Optional[str]:
    """Le budget doit être positif."""
    try:
        if float(row.get("budget")) <= 0:
            return f"Budget non positif : {row.get('budget')}"
    except (TypeError, ValueError):
        return None  # géré par accuracy_service (format), pas par cette règle
    return None


# Registre des règles actives : nom -> fonction
ACTIVE_RULES: Dict[str, Callable] = {
    "start_date <= end_date": rule_start_before_end,
    "completed_status_requires_end_date": rule_completed_has_end_date,
    "planned_status_not_past_end_date": rule_planned_not_past_end_date,
    "postal_code_compatible_with_country": rule_postal_code_matches_country,
    "positive_budget": rule_positive_budget,
}
