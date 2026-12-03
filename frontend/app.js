document.addEventListener("DOMContentLoaded", () => {
  // DOM Elements
  const seasonSelect = document.getElementById("seasonSelect");
  const globalTrendPill = document.getElementById("globalTrendPill");
  const alertBannerText = document.getElementById("alertBannerText");

  // Treemap Elements
  const valForecastPct = document.getElementById("valForecastPct");
  const valLag1Pct = document.getElementById("valLag1Pct");
  const valBaselinePct = document.getElementById("valBaselinePct");
  const valLag7Pct = document.getElementById("valLag7Pct");
  const valTariffPct = document.getElementById("valTariffPct");
  const valCarbonPct = document.getElementById("valCarbonPct");
  const valMaePct = document.getElementById("valMaePct");
  const valR2Pct = document.getElementById("valR2Pct");
  const stripDetails = document.getElementById("stripDetails");

  // Table Row Elements
  const tableEmittedVal = document.getElementById("tableEmittedVal");
  const tableVsVal = document.getElementById("tableVsVal");
  const tableTrendPill = document.getElementById("tableTrendPill");
  const tableSparklinePath = document.getElementById("tableSparklinePath");

  // Sidebar Elements
  const gaugeGradeLetter = document.getElementById("gaugeGradeLetter");
  const radialTicksSvg = document.getElementById("radialTicksSvg");
  const recent7dBars = document.getElementById("recent7dBars");
  const savingsBigNumber = document.getElementById("savingsBigNumber");
  const savingsCaption = document.getElementById("savingsCaption");
  const countdownLabel = document.getElementById("countdownLabel");
  const insightTipText = document.getElementById("insightTipText");

  // Recommendation Panel Elements
  const recPanel = document.getElementById("recPanel");
  const recTitle = document.getElementById("recTitle");
  const recCategory = document.getElementById("recCategory");
  const recImpact = document.getElementById("recImpact");
  const recDescription = document.getElementById("recDescription");
  const recSaveKwh = document.getElementById("recSaveKwh");
  const recSaveInr = document.getElementById("recSaveInr");
  const recSaveCo2 = document.getElementById("recSaveCo2");
  const recKicker = document.getElementById("recKicker");
  const tabRecAdvice = document.getElementById("tabRecAdvice");
  const tabRecScheme = document.getElementById("tabRecScheme");
  const recSchemeActionWrap = document.getElementById("recSchemeActionWrap");
  const recApplyLink = document.getElementById("recApplyLink");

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

  // Indian Bill Units Calculator Modal Elements
  const openBillUnitsBtn = document.getElementById("openBillUnitsBtn");
  const billUnitsModal = document.getElementById("billUnitsModal");
  const closeBillUnitsModal = document.getElementById("closeBillUnitsModal");
  const billUnitsForm = document.getElementById("billUnitsForm");
  const inputBillUnits = document.getElementById("inputBillUnits");
  const inputSanctionedLoad = document.getElementById("inputSanctionedLoad");
  const selectTariffState = document.getElementById("selectTariffState");
  const billTotalInr = document.getElementById("billTotalInr");
  const billDailyUnits = document.getElementById("billDailyUnits");
  const billMonthlyCo2 = document.getElementById("billMonthlyCo2");
  const billGradeLetter = document.getElementById("billGradeLetter");
  const billSlabsTableBody = document.getElementById("billSlabsTableBody");
  const billSubsidyAlert = document.getElementById("billSubsidyAlert");
  const applyUnitsToDashboardBtn = document.getElementById("applyUnitsToDashboardBtn");

  // Government Schemes Catalog Modal Elements
  const openSchemesBtn = document.getElementById("openSchemesBtn");
  const schemesModal = document.getElementById("schemesModal");
  const closeSchemesModal = document.getElementById("closeSchemesModal");
  const schemesCatalogGrid = document.getElementById("schemesCatalogGrid");

  // Filter Tabs
  const filterTabs = document.querySelectorAll(".filter-tab");

  let currentData = null;
  let activePeriod = "daily";
  let activeRecTab = "advice";
  let lastBillCalcResult = null;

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

  // 2. Render Real 7-Day Recent Daily Bars
  function render7dRecentBars(history = [], dates = []) {
    if (!recent7dBars) return;
    recent7dBars.innerHTML = "";
    if (!history || history.length === 0) return;

    const maxVal = Math.max(...history, 1.0);
    history.forEach((val, i) => {
      const col = document.createElement("div");
      col.className = "history-col";

      const pctHeight = Math.max(8, Math.min(100, Math.round((val / maxVal) * 100)));
      const isPeak = val === maxVal;
      const dateStr = dates[i] ? (dates[i].length > 5 ? dates[i].slice(5) : dates[i]) : `D-${7 - i}`;

      col.innerHTML = `
        <div class="history-bar ${isPeak ? 'peak' : ''}" style="height: ${pctHeight}%;" title="${dateStr}: ${val.toFixed(2)} kWh"></div>
        <span class="history-label">${val.toFixed(1)}</span>
      `;
      recent7dBars.appendChild(col);
    });
  }

  // 3. Render Dynamic Sparkline SVG from Real Telemetry
  function renderSparkline(history = []) {
    if (!tableSparklinePath || !history || history.length < 2) return;
    const minVal = Math.min(...history);
    const maxVal = Math.max(...history);
    const range = (maxVal - minVal) || 1.0;

    const width = 60;
    const height = 16;
    const paddingX = 2;
    const paddingY = 2;

    const points = history.map((val, idx) => {
      const x = paddingX + (idx / (history.length - 1)) * (width - 2 * paddingX);
      const normalized = (val - minVal) / range;
      const y = (height - paddingY) - normalized * (height - 2 * paddingY);
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    });

    tableSparklinePath.setAttribute("d", `M ${points.join(" L ")}`);
  }

  function updateTrendPills(forecastKwh, rollingMean7) {
    let text = "0.0% vs 7d avg";
    if (rollingMean7 > 0 && Number.isFinite(forecastKwh)) {
      const pct = ((forecastKwh - rollingMean7) / rollingMean7) * 100;
      text = `${pct >= 0 ? "+" : ""}${pct.toFixed(1)}% vs 7d avg`;
    }
    if (globalTrendPill) globalTrendPill.textContent = text;
    if (tableTrendPill) tableTrendPill.textContent = text;
  }

  // 3. Update Dashboard with API Response
  function updateDashboard(data) {
    currentData = data;

    // Active Forecast Telemetry Bar
    if (stripDetails) {
      stripDetails.innerHTML = `Predicted Tomorrow: <strong>${data.forecast_kwh.toFixed(2)} kWh</strong> · Carbon: <strong>${data.carbon_emissions_kg.toFixed(2)} kg CO₂e</strong> · Daily Cost: <strong>₹${data.estimated_cost_inr.toFixed(2)}</strong> · Model: <strong>${escapeHtml(data.metadata ? data.metadata.model : "Ridge Regression")}</strong>`;
    }

    // Modal Input Defaults & Telemetry Cards
    if (data.telemetry) {
      if (modalLag1) modalLag1.value = data.telemetry.lag_1;
      if (modalLag7) modalLag7.value = data.telemetry.lag_7;
      if (modalRolling7) modalRolling7.value = data.telemetry.rolling_mean_7;
      if (modalMonth) modalMonth.value = String(data.telemetry.month || 8);

      if (valLag1Pct) valLag1Pct.textContent = `${Number(data.telemetry.lag_1).toFixed(2)} kWh`;
      if (valLag7Pct) valLag7Pct.textContent = `${Number(data.telemetry.lag_7).toFixed(2)} kWh`;
      if (valBaselinePct) valBaselinePct.textContent = `${Number(data.telemetry.rolling_mean_7).toFixed(2)} kWh`;
      updateTrendPills(Number(data.forecast_kwh), Number(data.telemetry.rolling_mean_7));
    }

    if (data.metadata) {
      if (valMaePct && data.metadata.mae_kwh !== undefined) {
        valMaePct.textContent = `${Number(data.metadata.mae_kwh).toFixed(3)} kWh`;
      }
      if (valR2Pct && data.metadata.r2_score !== undefined) {
        valR2Pct.textContent = `R² ${Number(data.metadata.r2_score).toFixed(3)}`;
      }
    }

    if (valForecastPct) valForecastPct.textContent = `${data.forecast_kwh.toFixed(2)} kWh`;
    if (valTariffPct) valTariffPct.textContent = `₹${data.estimated_cost_inr.toFixed(2)}`;
    if (valCarbonPct) valCarbonPct.textContent = `${data.carbon_emissions_kg.toFixed(2)} kg`;

    if (tableEmittedVal) tableEmittedVal.textContent = `${data.carbon_emissions_kg.toFixed(2)} kg CO₂e`;
    if (tableVsVal) tableVsVal.textContent = `₹${data.estimated_cost_inr.toFixed(2)} / day`;

    // Radial Dial Load Intensity / Grade
    const grade = (data.efficiency && data.efficiency.grade) || "B+";
    if (gaugeGradeLetter) {
      gaugeGradeLetter.textContent = grade;
      if (grade === "A+" || grade === "A") {
        gaugeGradeLetter.style.color = "#2e6635";
      } else if (grade === "B+" || grade === "B") {
        gaugeGradeLetter.style.color = "#477840";
      } else {
        gaugeGradeLetter.style.color = "#8f5e26";
      }
    }
    const score = (data.efficiency && data.efficiency.score) || 82;
    drawRadialTicks(score / 100);

    // Tip Banner based on real historical average (6.42 kWh) and letter grading system
    if (insightTipText) {
      const histMean = 6.42;
      const diffFromMean = ((data.forecast_kwh - histMean) / histMean) * 100;
      const targetGrade = grade.startsWith("A") ? "A+" : "A";
      if (grade === "A+") {
        insightTipText.textContent = `Grade A+ achieved. Predicted load (${data.forecast_kwh.toFixed(2)} kWh) is in the optimal top efficiency tier for household BR28.`;
      } else if (diffFromMean > 0) {
        insightTipText.textContent = `Currently Grade ${grade} (${data.forecast_kwh.toFixed(2)} kWh). Shave ~1.5 kWh during peak hours to reach Grade ${targetGrade}.`;
      } else {
        insightTipText.textContent = `Grade ${grade} efficiency (${data.forecast_kwh.toFixed(2)} kWh). Maintaining sub-6.0 kWh consumption secures Grade ${targetGrade}.`;
      }
    }

    // Actionable Recommendation Update
    const rec = data.primary_recommendation || (data.all_recommendations && data.all_recommendations[0]) || (data.recommendations && data.recommendations[0]);
    updateRecommendation(rec);

    // Real 7-Day Telemetry Bars and Sparkline
    if (data.history_7d) {
      render7dRecentBars(data.history_7d, data.dates_7d);
      renderSparkline(data.history_7d);
    }

    // Reset active metric/timeframe tab to By metric so display stays consistent with newly loaded scenario
    filterTabs.forEach(t => t.classList.toggle("active", t.getAttribute("data-tab") === "category"));

    // Savings Number based on active period
    updateSavingsDisplay();
  }

  function updateRecommendation(rec, isScheme = false) {
    if (!rec || !recTitle) return;
    recTitle.textContent = rec.title || rec.name || "Optimize Domestic Load";
    if (recCategory) recCategory.textContent = rec.category || (isScheme ? "Government Subsidy" : "Efficiency");
    if (recImpact) recImpact.textContent = rec.impact_level || (rec.max_subsidy_inr ? `Up to ₹${rec.max_subsidy_inr.toLocaleString('en-IN')} Subsidy` : "High Impact");
    if (recDescription) recDescription.textContent = rec.description || rec.headline || "";

    const recLabelKwh = document.getElementById("recLabelKwh");
    const recLabelInr = document.getElementById("recLabelInr");
    const recLabelCo2 = document.getElementById("recLabelCo2");

    if (isScheme) {
      if (recKicker) recKicker.textContent = "GOVERNMENT SCHEME & SUBSIDY";
      if (recSaveKwh) recSaveKwh.textContent = rec.free_units_monthly ? `Up to ${rec.free_units_monthly} Units / mo` : `~${rec.potential_saving_kwh || 8.0} Units / day`;
      const rupeeSave = rec.potential_saving_inr || (rec.free_units_monthly ? (rec.free_units_monthly * 6.5) : 1950);
      if (recSaveInr) recSaveInr.textContent = `~₹${Number(rupeeSave).toFixed(0)} / month`;
      if (recSaveCo2) recSaveCo2.textContent = `~${Number(rec.co2_reduction_kg || 215).toFixed(0)} kg CO₂e / mo`;

      if (recLabelKwh) recLabelKwh.textContent = "Clean Solar Generation";
      if (recLabelInr) recLabelInr.textContent = "Estimated Bill Offset";
      if (recLabelCo2) recLabelCo2.textContent = "Carbon Abatement";

      if (recSchemeActionWrap && recApplyLink) {
        recSchemeActionWrap.style.display = "block";
        recApplyLink.href = rec.apply_url || "https://pmsuryaghar.gov.in";
        recApplyLink.textContent = `Apply on Official Portal (${rec.name || rec.title || 'PM Surya Ghar'}) →`;
      }
    } else {
      if (recKicker) recKicker.textContent = "ENERGY CONSERVATION ADVICE";
      if (recSaveKwh) recSaveKwh.textContent = `-${Number(rec.potential_saving_kwh || 0).toFixed(2)} kWh / day`;
      if (recSaveInr) recSaveInr.textContent = `₹${Number(rec.potential_saving_inr || 0).toFixed(2)} / day`;
      if (recSaveCo2) recSaveCo2.textContent = `${Number(rec.co2_reduction_kg || 0).toFixed(2)} kg CO₂e`;

      if (recLabelKwh) recLabelKwh.textContent = "Potential Daily Energy";
      if (recLabelInr) recLabelInr.textContent = "Estimated Bill Saving";
      if (recLabelCo2) recLabelCo2.textContent = "Carbon Abatement";

      if (recSchemeActionWrap) recSchemeActionWrap.style.display = "none";
    }
  }

  // Recommendation Tab Listeners
  if (tabRecAdvice && tabRecScheme) {
    tabRecAdvice.addEventListener("click", () => {
      activeRecTab = "advice";
      tabRecAdvice.classList.add("active");
      tabRecScheme.classList.remove("active");
      if (currentData) {
        const rec = currentData.primary_recommendation || (currentData.all_recommendations && currentData.all_recommendations[0]);
        updateRecommendation(rec, false);
      }
    });

    tabRecScheme.addEventListener("click", () => {
      activeRecTab = "scheme";
      tabRecScheme.classList.add("active");
      tabRecAdvice.classList.remove("active");
      if (currentData) {
        const govRec = (currentData.all_recommendations && currentData.all_recommendations.find(r => r.is_government_scheme)) || currentData.primary_scheme || (currentData.government_schemes && currentData.government_schemes[0]);
        updateRecommendation(govRec, true);
      }
    });
  }

  function updateSavingsDisplay() {
    if (!currentData) return;
    const fKwh = currentData.forecast_kwh || 7.56;
    if (activePeriod === "daily") {
      savingsBigNumber.textContent = `${fKwh.toFixed(2)} kWh`;
      savingsCaption.textContent = `${(fKwh * 0.716).toFixed(2)} kg CO₂e daily carbon footprint`;
      countdownLabel.textContent = "Preceding 7-Day Smart-Meter Telemetry";
    } else {
      const monthlyKwh = (fKwh * 30).toFixed(1);
      const monthlyCarbon = (fKwh * 30 * 0.716).toFixed(1);
      savingsBigNumber.textContent = `${monthlyKwh} kWh`;
      savingsCaption.textContent = `${monthlyCarbon} kg CO₂e monthly projection`;
      countdownLabel.textContent = "30-day projected electricity consumption";
    }
  }

  // 4. Fetch Telemetry from Backend
  async function fetchScenarioData(scenario = "monsoon") {
    try {
      const res = await fetch(`/api/dashboard/summary?scenario=${encodeURIComponent(scenario)}`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      updateDashboard(data);
    } catch (err) {
      console.error("Failed to fetch scenario telemetry:", err);
      if (stripDetails) {
        stripDetails.innerHTML = `<span style="color:#991b1b;">Telemetry backend unavailable (${escapeHtml(err.message)}). Start FastAPI server and reload.</span>`;
      }
      if (alertBannerText) {
        alertBannerText.textContent = "Backend connection failed — displayed metrics could not be refreshed.";
      }
    }
  }

  // 5. Event Listeners

  // Season Select
  if (seasonSelect) {
    seasonSelect.addEventListener("change", (e) => {
      fetchScenarioData(e.target.value);
    });
  }

  // Period Toggles (Daily / Monthly)
  if (periodMonth && periodYear) {
    periodMonth.addEventListener("click", () => {
      periodMonth.classList.add("active");
      periodYear.classList.remove("active");
      activePeriod = "daily";
      updateSavingsDisplay();
    });

    periodYear.addEventListener("click", () => {
      periodYear.classList.add("active");
      periodMonth.classList.remove("active");
      activePeriod = "monthly";
      updateSavingsDisplay();
    });
  }

  // Filter Tabs (Pure Electricity Perspectives)
  filterTabs.forEach(tab => {
    tab.addEventListener("click", () => {
      filterTabs.forEach(t => t.classList.remove("active"));
      tab.classList.add("active");

      const fKwh = currentData ? currentData.forecast_kwh : 7.56;
      const tData = (currentData && currentData.telemetry) ? currentData.telemetry : { lag_1: 7.42, lag_7: 8.15, rolling_mean_7: 7.85 };
      const bKwh = tData.rolling_mean_7 || 7.85;
      const tabType = tab.getAttribute("data-tab");

      if (tabType === "yearly") {
        const yKwh = (fKwh * 365).toFixed(0);
        const yTariff = (fKwh * 365 * 6.5).toFixed(0);
        valForecastPct.textContent = `${yKwh} kWh/yr`;
        if (valLag1Pct) valLag1Pct.textContent = `${Number(tData.lag_1).toFixed(2)} kWh`;
        if (valLag7Pct) valLag7Pct.textContent = `${Number(tData.lag_7).toFixed(2)} kWh`;
        valTariffPct.textContent = `₹${yTariff}/yr`;
        if (valCarbonPct) valCarbonPct.textContent = `${(fKwh * 365 * 0.716).toFixed(0)} kg/yr`;
        valBaselinePct.textContent = `${(bKwh * 365).toFixed(0)} kWh/yr`;
        tableEmittedVal.textContent = `${(fKwh * 365 * 0.716).toFixed(0)} kg CO₂e`;
        tableVsVal.textContent = `₹${yTariff} / yr`;
      } else if (tabType === "monthly") {
        const mKwh = (fKwh * 30).toFixed(0);
        const mTariff = (fKwh * 30 * 6.5).toFixed(0);
        valForecastPct.textContent = `${mKwh} kWh/mo`;
        if (valLag1Pct) valLag1Pct.textContent = `${Number(tData.lag_1).toFixed(2)} kWh`;
        if (valLag7Pct) valLag7Pct.textContent = `${Number(tData.lag_7).toFixed(2)} kWh`;
        valTariffPct.textContent = `₹${mTariff}/mo`;
        if (valCarbonPct) valCarbonPct.textContent = `${(fKwh * 30 * 0.716).toFixed(1)} kg/mo`;
        valBaselinePct.textContent = `${(bKwh * 30).toFixed(0)} kWh/mo`;
        tableEmittedVal.textContent = `${(fKwh * 30 * 0.716).toFixed(1)} kg CO₂e`;
        tableVsVal.textContent = `₹${mTariff} / mo`;
      } else if (tabType === "weekly") {
        const wKwh = (fKwh * 7).toFixed(1);
        const wTariff = (fKwh * 7 * 6.5).toFixed(0);
        valForecastPct.textContent = `${wKwh} kWh/wk`;
        if (valLag1Pct) valLag1Pct.textContent = `${Number(tData.lag_1).toFixed(2)} kWh`;
        if (valLag7Pct) valLag7Pct.textContent = `${Number(tData.lag_7).toFixed(2)} kWh`;
        valTariffPct.textContent = `₹${wTariff}/wk`;
        if (valCarbonPct) valCarbonPct.textContent = `${(fKwh * 7 * 0.716).toFixed(1)} kg/wk`;
        valBaselinePct.textContent = `${(bKwh * 7).toFixed(1)} kWh/wk`;
        tableEmittedVal.textContent = `${(fKwh * 7 * 0.716).toFixed(1)} kg CO₂e`;
        tableVsVal.textContent = `₹${wTariff} / wk`;
      } else {
        // Daily / By metric
        valForecastPct.textContent = `${fKwh.toFixed(2)} kWh`;
        if (valLag1Pct) valLag1Pct.textContent = `${Number(tData.lag_1).toFixed(2)} kWh`;
        if (valLag7Pct) valLag7Pct.textContent = `${Number(tData.lag_7).toFixed(2)} kWh`;
        valTariffPct.textContent = `₹${(fKwh * 6.5).toFixed(2)}`;
        if (valCarbonPct) valCarbonPct.textContent = `${(fKwh * 0.716).toFixed(2)} kg`;
        valBaselinePct.textContent = `${bKwh.toFixed(2)} kWh`;
        tableEmittedVal.textContent = `${(fKwh * 0.716).toFixed(2)} kg CO₂e`;
        tableVsVal.textContent = `₹${(fKwh * 6.5).toFixed(2)} / day`;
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
          const actualInputEl = document.getElementById("actualPredictionId");
          if (actualInputEl && data.prediction_id) {
            actualInputEl.value = data.prediction_id;
          }
          updateDashboard({
            ...(currentData || {}),
            forecast_kwh: data.forecast_kwh,
            carbon_emissions_kg: data.carbon_emissions_kg,
            estimated_cost_inr: data.estimated_cost_inr,
            telemetry: payload,
            efficiency: {
              grade: data.efficiency_grade || "B+",
              score: data.efficiency_score || 82,
            },
            primary_recommendation: (data.recommendations && data.recommendations[0]) || (currentData && currentData.primary_recommendation),
            all_recommendations: data.recommendations || (currentData && currentData.all_recommendations),
            metadata: {
              ...(currentData && currentData.metadata ? currentData.metadata : {}),
              model: data.model_name,
            },
          });
          if (stripDetails) {
            const idBadge = data.prediction_id ? ` · ID: <code>${escapeHtml(data.prediction_id)}</code>` : "";
            stripDetails.innerHTML = `Custom Prediction: <strong>${data.forecast_kwh.toFixed(2)} kWh</strong> · Carbon: <strong>${data.carbon_emissions_kg.toFixed(2)} kg CO₂e</strong> · Daily Cost: <strong>₹${data.estimated_cost_inr.toFixed(2)}</strong> · Model: <strong>${escapeHtml(data.model_name)}</strong>${idBadge}`;
          }
          sandboxModal.classList.add("hidden");
        }
      } catch (err) {
        console.error("Custom forecast error:", err);
      }
    });
  }

  // ─── Indian Electricity Bill Units Calculator Logic ───────
  async function calculateBillUnits(units = 220, load = 1.0, state = "UP") {
    try {
      const res = await fetch("/api/billing/calculate-units", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ monthly_units: units, sanctioned_load_kw: load, state }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const serverData = await res.json();
      renderBillResults(serverData, load);
      return serverData;
    } catch (err) {
      if (billSubsidyAlert) {
        billSubsidyAlert.textContent = `Unable to calculate bill: ${err.message}`;
      }
      return null;
    }
  }

  function renderBillResults(data, load = 1.0) {
    lastBillCalcResult = data;
    if (billTotalInr) billTotalInr.textContent = `₹${data.total_bill_inr.toFixed(2)}`;
    if (billDailyUnits) billDailyUnits.textContent = `${data.daily_units.toFixed(2)} Units/day`;
    if (billMonthlyCo2) billMonthlyCo2.textContent = `${data.monthly_carbon_kg.toFixed(1)} kg/mo`;
    if (billGradeLetter) {
      billGradeLetter.textContent = `Grade ${data.efficiency_grade}`;
      billGradeLetter.style.color = (data.efficiency_grade.startsWith("A") ? "#2e6635" : (data.efficiency_grade.startsWith("B") ? "#477840" : "#8f5e26"));
    }

    if (billSlabsTableBody && data.slab_breakdown) {
      billSlabsTableBody.innerHTML = "";
      data.slab_breakdown.forEach((s) => {
        const tr = document.createElement("tr");
        tr.innerHTML = `
          <td>${escapeHtml(s.slab_range)}</td>
          <td>${s.units_in_slab}</td>
          <td>₹${s.rate_per_unit_inr.toFixed(2)}</td>
          <td style="text-align:right; font-weight:600;">₹${s.charge_inr.toFixed(2)}</td>
        `;
        billSlabsTableBody.appendChild(tr);
      });
      const trFixed = document.createElement("tr");
      trFixed.innerHTML = `
        <td colspan="3" style="color:#727c75;">Fixed Charges (${load} kW)</td>
        <td style="text-align:right; font-weight:600;">₹${data.fixed_charges_inr.toFixed(2)}</td>
      `;
      billSlabsTableBody.appendChild(trFixed);

      const dutyRatePct = data.state === "KA" ? 9 : 5;
      const trDuty = document.createElement("tr");
      trDuty.innerHTML = `
        <td colspan="3" style="color:#727c75;">Electricity Duty (${dutyRatePct}%)</td>
        <td style="text-align:right; font-weight:600;">₹${data.electricity_duty_inr.toFixed(2)}</td>
      `;
      billSlabsTableBody.appendChild(trDuty);
    }

    if (billSubsidyAlert && data.matched_scheme) {
      billSubsidyAlert.innerHTML = `<strong>Eligible Government Scheme:</strong> ${escapeHtml(data.matched_scheme.advice)}`;
    }
  }

  function getBillInputs() {
    return {
      units: parseFloat(inputBillUnits ? inputBillUnits.value : 220) || 0,
      load: parseFloat(inputSanctionedLoad ? inputSanctionedLoad.value : 1.0) || 1.0,
      state: selectTariffState ? selectTariffState.value : "UP",
    };
  }

  [inputBillUnits, inputSanctionedLoad, selectTariffState].forEach((el) => {
    if (!el) return;
    const evt = el === selectTariffState ? "change" : "input";
    el.addEventListener(evt, () => {
      const { units, load, state } = getBillInputs();
      if (units > 0) calculateBillUnits(units, load, state);
    });
  });

  if (openBillUnitsBtn && billUnitsModal) {
    openBillUnitsBtn.addEventListener("click", () => {
      billUnitsModal.classList.remove("hidden");
      const { units, load, state } = getBillInputs();
      if (units > 0) calculateBillUnits(units, load, state);
    });
  }

  if (closeBillUnitsModal && billUnitsModal) {
    closeBillUnitsModal.addEventListener("click", () => billUnitsModal.classList.add("hidden"));
  }

  if (billUnitsModal) {
    billUnitsModal.addEventListener("click", (e) => {
      if (e.target === billUnitsModal) billUnitsModal.classList.add("hidden");
    });
  }

  if (billUnitsForm) {
    billUnitsForm.addEventListener("submit", (e) => {
      e.preventDefault();
      const { units, load, state } = getBillInputs();
      if (units > 0) calculateBillUnits(units, load, state);
    });
  }

  async function applyBillUnitsToLiveDashboard(units, load, state = "UP") {
    const billData = (
      lastBillCalcResult &&
      lastBillCalcResult.monthly_units === units &&
      lastBillCalcResult.state === state
    )
      ? lastBillCalcResult
      : await calculateBillUnits(units, load, state);
    if (!billData) return;
    lastBillCalcResult = billData;
    const dailyU = billData.daily_units;
    const dailyCost = Math.round((billData.total_bill_inr / 30.0) * 100) / 100;
    const dailyCarbon = billData.daily_carbon_kg;

    // 1. Update strip details
    if (stripDetails) {
      stripDetails.innerHTML = `Bill Units Mode (${escapeHtml(state)}): <strong>${billData.monthly_units} Units/month</strong> (${dailyU.toFixed(2)} Units/day) · Est. Bill: <strong>₹${billData.total_bill_inr.toFixed(2)}</strong> · Carbon: <strong>${billData.monthly_carbon_kg.toFixed(1)} kg CO₂e</strong>`;
    }

    // 2. Update telemetry tiles & trend pills
    if (valForecastPct) valForecastPct.textContent = `${dailyU.toFixed(2)} Units`;
    if (valLag1Pct) valLag1Pct.textContent = `${dailyU.toFixed(2)} Units`;
    if (valLag7Pct) valLag7Pct.textContent = `${dailyU.toFixed(2)} Units`;
    if (valBaselinePct) valBaselinePct.textContent = `${dailyU.toFixed(2)} Units`;
    if (valTariffPct) valTariffPct.textContent = `₹${dailyCost.toFixed(2)}`;
    if (valCarbonPct) valCarbonPct.textContent = `${dailyCarbon.toFixed(2)} kg`;
    updateTrendPills(dailyU, dailyU);

    // 3. Update table row
    if (tableEmittedVal) tableEmittedVal.textContent = `${dailyCarbon.toFixed(2)} kg CO₂e`;
    if (tableVsVal) tableVsVal.textContent = `₹${dailyCost.toFixed(2)} / day`;

    // 4. Update right sidebar callout & efficiency gauge
    if (savingsBigNumber) savingsBigNumber.textContent = `${dailyU.toFixed(2)} Units (kWh)`;
    if (savingsCaption) savingsCaption.textContent = `${dailyCarbon.toFixed(2)} kg CO₂e daily carbon footprint`;

    if (gaugeGradeLetter) {
      const gr = billData.efficiency_grade || "B+";
      gaugeGradeLetter.textContent = gr;
      gaugeGradeLetter.style.color = (gr.startsWith("A") ? "#2e6635" : (gr.startsWith("B") ? "#477840" : "#8f5e26"));
      drawRadialTicks((billData.efficiency_score || 82) / 100);
    }

    // 5. Update 7-day bars uniformly with user's entered daily average (no fabricated noise)
    const uniformDailyBars = Array(7).fill(dailyU);
    render7dRecentBars(uniformDailyBars);
    renderSparkline(uniformDailyBars);

    // 6. Update insight tip
    if (insightTipText) {
      insightTipText.textContent = `Grade ${billData.efficiency_grade} computed for ${billData.monthly_units} monthly units (${dailyU.toFixed(2)} units/day). ${billData.matched_scheme ? billData.matched_scheme.advice : ""}`;
    }

    // 7. Close modal
    if (billUnitsModal) billUnitsModal.classList.add("hidden");
  }

  if (applyUnitsToDashboardBtn) {
    applyUnitsToDashboardBtn.addEventListener("click", async () => {
      const units = parseFloat(inputBillUnits ? inputBillUnits.value : 220) || 220;
      const load = parseFloat(inputSanctionedLoad ? inputSanctionedLoad.value : 1.0) || 1.0;
      const state = selectTariffState ? selectTariffState.value : "UP";

      // 1. Immediately apply to dashboard and close modal without waiting
      await applyBillUnitsToLiveDashboard(units, load, state);

      // 2. Run Ridge model forecast on entered daily average
      const dailyU = Math.round((units / 30.0) * 100) / 100;
      const payload = {
        lag_1: dailyU,
        lag_7: dailyU,
        rolling_mean_7: dailyU,
        day_of_week: 2,
        month: 8,
      };

      try {
        const res = await fetch("/api/forecast", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        if (res.ok) {
          const fData = await res.json();
          if (valForecastPct) valForecastPct.textContent = `${fData.forecast_kwh.toFixed(2)} Units`;
          if (valTariffPct) valTariffPct.textContent = `₹${(fData.estimated_cost_inr).toFixed(2)}`;
          if (valCarbonPct) valCarbonPct.textContent = `${(fData.carbon_emissions_kg).toFixed(2)} kg`;
          updateTrendPills(fData.forecast_kwh, dailyU);
          if (fData.recommendations && fData.recommendations.length > 0) {
            updateRecommendation(fData.recommendations[0], false);
          }
        }
      } catch (err) {
        // Local dashboard update already complete
      }
    });
  }

  // ─── Government Schemes Awareness Catalog Logic ───────────
  async function loadAndRenderSchemes() {
    if (!schemesCatalogGrid) return;
    try {
      const res = await fetch("/api/schemes");
      if (res.ok) {
        const schemes = await res.json();
        schemesCatalogGrid.innerHTML = "";
        schemes.forEach(sc => {
          const card = document.createElement("div");
          card.className = "scheme-card-item";

          const docsText = sc.documents_required ? sc.documents_required.join(" · ") : "Electricity Bill, ID Proof";
          const highlightText = sc.free_units_monthly ? `Generates up to ${sc.free_units_monthly} Free Units every month` : (sc.subsidy_slabs && sc.subsidy_slabs.length > 0 ? "Tiered Subsidies Available" : "Direct Benefit Transfer");

          card.innerHTML = `
            <div class="scheme-card-header">
              <div>
                <div class="scheme-authority-tag">${sc.authority}</div>
                <h4 class="scheme-card-title">${sc.name}</h4>
              </div>
              <span class="scheme-subsidy-badge">Up to ₹${Number(sc.max_subsidy_inr).toLocaleString('en-IN')} Subsidy</span>
            </div>
            <p class="scheme-desc-text">${sc.description}</p>
            <div class="scheme-meta-grid">
              <div class="scheme-meta-col">
                <strong>Household Eligibility</strong>
                <span>${sc.eligibility}</span>
              </div>
              <div class="scheme-meta-col">
                <strong>Required Documents</strong>
                <span>${docsText}</span>
              </div>
            </div>
            <div class="scheme-footer-row">
              <span style="font-size:11.5px; color:#477840; font-weight:700;">${highlightText}</span>
              <a href="${sc.apply_url}" target="_blank" rel="noopener noreferrer" class="scheme-apply-btn">
                Apply on Official Portal &rarr;
              </a>
            </div>
          `;
          schemesCatalogGrid.appendChild(card);
        });
      }
    } catch (err) {
      console.error("Schemes catalog load error:", err);
    }
  }

  if (openSchemesBtn && schemesModal) {
    openSchemesBtn.addEventListener("click", () => {
      schemesModal.classList.remove("hidden");
      loadAndRenderSchemes();
    });
  }

  if (closeSchemesModal && schemesModal) {
    closeSchemesModal.addEventListener("click", () => schemesModal.classList.add("hidden"));
  }

  if (schemesModal) {
    schemesModal.addEventListener("click", (e) => {
      if (e.target === schemesModal) schemesModal.classList.add("hidden");
    });
  }

  // Showcase Arena Modal Handlers
  const openArenaBtn = document.getElementById("openArenaBtn");
  const arenaModal = document.getElementById("arenaModal");
  const closeArenaModal = document.getElementById("closeArenaModal");
  const tabArenaCompare = document.getElementById("tabArenaCompare");
  const tabArenaFeatures = document.getElementById("tabArenaFeatures");
  const tabArenaStream = document.getElementById("tabArenaStream");
  const arenaViewCompare = document.getElementById("arenaViewCompare");
  const arenaViewFeatures = document.getElementById("arenaViewFeatures");
  const arenaViewStream = document.getElementById("arenaViewStream");
  const arenaCardsGrid = document.getElementById("arenaCardsGrid");
  const featureImportanceList = document.getElementById("featureImportanceList");
  const streamRunBtn = document.getElementById("streamRunBtn");
  const streamStatus = document.getElementById("streamStatus");
  const streamLogTerminal = document.getElementById("streamLogTerminal");

  if (openArenaBtn && arenaModal) {
    openArenaBtn.addEventListener("click", () => {
      arenaModal.classList.remove("hidden");
      loadArenaData();
    });
  }
  if (closeArenaModal && arenaModal) {
    closeArenaModal.addEventListener("click", () => arenaModal.classList.add("hidden"));
  }
  if (arenaModal) {
    arenaModal.addEventListener("click", (e) => {
      if (e.target === arenaModal) arenaModal.classList.add("hidden");
    });
  }

  // Showcase Tab Switchers
  const arenaTabs = [
    { tab: tabArenaCompare, view: arenaViewCompare },
    { tab: tabArenaFeatures, view: arenaViewFeatures },
    { tab: tabArenaStream, view: arenaViewStream },
  ];

  arenaTabs.forEach(item => {
    if (!item.tab) return;
    item.tab.addEventListener("click", () => {
      arenaTabs.forEach(i => {
        i.tab.classList.remove("active");
        i.view.classList.add("hidden");
      });
      item.tab.classList.add("active");
      item.view.classList.remove("hidden");
      if (item.tab === tabArenaCompare && !arenaCardsGrid.hasChildNodes()) {
        loadArenaData();
      }
    });
  });

  function renderArenaCards(models) {
    if (!arenaCardsGrid) return;
    arenaCardsGrid.innerHTML = models.map(m => {
      const isChamp = m.is_champion;
      return `
        <div class="arena-model-card ${isChamp ? 'champion-card' : ''}">
          <div class="card-badge-row">
            <span class="card-model-name">${escapeHtml(m.model)}</span>
            <span class="card-role-pill ${isChamp ? 'champ' : ''}">${isChamp ? 'CHAMPION' : 'CANDIDATE'}</span>
          </div>
          <div class="card-pred-kwh">
            ${Number(m.prediction_kwh).toFixed(2)} <small>kWh</small>
          </div>
          <div class="card-metric-list">
            <span>MAE (Test Set): <strong>${Number(m.mae_kwh).toFixed(3)} kWh</strong></span>
            <span>R² Score: <strong>${Number(m.r2_score).toFixed(3)}</strong></span>
            <span>Carbon: <strong>${Number(m.carbon_kg).toFixed(2)} kg CO₂e</strong></span>
            <span>Daily Tariff: <strong>₹${Number(m.cost_inr).toFixed(2)}</strong></span>
            <span>Latency: <strong>${Number(m.latency_ms).toFixed(2)} ms</strong></span>
            <span>Hyperparams: <strong>${escapeHtml(m.params)}</strong></span>
          </div>
        </div>
      `;
    }).join("");
  }

  function renderFeatureImportances(features) {
    if (!featureImportanceList) return;
    featureImportanceList.innerHTML = features.map(f => `
      <div class="feature-bar-row">
        <div class="feat-label-row">
          <span>${escapeHtml(f.feature)}</span>
          <span>${Number(f.importance_pct).toFixed(1)}%</span>
        </div>
        <div class="feat-progress-track">
          <div class="feat-progress-fill" style="width: ${f.importance_pct}%;"></div>
        </div>
      </div>
    `).join("");
  }

  async function loadArenaData() {
    if (!arenaCardsGrid) return;
    arenaCardsGrid.innerHTML = `<div style="grid-column:1/-1; padding:16px; text-align:center; color:#64748b;">Evaluating live candidate models via /api/models/predict-all...</div>`;
    if (featureImportanceList) {
      featureImportanceList.innerHTML = `<div style="padding:12px; color:#64748b;">Loading Random Forest feature importances...</div>`;
    }

    const payload = {
      lag_1: (currentData && currentData.telemetry && currentData.telemetry.lag_1) || 7.42,
      lag_7: (currentData && currentData.telemetry && currentData.telemetry.lag_7) || 8.15,
      rolling_mean_7: (currentData && currentData.telemetry && currentData.telemetry.rolling_mean_7) || 7.85,
      day_of_week: (currentData && currentData.telemetry && currentData.telemetry.day_of_week) ?? 2,
      month: (currentData && currentData.telemetry && currentData.telemetry.month) || 8,
    };

    try {
      const res = await fetch("/api/models/predict-all", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();

      if (data && Array.isArray(data.models) && data.models.length > 0) {
        renderArenaCards(data.models);
      } else {
        arenaCardsGrid.innerHTML = `<div style="grid-column:1/-1; padding:16px; color:#991b1b;">No candidate models available.</div>`;
      }
      if (data && Array.isArray(data.feature_importances)) {
        renderFeatureImportances(data.feature_importances);
      }
    } catch (err) {
      arenaCardsGrid.innerHTML = `
        <div style="grid-column:1/-1; padding:16px; color:#991b1b;">
          Failed to run live multi-model comparison (${escapeHtml(err.message)}).
          <button type="button" id="retryArenaBtn" class="mon-action-btn secondary" style="margin-left:8px;">Retry</button>
        </div>`;
      const retryBtn = document.getElementById("retryArenaBtn");
      if (retryBtn) {
        retryBtn.addEventListener("click", () => loadArenaData());
      }
    }
  }

  // Live Stream Inference using real BR28 held-out samples & POST /api/forecast
  if (streamRunBtn && streamLogTerminal) {
    streamRunBtn.addEventListener("click", async () => {
      streamRunBtn.disabled = true;
      streamStatus.textContent = "Streaming live test records...";
      streamLogTerminal.innerHTML = "";

      let sampleRows = [];
      try {
        const res = await fetch("/api/data/samples?limit=10");
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        sampleRows = await res.json();
      } catch (err) {
        streamLogTerminal.innerHTML = `<div class="term-line" style="color:#fca5a5;">Failed to fetch historical test samples: ${escapeHtml(err.message)}</div>`;
        streamStatus.textContent = "Stream Error";
        streamRunBtn.disabled = false;
        return;
      }

      if (!Array.isArray(sampleRows) || sampleRows.length === 0) {
        streamLogTerminal.innerHTML = `<div class="term-line" style="color:#fca5a5;">No held-out telemetry rows returned by /api/data/samples.</div>`;
        streamStatus.textContent = "No Samples";
        streamRunBtn.disabled = false;
        return;
      }

      let totalErr = 0;
      let processed = 0;
      for (let i = 0; i < sampleRows.length; i++) {
        const row = sampleRows[i];
        const actual = Number(row.target_kwh);
        const dStr = row.date || `Sample #${i + 1}`;
        const tStart = performance.now();

        try {
          const fRes = await fetch("/api/forecast", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              lag_1: Number(row.lag_1),
              lag_7: Number(row.lag_7),
              rolling_mean_7: Number(row.rolling_mean_7),
              day_of_week: Number(row.day_of_week ?? 2),
              month: Number(row.month ?? 8),
            }),
          });
          if (!fRes.ok) throw new Error(`HTTP ${fRes.status}`);
          const predData = await fRes.json();
          const rttMs = (performance.now() - tStart).toFixed(2);
          const predVal = Number(predData.forecast_kwh);
          const err = Math.abs(predVal - actual);
          totalErr += err;
          processed += 1;

          const line = document.createElement("div");
          line.className = "term-line";
          line.innerHTML = `[${escapeHtml(dStr)}] Actual: <strong>${actual.toFixed(2)} kWh</strong> | <span class="term-champ">${escapeHtml(predData.model_name)}: ${predVal.toFixed(2)} kWh</span> | Err: ${err.toFixed(2)} kWh | Carbon: ${Number(predData.carbon_emissions_kg).toFixed(2)} kg | Round-trip: ${rttMs}ms`;
          streamLogTerminal.appendChild(line);
        } catch (err) {
          const line = document.createElement("div");
          line.className = "term-line";
          line.style.color = "#fca5a5";
          line.textContent = `[${dStr}] Request error: ${err.message}`;
          streamLogTerminal.appendChild(line);
        }
        streamLogTerminal.scrollTop = streamLogTerminal.scrollHeight;
      }

      if (processed > 0) {
        const meanBatchErr = (totalErr / processed).toFixed(3);
        const summaryLine = document.createElement("div");
        summaryLine.className = "term-line term-champ";
        summaryLine.style.marginTop = "8px";
        summaryLine.textContent = `Live inference complete: ${processed}/${sampleRows.length} real samples evaluated via /api/forecast. Batch MAE: ${meanBatchErr} kWh.`;
        streamLogTerminal.appendChild(summaryLine);
      }

      streamStatus.textContent = `Stream Finished (${processed}/${sampleRows.length} Processed)`;
      streamRunBtn.disabled = false;
    });
  }

  // ============================================================================
  // Citations & Mathematical Formulations Modal
  // ============================================================================
  const citationsModal = document.getElementById("citationsModal");
  const openCitationsBtn = document.getElementById("openCitationsBtn");
  const closeCitationsModal = document.getElementById("closeCitationsModal");
  const citationsList = document.getElementById("citationsList");

  if (openCitationsBtn && citationsModal && closeCitationsModal) {
    openCitationsBtn.addEventListener("click", async () => {
      citationsModal.classList.remove("hidden");
      if (citationsList && (!citationsList.children || citationsList.children.length === 0)) {
        citationsList.innerHTML = `<div style="padding:20px; text-align:center; color:#64748b;">Loading official regulatory & academic citations...</div>`;
        try {
          const res = await fetch("/api/citations");
          const items = await res.json();
          citationsList.innerHTML = "";
          items.forEach(c => {
            const card = document.createElement("div");
            card.className = "citation-card";
            card.innerHTML = `
              <span class="citation-cat-tag">${escapeHtml(c.category)}</span>
              <div class="citation-title">${escapeHtml(c.title)}</div>
              ${renderFormulaBlock(c)}
              <p class="citation-desc"><strong>Why We Use This:</strong> ${escapeHtml(c.why_used)}</p>
              <div class="citation-meta">
                <span><strong>Authority:</strong> ${escapeHtml(c.authority)}</span>
                <a href="${escapeHtml(c.url)}" target="_blank" rel="noopener noreferrer" class="citation-link">
                  Official Source / Regulatory Order &rarr;
                </a>
              </div>
            `;
            citationsList.appendChild(card);
          });
        } catch (e) {
          citationsList.innerHTML = `<div style="color:#b91c1c; padding:16px;">Failed to load citations: ${e.message}</div>`;
        }
      }
    });

    closeCitationsModal.addEventListener("click", () => {
      citationsModal.classList.add("hidden");
    });

    citationsModal.addEventListener("click", (e) => {
      if (e.target === citationsModal) citationsModal.classList.add("hidden");
    });
  }

  // ============================================================================
  // Mobile / Tablet Device Demonstration Modal
  // ============================================================================
  const deviceModal = document.getElementById("deviceModal");
  const openDeviceBtn = document.getElementById("openDeviceBtn");
  const closeDeviceModal = document.getElementById("closeDeviceModal");
  const deviceQrImg = document.getElementById("deviceQrImg");
  const deviceUrlPill = document.getElementById("deviceUrlPill");
  const deviceHelpText = document.getElementById("deviceHelpText");
  const copyDeviceUrlBtn = document.getElementById("copyDeviceUrlBtn");
  const openDeviceLinkBtn = document.getElementById("openDeviceLinkBtn");

  if (openDeviceBtn && deviceModal && closeDeviceModal) {
    openDeviceBtn.addEventListener("click", async () => {
      deviceModal.classList.remove("hidden");
      try {
        const res = await fetch("/api/network-info");
        const info = await res.json();
        const activeUrl = info.active_device_url || `http://${window.location.hostname}:${info.port || 8000}`;
        
        if (deviceUrlPill) deviceUrlPill.textContent = activeUrl;
        if (openDeviceLinkBtn) openDeviceLinkBtn.href = activeUrl;
        if (deviceQrImg) {
          deviceQrImg.src = `https://api.qrserver.com/v1/create-qr-code/?size=220x220&data=${encodeURIComponent(activeUrl)}`;
        }
        if (deviceHelpText) {
          if (info.public_tunnel_url) {
            deviceHelpText.innerHTML = `<strong>Active Public HTTPS Tunnel:</strong> Accessible globally over 4G/5G mobile cellular data.`;
          } else {
            deviceHelpText.innerHTML = `<strong>Local Wi-Fi Address:</strong> Connect your mobile phone to the same Wi-Fi (or mobile hotspot) as this laptop and scan the QR code.`;
          }
        }
      } catch (e) {
        const fallbackUrl = `http://${window.location.hostname}:8000`;
        if (deviceUrlPill) deviceUrlPill.textContent = fallbackUrl;
        if (deviceQrImg) {
          deviceQrImg.src = `https://api.qrserver.com/v1/create-qr-code/?size=220x220&data=${encodeURIComponent(fallbackUrl)}`;
        }
      }
    });

    closeDeviceModal.addEventListener("click", () => {
      deviceModal.classList.add("hidden");
    });

    deviceModal.addEventListener("click", (e) => {
      if (e.target === deviceModal) deviceModal.classList.add("hidden");
    });

    if (copyDeviceUrlBtn && deviceUrlPill) {
      copyDeviceUrlBtn.addEventListener("click", () => {
        navigator.clipboard.writeText(deviceUrlPill.textContent).then(() => {
          const prev = copyDeviceUrlBtn.textContent;
          copyDeviceUrlBtn.textContent = "Copied!";
          setTimeout(() => { copyDeviceUrlBtn.textContent = prev; }, 1800);
        });
      });
    }
  }

  // ============================================================================
  // Phase 3: Native Monitoring & Governance Dialog
  // ============================================================================
  const openMonitoringBtn = document.getElementById("openMonitoringBtn");
  const monitoringDialog = document.getElementById("monitoringDialog");
  const monTabButtons = Array.from(document.querySelectorAll(".mon-tab-btn"));
  const monTabPanels = Array.from(document.querySelectorAll(".mon-tabpanel"));
  const runRetrainCheckBtn = document.getElementById("runRetrainCheckBtn");
  const forceRetrainBtn = document.getElementById("forceRetrainBtn");
  const retrainStatusText = document.getElementById("retrainStatusText");
  const refreshLogsBtn = document.getElementById("refreshLogsBtn");
  const logFilterButtons = Array.from(document.querySelectorAll(".mon-log-filter"));

  let activeLogFilter = "all";

  function escapeHtml(val) {
    return String(val ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function formatMathExpr(expr) {
    return escapeHtml(expr)
      .replace(/_\{([^{}]+)\}/g, "<sub>$1</sub>")
      .replace(/\^\{([^{}]+)\}/g, "<sup>$1</sup>");
  }

  function renderFormulaBlock(c) {
    const lines = Array.isArray(c.formula_lines) && c.formula_lines.length > 0
      ? c.formula_lines
      : [{ label: "Formula", expr: c.formula || "-" }];
    const rowsHtml = lines.map((row) => `
      <div class="citation-formula-row">
        <span class="citation-formula-label">${escapeHtml(row.label || "Formula")}</span>
        <span class="citation-formula-expr">${formatMathExpr(row.expr || "")}</span>
      </div>
    `).join("");
    const noteHtml = c.formula_note
      ? `<div class="citation-formula-note">${escapeHtml(c.formula_note)}</div>`
      : "";
    return `<div class="citation-formula">${rowsHtml}${noteHtml}</div>`;
  }

  async function fetchJsonSafe(url) {
    try {
      const res = await fetch(url);
      let data = null;
      try {
        data = await res.json();
      } catch (_) {
        data = null;
      }
      if (!res.ok) {
        return { ok: false, error: (data && data.detail) || `HTTP ${res.status}` };
      }
      return { ok: true, data };
    } catch (err) {
      return { ok: false, error: err.message || "Network error" };
    }
  }

  // Fallback for closedby="any" light dismiss where browser support is absent
  if (monitoringDialog && !("closedBy" in HTMLDialogElement.prototype)) {
    const isOutside = (e, dlg) => {
      const r = dlg.getBoundingClientRect();
      return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
    };
    let pressedOutside = false;
    monitoringDialog.addEventListener("pointerdown", (e) => {
      pressedOutside = isOutside(e, monitoringDialog);
    });
    monitoringDialog.addEventListener("pointerup", (e) => {
      if (pressedOutside && isOutside(e, monitoringDialog)) monitoringDialog.close();
    });
  }

  function selectMonitoringTab(selectedTab) {
    monTabButtons.forEach((tab) => {
      const isSelected = tab === selectedTab;
      tab.setAttribute("aria-selected", String(isSelected));
      tab.tabIndex = isSelected ? 0 : -1;
    });
    monTabPanels.forEach((panel) => {
      const matches = panel.getAttribute("aria-labelledby") === selectedTab.id;
      if (matches) {
        panel.removeAttribute("hidden");
        panel.tabIndex = 0;
      } else {
        panel.hidden = "until-found";
        panel.removeAttribute("tabindex");
      }
    });
  }

  monTabButtons.forEach((tab, idx) => {
    tab.addEventListener("click", () => selectMonitoringTab(tab));
    tab.addEventListener("keydown", (e) => {
      let nextIdx = null;
      if (e.key === "ArrowRight") nextIdx = (idx + 1) % monTabButtons.length;
      else if (e.key === "ArrowLeft") nextIdx = (idx - 1 + monTabButtons.length) % monTabButtons.length;
      else if (e.key === "Home") nextIdx = 0;
      else if (e.key === "End") nextIdx = monTabButtons.length - 1;
      if (nextIdx !== null) {
        e.preventDefault();
        monTabButtons[nextIdx].focus();
        selectMonitoringTab(monTabButtons[nextIdx]);
      }
    });
  });

  monTabPanels.forEach((panel) => {
    panel.addEventListener("beforematch", () => {
      const tab = monTabButtons.find((t) => t.id === panel.getAttribute("aria-labelledby"));
      if (tab) selectMonitoringTab(tab);
    });
  });

  function renderMonitoringOverview(stats, drift, errors = {}) {
    const kpiEl = document.getElementById("monKpiGrid");
    const driftBody = document.getElementById("monDriftBody");
    const driftNote = document.getElementById("monDriftNote");

    if (kpiEl && (stats !== undefined || errors.stats)) {
      if (errors.stats || !stats) {
        kpiEl.innerHTML = `<div class="mon-kpi-card"><span class="mon-kpi-label">Telemetry Error</span><div class="mon-kpi-sub">${escapeHtml(errors.stats || "Stats unavailable")}</div></div>`;
      } else {
        const reg = stats.model_registry || {};
        const metrics = stats.champion_metrics || {};
        const predDist = stats.prediction_distribution || {};
        const latPct = stats.latency_percentiles || {};
        const driftBadgeClass = stats.drift_status === "NORMAL" ? "ok" : "warn";
        const gateBadgeClass = stats.quality_gate === "PASSED" ? "ok" : "err";
        const predMean = predDist.mean ?? predDist.mean_kwh;
        const predMin = predDist.min ?? predDist.min_kwh;
        const predMax = predDist.max ?? predDist.max_kwh;
        const meanPredText = predMean !== null && predMean !== undefined
          ? `${Number(predMean).toFixed(2)} kWh avg (${Number(predMin).toFixed(1)}-${Number(predMax).toFixed(1)})`
          : "No predictions logged yet";
        const totalReqs = stats.total_requests ?? stats.total_inferences_logged ?? 0;
        const avgLat = latPct.mean ?? stats.average_inference_latency_ms ?? 0;
        const p95Lat = latPct.p95 ?? stats.p95_inference_latency_ms ?? 0;
        const errCount = stats.failed_inferences ?? stats.total_errors_logged ?? 0;

        kpiEl.innerHTML = `
          <div class="mon-kpi-card">
            <span class="mon-kpi-label">Champion Version</span>
            <div class="mon-kpi-value">${escapeHtml(stats.champion_model)} v${escapeHtml(stats.model_version)}</div>
            <div class="mon-kpi-sub">Alias: @${escapeHtml(reg.alias || "champion")} · <span class="mon-badge ${gateBadgeClass}">${escapeHtml(stats.quality_gate)}</span></div>
          </div>
          <div class="mon-kpi-card">
            <span class="mon-kpi-label">Test Set Evaluation</span>
            <div class="mon-kpi-value">MAE ${Number(metrics.mae_kwh || 0.707).toFixed(3)} kWh</div>
            <div class="mon-kpi-sub">RMSE ${Number(metrics.rmse_kwh || 1.371).toFixed(3)} · R² ${Number(metrics.r2_score || 0.304).toFixed(3)}</div>
          </div>
          <div class="mon-kpi-card">
            <span class="mon-kpi-label">API Volume &amp; Latency</span>
            <div class="mon-kpi-value">${Number(totalReqs)} calls · ${Number(avgLat).toFixed(2)} ms</div>
            <div class="mon-kpi-sub">p95 ${Number(p95Lat).toFixed(2)} ms · Errors ${Number(errCount)} (${Number(stats.error_rate_pct || 0).toFixed(1)}%)</div>
          </div>
          <div class="mon-kpi-card">
            <span class="mon-kpi-label">Input Drift &amp; Output</span>
            <div class="mon-kpi-value"><span class="mon-badge ${driftBadgeClass}">${escapeHtml(stats.drift_status)}</span></div>
            <div class="mon-kpi-sub">${Number(stats.drifted_features_count || 0)}/3 features shifted · ${escapeHtml(meanPredText)}</div>
          </div>
        `;
      }
    }

    if (driftBody && (drift !== undefined || errors.drift)) {
      if (errors.drift) {
        driftBody.innerHTML = `<tr><td colspan="7">Failed to load KS drift metrics: ${escapeHtml(errors.drift)}</td></tr>`;
      } else if (drift && drift.features) {
        driftBody.innerHTML = Object.entries(drift.features).map(([feat, vals]) => `
          <tr>
            <th scope="row">${escapeHtml(feat)}</th>
            <td data-label="Baseline">${Number(vals.baseline_mean).toFixed(2)} kWh</td>
            <td data-label="Current">${Number(vals.current_mean).toFixed(2)} kWh</td>
            <td data-label="Shift">${Number(vals.mean_shift_kwh) >= 0 ? "+" : ""}${Number(vals.mean_shift_kwh).toFixed(2)} kWh</td>
            <td data-label="KS Stat">${Number(vals.ks_statistic).toFixed(4)}</td>
            <td data-label="p-value">${Number(vals.p_value).toExponential(2)}</td>
            <td data-label="Status"><span class="mon-badge ${vals.drift_detected ? "warn" : "ok"}">${vals.drift_detected ? "DRIFT" : "STABLE"}</span></td>
          </tr>
        `).join("");
      } else {
        driftBody.innerHTML = `<tr><td colspan="7">No drift feature metrics available.</td></tr>`;
      }
    }

    if (driftNote && drift && drift.key_discovery) {
      driftNote.textContent = drift.key_discovery;
    }
  }

  function renderDegradationAndRetrain(degData, stats, errors = {}) {
    const winBody = document.getElementById("monWindowsBody");
    const degBody = document.getElementById("monDegradationBody");
    const retBody = document.getElementById("monRetrainBody");
    const degNote = document.getElementById("monDegradationNote");

    if (winBody && (degData !== undefined || errors.deg)) {
      if (errors.deg) {
        winBody.innerHTML = `<tr><td colspan="7">Failed to load chronological windows: ${escapeHtml(errors.deg)}</td></tr>`;
      } else if (degData === null) {
        winBody.innerHTML = `<tr><td colspan="7">Loading chronological stability windows...</td></tr>`;
      } else if (Array.isArray(degData.chronological_windows) && degData.chronological_windows.length > 0) {
        winBody.innerHTML = degData.chronological_windows.map((w) => `
          <tr>
            <th scope="row">${escapeHtml(w.window)}</th>
            <td data-label="Date Range">${escapeHtml(w.start_date)} to ${escapeHtml(w.end_date)}</td>
            <td data-label="Rows">${Number(w.rows)}</td>
            <td data-label="MAE">${Number(w.mae_kwh).toFixed(3)}</td>
            <td data-label="RMSE">${Number(w.rmse_kwh).toFixed(3)}</td>
            <td data-label="R²">${Number(w.r2_score).toFixed(3)}</td>
            <td data-label="KS D">${Number(w.ks_statistic_d).toFixed(4)}</td>
          </tr>
        `).join("");
      } else {
        winBody.innerHTML = `<tr><td colspan="7">No chronological window data available.</td></tr>`;
      }
    }

    if (degBody && (degData !== undefined || errors.deg)) {
      if (errors.deg) {
        degBody.innerHTML = `<tr><td colspan="7">Failed to load degradation scenarios: ${escapeHtml(errors.deg)}</td></tr>`;
      } else if (degData === null) {
        degBody.innerHTML = `<tr><td colspan="7">Running Evidently degradation benchmark...</td></tr>`;
      } else if (Array.isArray(degData.results) && degData.results.length > 0) {
        degBody.innerHTML = degData.results.map((r) => `
          <tr>
            <th scope="row">${escapeHtml(r.experiment_scenario)}</th>
            <td data-label="MAE">${Number(r.mae_kwh).toFixed(3)}</td>
            <td data-label="RMSE">${Number(r.rmse_kwh).toFixed(3)}</td>
            <td data-label="R²">${Number(r.r2_score).toFixed(3)}</td>
            <td data-label="KS D">${Number(r.ks_statistic_d).toFixed(4)}</td>
            <td data-label="Quality Gate"><span class="mon-badge ${r.quality_gate_passed ? "ok" : "err"}">${r.quality_gate_passed ? "PASSED" : "FAILED"}</span></td>
            <td data-label="Retrain Trigger">${r.retraining_trigger ? "TRIPPED" : "IDLE"}</td>
          </tr>
        `).join("");
      } else {
        degBody.innerHTML = `<tr><td colspan="7">No degradation benchmark scenarios available.</td></tr>`;
      }
    }

    const degSummaryText = degData && (degData.interpretation || degData.key_conclusion);
    if (degNote && degSummaryText) {
      degNote.textContent = degSummaryText;
    }

    if (retBody && (stats !== undefined || errors.stats)) {
      if (errors.stats || !stats) {
        retBody.innerHTML = `<tr><td colspan="5">Failed to load retraining history: ${escapeHtml(errors.stats || "Stats unavailable")}</td></tr>`;
      } else {
        const history = Array.isArray(stats.retraining_history) ? stats.retraining_history : [];
        if (history.length === 0) {
          retBody.innerHTML = `<tr><td colspan="5">No retraining executions recorded yet.</td></tr>`;
        } else {
          retBody.innerHTML = history.map((h) => {
            const ts = h.timestamp ? new Date(h.timestamp).toLocaleString() : "-";
            const reasons = Array.isArray(h.trigger_reasons) && h.trigger_reasons.length ? h.trigger_reasons.join("; ") : "-";
            const gate = h.quality_gate || h.execution_status || "-";
            const gateClass = gate === "PASSED" || gate === "SUCCESS" ? "ok" : (gate === "FAILED" ? "err" : "warn");
            return `
              <tr>
                <th scope="row">${escapeHtml(ts)}</th>
                <td data-label="Action">${escapeHtml(h.action_taken || "-")}</td>
                <td data-label="Gate"><span class="mon-badge ${gateClass}">${escapeHtml(gate)}</span></td>
                <td data-label="Version">${h.model_version ? `v${escapeHtml(h.model_version)}` : "-"}</td>
                <td data-label="Reason">${escapeHtml(reasons)}</td>
              </tr>
            `;
          }).join("");
        }
      }
    }
  }

  async function loadAuditLogs() {
    const logsBody = document.getElementById("monLogsBody");
    if (!logsBody) return;
    try {
      const res = await fetch(`/api/monitoring/logs?limit=30&event_type=${encodeURIComponent(activeLogFilter)}`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const logs = await res.json();
      if (!Array.isArray(logs) || logs.length === 0) {
        logsBody.innerHTML = `<tr><td colspan="6">No matching audit log events recorded yet.</td></tr>`;
        return;
      }
      logsBody.innerHTML = logs.map((row) => {
        const ts = row.timestamp ? new Date(row.timestamp).toLocaleString() : "-";
        const isErr = row.status === "ERROR" || row.event_type === "error";
        const badge = isErr
          ? `<span class="mon-badge err">ERROR ${escapeHtml(row.status_code || 500)}</span>`
          : `<span class="mon-badge ok">PREDICTION</span>`;
        const target = isErr
          ? `${escapeHtml(row.method || "POST")} ${escapeHtml(row.endpoint || "/api/forecast")}`
          : `${escapeHtml(row.endpoint || "/api/forecast")} (lag_1=${row.inputs?.lag_1 ?? "-"}, roll7=${row.inputs?.rolling_mean_7 ?? "-"})`;
        let outcome = "";
        if (isErr) {
          outcome = escapeHtml((row.error_detail || "Validation or server error").slice(0, 80));
        } else if (row.prediction_kwh !== undefined) {
          outcome = `${Number(row.prediction_kwh).toFixed(2)} kWh (${Number(row.carbon_kg || 0).toFixed(2)} kg CO₂e)`;
        } else if (row.predictions && typeof row.predictions === "object") {
          const ridgeVal = row.predictions["Ridge Regression"];
          outcome = ridgeVal !== undefined
            ? `Arena Ridge: ${Number(ridgeVal).toFixed(2)} kWh (${Object.keys(row.predictions).length} models)`
            : `${Object.keys(row.predictions).length} models evaluated`;
        } else {
          outcome = "-";
        }
        return `
          <tr>
            <th scope="row">${escapeHtml(ts)}</th>
            <td data-label="Type">${badge}</td>
            <td data-label="Model">${escapeHtml(row.champion_model || "Ridge")} v${escapeHtml(row.model_version || "-")}</td>
            <td data-label="Input / Route">${target}</td>
            <td data-label="Output / Detail">${outcome}</td>
            <td data-label="Latency">${Number(row.latency_ms || 0).toFixed(2)} ms</td>
          </tr>
        `;
      }).join("");
    } catch (err) {
      logsBody.innerHTML = `<tr><td colspan="6">Failed to load audit logs: ${escapeHtml(err.message)}</td></tr>`;
    }
  }

  function renderGovernanceDetails(stats, govAudit, errors = {}) {
    const gatesBody = document.getElementById("monGatesBody");
    if (gatesBody && (stats !== undefined || errors.stats)) {
      if (errors.stats || !stats || !stats.quality_gate_details) {
        gatesBody.innerHTML = `<tr><td colspan="4">Failed to load quality gates: ${escapeHtml(errors.stats || "Details unavailable")}</td></tr>`;
      } else {
        const checks = stats.quality_gate_details.checks || {};
        const rows = [
          ["Test MAE Limit", `< ${checks.mae_threshold_1_0_kwh?.threshold ?? 1.0} kWh`, `${Number(checks.mae_threshold_1_0_kwh?.actual ?? 0).toFixed(3)} kWh`, checks.mae_threshold_1_0_kwh?.passed],
          ["Test RMSE Limit", `< ${checks.rmse_threshold_1_5_kwh?.threshold ?? 1.5} kWh`, `${Number(checks.rmse_threshold_1_5_kwh?.actual ?? 0).toFixed(3)} kWh`, checks.rmse_threshold_1_5_kwh?.passed],
          ["Minimum R² Score", `> ${checks.r2_threshold_0_25?.threshold ?? 0.25}`, `${Number(checks.r2_threshold_0_25?.actual ?? 0).toFixed(3)}`, checks.r2_threshold_0_25?.passed],
          ["Baseline MAE Reduction", ">= 50.0%", `${Number(checks.beats_baseline_50pct?.reduction_pct ?? 0).toFixed(2)}%`, checks.beats_baseline_50pct?.passed],
        ];
        gatesBody.innerHTML = rows.map(([name, limit, actual, passed]) => `
          <tr>
            <th scope="row">${name}</th>
            <td data-label="Threshold">${limit}</td>
            <td data-label="Actual">${actual}</td>
            <td data-label="Status"><span class="mon-badge ${passed ? "ok" : "err"}">${passed ? "PASSED" : "FAILED"}</span></td>
          </tr>
        `).join("");
      }
    }

    const govStatusBadge = document.getElementById("govStatusBadge");
    const govStatusText = document.getElementById("govStatusText");
    const govChecksBody = document.getElementById("monGovChecksBody");
    const govSlicesBody = document.getElementById("monGovSlicesBody");
    if (govAudit === undefined && !errors.gov) return;

    if (errors.gov || !govAudit) {
      const msg = errors.gov || "Governance audit unavailable";
      if (govStatusBadge) {
        govStatusBadge.className = "mon-badge err";
        govStatusBadge.textContent = "ERROR";
      }
      if (govStatusText) govStatusText.textContent = `Governance audit unavailable: ${msg}`;
      if (govChecksBody) govChecksBody.innerHTML = `<tr><td colspan="4">${escapeHtml(msg)}</td></tr>`;
      if (govSlicesBody) govSlicesBody.innerHTML = `<tr><td colspan="6">${escapeHtml(msg)}</td></tr>`;
      return;
    }

    if (govStatusBadge) {
      const compliant = govAudit.status === "COMPLIANT";
      govStatusBadge.className = `mon-badge ${compliant ? "ok" : "warn"}`;
      govStatusBadge.textContent = govAudit.status || "UNKNOWN";
    }
    if (govStatusText) {
      const toolSummary = (govAudit.tools || []).map((t) => `${t.name} ${t.version}`).join(" · ");
      const ts = govAudit.generated_at ? new Date(govAudit.generated_at).toLocaleString() : "-";
      govStatusText.textContent = `${toolSummary} | Last audit: ${ts}`;
    }

    if (govChecksBody) {
      const dc = govAudit.data_contract || {};
      const sec = govAudit.artifact_security || {};
      const ev = govAudit.evidently_regression || {};
      const card = govAudit.skops_model_card || {};
      const rows = [
        {
          name: "Feature Schema & Leakage Contract",
          tool: `Pandera ${govAudit.tools?.[0]?.version ?? ""}`.trim(),
          detail: `${dc.rows_validated ?? 0} rows (${dc.train_rows ?? 0} train / ${dc.test_rows ?? 0} test), split leak-free: ${dc.chronological_split_verified ? "yes" : "no"}`,
          passed: Boolean(dc.passed),
        },
        {
          name: "Safe Model Serialization (.skops)",
          tool: "Skops (skops.io)",
          detail: `${sec.skops_size_bytes ?? 0} bytes, untrusted types: ${(sec.untrusted_types || []).length}`,
          passed: Boolean(sec.safe_serialization),
        },
        {
          name: "Automated Skops Model Card",
          tool: "Skops (skops.card)",
          detail: `${card.card_path || "skops_model_card.md"} (top driver: ${card.top_feature || "-"})`,
          passed: Boolean(card.card_path),
        },
        {
          name: "Regression Quality Suite",
          tool: "Evidently AI",
          detail: `${ev.passed_tests ?? 0}/${ev.total_tests ?? 0} regression tests passed`,
          passed: Boolean(ev.all_passed),
        },
        ...(govAudit.behavioral_checks || []).map((c) => ({
          name: c.name,
          tool: "Behavioral Guardrail",
          detail: c.detail,
          passed: c.status === "PASSED",
        })),
      ];
      govChecksBody.innerHTML = rows.map((r) => `
        <tr>
          <th scope="row">${escapeHtml(r.name)}</th>
          <td data-label="Tool">${escapeHtml(r.tool)}</td>
          <td data-label="Detail">${escapeHtml(r.detail)}</td>
          <td data-label="Status"><span class="mon-badge ${r.passed ? "ok" : "err"}">${r.passed ? "PASSED" : "FAILED"}</span></td>
        </tr>
      `).join("");
    }

    if (govSlicesBody) {
      const slices = govAudit.slice_performance || [];
      govSlicesBody.innerHTML = slices.length
        ? slices.map((s) => `
            <tr>
              <th scope="row">${escapeHtml(s.slice_name)}</th>
              <td data-label="Rows">${s.rows}</td>
              <td data-label="MAE">${Number(s.mae_kwh).toFixed(3)} kWh</td>
              <td data-label="RMSE">${Number(s.rmse_kwh).toFixed(3)} kWh</td>
              <td data-label="R²">${Number(s.r2_score).toFixed(3)}</td>
              <td data-label="Status"><span class="mon-badge ${s.status === "PASSED" ? "ok" : "warn"}">${escapeHtml(s.status)}</span></td>
            </tr>
          `).join("")
        : `<tr><td colspan="6">No slice audit records available.</td></tr>`;
    }
  }

  let monitoringLoadSeq = 0;

  async function loadMonitoringData() {
    const seq = ++monitoringLoadSeq;
    renderDegradationAndRetrain(null, undefined);

    const statsPromise = fetchJsonSafe("/api/monitoring/stats").then((res) => {
      if (seq !== monitoringLoadSeq) return;
      if (res.ok) {
        renderMonitoringOverview(res.data, undefined);
        renderDegradationAndRetrain(undefined, res.data);
        renderGovernanceDetails(res.data, undefined);
      } else {
        renderMonitoringOverview(undefined, undefined, { stats: res.error });
        renderDegradationAndRetrain(undefined, undefined, { stats: res.error });
        renderGovernanceDetails(undefined, undefined, { stats: res.error });
      }
    });

    const driftPromise = fetchJsonSafe("/api/model/drift").then((res) => {
      if (seq !== monitoringLoadSeq) return;
      if (res.ok) renderMonitoringOverview(undefined, res.data);
      else renderMonitoringOverview(undefined, undefined, { drift: res.error });
    });

    const govPromise = fetchJsonSafe("/api/governance/audit").then((res) => {
      if (seq !== monitoringLoadSeq) return;
      if (res.ok) renderGovernanceDetails(undefined, res.data);
      else renderGovernanceDetails(undefined, undefined, { gov: res.error });
    });

    // Degradation benchmark can run several seconds on a cold container; render independently when ready
    fetchJsonSafe("/api/model/degradation-benchmark").then((res) => {
      if (seq !== monitoringLoadSeq) return;
      if (res.ok) renderDegradationAndRetrain(res.data, undefined);
      else renderDegradationAndRetrain(undefined, undefined, { deg: res.error });
    });

    await Promise.allSettled([statsPromise, driftPromise, govPromise, loadAuditLogs()]);
  }

  async function executeGovernanceAudit() {
    const runGovBtn = document.getElementById("runGovAuditBtn");
    const govStatusBadge = document.getElementById("govStatusBadge");
    const govStatusText = document.getElementById("govStatusText");
    if (runGovBtn) runGovBtn.disabled = true;
    if (govStatusBadge) {
      govStatusBadge.className = "mon-badge warn";
      govStatusBadge.textContent = "RUNNING";
    }
    if (govStatusText) govStatusText.textContent = "Running Pandera, Skops & Evidently governance audit...";
    try {
      const res = await fetch("/api/governance/audit", { method: "POST" });
      const govAudit = await res.json();
      if (!res.ok) throw new Error(govAudit.detail || `HTTP ${res.status}`);
      renderGovernanceDetails(undefined, govAudit);
    } catch (err) {
      renderGovernanceDetails(undefined, undefined, { gov: err.message });
    } finally {
      if (runGovBtn) runGovBtn.disabled = false;
    }
  }

  async function executeRetrain(force) {
    if (!retrainStatusText) return;
    if (runRetrainCheckBtn) runRetrainCheckBtn.disabled = true;
    if (forceRetrainBtn) forceRetrainBtn.disabled = true;
    retrainStatusText.textContent = force ? "Running forced retraining and quality gates..." : "Evaluating drift/MAE tripwires...";
    try {
      const res = await fetch(`/api/model/retrain?force=${force}`, { method: "POST" });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
      if (data.execution_status === "FAILED" || data.action_taken === "RETRAINING_FAILED" || data.quality_gate === "FAILED") {
        const errDetail = data.error
          ? String(data.error).trim().split("\n").pop().slice(0, 120)
          : (Array.isArray(data.trigger_reasons) && data.trigger_reasons.length ? data.trigger_reasons.join("; ") : "Training or quality gate failed");
        retrainStatusText.textContent = `${data.action_taken || "RETRAINING_FAILED"} (Gate: ${data.quality_gate || "FAILED"}): ${errDetail}`;
      } else if (!data.triggered) {
        const reason = Array.isArray(data.trigger_reasons) && data.trigger_reasons.length
          ? data.trigger_reasons.join("; ")
          : "Tripwires healthy";
        retrainStatusText.textContent = `${data.action_taken || "NO_OP_INSUFFICIENT_DATA"}: ${reason}`;
      } else {
        retrainStatusText.textContent = `${data.action_taken}: ${data.new_champion || "Champion"} v${data.model_version || "-"} (Gate: ${data.quality_gate || "PENDING"})`;
      }
      await loadMonitoringData();
    } catch (err) {
      retrainStatusText.textContent = `Retraining check failed: ${err.message}`;
    } finally {
      if (runRetrainCheckBtn) runRetrainCheckBtn.disabled = false;
      if (forceRetrainBtn) forceRetrainBtn.disabled = false;
    }
  }

  if (openMonitoringBtn && monitoringDialog) {
    openMonitoringBtn.addEventListener("click", () => {
      monitoringDialog.showModal();
      loadMonitoringData();
    });
  }
  if (runRetrainCheckBtn) runRetrainCheckBtn.addEventListener("click", () => executeRetrain(false));
  if (forceRetrainBtn) forceRetrainBtn.addEventListener("click", () => executeRetrain(true));
  const runGovAuditBtn = document.getElementById("runGovAuditBtn");
  if (runGovAuditBtn) runGovAuditBtn.addEventListener("click", executeGovernanceAudit);
  if (refreshLogsBtn) refreshLogsBtn.addEventListener("click", () => loadAuditLogs());

  const actualReadingForm = document.getElementById("actualReadingForm");
  if (actualReadingForm) {
    actualReadingForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const predId = (document.getElementById("actualPredictionId")?.value || "").trim();
      const actualVal = parseFloat(document.getElementById("actualKwhInput")?.value);
      const statusEl = document.getElementById("actualSubmitStatus");
      if (!predId || Number.isNaN(actualVal)) return;
      try {
        const res = await fetch(`/api/predictions/${encodeURIComponent(predId)}/actual`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ actual_kwh: actualVal, source: "ui" }),
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
        if (statusEl) {
          statusEl.textContent = `Saved actual ${data.actual_kwh} kWh (Error: ${data.abs_error_kwh ?? "-"} kWh)`;
        }
        await loadMonitoringData();
      } catch (err) {
        if (statusEl) statusEl.textContent = `Failed: ${err.message}`;
      }
    });
  }
  logFilterButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      activeLogFilter = btn.dataset.filter || "all";
      logFilterButtons.forEach((b) => b.classList.toggle("active", b === btn));
      loadAuditLogs();
    });
  });

  // Initial Boot
  drawRadialTicks(0.72);
  fetchScenarioData("monsoon");
});
