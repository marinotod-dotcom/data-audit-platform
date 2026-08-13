import logging
from pathlib import Path

import pandas as pd
from fastapi import APIRouter, HTTPException

from app.services import csv_service, audit_service
from app.models.audit import AuditRequest, AuditResult, DimensionResult

logger = logging.getLogger("audit_platform.api.audit")
router = APIRouter(prefix="/api/audit", tags=["audit"])

REFERENCE_CSV_PATH = Path(__file__).resolve().parents[3] / "data" / "reference_clients.csv"

_reference_df_cache = None


def _load_reference_df():
    global _reference_df_cache
    if _reference_df_cache is None and REFERENCE_CSV_PATH.exists():
        _reference_df_cache = pd.read_csv(REFERENCE_CSV_PATH, dtype=str)
    return _reference_df_cache


def _get_dataset_or_404(dataset_id: str):
    try:
        return csv_service.get_dataset(dataset_id)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Dataset introuvable : {dataset_id}")


@router.post("", response_model=AuditResult)
def run_audit(request: AuditRequest):
    """Exécute l'audit complet (5 dimensions) sur un dataset déjà chargé."""
    filename, df = _get_dataset_or_404(request.dataset_id)
    reference_df = _load_reference_df()

    result = audit_service.run_full_audit(
        dataset_id=request.dataset_id,
        filename=filename,
        df=df,
        reference_df=reference_df,
        weights=request.weights,
        freshness_threshold_days=request.freshness_threshold_days,
        fuzzy_threshold=request.fuzzy_threshold,
    )
    return result


@router.post("/{dimension}", response_model=DimensionResult)
def run_dimension_audit(dimension: str, request: AuditRequest):
    """Exécute l'audit d'une seule dimension : completeness | accuracy | consistency | uniqueness | freshness."""
    filename, df = _get_dataset_or_404(request.dataset_id)
    reference_df = _load_reference_df()

    try:
        result = audit_service.run_single_dimension(
            dimension, df, reference_df=reference_df,
            fuzzy_threshold=request.fuzzy_threshold,
            freshness_threshold_days=request.freshness_threshold_days,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return result


@router.get("/{audit_id}", response_model=AuditResult)
def get_audit_result(audit_id: str):
    try:
        return audit_service.get_audit(audit_id)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Audit introuvable : {audit_id}")
