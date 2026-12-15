const CATEGORY_COLORS = {
  Menor: "#38bdf8",
  Moderado: "#eab308",
  Fuerte: "#f97316",
  Mayor: "#ef4444",
};

let allTopEvents = [];
let dailyChartInstance = null;
let categoryChartInstance = null;

function formatNumber(value, decimals = 0) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return "--";
  }
  return Number(value).toLocaleString("es-ES", {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
}

function renderKPIs(kpis, pipelineStatus) {
  document.getElementById("kpi-total").textContent = formatNumber(kpis.total_earthquakes);
  document.getElementById("kpi-max-mag").textContent = `${formatNumber(kpis.max_magnitude, 1)} Mw`;
  document.getElementById("kpi-avg-depth").textContent = `${formatNumber(kpis.avg_depth_km, 1)} km`;
  document.getElementById("kpi-strong").textContent = formatNumber(kpis.strong_events_count);
  document.getElementById("last-updated").textContent = kpis.last_updated_utc || "Sin registro";

  const badge = document.getElementById("dbt-test-badge");
  const status = pipelineStatus?.dbt_tests_status || "unknown";
  const passed = pipelineStatus?.dbt_tests_passed ?? 0;
  const total = pipelineStatus?.dbt_tests_total ?? 0;

  badge.classList.remove("passed", "failed");
  if (status === "passed") {
    badge.classList.add("passed");
    badge.textContent = `dbt test: ${passed}/${total} PASSED`;
  } else if (status === "failed") {
    badge.classList.add("failed");
    badge.textContent = `dbt test: ${passed}/${total} FAILED`;
  } else {
    badge.textContent = "dbt test: ejecutado";
  }
}

function renderDailyTrendsChart(dailyTrends) {
  const ctx = document.getElementById("dailyTrendsChart").getContext("2d");
  if (dailyChartInstance) {
    dailyChartInstance.destroy();
  }

  const labels = dailyTrends.map((d) => d.event_date_utc);
  const counts = dailyTrends.map((d) => d.total_events);
  const maxMags = dailyTrends.map((d) => d.max_magnitude);

  dailyChartInstance = new Chart(ctx, {
    type: "bar",
    data: {
      labels,
      datasets: [
        {
          label: "Sismos por día",
          data: counts,
          backgroundColor: "rgba(56, 189, 248, 0.55)",
          borderColor: "#38bdf8",
          borderWidth: 1,
          borderRadius: 6,
          yAxisID: "y",
        },
        {
          label: "Magnitud máxima (Mw)",
          data: maxMags,
          type: "line",
          borderColor: "#f59e0b",
          backgroundColor: "rgba(245, 158, 11, 0.2)",
          tension: 0.3,
          pointRadius: 4,
          pointBackgroundColor: "#f59e0b",
          yAxisID: "y1",
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      plugins: {
        legend: {
          labels: { color: "#cbd5e1", font: { family: "Inter" } },
        },
      },
      scales: {
        x: {
          ticks: { color: "#94a3b8" },
          grid: { color: "rgba(148, 163, 184, 0.08)" },
        },
        y: {
          beginAtZero: true,
          position: "left",
          title: { display: true, text: "Cantidad", color: "#94a3b8" },
          ticks: { color: "#94a3b8", precision: 0 },
          grid: { color: "rgba(148, 163, 184, 0.08)" },
        },
        y1: {
          beginAtZero: true,
          position: "right",
          title: { display: true, text: "Magnitud (Mw)", color: "#f59e0b" },
          ticks: { color: "#f59e0b" },
          grid: { drawOnChartArea: false },
        },
      },
    },
  });
}

function renderCategoryChart(summary) {
  const ctx = document.getElementById("categoryChart").getContext("2d");
  if (categoryChartInstance) {
    categoryChartInstance.destroy();
  }

  const labels = summary.map((s) => s.magnitude_category);
  const values = summary.map((s) => s.total_events);
  const colors = labels.map((cat) => CATEGORY_COLORS[cat] || "#64748b");

  categoryChartInstance = new Chart(ctx, {
    type: "doughnut",
    data: {
      labels,
      datasets: [
        {
          data: values,
          backgroundColor: colors,
          borderColor: "#151e2e",
          borderWidth: 3,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "62%",
      plugins: {
        legend: {
          position: "bottom",
          labels: { color: "#cbd5e1", padding: 16, font: { family: "Inter" } },
        },
        tooltip: {
          callbacks: {
            label: (ctxItem) => {
              const row = summary[ctxItem.dataIndex];
              return `${row.magnitude_category}: ${row.total_events} sismos (Prom: ${row.avg_magnitude} Mw)`;
            },
          },
        },
      },
    },
  });
}

function renderEventsTable(category = "ALL") {
  const tbody = document.getElementById("events-table-body");
  const filtered =
    category === "ALL"
      ? allTopEvents
      : allTopEvents.filter((ev) => ev.magnitude_category === category);

  if (!filtered.length) {
    tbody.innerHTML = `<tr><td colspan="8" class="empty-state">No hay eventos en la categoría "${category}" dentro del Top 15.</td></tr>`;
    return;
  }

  tbody.innerHTML = filtered
    .map((ev, index) => {
      const tsunamiLabel = ev.tsunami === 1 ? '<span class="tsunami-yes">Alerta</span>' : "No";
      const safeUrl = ev.url || "https://earthquake.usgs.gov/";
      return `
        <tr>
          <td class="mono">${index + 1}</td>
          <td class="mono">${ev.event_time_formatted}</td>
          <td>${ev.place}</td>
          <td class="mono"><strong>${formatNumber(ev.magnitude, 2)}</strong></td>
          <td><span class="mag-badge cat-${ev.magnitude_category}">${ev.magnitude_category}</span></td>
          <td class="mono">${formatNumber(ev.depth_km, 1)} km</td>
          <td>${tsunamiLabel}</td>
          <td><a class="usgs-link" href="${safeUrl}" target="_blank" rel="noopener noreferrer">USGS &nearr;</a></td>
        </tr>
      `;
    })
    .join("");
}

function setupFilters() {
  const buttons = document.querySelectorAll(".filter-btn");
  buttons.forEach((btn) => {
    btn.addEventListener("click", () => {
      buttons.forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      renderEventsTable(btn.dataset.category);
    });
  });
}

async function initDashboard() {
  setupFilters();
  try {
    const response = await fetch("data/dashboard_data.json", { cache: "no-store" });
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }
    const data = await response.json();
    allTopEvents = data.top_events || [];

    renderKPIs(data.kpis || {}, data.pipeline_status || {});
    renderDailyTrendsChart(data.daily_trends || []);
    renderCategoryChart(data.summary || []);
    renderEventsTable("ALL");
  } catch (err) {
    console.error("Error cargando dashboard_data.json:", err);
    document.getElementById("events-table-body").innerHTML =
      '<tr><td colspan="8" class="empty-state">No se pudo cargar data/dashboard_data.json. Ejecuta el pipeline ELT primero.</td></tr>';
  }
}

document.addEventListener("DOMContentLoaded", initDashboard);
