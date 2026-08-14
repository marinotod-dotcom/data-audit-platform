// Client API minimal pour la plateforme d'audit.
// L'URL de base est configurable via window.API_BASE_URL (injectée par le HTML ou par défaut ci-dessous).
const API_BASE_URL = window.API_BASE_URL || "http://localhost:8000";

// Header requis quand l'API passe par un tunnel ngrok (gratuit) : sans lui,
// ngrok renvoie sa page interstitielle HTML "Visit Site" au lieu de la vraie
// réponse de l'API, ce qui casse le .json() côté client. Inoffensif si
// l'API n'est pas derrière ngrok (le backend l'ignore simplement).
const NGROK_HEADERS = { "ngrok-skip-browser-warning": "true" };

async function apiValidateFile(file) {
  const formData = new FormData();
  formData.append("file", file);
  const res = await fetch(`${API_BASE_URL}/api/datasets/validate`, {
    method: "POST",
    headers: { ...NGROK_HEADERS },
    body: formData,
    credentials: "include",
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail?.message || "Échec de la validation du fichier");
  }
  return res.json();
}

async function apiUploadFile(file) {
  const formData = new FormData();
  formData.append("file", file);
  const res = await fetch(`${API_BASE_URL}/api/datasets/upload`, {
    method: "POST",
    headers: { ...NGROK_HEADERS },
    body: formData,
    credentials: "include",
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail?.message || "Échec de l'upload");
  }
  return res.json();
}

async function apiRunAudit(datasetId, options = {}) {
  const res = await fetch(`${API_BASE_URL}/api/audit`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...NGROK_HEADERS },
    credentials: "include",
    body: JSON.stringify({
      dataset_id: datasetId,
      freshness_threshold_days: options.freshnessThresholdDays,
      fuzzy_threshold: options.fuzzyThreshold,
    }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail?.message || "Échec de l'audit");
  }
  return res.json();
}

async function apiGetAudit(auditId) {
  const res = await fetch(`${API_BASE_URL}/api/audit/${auditId}`, {
    headers: { ...NGROK_HEADERS },
    credentials: "include",
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail?.message || "Échec de la récupération de l'audit");
  }
  return res.json();
}