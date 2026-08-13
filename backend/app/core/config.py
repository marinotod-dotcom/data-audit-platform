"""
Configuration centrale de la plateforme d'audit.
Regroupe les champs obligatoires, les seuils et les pondérations,
afin que les moteurs d'audit restent génériques et paramétrables.
"""
from typing import Dict, List


class Settings:
    # --- Upload ---
    UPLOAD_DIR: str = "data/uploads"
    ALLOWED_EXTENSIONS: List[str] = [".csv"]
    ALLOWED_MIME_TYPES: List[str] = ["text/csv", "application/vnd.ms-excel", "text/plain"]
    MAX_FILE_SIZE_MB: int = 20

    # --- Colonnes attendues du référentiel projets ---
    EXPECTED_COLUMNS: List[str] = [
        "project_id", "project_name", "client_name", "project_manager",
        "start_date", "end_date", "status", "budget", "currency",
        "country", "postal_code", "last_modified", "client_email",
    ]

    # --- Complétude ---
    REQUIRED_FIELDS: List[str] = [
        "project_id", "project_name", "client_name", "start_date",
        "status", "budget", "country", "client_email",
    ]

    # --- Exactitude ---
    VALID_STATUSES: List[str] = ["Planned", "In Progress", "Completed", "On Hold", "Cancelled"]
    VALID_CURRENCIES: List[str] = ["EUR", "USD", "GBP", "MGA", "CHF"]

    # --- Unicité (fuzzy matching) ---
    FUZZY_THRESHOLD_PROBABLE: float = 90.0
    FUZZY_THRESHOLD_POSSIBLE: float = 80.0
    FUZZY_MATCH_FIELDS: List[str] = ["project_name"]

    # --- Actualité ---
    FRESHNESS_RECENT_DAYS: int = 30
    FRESHNESS_STALE_DAYS: int = 90

    # --- Scoring global (pondérations par défaut, personnalisables via l'API) ---
    DEFAULT_WEIGHTS: Dict[str, float] = {
        "completeness": 0.20,
        "accuracy": 0.25,
        "consistency": 0.20,
        "uniqueness": 0.20,
        "freshness": 0.15,
    }

    # --- Interprétation du score global ---
    SCORE_THRESHOLDS: Dict[str, float] = {
        "Excellent": 90.0,
        "Bon": 75.0,
        "Moyen": 60.0,
        "Critique": 0.0,
    }

    # --- Codes postaux : longueur attendue par pays (simplifié, extensible) ---
    POSTAL_CODE_LENGTH: Dict[str, int] = {
        "France": 5,
        "Germany": 5,
        "Spain": 5,
        "Italy": 5,
        "United States": 5,
        "United Kingdom": 6,
        "Madagascar": 3,
        "Belgium": 4,
        "Netherlands": 6,
        "Switzerland": 4,
    }


settings = Settings()
