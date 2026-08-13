"""
Service d'orchestration de l'audit complet : exécute les 5 moteurs,
calcule le score global et assemble le résultat final.
"""
import uuid
import logging
from typing import Dict, Optional

import pandas as pd

from app.core.config import settings
from app.core.scoring import compute_global_score, interpret_score
from app.models.audit import AuditResult, DimensionResult

from app.services.completeness_service import audit_completeness
from app.services.accuracy_service import audit_accuracy
from app.services.consistency_service import audit_consistency
from app.services.uniqueness_service import audit_uniqueness
from app.services.freshness_service import audit_freshness

logger = logging.getLogger("audit_platform.audit_service")

# Registre en mémoire des audits exécutés (audit_id -> AuditResult)
_AUDITS: Dict[str, AuditResult] = {}


def run_full_audit(
    dataset_id: str,
    filename: str,
    df: pd.DataFrame,
    reference_df: Optional[pd.DataFrame] = None,
    weights: Optional[Dict[str, float]] = None,
    freshness_threshold_days: Optional[int] = None,
    fuzzy_threshold: Optional[float] = None,
) -> AuditResult:
    completeness = audit_completeness(df)
    accuracy = audit_accuracy(df, reference_df=reference_df)
    consistency = audit_consistency(df)
    uniqueness = audit_uniqueness(df, fuzzy_threshold=fuzzy_threshold)
    freshness = audit_freshness(df, stale_days=freshness_threshold_days)

    dimensions = {
        "completeness": completeness,
        "accuracy": accuracy,
        "consistency": consistency,
        "uniqueness": uniqueness,
        "freshness": freshness,
    }

    dimension_scores = {k: v.score for k, v in dimensions.items()}
    global_score = compute_global_score(dimension_scores, weights=weights)
    interpretation = interpret_score(global_score)

    total_anomalies = sum(len(d.anomalies) for d in dimensions.values())
    total_duplicates = (
        uniqueness.summary.get("exact_duplicates", 0)
        + uniqueness.summary.get("functional_duplicates", 0)
        + len(uniqueness.summary.get("fuzzy_duplicate_pairs", []))
    )
    total_missing_values = completeness.summary.get("total_missing_values", 0)
    total_rules_violated = consistency.summary.get("total_violations", 0)
    total_stale = freshness.summary.get("stale_count", 0)

    stats = {
        "total_anomalies": total_anomalies,
        "total_duplicates": total_duplicates,
        "total_missing_values": total_missing_values,
        "total_rules_violated": total_rules_violated,
        "total_stale_records": total_stale,
    }

    audit_id = str(uuid.uuid4())
    result = AuditResult(
        audit_id=audit_id,
        dataset_id=dataset_id,
        filename=filename,
        row_count=len(df),
        column_count=len(df.columns),
        global_score=global_score,
        interpretation=interpretation,
        dimensions=dimensions,
        stats=stats,
    )
    _AUDITS[audit_id] = result
    logger.info("Audit terminé: %s | score global=%.2f (%s)", audit_id, global_score, interpretation)
    return result


def run_single_dimension(
    dimension: str,
    df: pd.DataFrame,
    reference_df: Optional[pd.DataFrame] = None,
    **kwargs,
) -> DimensionResult:
    engines = {
        "completeness": lambda: audit_completeness(df),
        "accuracy": lambda: audit_accuracy(df, reference_df=reference_df),
        "consistency": lambda: audit_consistency(df),
        "uniqueness": lambda: audit_uniqueness(df, fuzzy_threshold=kwargs.get("fuzzy_threshold")),
        "freshness": lambda: audit_freshness(df, stale_days=kwargs.get("freshness_threshold_days")),
    }
    if dimension not in engines:
        raise ValueError(f"Dimension inconnue : {dimension}")
    return engines[dimension]()


def get_audit(audit_id: str) -> AuditResult:
    result = _AUDITS.get(audit_id)
    if result is None:
        raise KeyError(f"Audit introuvable : {audit_id}")
    return result
