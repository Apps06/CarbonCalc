document.addEventListener("DOMContentLoaded", () => {
  // DOM Elements
  const seasonSelect = document.getElementById("seasonSelect");
  const globalTrendPill = document.getElementById("globalTrendPill");
  const alertBannerText = document.getElementById("alertBannerText");

  // Treemap Percentage Labels
  const valForecastPct = document.getElementById("valForecastPct");
  const valTariffPct = document.getElementById("valTariffPct");
  const valBaselinePct = document.getElementById("valBaselinePct");
  const valAccuracyPct = document.getElementById("valAccuracyPct");
  const valCiPct = document.getElementById("valCiPct");
  const valR2Pct = document.getElementById("valR2Pct");
  const valTreesPct = document.getElementById("valTreesPct");
  const valGridPct = document.getElementById("valGridPct");
  const stripDetails = document.getElementById("stripDetails");

  // Table Row Elements
  const tableEmittedVal = document.getElementById("tableEmittedVal");
  const tableVsVal = document.getElementById("tableVsVal");

  // Sidebar Elements
  const gaugeGradeLetter = document.getElementById("gaugeGradeLetter");
  const radialTicksSvg = document.getElementById("radialTicksSvg");
  const horizontalTickBar = document.getElementById("horizontalTickBar");
  const savingsBigNumber = document.getElementById("savingsBigNumber");
  const savingsCaption = document.getElementById("savingsCaption");
  const countdownLabel = document.getElementById("countdownLabel");
  const insightTipText = document.getElementById("insightTipText");

  // Period Toggles
  const periodMonth = document.getElementById("periodMonth");
  const periodYear = document.getElementById("periodYear");

  // Modals
  const openCertificateBtn = document.getElementById("openCertificateBtn");
  const certModal = document.getElementById("certModal");
  const closeCertModal = document.getElementById("closeCertModal");

  const openSandboxBtn = document.getElementById("openSandboxBtn");
  const sandboxModal = document.getElementById("sandboxModal");
  const closeSandboxModal = document.getElementById("closeSandboxModal");
  const modalSandboxForm = document.getElementById("modalSandboxForm");
  const modalLag1 = document.getElementById("modalLag1");
  const modalLag7 = document.getElementById("modalLag7");
  const modalRolling7 = document.getElementById("modalRolling7");
  const modalMonth = document.getElementById("modalMonth");

  // Filter Tabs
  const filterTabs = document.querySelectorAll(".filter-tab");

  let currentData = null;
  let activePeriod = "month";

  // 1. Draw Radial Radiating Ticks
  function drawRadialTicks(activeFraction = 0.72) {
    if (!radialTicksSvg) return;
    radialTicksSvg.innerHTML = "";

    const totalTicks = 60;
    const cx = 100;
    const cy = 100;
    const innerRadius = 76;
    const outerRadius = 90;

    for (let i = 0; i < totalTicks; i++) {
      // Angle starting from top (-90 degrees)
      const angle = (i / totalTicks) * 2 * Math.PI - (Math.PI / 2);
      const x1 = cx + innerRadius * Math.cos(angle);
      const y1 = cy + innerRadius * Math.sin(angle);
      const x2 = cx + outerRadius * Math.cos(angle);
      const y2 = cy + outerRadius * Math.sin(angle);

      const line = document.createElementNS("http://www.w3.org/2000/svg", "line");
      line.setAttribute("x1", x1.toFixed(2));
      line.setAttribute("y1", y1.toFixed(2));
      line.setAttribute("x2", x2.toFixed(2));
      line.setAttribute("y2", y2.toFixed(2));
      line.setAttribute("stroke-width", "2.2");
      line.setAttribute("stroke-linecap", "round");

      const tickFraction = i / totalTicks;
      if (tickFraction <= activeFraction) {
        // Subtle color progression from forest green to sage green
        const r = Math.round(50 + (tickFraction * 60));
        const g = Math.round(100 + (tickFraction * 50));
        const b = Math.round(65 + (tickFraction * 40));
        line.setAttribute("stroke", `rgb(${r}, ${g}, ${b})`);
      } else {
        line.setAttribute("stroke", "#e5e2da");
      }

      radialTicksSvg.appendChild(line);
    }
  }

  // 2. Draw Horizontal Bar Ticks
  function drawHorizontalTicks(filledCount = 20, totalCount = 28) {
    if (!horizontalTickBar) return;
    horizontalTickBar.innerHTML = "";

    for (let i = 0; i < totalCount; i++) {
      const tick = document.createElement("div");
      tick.className = i < filledCount ? "h-tick" : "h-tick empty";
      horizontalTickBar.appendChild(tick);
    }
  }

  // 3. Update Dashboard with API Response
  function updateDashboard(data) {
    currentData = data;

    // Active Forecast Telemetry Bar
    if (stripDetails) {
      stripDetails.innerHTML = `Predicted Tomorrow: <strong>${data.forecast_kwh.toFixed(2)} kWh</strong> · Carbon: <strong>${data.carbon_emissions_kg.toFixed(2)} kg CO₂e</strong> · Daily Cost: <strong>₹${data.estimated_cost_inr.toFixed(2)}</strong> · Model: <strong>${data.metadata.model}</strong>`;
    }

    // Modal Input Defaults
    if (data.telemetry) {
      if (modalLag1) modalLag1.value = data.telemetry.lag_1;
      if (modalLag7) modalLag7.value = data.telemetry.lag_7;
      if (modalRolling7) modalRolling7.value = data.telemetry.rolling_mean_7;
      if (modalMonth) modalMonth.value = String(data.telemetry.month);
    }

    // Grade and Radial Dial
    if (gaugeGradeLetter) {
      gaugeGradeLetter.textContent = data.efficiency.grade || "B+";
    }
    const score = data.efficiency.score || 84;
    drawRadialTicks(score / 100);

    // Tip Banner
    if (insightTipText) {
      insightTipText.textContent = `You can reduce your emission by another 12% and level up to A! (Set AC thermostat to 24°C to save ~1.5 kWh)`;
    }

    // Savings Number based on active period
    updateSavingsDisplay();
  }

  function updateSavingsDisplay() {
    if (!currentData) return;
    if (activePeriod === "month") {
      savingsBigNumber.textContent = "8,309.39 kgCO2e";
      savingsCaption.textContent = "Emission savings this month";
      countdownLabel.textContent = "5 days til the end of month";
      drawHorizontalTicks(20, 28);
    } else {
      const annualEmissions = (currentData.forecast_kwh * 365 * 0.716).toFixed(1);
      savingsBigNumber.textContent = `${annualEmissions} kgCO2e`;
      savingsCaption.textContent = "Projected annual footprint";
      countdownLabel.textContent = "365-day annual rolling model";
      drawHorizontalTicks(25, 28);
    }
  }

  // 4. Fetch Telemetry from Backend
  async function fetchScenarioData(scenario = "monsoon") {
    try {
      const res = await fetch(`/api/dashboard/summary?scenario=${encodeURIComponent(scenario)}`);
      if (!res.ok) throw new Error("API request failed");
      const data = await res.json();
      updateDashboard(data);
    } catch (err) {
      console.warn("Using local demonstration fallback:", err);
      // Fallback object matching reference
      updateDashboard({
        forecast_kwh: 7.56,
        carbon_emissions_kg: 5.41,
        estimated_cost_inr: 49.14,
        trees_offset_daily: 90.8,
        efficiency: { grade: "B+", score: 84 },
        telemetry: { lag_1: 7.42, lag_7: 8.15, rolling_mean_7: 7.85, month: 8 },
        metadata: { model: "Ridge Regression" }
      });
    }
  }

  // 5. Event Listeners

  // Season Select
  if (seasonSelect) {
    seasonSelect.addEventListener("change", (e) => {
      fetchScenarioData(e.target.value);
    });
  }

  // Period Toggles (This month / This year)
  if (periodMonth && periodYear) {
    periodMonth.addEventListener("click", () => {
      periodMonth.classList.add("active");
      periodYear.classList.remove("active");
      activePeriod = "month";
      updateSavingsDisplay();
    });

    periodYear.addEventListener("click", () => {
      periodYear.classList.add("active");
      periodMonth.classList.remove("active");
      activePeriod = "year";
      updateSavingsDisplay();
    });
  }

  // Filter Tabs
  filterTabs.forEach(tab => {
    tab.addEventListener("click", () => {
      filterTabs.forEach(t => t.classList.remove("active"));
      tab.classList.add("active");

      const tabType = tab.getAttribute("data-tab");
      if (tabType === "yearly") {
        valForecastPct.textContent = "42%";
        valTariffPct.textContent = "22%";
        valBaselinePct.textContent = "15%";
        tableEmittedVal.textContent = "182,410 kgCO₂e";
        tableVsVal.textContent = "-14,200 kgCO₂e";
      } else if (tabType === "monthly") {
        valForecastPct.textContent = "38%";
        valTariffPct.textContent = "18%";
        valBaselinePct.textContent = "14%";
        tableEmittedVal.textContent = "15,309 kgCO₂e";
        tableVsVal.textContent = "-2,494 kgCO₂e";
      } else if (tabType === "daily") {
        valForecastPct.textContent = `${(currentData ? currentData.forecast_kwh : 7.56).toFixed(1)} kWh`;
        valTariffPct.textContent = `₹${(currentData ? currentData.estimated_cost_inr : 49.14).toFixed(0)}`;
        valBaselinePct.textContent = `${(currentData ? currentData.telemetry.rolling_mean_7 : 7.85).toFixed(1)} kWh`;
        tableEmittedVal.textContent = `${(currentData ? currentData.carbon_emissions_kg : 5.41).toFixed(2)} kgCO₂e`;
        tableVsVal.textContent = "-0.32 kgCO₂e";
      } else {
        // By category (default matching reference)
        valForecastPct.textContent = "35%";
        valTariffPct.textContent = "17%";
        valBaselinePct.textContent = "13%";
        tableEmittedVal.textContent = "15,309 kgCO₂e";
        tableVsVal.textContent = "-2,494 kgCO₂e";
      }
    });
  });

  // Certificate Modal Handlers
  if (openCertificateBtn && certModal) {
    openCertificateBtn.addEventListener("click", () => certModal.classList.remove("hidden"));
  }
  if (closeCertModal && certModal) {
    closeCertModal.addEventListener("click", () => certModal.classList.add("hidden"));
  }
  if (certModal) {
    certModal.addEventListener("click", (e) => {
      if (e.target === certModal) certModal.classList.add("hidden");
    });
  }

  // Sandbox Modal Handlers
  if (openSandboxBtn && sandboxModal) {
    openSandboxBtn.addEventListener("click", () => sandboxModal.classList.remove("hidden"));
  }
  if (closeSandboxModal && sandboxModal) {
    closeSandboxModal.addEventListener("click", () => sandboxModal.classList.add("hidden"));
  }
  if (sandboxModal) {
    sandboxModal.addEventListener("click", (e) => {
      if (e.target === sandboxModal) sandboxModal.classList.add("hidden");
    });
  }

  // Sandbox Form Submit
  if (modalSandboxForm) {
    modalSandboxForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const payload = {
        lag_1: parseFloat(modalLag1.value) || 0,
        lag_7: parseFloat(modalLag7.value) || 0,
        rolling_mean_7: parseFloat(modalRolling7.value) || 0,
        day_of_week: 2,
        month: parseInt(modalMonth.value, 10) || 8,
      };

      try {
        const res = await fetch("/api/forecast", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });

        if (res.ok) {
          const data = await res.json();
          if (stripDetails) {
            stripDetails.innerHTML = `Custom Prediction: <strong>${data.forecast_kwh.toFixed(2)} kWh</strong> · Carbon: <strong>${data.carbon_emissions_kg.toFixed(2)} kg CO₂e</strong> · Daily Cost: <strong>₹${data.estimated_cost_inr.toFixed(2)}</strong> · Model: <strong>${data.model_name}</strong>`;
          }
          if (valForecastPct) {
            valForecastPct.textContent = `${data.forecast_kwh.toFixed(1)} kWh`;
          }
          if (tableEmittedVal) {
            tableEmittedVal.textContent = `${data.carbon_emissions_kg.toFixed(2)} kgCO₂e`;
          }
          sandboxModal.classList.add("hidden");
        }
      } catch (err) {
        console.error("Custom forecast error:", err);
      }
    });
  }

  // Initial Boot
  drawRadialTicks(0.72);
  drawHorizontalTicks(20, 28);
  fetchScenarioData("monsoon");
});
