"""
Service de gestion des fichiers CSV : validation de structure,
stockage temporaire sécurisé et registre en mémoire des datasets
chargés (dataset_id -> DataFrame + métadonnées).
"""
import os
import re
import uuid
import logging
from typing import Dict, Tuple, Optional

import pandas as pd

from app.core.config import settings
from app.models.dataset import ValidationResult, UploadResult

logger = logging.getLogger("audit_platform.csv_service")

# Registre en mémoire des datasets chargés (suffisant pour un prototype)
_DATASETS: Dict[str, Dict] = {}


def _sanitize_filename(filename: str) -> str:
    """Empêche les noms de fichiers dangereux (path traversal, caractères spéciaux)."""
    filename = os.path.basename(filename)
    filename = re.sub(r"[^a-zA-Z0-9._-]", "_", filename)
    return filename or "upload.csv"


def _check_extension(filename: str) -> bool:
    return any(filename.lower().endswith(ext) for ext in settings.ALLOWED_EXTENSIONS)


def validate_csv_bytes(filename: str, content: bytes) -> Tuple[ValidationResult, Optional[pd.DataFrame]]:
    """Valide la structure d'un CSV sans encore l'enregistrer comme dataset actif."""
    errors = []
    warnings = []

    safe_name = _sanitize_filename(filename)

    if not _check_extension(safe_name):
        errors.append(f"Extension non autorisée. Extensions acceptées : {settings.ALLOWED_EXTENSIONS}")

    size_mb = len(content) / (1024 * 1024)
    if size_mb > settings.MAX_FILE_SIZE_MB:
        errors.append(f"Fichier trop volumineux ({size_mb:.1f} Mo > {settings.MAX_FILE_SIZE_MB} Mo).")

    if errors:
        return ValidationResult(
            filename=safe_name, is_valid=False, row_count=0, column_count=0,
            detected_columns=[], missing_expected_columns=[], unexpected_columns=[],
            errors=errors, warnings=warnings,
        ), None

    try:
        from io import BytesIO
        df = pd.read_csv(BytesIO(content), dtype=str, keep_default_na=True)
    except Exception as exc:  # pragma: no cover - parsing errors are user-facing
        logger.warning("Erreur de parsing CSV pour %s", safe_name)
        errors.append(f"Impossible de lire le fichier CSV : {type(exc).__name__}")
        return ValidationResult(
            filename=safe_name, is_valid=False, row_count=0, column_count=0,
            detected_columns=[], missing_expected_columns=[], unexpected_columns=[],
            errors=errors, warnings=warnings,
        ), None

    detected_columns = list(df.columns)
    missing = [c for c in settings.EXPECTED_COLUMNS if c not in detected_columns]
    unexpected = [c for c in detected_columns if c not in settings.EXPECTED_COLUMNS]

    if missing:
        warnings.append(f"Colonnes attendues manquantes : {missing}")
    if unexpected:
        warnings.append(f"Colonnes inattendues détectées : {unexpected}")
    if df.empty:
        errors.append("Le fichier CSV ne contient aucune ligne de données.")

    is_valid = len(errors) == 0

    preview = df.head(5).fillna("").to_dict(orient="records")

    result = ValidationResult(
        filename=safe_name,
        is_valid=is_valid,
        row_count=len(df),
        column_count=len(detected_columns),
        detected_columns=detected_columns,
        missing_expected_columns=missing,
        unexpected_columns=unexpected,
        errors=errors,
        warnings=warnings,
        preview=preview,
    )
    return result, (df if is_valid else None)


def register_dataset(filename: str, df: pd.DataFrame) -> UploadResult:
    """Enregistre un dataset validé en mémoire et retourne son identifiant."""
    dataset_id = str(uuid.uuid4())
    _DATASETS[dataset_id] = {"filename": filename, "df": df}
    logger.info("Dataset enregistré: %s (%d lignes)", dataset_id, len(df))
    return UploadResult(
        dataset_id=dataset_id,
        filename=filename,
        row_count=len(df),
        column_count=len(df.columns),
        message="Dataset chargé avec succès.",
    )


def get_dataset(dataset_id: str) -> Tuple[str, pd.DataFrame]:
    entry = _DATASETS.get(dataset_id)
    if entry is None:
        raise KeyError(f"Dataset introuvable : {dataset_id}")
    return entry["filename"], entry["df"]

