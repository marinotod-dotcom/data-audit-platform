"""Tests unitaires des moteurs d'audit — exécuter avec: pytest"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
import pytest

from app.services.completeness_service import audit_completeness
from app.services.accuracy_service import audit_accuracy
from app.services.consistency_service import audit_consistency
from app.services.uniqueness_service import audit_uniqueness
from app.services.freshness_service import audit_freshness
from app.core.scoring import compute_global_score, interpret_score


def make_df(rows):
    return pd.DataFrame(rows)


def test_completeness_detects_missing_required_field():
    df = make_df([
        {"project_id": "P1", "project_name": "A", "client_name": "C", "start_date": "2025-01-01",
         "status": "Planned", "budget": "1000", "country": "France", "client_email": ""},
    ])
    result = audit_completeness(df)
    assert result.score < 100
    assert any(a.field == "client_email" for a in result.anomalies)


def test_accuracy_flags_invalid_email_and_date():
    df = make_df([
        {"project_id": "P1", "project_name": "A", "client_name": "C", "start_date": "not-a-date",
         "end_date": "2025-01-01", "status": "Planned", "budget": "1000", "currency": "EUR",
         "client_email": "invalid-email", "country": "France"},
    ])
    result = audit_accuracy(df)
    rules = {a.rule for a in result.anomalies}
    assert "valid_email_format" in rules
    assert "valid_date_format" in rules


def test_consistency_flags_start_after_end():
    df = make_df([
        {"start_date": "2025-06-01", "end_date": "2025-01-01", "status": "Planned",
         "budget": "1000", "country": "France", "postal_code": "75000"},
    ])
    result = audit_consistency(df)
    assert any(a.rule == "start_date <= end_date" for a in result.anomalies)


def test_uniqueness_detects_exact_duplicate_id():
    df = make_df([
        {"project_id": "P1", "project_name": "Alpha"},
        {"project_id": "P1", "project_name": "Beta"},
    ])
    result = audit_uniqueness(df)
    assert result.summary["exact_duplicates"] == 1


def test_uniqueness_detects_fuzzy_duplicate_names():
    df = make_df([
        {"project_id": "P1", "project_name": "SmartOne ERP"},
        {"project_id": "P2", "project_name": "Smart-One ERP"},
    ])
    result = audit_uniqueness(df, fuzzy_threshold=80)
    assert len(result.summary["fuzzy_duplicate_pairs"]) >= 1


def test_freshness_classifies_stale_records():
    df = make_df([{"last_modified": "2020-01-01"}])
    result = audit_freshness(df, recent_days=30, stale_days=90)
    assert result.summary["stale_count"] == 1


def test_global_score_and_interpretation():
    scores = {"completeness": 90, "accuracy": 90, "consistency": 90, "uniqueness": 90, "freshness": 90}
    score = compute_global_score(scores)
    assert score == pytest.approx(90, abs=0.5)
    assert interpret_score(score) == "Excellent"
