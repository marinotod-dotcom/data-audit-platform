// Lance l'audit complet et affiche le dashboard + le détail des anomalies.
const runAuditBtn = document.getElementById("run-audit-btn");
const dashboardSection = document.getElementById("dashboard-section");
const anomaliesSection = document.getElementById("anomalies-section");
const dimensionBars = document.getElementById("dimension-bars");
const statsGrid = document.getElementById("stats-grid");
const dimensionTabs = document.getElementById("dimension-tabs");
const anomaliesList = document.getElementById("anomalies-list");

const DIMENSION_LABELS = {
  completeness: "Complétude",
  accuracy: "Exactitude",
  consistency: "Cohérence",
  uniqueness: "Unicité",
  freshness: "Actualité",
};

const STAT_LABELS = {
  total_anomalies: "Anomalies totales",
  total_duplicates: "Doublons",
  total_missing_values: "Valeurs manquantes",
  total_rules_violated: "Règles violées",
  total_stale_records: "Données obsolètes",
};

const SEVERITY_LABELS = { high: "Critique", medium: "Moyenne", low: "Mineure" };

let lastAuditResult = null;

runAuditBtn.addEventListener("click", async () => {
  if (!currentDatasetId) return;
  runAuditBtn.disabled = true;
  runAuditBtn.textContent = "Audit en cours…";

  const freshnessThreshold = parseInt(document.getElementById("freshness-threshold").value, 10);
  const fuzzyThreshold = parseFloat(document.getElementById("fuzzy-threshold").value);

  try {
    const result = await apiRunAudit(currentDatasetId, {
      freshnessThresholdDays: freshnessThreshold,
      fuzzyThreshold: fuzzyThreshold,
    });
    lastAuditResult = result;
    renderDashboard(result);
    renderAnomalies(result);
    dashboardSection.classList.remove("hidden");
    anomaliesSection.classList.remove("hidden");
    dashboardSection.scrollIntoView({ behavior: "smooth" });
  } catch (err) {
    alert(`Erreur lors de l'audit : ${err.message}`);
  } finally {
    runAuditBtn.disabled = false;
    runAuditBtn.textContent = "Lancer l'audit complet";
  }
});

function renderDashboard(result) {
  // Score global — rendu monochrome, aucune variation de couleur par palier ;
  // les couleurs viennent des variables CSS pour rester cohérentes avec la charte.
  const circle = document.getElementById("global-score-circle");
  const deg = (result.global_score / 100) * 360;
  circle.style.background = `conic-gradient(var(--ink-950) ${deg}deg, var(--ink-100) ${deg}deg)`;
  document.getElementById("global-score-value").textContent = `${result.global_score}`;
  document.getElementById("global-interpretation").textContent = result.interpretation;

  // Barres par dimension — même couleur pour toutes les dimensions (cf. charte monochrome).
  dimensionBars.innerHTML = Object.entries(result.dimensions)
    .map(([key, dim]) => {
      return `
        <div class="dim-row">
          <span class="dim-name">${escapeHtml(DIMENSION_LABELS[key] || key)}</span>
          <div class="dim-track"><div class="dim-fill" style="width:${dim.score}%"></div></div>
          <span class="dim-score">${dim.score}%</span>
        </div>`;
    })
    .join("");

  // Stats globales
  const extraStats = {
    total_rows: result.row_count,
    total_columns: result.column_count,
    ...result.stats,
  };
  const statLabels = { total_rows: "Lignes", total_columns: "Colonnes", ...STAT_LABELS };
  statsGrid.innerHTML = Object.entries(extraStats)
    .map(
      ([key, value]) => `
      <div class="stat-box">
        <div class="stat-value">${escapeHtml(String(value))}</div>
        <div class="stat-label">${escapeHtml(statLabels[key] || key)}</div>
      </div>`
    )
    .join("");
}

function renderAnomalies(result) {
  const dims = Object.keys(result.dimensions);
  dimensionTabs.innerHTML = dims
    .map(
      (key, i) =>
        `<button class="tab-btn ${i === 0 ? "active" : ""}" role="tab" aria-selected="${i === 0}" data-dim="${key}">${escapeHtml(DIMENSION_LABELS[key] || key)} <span class="tab-count">${result.dimensions[key].anomalies.length}</span></button>`
    )
    .join("");

  dimensionTabs.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      dimensionTabs.querySelectorAll(".tab-btn").forEach((b) => {
        b.classList.remove("active");
        b.setAttribute("aria-selected", "false");
      });
      btn.classList.add("active");
      btn.setAttribute("aria-selected", "true");
      renderAnomalyList(result.dimensions[btn.dataset.dim].anomalies);
    });
  });

  if (dims.length) renderAnomalyList(result.dimensions[dims[0]].anomalies);
}

function renderAnomalyList(anomalies) {
  if (!anomalies.length) {
    anomaliesList.innerHTML = `<p class="empty-state">Aucune anomalie détectée pour cette dimension.</p>`;
    return;
  }
  anomaliesList.innerHTML = anomalies
    .slice(0, 100)
    .map((a) => {
      const details = Object.entries(a.details || {})
        .map(([k, v]) => `${escapeHtml(k)}: ${escapeHtml(JSON.stringify(v))}`)
        .join(" · ");
      const severity = a.severity || "low";
      return `
        <div class="anomaly-item ${escapeHtml(severity)}">
          <span class="sev-icon ${escapeHtml(severity)}" title="${escapeHtml(SEVERITY_LABELS[severity] || severity)}"></span>
          <div class="anomaly-body">
            <div class="anomaly-rule">${escapeHtml(a.rule)}${a.field ? ` — ${escapeHtml(a.field)}` : ""}</div>
            <div class="anomaly-meta">Ligne ${a.row_index ?? "-"} · ${details}</div>
          </div>
        </div>`;
    })
    .join("");
  if (anomalies.length > 100) {
    anomaliesList.insertAdjacentHTML(
      "beforeend",
      `<p class="muted">… et ${anomalies.length - 100} anomalies supplémentaires.</p>`
    );
  }
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}