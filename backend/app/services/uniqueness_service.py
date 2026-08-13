"""
Moteur d'audit d'unicité : détecte les doublons exacts, fonctionnels et flous.
"""
from typing import Optional
import pandas as pd

from app.core.config import settings
from app.models.audit import DimensionResult, Anomaly
from app.utils.fuzzy_matching import find_fuzzy_duplicates


def audit_uniqueness(df: pd.DataFrame, fuzzy_threshold: Optional[float] = None) -> DimensionResult:
    total_rows = len(df)
    anomalies = []

    threshold = fuzzy_threshold if fuzzy_threshold is not None else settings.FUZZY_THRESHOLD_POSSIBLE

    # 1) Doublons exacts sur project_id
    exact_dupes = 0
    if "project_id" in df.columns:
        dup_mask = df["project_id"].duplicated(keep=False) & df["project_id"].notna() & (df["project_id"] != "")
        exact_dupes = int(df["project_id"].duplicated(keep="first").sum())
        for idx in df.index[dup_mask]:
            anomalies.append(Anomaly(
                dimension="uniqueness", rule="exact_duplicate_project_id", row_index=int(idx),
                field="project_id", details={"value": df.at[idx, "project_id"]}, severity="high",
            ))

    # 2) Doublons fonctionnels : project_name + client_name identiques
    functional_dupes = 0
    if "project_name" in df.columns and "client_name" in df.columns:
        combo = (df["project_name"].astype(str).str.strip().str.lower() + "||" +
                 df["client_name"].astype(str).str.strip().str.lower())
        dup_mask = combo.duplicated(keep=False) & (combo != "||")
        functional_dupes = int(combo.duplicated(keep="first").sum())
        for idx in df.index[dup_mask]:
            anomalies.append(Anomaly(
                dimension="uniqueness", rule="functional_duplicate_name_client", row_index=int(idx),
                details={"project_name": df.at[idx, "project_name"], "client_name": df.at[idx, "client_name"]},
                severity="medium",
            ))

    # 3) Doublons flous (fuzzy matching) sur project_name
    fuzzy_pairs = []
    if "project_name" in df.columns:
        values = list(zip(df.index.tolist(), df["project_name"].tolist()))
        fuzzy_matches = find_fuzzy_duplicates(values, threshold=threshold)
        for idx_a, idx_b, text_a, text_b, score in fuzzy_matches:
            severity = "high" if score >= settings.FUZZY_THRESHOLD_PROBABLE else "medium"
            classification = "doublon probable" if score >= settings.FUZZY_THRESHOLD_PROBABLE else "doublon potentiel"
            fuzzy_pairs.append({
                "record_a": int(idx_a), "record_b": int(idx_b),
                "value_a": text_a, "value_b": text_b,
                "similarity": score, "classification": classification,
            })
            anomalies.append(Anomaly(
                dimension="uniqueness", rule="fuzzy_duplicate_project_name",
                row_index=int(idx_a), field="project_name",
                details={
                    "compared_row": int(idx_b), "value_a": text_a, "value_b": text_b,
                    "similarity": score, "classification": classification,
                },
                severity=severity,
            ))

    total_issue_rows = len({a.row_index for a in anomalies if a.row_index is not None})
    score = round(100 * (total_rows - total_issue_rows) / total_rows, 2) if total_rows else 100.0

    summary = {
        "exact_duplicates": exact_dupes,
        "functional_duplicates": functional_dupes,
        "fuzzy_duplicate_pairs": fuzzy_pairs,
        "fuzzy_threshold_used": threshold,
        "affected_rows": total_issue_rows,
    }

    return DimensionResult(dimension="uniqueness", score=score, summary=summary, anomalies=anomalies)
