import logging
from fastapi import APIRouter, UploadFile, File, HTTPException

from app.services import csv_service
from app.models.dataset import ValidationResult, UploadResult

logger = logging.getLogger("audit_platform.api.upload")
router = APIRouter(prefix="/api/datasets", tags=["datasets"])


@router.post("/validate", response_model=ValidationResult)
async def validate_dataset(file: UploadFile = File(...)):
    """Vérifie l'extension, la structure et les colonnes d'un CSV sans l'enregistrer."""
    content = await file.read()
    result, _ = csv_service.validate_csv_bytes(file.filename, content)
    return result


@router.post("/upload", response_model=UploadResult)
async def upload_dataset(file: UploadFile = File(...)):
    """Valide puis enregistre le dataset en mémoire, retourne un dataset_id."""
    content = await file.read()
    validation, df = csv_service.validate_csv_bytes(file.filename, content)

    if not validation.is_valid or df is None:
        raise HTTPException(status_code=400, detail={
            "message": "Le fichier n'a pas passé la validation.",
            "errors": validation.errors,
        })

    result = csv_service.register_dataset(validation.filename, df)
    return result
