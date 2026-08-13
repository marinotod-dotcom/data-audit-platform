import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import health, upload, audit

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger("audit_platform")

app = FastAPI(
    title="Data Quality Audit Platform",
    description="API d'audit de la qualité et de l'intégrité de jeux de données CSV.",
    version="1.0.0",
)

# CORS ouvert pour le prototype (frontend servi sur un autre port/conteneur)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(upload.router)
app.include_router(audit.router)


@app.get("/")
def root():
    return {"message": "Data Quality Audit Platform API", "docs": "/docs"}
