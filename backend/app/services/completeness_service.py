"""Moteur d'audit de complétude : taux de remplissage des champs obligatoires."""
import pandas as pd
from app.core.config import settings
from app.models.audit import DimensionResult, Anomaly


def audit_completeness(df: pd.DataFrame) -> DimensionResult:
    total_rows = len(df)
    required = [f for f in settings.REQUIRED_FIELDS if f in df.columns]

    per_field = {}
    anomalies = []

    for field in required:
        series = df[field]
        empty_mask = series.isna() | (series.astype(str).str.strip() == "")
        n_missing = int(empty_mask.sum())
        rate = round(100 * (total_rows - n_missing) / total_rows, 2) if total_rows else 0.0
        per_field[field] = {"missing": n_missing, "completion_rate": rate}

        for idx in df.index[empty_mask]:
            anomalies.append(Anomaly(
                dimension="completeness",
                rule="required_field_present",
                row_index=int(idx),
                field=field,
                details={"message": f"Champ obligatoire '{field}' vide ou manquant."},
                severity="high",
            ))

    if required:
        score = round(sum(v["completion_rate"] for v in per_field.values()) / len(required), 2)
    else:
        score = 100.0

    summary = {
        "required_fields": required,
        "per_field": per_field,
        "total_rows": total_rows,
        "total_missing_values": sum(v["missing"] for v in per_field.values()),
    }

    return DimensionResult(dimension="completeness", score=score, summary=summary, anomalies=anomalies)
