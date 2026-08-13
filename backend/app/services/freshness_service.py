"""Moteur d'audit d'actualité : classe les données selon l'âge de last_modified."""
from datetime import datetime
from typing import Optional
import pandas as pd

from app.core.config import settings
from app.models.audit import DimensionResult, Anomaly


def _parse_date(value) -> Optional[datetime]:
    if value is None or (isinstance(value, float) and pd.isna(value)) or str(value).strip() == "":
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(str(value).strip(), fmt)
        except ValueError:
            continue
    return None


def audit_freshness(
    df: pd.DataFrame,
    recent_days: Optional[int] = None,
    stale_days: Optional[int] = None,
) -> DimensionResult:
    recent_days = recent_days if recent_days is not None else settings.FRESHNESS_RECENT_DAYS
    stale_days = stale_days if stale_days is not None else settings.FRESHNESS_STALE_DAYS

    total_rows = len(df)
    anomalies = []
    n_recent = n_aging = n_stale = n_unparseable = 0
    now = datetime.now()

    if "last_modified" not in df.columns:
        return DimensionResult(
            dimension="freshness", score=100.0,
            summary={"error": "Colonne 'last_modified' absente."}, anomalies=[],
        )

    for idx, value in df["last_modified"].items():
        parsed = _parse_date(value)
        if parsed is None:
            n_unparseable += 1
            anomalies.append(Anomaly(
                dimension="freshness", rule="valid_last_modified_date", row_index=int(idx),
                field="last_modified", details={"value": str(value)}, severity="medium",
            ))
            continue

        age_days = (now - parsed).days
        if age_days <= recent_days:
            n_recent += 1
        elif age_days <= stale_days:
            n_aging += 1
        else:
            n_stale += 1
            anomalies.append(Anomaly(
                dimension="freshness", rule="data_not_stale", row_index=int(idx),
                field="last_modified",
                details={"value": str(value), "age_days": age_days, "threshold_days": stale_days},
                severity="low",
            ))

    denom = total_rows if total_rows else 1
    freshness_rate = round(100 * (n_recent + n_aging) / denom, 2)
    score = round(100 * n_recent / denom + 50 * n_aging / denom, 2)  # récent=plein poids, ancien=demi-poids
    score = min(score, 100.0)

    summary = {
        "recent_threshold_days": recent_days,
        "stale_threshold_days": stale_days,
        "recent_count": n_recent,
        "aging_count": n_aging,
        "stale_count": n_stale,
        "unparseable_count": n_unparseable,
        "freshness_rate": freshness_rate,
    }

    return DimensionResult(dimension="freshness", score=score, summary=summary, anomalies=anomalies)
