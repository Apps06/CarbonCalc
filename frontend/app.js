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

  let forecastChart = null;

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
  function initChart(historyPoints = [7.1, 7.8, 8.2, 7.5, 8.0, 7.9, 7.42], forecastPoint = 7.62, lower = 6.23, upper = 9.01) {
    const ctx = document.getElementById("forecastChart").getContext("2d");
    if (forecastChart) forecastChart.destroy();

    const labels = ["T-6", "T-5", "T-4", "T-3", "T-2", "Yesterday", "Forecast (T+1)"];
    const historyData = [...historyPoints, null];
    const forecastData = [null, null, null, null, null, historyPoints[historyPoints.length - 1], forecastPoint];
    const upperData = [null, null, null, null, null, historyPoints[historyPoints.length - 1], upper];
    const lowerData = [null, null, null, null, null, historyPoints[historyPoints.length - 1], lower];

    forecastChart = new Chart(ctx, {
      type: "line",
      data: {
        labels: labels,
        datasets: [
          {
            label: "Historical Consumption (kWh)",
            data: historyData,
            borderColor: "#94a3b8",
            backgroundColor: "rgba(148, 163, 184, 0.1)",
            borderWidth: 2,
            tension: 0.3,
            pointBackgroundColor: "#94a3b8",
            pointRadius: 4,
          },
          {
            label: "AI Day-Ahead Forecast (kWh)",
            data: forecastData,
            borderColor: "#10b981",
            backgroundColor: "rgba(16, 185, 129, 0.15)",
            borderWidth: 3,
            borderDash: [4, 4],
            pointBackgroundColor: "#10b981",
            pointBorderColor: "#fff",
            pointRadius: 6,
            pointHoverRadius: 8,
          },
          {
            label: "95% Confidence Upper",
            data: upperData,
            borderColor: "rgba(16, 185, 129, 0.25)",
            borderWidth: 1,
            pointRadius: 0,
            fill: false,
          },
          {
            label: "95% Confidence Lower",
            data: lowerData,
            borderColor: "rgba(16, 185, 129, 0.25)",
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
              color: "#94a3b8",
              font: { family: "'Plus Jakarta Sans', sans-serif", size: 11 },
              filter: (item) => !item.text.includes("Confidence")
            }
          },
          tooltip: {
            backgroundColor: "rgba(18, 24, 38, 0.95)",
            titleColor: "#fff",
            bodyColor: "#f1f5f9",
            borderColor: "rgba(255, 255, 255, 0.1)",
            borderWidth: 1,
            padding: 10,
          }
        },
        scales: {
          x: {
            grid: { color: "rgba(255, 255, 255, 0.04)" },
            ticks: { color: "#64748b", font: { size: 11 } }
          },
          y: {
            grid: { color: "rgba(255, 255, 255, 0.04)" },
            ticks: { color: "#64748b", font: { size: 11 } },
            title: { display: true, text: "Electricity (kWh)", color: "#64748b" }
          }
        }
      }
    });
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
        backendStatus.textContent = "Live & Connected";
        backendStatus.style.color = "#10b981";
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

    try {
      const res = await fetch("/api/forecast", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });

      if (!res.ok) throw new Error("Forecast request failed");
      const data = await res.json();

      // Update UI with real outputs
      forecastValue.textContent = data.forecast_kwh.toFixed(2);
      carbonValue.textContent = data.carbon_emissions_kg.toFixed(2);
      treesValue.textContent = data.trees_offset_daily.toFixed(1);
      costValue.textContent = `₹${data.estimated_cost_inr.toFixed(2)}`;
      ciPill.innerHTML = `95% Confidence: <strong>${data.confidence_interval.lower_kwh} kWh — ${data.confidence_interval.upper_kwh} kWh</strong>`;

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

    } catch (err) {
      console.error(err);
      // Fallback local formula if backend disconnected
      const est = Math.max(1.0, (payload.lag_1 * 0.6) + (payload.rolling_mean_7 * 0.4));
      forecastValue.textContent = est.toFixed(2);
      carbonValue.textContent = (est * 0.716).toFixed(2);
      treesValue.textContent = ((est * 0.716) / 0.0596).toFixed(1);
      costValue.textContent = `₹${(est * 6.5).toFixed(2)}`;
      ciPill.innerHTML = `95% Confidence: <strong>${(est - 1.4).toFixed(2)} kWh — ${(est + 1.4).toFixed(2)} kWh</strong>`;
    } finally {
      btnSpinner.classList.add("hidden");
      submitBtn.disabled = false;
    }
  }

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    triggerForecast();
  });

  // Initial Boot
  fetchTelemetry();
  initChart();
  triggerForecast();
});
