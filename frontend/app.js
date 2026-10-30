document.addEventListener("DOMContentLoaded", () => {
  // DOM Elements
  const backendStatus = document.getElementById("backendStatus");
  const ribbonModel = document.getElementById("ribbonModel");
  const ribbonMae = document.getElementById("ribbonMae");
  const ribbonR2 = document.getElementById("ribbonR2");
  const activeModelBadge = document.getElementById("activeModelBadge");
  const leaderboardBody = document.getElementById("leaderboardBody");

  const form = document.getElementById("forecastForm");
  const submitBtn = document.getElementById("submitBtn");
  const btnSpinner = document.getElementById("btnSpinner");
  const forecastStatus = document.getElementById("forecastStatus");

  const lag1Input = document.getElementById("lag1");
  const lag7Input = document.getElementById("lag7");
  const rolling7Input = document.getElementById("rolling7");
  const dayOfWeekSelect = document.getElementById("dayOfWeek");
  const monthSelect = document.getElementById("month");

  const forecastValue = document.getElementById("forecastValue");
  const carbonValue = document.getElementById("carbonValue");
  const ciPill = document.getElementById("ciPill");
  const treesValue = document.getElementById("treesValue");
  const costValue = document.getElementById("costValue");

  const presetSummer = document.getElementById("presetSummer");
  const presetMonsoon = document.getElementById("presetMonsoon");
  const presetWinter = document.getElementById("presetWinter");
  const themeToggle = document.getElementById("themeToggle");
  const themeToggleLabel = document.getElementById("themeToggleLabel");
  const themeIcon = document.getElementById("themeIcon");
  let forecastChart = null;

  function applyChartTheme() {
    if (!forecastChart) return;
    const isDark = document.documentElement.dataset.theme === "dark";
    const textColor = isDark ? "#d1d9d2" : "#6b7280";
    const mutedColor = isDark ? "#a3aea5" : "#9ca3af";
    const gridColor = isDark ? "rgba(255,255,255,0.08)" : "rgba(0,0,0,0.04)";

    forecastChart.options.plugins.legend.labels.color = textColor;
    forecastChart.options.plugins.tooltip.backgroundColor = isDark ? "#202722" : "#fff";
    forecastChart.options.plugins.tooltip.titleColor = isDark ? "#edf2ed" : "#111827";
    forecastChart.options.plugins.tooltip.bodyColor = isDark ? "#d1d9d2" : "#374151";
    forecastChart.options.plugins.tooltip.borderColor = isDark ? "#343e37" : "#e5e8ed";
    forecastChart.options.scales.x.grid.color = gridColor;
    forecastChart.options.scales.x.ticks.color = mutedColor;
    forecastChart.options.scales.y.grid.color = gridColor;
    forecastChart.options.scales.y.ticks.color = mutedColor;
    forecastChart.options.scales.y.title.color = mutedColor;
    forecastChart.update("none");
  }

  function applyTheme(theme) {
    const isDark = theme === "dark";
    document.documentElement.dataset.theme = isDark ? "dark" : "light";
    themeToggle.setAttribute("aria-pressed", String(isDark));
    themeToggle.setAttribute("aria-label", `Switch to ${isDark ? "light" : "dark"} mode`);
    themeToggleLabel.textContent = isDark ? "Light mode" : "Dark mode";
    themeIcon.textContent = isDark ? "☀" : "☾";
    localStorage.setItem("carboncalc-theme", isDark ? "dark" : "light");
    applyChartTheme();
  }

  applyTheme(localStorage.getItem("carboncalc-theme") || "light");
  themeToggle.addEventListener("click", () => {
    applyTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark");
  });

  // Presets based on actual Bareilly BR28 historical seasonal statistics
  const presets = {
    summer: { lag1: 10.45, lag7: 11.20, rolling7: 10.82, day: "2", month: "5" },
    monsoon: { lag1: 7.42, lag7: 8.15, rolling7: 7.85, day: "3", month: "8" },
    winter: { lag1: 4.85, lag7: 5.12, rolling7: 5.05, day: "4", month: "11" },
  };

  function applyPreset(presetKey, targetBtn) {
    document.querySelectorAll(".preset-btn").forEach(b => b.classList.remove("active"));
    if (targetBtn) targetBtn.classList.add("active");

    const p = presets[presetKey];
    lag1Input.value = p.lag1;
    lag7Input.value = p.lag7;
    rolling7Input.value = p.rolling7;
    dayOfWeekSelect.value = p.day;
    monthSelect.value = p.month;

    // Trigger immediate forecast
    triggerForecast();
  }

  presetSummer.addEventListener("click", () => applyPreset("summer", presetSummer));
  presetMonsoon.addEventListener("click", () => applyPreset("monsoon", presetMonsoon));
  presetWinter.addEventListener("click", () => applyPreset("winter", presetWinter));

  // Initialize Chart
  function initChart(historyPoints = [7.1, 7.8, 8.2, 7.5, 8.0, 7.42], forecastPoint = 7.62, lower = 6.23, upper = 9.01) {
    const labels = ["T-5", "T-4", "T-3", "T-2", "Yesterday", "Forecast (T+1)"];
    const historyData = [...historyPoints, null];
    const lastHistoryPoint = historyPoints[historyPoints.length - 1];
    const forecastData = [null, null, null, null, lastHistoryPoint, forecastPoint];
    const upperData = [null, null, null, null, lastHistoryPoint, upper];
    const lowerData = [null, null, null, null, lastHistoryPoint, lower];

    if (forecastChart) {
      forecastChart.data.labels = labels;
      forecastChart.data.datasets[0].data = historyData;
      forecastChart.data.datasets[1].data = forecastData;
      forecastChart.data.datasets[2].data = upperData;
      forecastChart.data.datasets[3].data = lowerData;
      forecastChart.update();
      return;
    }

    const ctx = document.getElementById("forecastChart").getContext("2d");

    forecastChart = new Chart(ctx, {
      type: "line",
      data: {
        labels: labels,
        datasets: [
          {
            label: "Illustrative Consumption Inputs (kWh)",
            data: historyData,
            borderColor: "#9ca3af",
            backgroundColor: "rgba(156, 163, 175, 0.08)",
            borderWidth: 2,
            tension: 0.3,
            pointBackgroundColor: "#9ca3af",
            pointRadius: 4,
          },
          {
            label: "Forecast (kWh)",
            data: forecastData,
            borderColor: "#34a85a",
            backgroundColor: "rgba(52, 168, 90, 0.10)",
            borderWidth: 2.5,
            borderDash: [5, 4],
            pointBackgroundColor: "#34a85a",
            pointBorderColor: "#fff",
            pointRadius: 6,
            pointHoverRadius: 8,
          },
          {
            label: "95% CI Upper",
            data: upperData,
            borderColor: "rgba(52, 168, 90, 0.2)",
            borderWidth: 1,
            pointRadius: 0,
            fill: false,
          },
          {
            label: "95% CI Lower",
            data: lowerData,
            borderColor: "rgba(52, 168, 90, 0.2)",
            borderWidth: 1,
            pointRadius: 0,
            fill: false,
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            display: true,
            labels: {
              color: "#6b7280",
              font: { family: "'Segoe UI', sans-serif", size: 11 },
              filter: (item) => !item.text.includes("CI")
            }
          },
          tooltip: {
            backgroundColor: "#fff",
            titleColor: "#111827",
            bodyColor: "#374151",
            borderColor: "#e5e8ed",
            borderWidth: 1,
            padding: 10,
          }
        },
        scales: {
          x: {
            grid: { color: "rgba(0,0,0,0.04)" },
            ticks: { color: "#9ca3af", font: { size: 11 } }
          },
          y: {
            grid: { color: "rgba(0,0,0,0.04)" },
            ticks: { color: "#9ca3af", font: { size: 11 } },
            title: { display: true, text: "kWh", color: "#9ca3af", font: { size: 11 } }
          }
        }
      }
    });
    applyChartTheme();
  }

  // Fetch Telemetry on Mount
  async function fetchTelemetry() {
    try {
      const metaRes = await fetch("/api/model/metadata");
      if (metaRes.ok) {
        const meta = await metaRes.json();
        ribbonModel.textContent = meta.champion_model || "Ridge Regressor";
        activeModelBadge.textContent = `Model: ${meta.champion_model || "Ridge Regressor"}`;
        ribbonMae.innerHTML = `${meta.metrics.mae_kwh.toFixed(3)} <small>kWh</small>`;
        ribbonR2.textContent = meta.metrics.r2_score.toFixed(3);
        backendStatus.textContent = "Connected";
        backendStatus.style.color = "#34a85a";
      }

      const compRes = await fetch("/api/model/comparison");
      if (compRes.ok) {
        const compList = await compRes.json();
        renderLeaderboard(compList);
      }
    } catch (e) {
      console.warn("API telemetry fetch error:", e);
      backendStatus.textContent = "Local Offline Mode";
      backendStatus.style.color = "#f59e0b";
    }
  }

  function renderLeaderboard(list) {
    if (!list || !list.length) return;
    leaderboardBody.innerHTML = "";
    list.forEach(item => {
      const isChampion = item.model.includes("Ridge") || item.model.includes("Gradient");
      const isBaseline = item.model.toLowerCase().includes("baseline") || item.model.toLowerCase().includes("mean");

      let badgeClass = "candidate";
      let roleText = "Candidate Model";
      if (item.model.includes("Ridge")) {
        badgeClass = "champion";
        roleText = "Champion Model";
      } else if (isBaseline) {
        badgeClass = "baseline";
        roleText = "Heuristic Benchmark";
      }

      const row = document.createElement("tr");
      row.innerHTML = `
        <td><strong>${item.model}</strong></td>
        <td class="${item.mae_kwh < 1.0 ? 'text-success' : 'text-danger'}">${Number(item.mae_kwh).toFixed(3)} kWh</td>
        <td>${Number(item.rmse_kwh).toFixed(3)} kWh</td>
        <td>${item.r2_score !== undefined ? Number(item.r2_score).toFixed(3) : "N/A"}</td>
        <td><span class="badge ${badgeClass}">${roleText}</span></td>
        <td>Logged in MLflow</td>
      `;
      leaderboardBody.appendChild(row);
    });
  }

  // Generate Forecast
  async function triggerForecast() {
    const payload = {
      lag_1: parseFloat(lag1Input.value) || 0,
      lag_7: parseFloat(lag7Input.value) || 0,
      rolling_mean_7: parseFloat(rolling7Input.value) || 0,
      day_of_week: parseInt(dayOfWeekSelect.value, 10),
      month: parseInt(monthSelect.value, 10),
    };

    btnSpinner.classList.remove("hidden");
    submitBtn.disabled = true;
    forecastStatus.className = "form-feedback";
    forecastStatus.textContent = "Generating forecast…";

    try {
      const res = await fetch("/api/forecast", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });

      if (!res.ok) {
        let message = `Request failed with HTTP ${res.status}.`;
        try {
          const errorData = await res.json();
          if (errorData.detail) {
            message = typeof errorData.detail === "string"
              ? errorData.detail
              : JSON.stringify(errorData.detail);
          }
        } catch (_) {
          // Keep the HTTP status message when the error response is not JSON.
        }
        throw new Error(message);
      }
      const data = await res.json();

      // Update UI with real outputs
      forecastValue.textContent = data.forecast_kwh.toFixed(2);
      carbonValue.textContent = data.carbon_emissions_kg.toFixed(2);
      treesValue.textContent = data.trees_offset_daily.toFixed(1);
      costValue.textContent = `₹${data.estimated_cost_inr.toFixed(2)}`;
      ciPill.innerHTML = `95% Confidence: <strong>${data.confidence_interval.lower_kwh} kWh to ${data.confidence_interval.upper_kwh} kWh</strong>`;

      // Update Chart
      const historyMock = [
        Math.max(1, payload.rolling_mean_7 * 0.95),
        Math.max(1, payload.rolling_mean_7 * 1.05),
        payload.lag_7,
        Math.max(1, payload.rolling_mean_7 * 0.98),
        Math.max(1, payload.rolling_mean_7 * 1.02),
        payload.lag_1,
      ];
      initChart(historyMock, data.forecast_kwh, data.confidence_interval.lower_kwh, data.confidence_interval.upper_kwh);

      // Render Actionable Recommendations
      if (data.recommendations) {
        renderRecommendations(data.recommendations);
      }
      forecastStatus.classList.add("success");
      forecastStatus.textContent = "Forecast updated.";

    } catch (err) {
      console.error(err);
      forecastStatus.classList.add("error");
      forecastStatus.textContent = `Forecast failed (${err.message}). Showing a local estimate.`;
      // Fallback local formula if backend disconnected
      const est = Math.max(1.0, (payload.lag_1 * 0.6) + (payload.rolling_mean_7 * 0.4));
      forecastValue.textContent = est.toFixed(2);
      carbonValue.textContent = (est * 0.716).toFixed(2);
      treesValue.textContent = ((est * 0.716) / 0.0596).toFixed(1);
      costValue.textContent = `₹${(est * 6.5).toFixed(2)}`;
      ciPill.innerHTML = `95% Confidence: <strong>${(est - 1.4).toFixed(2)} kWh to ${(est + 1.4).toFixed(2)} kWh</strong>`;
      initChart(
        [
          Math.max(1, payload.rolling_mean_7 * 0.95),
          Math.max(1, payload.rolling_mean_7 * 1.05),
          payload.lag_7,
          Math.max(1, payload.rolling_mean_7 * 0.98),
          Math.max(1, payload.rolling_mean_7 * 1.02),
          payload.lag_1,
        ],
        est,
        est - 1.4,
        est + 1.4
      );

      renderRecommendations([
        {
          category: "Efficiency",
          impact_level: "High Impact",
          title: "Optimize AC Setpoint to 24°C",
          description: "Setting cooling thermostats to 24°C saves approximately 6% electricity per degree compared to 18°C.",
          potential_saving_kwh: 1.5,
          potential_saving_inr: 9.75,
          co2_reduction_kg: 1.07
        },
        {
          category: "Standby",
          impact_level: "Quick Win",
          title: "Eliminate Idle Standby Power",
          description: "Switch off entertainment units and set top boxes overnight at the wall switch to cut continuous phantom drain.",
          potential_saving_kwh: 0.45,
          potential_saving_inr: 2.9,
          co2_reduction_kg: 0.32
        }
      ]);
    } finally {
      btnSpinner.classList.add("hidden");
      submitBtn.disabled = false;
    }
  }

  function renderRecommendations(recommendations) {
    const list = document.getElementById("recList");
    const totalPill = document.getElementById("recTotalPill");
    if (!list) return;

    if (!recommendations || recommendations.length === 0) {
      list.innerHTML = `<p style="font-size:0.82rem;color:var(--gray-500);">No specific alerts for current parameters.</p>`;
      if (totalPill) totalPill.style.display = "none";
      return;
    }

    let totalSavedKwh = 0;
    let totalSavedInr = 0;

    list.innerHTML = recommendations.map(rec => {
      totalSavedKwh += rec.potential_saving_kwh || 0;
      totalSavedInr += rec.potential_saving_inr || 0;
      const impactClass = (rec.impact_level || "").toLowerCase().replace(/\s+/g, "-");

      return `
        <div class="rec-card">
          <div class="rec-card-top">
            <span class="rec-category">${rec.category}</span>
            <span class="rec-impact ${impactClass}">${rec.impact_level}</span>
          </div>
          <div class="rec-card-title">${rec.title}</div>
          <div class="rec-card-desc">${rec.description}</div>
          <div class="rec-card-metrics">
            <span class="rec-metric-chip">Save ~${rec.potential_saving_kwh.toFixed(1)} kWh/day</span>
            <span class="rec-metric-chip">Save ~₹${rec.potential_saving_inr.toFixed(1)}/day</span>
            <span class="rec-metric-chip">Cut ${rec.co2_reduction_kg.toFixed(2)} kg CO₂</span>
          </div>
        </div>
      `;
    }).join("");

    if (totalPill) {
      totalPill.style.display = "inline-block";
      totalPill.textContent = `Potential Savings: ~${totalSavedKwh.toFixed(1)} kWh / ₹${totalSavedInr.toFixed(0)} daily`;
    }
  }

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    triggerForecast();
  });

  // Initial Boot
  fetchTelemetry();
  triggerForecast();
});
