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

# CORS : les URLs Cloud Shell Web Preview envoient des cookies d'authentification
# cross-origin (credentials), ce qui interdit l'usage de allow_origins=["*"].
# On autorise donc explicitement soit localhost/IP (dev), soit tout sous-domaine
# Cloud Shell (*-cs-*.cloudshell.dev), via une regex, avec credentials activés.
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=(
        r"^https?://"
        r"(localhost|127\.0\.0\.1|\d+\.\d+\.\d+\.\d+)"
        r"(:\d+)?$"
        r"|^https://[a-zA-Z0-9-]+\.trycloudflare\.com$"
        r"|^https://\d+-cs-[a-zA-Z0-9-]+\.cloudshell\.dev$"
    ),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(health.router)
app.include_router(upload.router)
app.include_router(audit.router)


@app.get("/")
def root():
    return {"message": "Data Quality Audit Platform API", "docs": "/docs"} 
