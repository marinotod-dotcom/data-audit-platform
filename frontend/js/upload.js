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

async function handleFileSelected(file) {
  currentFile = file;
  selectedFilename.textContent = `Fichier sélectionné : ${file.name}`;
  validationOutput.innerHTML = `<div class="validation-box">Validation en cours…</div>`;
  uploadBtn.disabled = true;

  try {
    const result = await apiValidateFile(file);
    renderValidation(result);
    uploadBtn.disabled = !result.is_valid;
  } catch (err) {
    validationOutput.innerHTML = `<div class="validation-box error">Erreur de connexion à l'API : ${err.message}</div>`;
  }
}

function renderValidation(result) {
  let html = "";
  if (result.is_valid) {
    html += `<div class="validation-box ok">
      ✅ Fichier valide — ${result.row_count} lignes, ${result.column_count} colonnes détectées.
    </div>`;
  } else {
    html += `<div class="validation-box error">
      ❌ Fichier invalide.
      <ul>${result.errors.map((e) => `<li>${escapeHtml(e)}</li>`).join("")}</ul>
    </div>`;
  }
  if (result.warnings && result.warnings.length) {
    html += `<div class="validation-box warning">
      ⚠️ Avertissements
      <ul>${result.warnings.map((w) => `<li>${escapeHtml(w)}</li>`).join("")}</ul>
    </div>`;
  }
  html += `<p class="muted">Colonnes détectées : ${result.detected_columns.join(", ")}</p>`;
  validationOutput.innerHTML = html;
}

uploadBtn.addEventListener("click", async () => {
  if (!currentFile) return;
  uploadBtn.disabled = true;
  uploadBtn.textContent = "Chargement…";
  try {
    const result = await apiUploadFile(currentFile);
    currentDatasetId = result.dataset_id;
    validationOutput.innerHTML += `<div class="validation-box ok">📦 Dataset chargé (id: ${result.dataset_id.slice(0, 8)}…). Prêt pour l'audit.</div>`;
    configSection.classList.remove("hidden");
    configSection.scrollIntoView({ behavior: "smooth" });
  } catch (err) {
    validationOutput.innerHTML += `<div class="validation-box error">${err.message}</div>`;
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
