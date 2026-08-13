"""
Moteur d'audit d'exactitude.
Deux niveaux :
  - validation intrinsèque : formats (email, date, montant), valeurs autorisées
  - validation externe simulée : rapprochement avec reference_clients.csv
"""
import re
from datetime import datetime
from typing import Optional

import pandas as pd

from app.core.config import settings
from app.models.audit import DimensionResult, Anomaly

EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")


def _is_valid_date(value: str) -> bool:
    if not value or pd.isna(value):
        return False
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            datetime.strptime(str(value).strip(), fmt)
            return True
        except ValueError:
            continue
    return False


def _is_valid_budget(value) -> bool:
    try:
        return float(value) > 0
    except (TypeError, ValueError):
        return False


def audit_accuracy(df: pd.DataFrame, reference_df: Optional[pd.DataFrame] = None) -> DimensionResult:
    total_rows = len(df)
    anomalies = []
    checks_run = 0
    checks_failed = 0

    for idx, row in df.iterrows():
        # Email
        if "client_email" in df.columns:
            checks_run += 1
            email = str(row.get("client_email", "") or "")
            if email and not EMAIL_RE.match(email.strip()):
                checks_failed += 1
                anomalies.append(Anomaly(
                    dimension="accuracy", rule="valid_email_format", row_index=int(idx),
                    field="client_email", details={"value": email}, severity="medium",
                ))

        # Dates
        for date_field in ("start_date", "end_date", "last_modified"):
            if date_field in df.columns:
                value = row.get(date_field)
                if value and not pd.isna(value):
                    checks_run += 1
                    if not _is_valid_date(value):
                        checks_failed += 1
                        anomalies.append(Anomaly(
                            dimension="accuracy", rule="valid_date_format", row_index=int(idx),
                            field=date_field, details={"value": str(value)}, severity="high",
                        ))

        # Budget
        if "budget" in df.columns:
            checks_run += 1
            if not _is_valid_budget(row.get("budget")):
                checks_failed += 1
                anomalies.append(Anomaly(
                    dimension="accuracy", rule="valid_positive_budget", row_index=int(idx),
                    field="budget", details={"value": str(row.get("budget"))}, severity="high",
                ))

        # Statut autorisé
        if "status" in df.columns:
            checks_run += 1
            status = str(row.get("status", "") or "").strip()
            if status and status not in settings.VALID_STATUSES:
                checks_failed += 1
                anomalies.append(Anomaly(
                    dimension="accuracy", rule="valid_status_value", row_index=int(idx),
                    field="status", details={"value": status, "allowed": settings.VALID_STATUSES}, severity="medium",
                ))

        # Devise autorisée
        if "currency" in df.columns:
            checks_run += 1
            currency = str(row.get("currency", "") or "").strip()
            if currency and currency not in settings.VALID_CURRENCIES:
                checks_failed += 1
                anomalies.append(Anomaly(
                    dimension="accuracy", rule="valid_currency_value", row_index=int(idx),
                    field="currency", details={"value": currency}, severity="low",
                ))

    # Validation externe simulée : rapprochement client_name/client_email avec reference_clients.csv
    external_mismatches = 0
    if reference_df is not None and "client_name" in df.columns and "client_email" in df.columns:
        ref_lookup = {
            str(r["client_name"]).strip().lower(): str(r["client_email"]).strip().lower()
            for _, r in reference_df.iterrows()
        }
        for idx, row in df.iterrows():
            client_name = str(row.get("client_name", "") or "").strip().lower()
            client_email = str(row.get("client_email", "") or "").strip().lower()
            if client_name in ref_lookup and client_email and ref_lookup[client_name] != client_email:
                external_mismatches += 1
                anomalies.append(Anomaly(
                    dimension="accuracy", rule="external_reference_mismatch", row_index=int(idx),
                    field="client_email",
                    details={
                        "value": client_email,
                        "expected_from_reference": ref_lookup[client_name],
                        "client_name": row.get("client_name"),
                    },
                    severity="medium",
                ))

    score = round(100 * (checks_run - checks_failed) / checks_run, 2) if checks_run else 100.0

    summary = {
        "checks_run": checks_run,
        "checks_failed": checks_failed,
        "external_reference_used": reference_df is not None,
        "external_mismatches": external_mismatches,
    }

    return DimensionResult(dimension="accuracy", score=score, summary=summary, anomalies=anomalies)
