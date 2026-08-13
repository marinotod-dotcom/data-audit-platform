from typing import List, Optional
from pydantic import BaseModel


class ColumnInfo(BaseModel):
    name: str
    dtype: str
    sample_values: List[str] = []


class ValidationResult(BaseModel):
    filename: str
    is_valid: bool
    row_count: int
    column_count: int
    detected_columns: List[str]
    missing_expected_columns: List[str]
    unexpected_columns: List[str]
    errors: List[str] = []
    warnings: List[str] = []
    preview: List[dict] = []


class UploadResult(BaseModel):
    dataset_id: str
    filename: str
    row_count: int
    column_count: int
    message: str
