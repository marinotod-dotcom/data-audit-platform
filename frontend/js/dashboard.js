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

function scoreColor(score) {
  if (score >= 90) return "#16a34a";
  if (score >= 75) return "#2563eb";
  if (score >= 60) return "#d97706";
  return "#dc2626";
}

function renderDashboard(result) {
  // Score global
  const circle = document.getElementById("global-score-circle");
  const color = scoreColor(result.global_score);
  const deg = (result.global_score / 100) * 360;
  circle.style.background = `conic-gradient(${color} ${deg}deg, #e2e8f0 ${deg}deg)`;
  document.getElementById("global-score-value").textContent = `${result.global_score}`;
  const interp = document.getElementById("global-interpretation");
  interp.textContent = result.interpretation;
  interp.style.color = color;

  // Barres par dimension
  dimensionBars.innerHTML = Object.entries(result.dimensions)
    .map(([key, dim]) => {
      const c = scoreColor(dim.score);
      return `
        <div class="dim-row">
          <span class="dim-name">${DIMENSION_LABELS[key] || key}</span>
          <div class="dim-track"><div class="dim-fill" style="width:${dim.score}%;background:${c}"></div></div>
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
        <div class="stat-value">${value}</div>
        <div class="stat-label">${statLabels[key] || key}</div>
      </div>`
    )
    .join("");
}

function renderAnomalies(result) {
  const dims = Object.keys(result.dimensions);
  dimensionTabs.innerHTML = dims
    .map(
      (key, i) =>
        `<button class="tab-btn ${i === 0 ? "active" : ""}" data-dim="${key}">${DIMENSION_LABELS[key] || key} (${result.dimensions[key].anomalies.length})</button>`
    )
    .join("");

  dimensionTabs.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      dimensionTabs.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      renderAnomalyList(result.dimensions[btn.dataset.dim].anomalies);
    });
  });

  if (dims.length) renderAnomalyList(result.dimensions[dims[0]].anomalies);
}

function renderAnomalyList(anomalies) {
  if (!anomalies.length) {
    anomaliesList.innerHTML = `<p class="muted">Aucune anomalie détectée pour cette dimension. 🎉</p>`;
    return;
  }
  anomaliesList.innerHTML = anomalies
    .slice(0, 100)
    .map((a) => {
      const details = Object.entries(a.details || {})
        .map(([k, v]) => `${k}: ${JSON.stringify(v)}`)
        .join(" · ");
      return `
        <div class="anomaly-item ${a.severity}">
          <div class="anomaly-rule">${a.rule}${a.field ? ` — ${a.field}` : ""}</div>
          <div class="anomaly-meta">Ligne ${a.row_index ?? "-"} · ${details}</div>
        </div>`;
    })
    .join("");
  if (anomalies.length > 100) {
    anomaliesList.innerHTML += `<p class="muted">… et ${anomalies.length - 100} anomalies supplémentaires.</p>`;
  }
}
