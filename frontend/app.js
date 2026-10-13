document.addEventListener("DOMContentLoaded", () => {
  // DOM Elements
  const backendDot = document.getElementById("backendDot");
  const backendStatus = document.getElementById("backendStatus");
  const activeModelTag = document.getElementById("activeModelTag");

  const forecastKwh = document.getElementById("forecastKwh");
  const costInr = document.getElementById("costInr");
  const carbonKg = document.getElementById("carbonKg");
  const ciBoundsText = document.getElementById("ciBoundsText");

  const observationText = document.getElementById("observationText");

  const recTitle = document.getElementById("recTitle");
  const recCategory = document.getElementById("recCategory");
  const recReason = document.getElementById("recReason");
  const saveKwh = document.getElementById("saveKwh");
  const saveInr = document.getElementById("saveInr");
  const saveCo2 = document.getElementById("saveCo2");

  const gaugeGrade = document.getElementById("gaugeGrade");
  const gaugeStatus = document.getElementById("gaugeStatus");
  const gaugeCircle = document.getElementById("gaugeCircle");
  const sideRollingMean = document.getElementById("sideRollingMean");
  const sideTrees = document.getElementById("sideTrees");
  const sideScenario = document.getElementById("sideScenario");

  const howItWorksTrigger = document.getElementById("howItWorksTrigger");
  const howItWorksDrawer = document.getElementById("howItWorksDrawer");

  const range7d = document.getElementById("range7d");
  const range30d = document.getElementById("range30d");

  const btnSummer = document.getElementById("btnSummer");
  const btnMonsoon = document.getElementById("btnMonsoon");
  const btnWinter = document.getElementById("btnWinter");

  const sandboxToggleBtn = document.getElementById("sandboxToggleBtn");
  const sandboxForm = document.getElementById("sandboxForm");
  const inputLag1 = document.getElementById("inputLag1");
  const inputLag7 = document.getElementById("inputLag7");
  const inputRolling7 = document.getElementById("inputRolling7");
  const inputDay = document.getElementById("inputDay");
  const inputMonth = document.getElementById("inputMonth");
  const sandboxRunBtn = document.getElementById("sandboxRunBtn");

  let currentDashboardData = null;
  let activeRange = "7d";
  let consumptionChart = null;

  // Toggle How It Works drawer
  if (howItWorksTrigger && howItWorksDrawer) {
    howItWorksTrigger.addEventListener("click", () => {
      const isCollapsed = howItWorksDrawer.classList.contains("collapsed");
      if (isCollapsed) {
        howItWorksDrawer.classList.remove("collapsed");
        howItWorksTrigger.classList.add("open");
      } else {
        howItWorksDrawer.classList.add("collapsed");
        howItWorksTrigger.classList.remove("open");
      }
    });
  }

  // Toggle What-If Sandbox Form
  if (sandboxToggleBtn && sandboxForm) {
    sandboxToggleBtn.addEventListener("click", () => {
      const isHidden = sandboxForm.classList.contains("hidden");
      if (isHidden) {
        sandboxForm.classList.remove("hidden");
        sandboxToggleBtn.textContent = "Close";
      } else {
        sandboxForm.classList.add("hidden");
        sandboxToggleBtn.textContent = "Configure";
      }
    });
  }

  // Range Toggle (7d vs 30d)
  if (range7d && range30d) {
    range7d.addEventListener("click", () => {
      if (activeRange === "7d") return;
      activeRange = "7d";
      range7d.classList.add("active");
      range30d.classList.remove("active");
      renderChart();
    });

    range30d.addEventListener("click", () => {
      if (activeRange === "30d") return;
      activeRange = "30d";
      range30d.classList.add("active");
      range7d.classList.remove("active");
      renderChart();
    });
  }

  // Scenario Buttons
  const scenarioBtns = [btnSummer, btnMonsoon, btnWinter];
  scenarioBtns.forEach(btn => {
    if (!btn) return;
    btn.addEventListener("click", () => {
      scenarioBtns.forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      const scenario = btn.getAttribute("data-scenario") || "summer";
      loadDashboardData(scenario);
    });
  });

  // Chart Rendering
  function renderChart() {
    if (!currentDashboardData) return;
    const canvas = document.getElementById("consumptionChart");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");

    if (consumptionChart) {
      consumptionChart.destroy();
      consumptionChart = null;
    }

    let labels = [];
    let historyVals = [];
    const forecastVal = currentDashboardData.forecast_kwh;

    if (activeRange === "7d") {
      labels = currentDashboardData.dates_7d ? [...currentDashboardData.dates_7d, "Tomorrow"] : ["T-6", "T-5", "T-4", "T-3", "T-2", "Yesterday", "Tomorrow"];
      historyVals = currentDashboardData.history_7d ? [...currentDashboardData.history_7d] : [8.2, 8.8, 9.1, 8.5, 9.4, 8.9, 8.1];
    } else {
      if (currentDashboardData.history_30d && currentDashboardData.history_30d.length >= 14) {
        labels = [...currentDashboardData.dates_30d, "Tomorrow"];
        historyVals = [...currentDashboardData.history_30d];
      } else {
        // Fallback smooth 14-day sequence
        labels = ["D-13", "D-11", "D-9", "D-7", "D-5", "D-3", "D-1", "Tomorrow"];
        historyVals = [7.8, 8.2, 8.6, 9.1, 8.8, 8.4, 8.1];
      }
    }

    const lastHist = historyVals[historyVals.length - 1];
    const chartHistory = [...historyVals, null];

    // Dashed forecast line starting from the last observed day
    const chartForecast = new Array(historyVals.length - 1).fill(null);
    chartForecast.push(lastHist);
    chartForecast.push(forecastVal);

    // Soft gradient fill
    const gradHistory = ctx.createLinearGradient(0, 0, 0, 220);
    gradHistory.addColorStop(0, "rgba(45, 85, 66, 0.16)");
    gradHistory.addColorStop(1, "rgba(45, 85, 66, 0.0)");

    const gradForecast = ctx.createLinearGradient(0, 0, 0, 220);
    gradForecast.addColorStop(0, "rgba(37, 66, 52, 0.22)");
    gradForecast.addColorStop(1, "rgba(37, 66, 52, 0.0)");

    consumptionChart = new Chart(ctx, {
      type: "line",
      data: {
        labels: labels,
        datasets: [
          {
            label: "Observed Telemetry (kWh)",
            data: chartHistory,
            borderColor: "#4a785c",
            backgroundColor: gradHistory,
            borderWidth: 2,
            tension: 0.28,
            fill: true,
            pointBackgroundColor: "#4a785c",
            pointBorderColor: "#ffffff",
            pointBorderWidth: 1.5,
            pointRadius: 3.5,
          },
          {
            label: "Forecast for Tomorrow (kWh)",
            data: chartForecast,
            borderColor: "#1b3327",
            backgroundColor: gradForecast,
            borderWidth: 2.4,
            borderDash: [5, 4],
            tension: 0.2,
            fill: true,
            pointBackgroundColor: "#1b3327",
            pointBorderColor: "#ffffff",
            pointBorderWidth: 2,
            pointRadius: 5.5,
            pointHoverRadius: 7,
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: { duration: 320 },
        plugins: {
          legend: {
            display: true,
            position: "top",
            align: "end",
            labels: {
              boxWidth: 12,
              color: "#58635b",
              font: { family: "'Inter', sans-serif", size: 11, weight: 500 }
            }
          },
          tooltip: {
            backgroundColor: "rgba(255, 255, 255, 0.96)",
            titleColor: "#18221c",
            bodyColor: "#34453b",
            borderColor: "rgba(37, 66, 52, 0.12)",
            borderWidth: 1,
            cornerRadius: 8,
            padding: 9,
            displayColors: false,
            titleFont: { weight: 600, size: 12 },
            bodyFont: { weight: 500, size: 12 },
            callbacks: {
              label: function(context) {
                return `${context.parsed.y.toFixed(2)} kWh`;
              }
            }
          }
        },
        scales: {
          x: {
            grid: { display: false },
            ticks: { color: "#869089", font: { size: 10.5 } }
          },
          y: {
            beginAtZero: false,
            grid: { color: "rgba(37, 66, 52, 0.05)" },
            ticks: { color: "#869089", font: { size: 10.5 } },
            title: { display: true, text: "kWh", color: "#869089", font: { size: 10.5, weight: 600 } }
          }
        }
      }
    });
  }

  // Update UI Elements with Dashboard Response
  function updateDashboardUI(data) {
    currentDashboardData = data;

    // Forecast Hero Numbers
    forecastKwh.textContent = Number(data.forecast_kwh).toFixed(2);
    costInr.textContent = `₹${Number(data.estimated_cost_inr).toFixed(2)}`;
    carbonKg.textContent = Number(data.carbon_emissions_kg).toFixed(2);

    if (data.confidence_interval) {
      ciBoundsText.textContent = `${data.confidence_interval.lower_kwh} kWh to ${data.confidence_interval.upper_kwh} kWh based on held-out residual variance.`;
    }

    if (data.metadata && data.metadata.model) {
      activeModelTag.textContent = `Model: ${data.metadata.model}`;
    }

    // Dynamic Data-Backed Observation
    observationText.textContent = data.observation || "Tomorrow's predicted consumption is aligned with your recent consumption pattern.";

    // Primary Recommendation
    if (data.primary_recommendation) {
      const rec = data.primary_recommendation;
      recTitle.textContent = rec.title;
      recCategory.textContent = rec.category;
      recReason.textContent = rec.description;
      saveKwh.textContent = `Save ~${Number(rec.potential_saving_kwh).toFixed(1)} kWh/day`;
      saveInr.textContent = `Save ~₹${Number(rec.potential_saving_inr).toFixed(1)}/day`;
      saveCo2.textContent = `Cut ${Number(rec.co2_reduction_kg).toFixed(2)} kg CO₂`;
    }

    // Circular Radial Efficiency Gauge
    if (data.efficiency) {
      gaugeGrade.textContent = data.efficiency.grade || "B+";
      gaugeStatus.textContent = data.efficiency.note || "Moderate Efficiency";

      // Circumference = 2 * PI * 68 = ~427
      // 100 score -> dashoffset = 427 * (1 - score / 100)
      const score = data.efficiency.score || 84;
      const totalCircumference = 427;
      const offset = totalCircumference * (1 - (score / 100));
      gaugeCircle.style.strokeDashoffset = String(Math.max(20, offset));
    }

    // Supporting Details
    if (data.telemetry) {
      sideRollingMean.textContent = `${Number(data.telemetry.rolling_mean_7).toFixed(2)} kWh`;
      inputLag1.value = data.telemetry.lag_1;
      inputLag7.value = data.telemetry.lag_7;
      inputRolling7.value = data.telemetry.rolling_mean_7;
      inputDay.value = String(data.telemetry.day_of_week);
      inputMonth.value = String(data.telemetry.month);
    }

    sideTrees.textContent = `${Number(data.trees_offset_daily).toFixed(0)} tree-days`;
    sideScenario.textContent = data.scenario_name || "Active Profile";

    // Re-render chart
    renderChart();
  }

  // Load Dashboard Data from Backend
  async function loadDashboardData(scenario = "summer") {
    try {
      const res = await fetch(`/api/dashboard/summary?scenario=${encodeURIComponent(scenario)}`);
      if (!res.ok) throw new Error("Dashboard summary API failed");
      const data = await res.json();

      backendStatus.textContent = "Connected";
      backendDot.classList.remove("offline");
      updateDashboardUI(data);

    } catch (err) {
      console.warn("Could not load /api/dashboard/summary:", err);
      backendStatus.textContent = "Offline Demonstration";
      backendDot.classList.add("offline");

      // Robust fallback object
      const fallback = {
        scenario: scenario,
        scenario_name: scenario === "winter" ? "Winter (Nov)" : scenario === "monsoon" ? "Monsoon (Aug)" : "Summer Peak (May)",
        telemetry: {
          lag_1: scenario === "winter" ? 4.85 : scenario === "monsoon" ? 7.42 : 10.45,
          lag_7: scenario === "winter" ? 5.12 : scenario === "monsoon" ? 8.15 : 11.20,
          rolling_mean_7: scenario === "winter" ? 5.05 : scenario === "monsoon" ? 7.85 : 10.82,
          day_of_week: 2,
          month: scenario === "winter" ? 11 : scenario === "monsoon" ? 8 : 5,
        },
        forecast_kwh: scenario === "winter" ? 4.88 : scenario === "monsoon" ? 7.56 : 10.35,
        carbon_emissions_kg: scenario === "winter" ? 3.49 : scenario === "monsoon" ? 5.41 : 7.41,
        estimated_cost_inr: scenario === "winter" ? 31.72 : scenario === "monsoon" ? 49.14 : 67.28,
        trees_offset_daily: scenario === "winter" ? 58.6 : scenario === "monsoon" ? 90.8 : 124.3,
        confidence_interval: {
          lower_kwh: scenario === "winter" ? 3.50 : scenario === "monsoon" ? 6.18 : 8.96,
          upper_kwh: scenario === "winter" ? 6.26 : scenario === "monsoon" ? 8.94 : 11.74,
        },
        observation: scenario === "monsoon"
          ? "Tomorrow's predicted consumption (7.56 kWh) is 3.7% below your recent 7-day average (7.85 kWh)."
          : "Tomorrow's predicted consumption aligns with historical seasonal smart-meter readings.",
        efficiency: {
          grade: scenario === "winter" ? "A" : scenario === "monsoon" ? "B+" : "B",
          score: scenario === "winter" ? 92 : scenario === "monsoon" ? 84 : 76,
          note: scenario === "winter" ? "High Energy Efficiency" : "Moderate Seasonal Efficiency",
        },
        history_7d: scenario === "monsoon" ? [7.6, 7.9, 8.2, 8.0, 7.8, 8.15, 7.42] : [9.8, 10.2, 10.9, 11.4, 10.6, 11.2, 10.45],
        dates_7d: ["T-6", "T-5", "T-4", "T-3", "T-2", "Yesterday"],
        primary_recommendation: {
          category: scenario === "winter" ? "Heating" : "Cooling",
          title: scenario === "winter" ? "Limit Water Geyser to 15 Minute Cycles" : "Optimize AC Setpoint to 24°C",
          description: scenario === "winter"
            ? "Water geysers consume 2000W continuously. Turning off power after 15 to 20 minutes prevents wasteful repetitive heating."
            : "Air conditioning contributes substantially to household electricity use during peak months. Raising thermostats to 24°C saves ~6% electricity per degree.",
          potential_saving_kwh: 1.5,
          potential_saving_inr: 9.75,
          co2_reduction_kg: 1.07,
        },
        metadata: {
          model: "Ridge Regression",
          mae_kwh: 0.707,
          r2_score: 0.304,
        }
      };
      updateDashboardUI(fallback);
    }
  }

  // Handle Custom What-If Sandbox Form Submission
  if (sandboxForm) {
    sandboxForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      sandboxRunBtn.disabled = true;
      sandboxRunBtn.textContent = "Calculating...";

      const payload = {
        lag_1: parseFloat(inputLag1.value) || 0,
        lag_7: parseFloat(inputLag7.value) || 0,
        rolling_mean_7: parseFloat(inputRolling7.value) || 0,
        day_of_week: parseInt(inputDay.value, 10),
        month: parseInt(inputMonth.value, 10),
      };

      try {
        const res = await fetch("/api/forecast", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });

        if (!res.ok) throw new Error("Forecast failed");
        const data = await res.json();

        // Update forecast numbers
        forecastKwh.textContent = Number(data.forecast_kwh).toFixed(2);
        costInr.textContent = `₹${Number(data.estimated_cost_inr).toFixed(2)}`;
        carbonKg.textContent = Number(data.carbon_emissions_kg).toFixed(2);

        if (data.confidence_interval) {
          ciBoundsText.textContent = `${data.confidence_interval.lower_kwh} kWh to ${data.confidence_interval.upper_kwh} kWh based on held-out residual variance.`;
        }

        // Calculate dynamic observation
        const rolling = payload.rolling_mean_7;
        if (rolling > 0) {
          const diffPct = (((data.forecast_kwh - rolling) / rolling) * 100).toFixed(1);
          if (diffPct < 0) {
            observationText.textContent = `Custom prediction (${data.forecast_kwh.toFixed(2)} kWh) is ${Math.abs(diffPct)}% below entered 7-day average.`;
          } else {
            observationText.textContent = `Custom prediction (${data.forecast_kwh.toFixed(2)} kWh) is ${diffPct}% above entered 7-day average.`;
          }
        }

        // Update recommendation if provided
        if (data.recommendations && data.recommendations.length > 0) {
          const rec = data.recommendations[0];
          recTitle.textContent = rec.title;
          recCategory.textContent = rec.category;
          recReason.textContent = rec.description;
          saveKwh.textContent = `Save ~${Number(rec.potential_saving_kwh).toFixed(1)} kWh/day`;
          saveInr.textContent = `Save ~₹${Number(rec.potential_saving_inr).toFixed(1)}/day`;
          saveCo2.textContent = `Cut ${Number(rec.co2_reduction_kg).toFixed(2)} kg CO₂`;
        }

        // Update current dashboard data for chart
        if (currentDashboardData) {
          currentDashboardData.forecast_kwh = data.forecast_kwh;
          currentDashboardData.history_7d = [
            payload.rolling_mean_7 * 0.95,
            payload.rolling_mean_7 * 1.05,
            payload.lag_7,
            payload.rolling_mean_7 * 0.98,
            payload.rolling_mean_7 * 1.02,
            payload.lag_1,
          ];
          renderChart();
        }

      } catch (err) {
        console.error("Custom forecast error:", err);
      } finally {
        sandboxRunBtn.disabled = false;
        sandboxRunBtn.textContent = "Calculate Custom Forecast";
      }
    });
  }

  // Initial Instant Load
  loadDashboardData("monsoon");
});
