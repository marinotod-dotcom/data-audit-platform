from typing import List, Dict, Any, Optional
from pydantic import BaseModel


class Anomaly(BaseModel):
    dimension: str
    rule: str
    row_index: Optional[int] = None
    field: Optional[str] = None
    details: Dict[str, Any] = {}
    severity: str = "medium"  # low | medium | high


class DimensionResult(BaseModel):
    dimension: str
    score: float
    summary: Dict[str, Any] = {}
    anomalies: List[Anomaly] = []


class AuditRequest(BaseModel):
    dataset_id: str
    weights: Optional[Dict[str, float]] = None
    freshness_threshold_days: Optional[int] = None
    fuzzy_threshold: Optional[float] = None


class AuditResult(BaseModel):
    audit_id: str
    dataset_id: str
    filename: str
    row_count: int
    column_count: int
    global_score: float
    interpretation: str
    dimensions: Dict[str, DimensionResult]
    stats: Dict[str, Any] = {}
