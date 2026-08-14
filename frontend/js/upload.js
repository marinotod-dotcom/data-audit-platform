// Gère la sélection du fichier, la validation de structure et l'upload.
let currentFile = null;
let currentDatasetId = null;

const dropZone = document.getElementById("drop-zone");
const fileInput = document.getElementById("file-input");
const browseBtn = document.getElementById("browse-btn");
const selectedFilename = document.getElementById("selected-filename");
const validationOutput = document.getElementById("validation-output");
const uploadBtn = document.getElementById("upload-btn");
const configSection = document.getElementById("config-section");

// Icônes ligne, cohérentes avec la charte monochrome (aucune couleur de statut).
const ICONS = {
  ok: `<svg viewBox="0 0 24 24" fill="none"><path d="M20 6L9 17L4 12" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  error: `<svg viewBox="0 0 24 24" fill="none"><path d="M6 6L18 18M18 6L6 18" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  warning: `<svg viewBox="0 0 24 24" fill="none"><path d="M12 9V13" stroke="currentColor" stroke-width="2" stroke-linecap="round"/><circle cx="12" cy="16.5" r="1" fill="currentColor"/><path d="M10.29 3.86L1.82 18a1 1 0 0 0 .86 1.5h18.64a1 1 0 0 0 .86-1.5L13.71 3.86a1 1 0 0 0-1.72 0Z" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/></svg>`,
  package: `<svg viewBox="0 0 24 24" fill="none"><path d="M21 8L12 3L3 8L12 13L21 8Z" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/><path d="M3 8V16L12 21L21 16V8" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/><path d="M12 13V21" stroke="currentColor" stroke-width="1.6"/></svg>`,
};

browseBtn.addEventListener("click", () => fileInput.click());

fileInput.addEventListener("change", (e) => {
  if (e.target.files.length) handleFileSelected(e.target.files[0]);
});

["dragenter", "dragover"].forEach((evt) =>
  dropZone.addEventListener(evt, (e) => {
    e.preventDefault();
    dropZone.classList.add("dragover");
  })
);
["dragleave", "drop"].forEach((evt) =>
  dropZone.addEventListener(evt, (e) => {
    e.preventDefault();
    dropZone.classList.remove("dragover");
  })
);
dropZone.addEventListener("drop", (e) => {
  const file = e.dataTransfer.files[0];
  if (file) handleFileSelected(file);
});

function formatFileSize(bytes) {
  if (bytes < 1024) return `${bytes} o`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} Ko`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} Mo`;
}

async function handleFileSelected(file) {
  currentFile = file;
  currentDatasetId = null;
  selectedFilename.textContent = `${file.name} · ${formatFileSize(file.size)}`;
  validationOutput.innerHTML = `<div class="validation-box"><span class="vb-icon">${ICONS.package}</span><span class="vb-body">Validation en cours…</span></div>`;
  uploadBtn.disabled = true;
  uploadBtn.textContent = "Valider et charger";

  try {
    const result = await apiValidateFile(file);
    renderValidation(result);
    uploadBtn.disabled = !result.is_valid;
  } catch (err) {
    validationOutput.innerHTML = `<div class="validation-box error"><span class="vb-icon">${ICONS.error}</span><span class="vb-body"><span class="vb-title">Erreur de connexion à l'API</span><br>${escapeHtml(err.message)}</span></div>`;
  }
}

function renderValidation(result) {
  let html = "";
  if (result.is_valid) {
    html += `<div class="validation-box ok">
      <span class="vb-icon">${ICONS.ok}</span>
      <span class="vb-body"><span class="vb-title">Fichier valide</span> — ${result.row_count} lignes, ${result.column_count} colonnes détectées.</span>
    </div>`;
  } else {
    html += `<div class="validation-box error">
      <span class="vb-icon">${ICONS.error}</span>
      <span class="vb-body">
        <span class="vb-title">Fichier invalide</span>
        <ul>${result.errors.map((e) => `<li>${escapeHtml(e)}</li>`).join("")}</ul>
      </span>
    </div>`;
  }
  if (result.warnings && result.warnings.length) {
    html += `<div class="validation-box warning">
      <span class="vb-icon">${ICONS.warning}</span>
      <span class="vb-body">
        <span class="vb-title">Avertissements</span>
        <ul>${result.warnings.map((w) => `<li>${escapeHtml(w)}</li>`).join("")}</ul>
      </span>
    </div>`;
  }
  html += `<p class="muted">Colonnes détectées : ${escapeHtml(result.detected_columns.join(", "))}</p>`;
  validationOutput.innerHTML = html;
}

uploadBtn.addEventListener("click", async () => {
  if (!currentFile) return;
  uploadBtn.disabled = true;
  uploadBtn.textContent = "Chargement…";
  try {
    const result = await apiUploadFile(currentFile);
    currentDatasetId = result.dataset_id;
    validationOutput.insertAdjacentHTML(
      "beforeend",
      `<div class="validation-box ok"><span class="vb-icon">${ICONS.package}</span><span class="vb-body"><span class="vb-title">Dataset chargé</span> — id ${escapeHtml(result.dataset_id.slice(0, 8))}…. Prêt pour l'audit.</span></div>`
    );
    configSection.classList.remove("hidden");
    configSection.scrollIntoView({ behavior: "smooth" });
  } catch (err) {
    validationOutput.insertAdjacentHTML(
      "beforeend",
      `<div class="validation-box error"><span class="vb-icon">${ICONS.error}</span><span class="vb-body">${escapeHtml(err.message)}</span></div>`
    );
  } finally {
    uploadBtn.disabled = false;
    uploadBtn.textContent = "Valider et charger";
  }
});

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}