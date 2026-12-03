"""Domain reference catalogs, tariff calculators, and advisory helpers for CarbonCalc."""

import os
from typing import Any, Dict, List, Optional

from pydantic import BaseModel

# Constants for Carbon & Energy conversions (configurable via environment variables)
# Ref: Central Electricity Authority (CEA) CO2 Baseline Database v19 (https://cea.nic.in/cdm-co2-baseline-database/?lang=en)
CEA_GRID_EMISSION_FACTOR = float(os.getenv("CEA_GRID_EMISSION_FACTOR", "0.716"))

# Ref: Forest Survey of India (FSI), Ministry of Environment, Forest and Climate Change (MoEFCC), Government of India (https://fsi.nic.in/)
TREE_DAILY_ABSORPTION_KG = float(os.getenv("TREE_DAILY_ABSORPTION_KG", "0.0548"))

# Ref: Uttar Pradesh Electricity Regulatory Commission (UPERC) Tariff Schedule LMV-1 (https://www.uperc.org/)
AVERAGE_DOMESTIC_TARIFF_INR = float(os.getenv("AVERAGE_DOMESTIC_TARIFF_INR", "6.50"))


class RecommendationItem(BaseModel):
    category: str
    title: str
    description: str
    potential_saving_kwh: float
    potential_saving_inr: float
    co2_reduction_kg: float
    impact_level: str
    scheme_name: Optional[str] = None
    subsidy_amount_inr: Optional[float] = None
    apply_url: Optional[str] = None
    is_government_scheme: bool = False


INDIAN_GOVERNMENT_SCHEMES = [
    {
        "id": "pm-surya-ghar",
        "name": "PM Surya Ghar: Muft Bijli Yojana",
        "authority": "Ministry of New and Renewable Energy (MNRE)",
        "category": "Solar Rooftop Subsidy",
        "max_subsidy_inr": 78000.0,
        "state_topup_subsidy_inr": 30000.0,
        "free_units_monthly": 300,
        "headline": "Up to Rs 78,000 Central + Rs 30,000 UP State Subsidy for Rooftop Solar",
        "description": "National flagship initiative providing direct subsidy for residential rooftop solar systems. Eliminates domestic monthly electricity bills by generating up to 300 units of free power each month.",
        "subsidy_slabs": [
            {"capacity": "1 kW System", "central_subsidy": 30000, "state_subsidy": 15000, "total_subsidy": 45000, "monthly_generation_units": 120},
            {"capacity": "2 kW System", "central_subsidy": 60000, "state_subsidy": 30000, "total_subsidy": 90000, "monthly_generation_units": 240},
            {"capacity": "3 kW or Higher", "central_subsidy": 78000, "state_subsidy": 30000, "total_subsidy": 108000, "monthly_generation_units": 360},
        ],
        "eligibility": "Residential households with an active domestic smart meter / connection and adequate shadow-free roof area (~100 sq ft per kW).",
        "documents_required": [
            "Recent Electricity Bill with Consumer Account (CA) Number",
            "Aadhaar Card of Electricity Account Holder",
            "Bank Account Passbook / Cancelled Cheque (for Direct Benefit Transfer)",
            "Proof of Roof Ownership or Tenancy No-Objection Certificate",
        ],
        "apply_url": "https://pmsuryaghar.gov.in",
        "application_steps": [
            "Register on the National Portal (pmsuryaghar.gov.in) with your State, DISCOM name, and Consumer Account Number.",
            "Apply for Rooftop Solar and receive technical feasibility approval from your local DISCOM.",
            "Select an empanelled vendor in your district to install the approved capacity system.",
            "Submit installation details and apply for Net Meter commissioning inspection.",
            "Receive the subsidy directly in your linked bank account within 30 days of net meter commissioning.",
        ],
    },
    {
        "id": "ujala-scheme",
        "name": "UJALA Scheme (Unnat Jyoti by Affordable LEDs for All)",
        "authority": "Energy Efficiency Services Limited (EESL) / Ministry of Power",
        "category": "High-Efficiency Appliance Subsidy",
        "max_subsidy_inr": 1800.0,
        "state_topup_subsidy_inr": 0.0,
        "free_units_monthly": None,
        "headline": "Subsidized 5-Star BLDC Fans & 9W LED Lighting",
        "description": "Distributes high-efficiency LED bulbs, LED tube lights, and Bureau of Energy Efficiency (BEE) 5-star rated energy-efficient ceiling fans at 40% to 60% below market retail prices through DISCOM billing counters.",
        "subsidy_slabs": [
            {"item": "9W LED Bulb", "subsidized_price": 70, "market_price": 160, "saving_per_unit": 90},
            {"item": "20W LED Tube Light", "subsidized_price": 220, "market_price": 420, "saving_per_unit": 200},
            {"item": "5-Star 28W BLDC Fan", "subsidized_price": 1200, "market_price": 2800, "saving_per_unit": 1600},
        ],
        "eligibility": "All domestic electricity consumers possessing an active electricity connection.",
        "documents_required": [
            "Latest Electricity Bill copy",
            "Photo ID Proof (Aadhaar, Voter ID, or Driving License)",
        ],
        "apply_url": "http://ujala.gov.in",
        "application_steps": [
            "Visit your local electricity bill collection counter or DISCOM office.",
            "Present your latest electricity bill and photo ID.",
            "Purchase up to 10 LED bulbs, 5 tube lights, and 2 energy-efficient 5-star fans at subsidized rates.",
            "Enjoy free 3-year replacement warranty on all UJALA equipment.",
        ],
    },
    {
        "id": "pm-kusum",
        "name": "PM-KUSUM Scheme (Solar Agriculture & Feeder Solarization)",
        "authority": "Ministry of New and Renewable Energy (MNRE)",
        "category": "Rural & Agricultural Solar Subsidy",
        "max_subsidy_inr": 200000.0,
        "state_topup_subsidy_inr": 100000.0,
        "free_units_monthly": None,
        "headline": "Up to 60% Subsidy for Solar Pumps and Rural Grid Feeder Solarization",
        "description": "Provides 30% Central Financial Assistance + 30% State Subsidy + 30% concessional bank loan for replacing diesel/grid pumps with high-efficiency solar water pumping systems and solarizing rural agricultural feeders.",
        "subsidy_slabs": [
            {"item": "3 HP Solar Pump", "central_subsidy_pct": 30, "state_subsidy_pct": 30, "farmer_share_pct": 10, "bank_loan_pct": 30},
            {"item": "5 HP Solar Pump", "central_subsidy_pct": 30, "state_subsidy_pct": 30, "farmer_share_pct": 10, "bank_loan_pct": 30},
            {"item": "7.5 HP Solar Pump", "central_subsidy_pct": 30, "state_subsidy_pct": 30, "farmer_share_pct": 10, "bank_loan_pct": 30},
        ],
        "eligibility": "Individual farmers, farmer groups, cooperatives, water user associations, and rural peri-urban agricultural setups.",
        "documents_required": [
            "Land ownership revenue documents (Khasra / Khatauni)",
            "Aadhaar Card and Bank Account details",
            "Existing electricity connection / pump details (if grid-connected)",
        ],
        "apply_url": "https://pmkusum.mnre.gov.in",
        "application_steps": [
            "Apply online through the State Nodal Agency (UPNEDA in Uttar Pradesh).",
            "Upload land records and select pump capacity (3 HP, 5 HP, 7.5 HP).",
            "Pay 10% farmer share after application verification.",
            "Empanelled vendor installs the solar array and pump; inspection and commissioning follows.",
        ],
    },
    {
        "id": "bee-star-labeling",
        "name": "BEE Star-Label Appliance Efficiency Program",
        "authority": "Bureau of Energy Efficiency (BEE), Ministry of Power",
        "category": "Appliance Energy Conservation",
        "max_subsidy_inr": 5000.0,
        "state_topup_subsidy_inr": 0.0,
        "free_units_monthly": None,
        "headline": "Save 30% to 40% Power with 5-Star Inverter Air Conditioners & Appliances",
        "description": "Standardized energy efficiency rating and manufacturer rebate framework. Upgrading from non-star to 5-star inverter air conditioners and refrigerators cuts seasonal household power consumption by 35% to 40%.",
        "subsidy_slabs": [
            {"appliance": "1.5 Ton Inverter AC (5-Star vs 1-Star)", "annual_unit_savings": 450, "annual_rupee_savings": 2925},
            {"appliance": "Frost-Free Refrigerator (5-Star)", "annual_unit_savings": 260, "annual_rupee_savings": 1690},
        ],
        "eligibility": "All domestic consumers purchasing BEE Star labeled appliances.",
        "documents_required": [
            "Purchase invoice with GST identification",
            "BEE Star rating certificate label on appliance",
        ],
        "apply_url": "https://beeindia.gov.in",
        "application_steps": [
            "Verify the BEE energy star label before purchasing home cooling and refrigeration equipment.",
            "Register the appliance on the manufacturer portal for warranty and utility demand-side rebates.",
        ],
    },
    {
        "id": "gruha-jyothi",
        "name": "Gruha Jyothi Scheme (Government of Karnataka)",
        "authority": "Energy Department, Government of Karnataka / BESCOM",
        "category": "100% Free Domestic Electricity Lifeline",
        "max_subsidy_inr": 18000.0,
        "state_topup_subsidy_inr": 18000.0,
        "free_units_monthly": 200,
        "headline": "Up to 200 Units of Free Electricity Every Month for Karnataka Residents",
        "description": "Statutory state welfare scheme providing 100% free electricity to all domestic household connections in Karnataka whose average monthly consumption does not exceed 200 units. Applicable across BESCOM, MESCOM, HESCOM, GESCOM, and CHESCOM.",
        "subsidy_slabs": [
            {"consumption": "0 - 100 Units", "subsidy_pct": 100, "consumer_bill": 0},
            {"consumption": "101 - 200 Units", "subsidy_pct": 100, "consumer_bill": 0},
            {"consumption": "> 200 Units", "subsidy_pct": 0, "consumer_bill": "Standard BESCOM LT-2 Tariff"},
        ],
        "eligibility": "All domestic consumers in Karnataka registered on the Seva Sindhu portal with linked Consumer Account ID and Aadhaar.",
        "documents_required": [
            "Aadhaar Card of the resident/consumer",
            "Electricity Consumer Account (CA) ID from BESCOM/ESCOM bill",
            "Voter ID / Rental Agreement (if tenant)",
        ],
        "apply_url": "https://sevasindhugs.karnataka.gov.in",
        "application_steps": [
            "Visit the Karnataka Seva Sindhu portal (sevasindhugs.karnataka.gov.in).",
            "Select 'Gruha Jyothi Scheme' application.",
            "Enter your BESCOM Account ID and authenticate via Aadhaar OTP.",
            "Confirm applicant details as owner or tenant.",
            "Zero electricity bill is automatically generated if consumption is within 200 units.",
        ],
    },
]

CITATIONS_AND_FORMULAS = [
    {
        "id": "cea-carbon-factor",
        "title": "Central Electricity Authority (CEA) National Grid Carbon Emission Factor",
        "category": "Regulatory Standard / Carbon Accounting",
        "value": "0.716 kg CO2e / kWh",
        "formula": "Emissions (kg CO₂e) = Electricity (kWh) × 0.716",
        "formula_lines": [
            {"label": "Formula", "expr": "Emissions (kg CO_{2}e) = Electricity (kWh) × 0.716"}
        ],
        "formula_note": "0.716 kg CO₂e per kWh is the CEA weighted-average emission factor for India's national grid.",
        "authority": "Ministry of Power, Government of India",
        "citation": "Central Electricity Authority (CEA), 'CO2 Baseline Database for the Indian Power Sector', User Guide Version 19.0 (Published December 2023).",
        "url": "https://cea.nic.in/cdm-co2-baseline-database/?lang=en",
        "why_used": "India's national grid is predominantly thermal coal-fired. Using Western grid factors (0.20 to 0.38 kg/kWh) underestimates Indian domestic emissions by 47% to 72%. The CEA Combined Margin factor reflects the true weighted average of operating and build margins in India.",
    },
    {
        "id": "fsi-tree-sequestration",
        "title": "Forest Survey of India (FSI) & MoEFCC Carbon Sequestration Standard",
        "category": "Indian Environmental Standard",
        "value": "0.0548 kg CO2 / tree / day (20.0 kg CO2 / mature native tree / year)",
        "formula": "Tree-Days Offset = Emissions (kg CO₂e) ÷ 0.0548",
        "formula_lines": [
            {"label": "Formula", "expr": "Tree-Days Offset = Emissions (kg CO_{2}e) ÷ 0.0548"}
        ],
        "formula_note": "Based on 20.0 kg CO₂ absorbed per year (~0.0548 kg/day) by a mature native Indian broadleaved tree.",
        "authority": "Forest Survey of India, Ministry of Environment, Forest and Climate Change (MoEFCC), Government of India",
        "citation": "Forest Survey of India (FSI), 'Carbon Stock in India's Forests', India State of Forest Report (ISFR), Ministry of Environment, Forest and Climate Change, Dehradun (2021-2023).",
        "url": "https://fsi.nic.in/",
        "why_used": "Reflects carbon sequestration rates of native Indian broadleaved tree species (e.g., Azadirachta indica / Neem, Ficus religiosa / Peepal) under Indian climatic conditions, rather than North American temperate forestry models.",
    },
    {
        "id": "uperc-domestic-tariff",
        "title": "UPERC Schedule LMV-1 Domestic Telescopic Tariff Schedule",
        "category": "Statutory Tariff Law",
        "value": "Tiers: ₹3.35 (0-100u), ₹3.85 (101-150u), ₹5.00 (151-300u), ₹6.50 (>300u) + ₹110/kW Fixed Charge + 5% Duty",
        "formula": "Bill (₹) = Σ(Unitsₖ × Rateₖ) + Fixed Charge + 5% Electricity Duty",
        "formula_lines": [
            {"label": "Formula", "expr": "Bill (₹) = Σ (Units_{k} × Rate_{k}) + (Load × ₹110) + 5% Duty"}
        ],
        "formula_note": "Telescopic slabs: ₹3.35 (0–100 u), ₹3.85 (101–150 u), ₹5.00 (151–300 u), and ₹6.50 (>300 u per month).",
        "authority": "Uttar Pradesh Electricity Regulatory Commission (UPERC)",
        "citation": "UPERC Rate Schedule LMV-1 (Domestic Light, Fan and Power), Tariff Order for UPPCL Distribution Companies (2022-2025).",
        "url": "https://www.uperc.org/",
        "why_used": "Domestic electricity billing in Uttar Pradesh is strictly progressive (telescopic). Applying a flat-rate multiplier distorts electric bills by up to 35% across consumption tiers.",
    },
    {
        "id": "karnataka-gruha-jyothi",
        "title": "Karnataka KERC Tariff & Gruha Jyothi Free Electricity Welfare Scheme",
        "category": "Statutory Tariff Law / Government Subsidy",
        "value": "Flat ₹5.90/kWh energy charge + 100% Free Bill guarantee for domestic consumption under 200 units/month",
        "formula": "Bill (₹) = ₹0.00 if Units ≤ 200 (registered); else (Units × ₹5.90) + (Load × ₹110)",
        "formula_lines": [
            {"label": "Lifeline Tier", "expr": "Bill = ₹0.00   (when monthly Units ≤ 200 and registered)"},
            {"label": "Standard Tier", "expr": "Bill = (Units × ₹5.90) + (Sanctioned Load_{kW} × ₹110)"}
        ],
        "formula_note": "Implements BESCOM/KERC domestic billing and Karnataka's Gruha Jyothi zero-bill lifeline entitlement.",
        "authority": "Karnataka Electricity Regulatory Commission (KERC) & BESCOM",
        "citation": "Government of Karnataka Energy Department Order EN 31 EBS 2023 (Gruha Jyothi Scheme Guidelines) and KERC Tariff Order 2023-2024.",
        "url": "https://bescom.karnataka.gov.in/",
        "why_used": "Incorporates regional lifeline welfare tariffs for RV College of Engineering (Karnataka context), allowing Bangalore households consuming under 200 units to verify zero-bill statutory entitlement.",
    },
    {
        "id": "ceew-dataset",
        "title": "CEEW Indian Residential Smart-Meter Dataset (Harvard Dataverse)",
        "category": "Primary Empirical Dataset",
        "value": "84 smart meters, 3-minute intervals, May 2019 to Oct 2021 (Meter BR28 champion: 776 contiguous days, 98.7% completeness)",
        "formula": "E_day = Σ(Vₜ × Iₜ × PFₜ × Δt) = Daily Total (0.000000 kWh verified error)",
        "formula_lines": [
            {"label": "Re-aggregation", "expr": "E_{day} = Σ (V_{t} × I_{t} × PF_{t} × Δt) = Daily Meter Total"}
        ],
        "formula_note": "Integrates 3-minute voltage (Vₜ), current (Iₜ), and power factor (PFₜ); verified at 0.000000 kWh error.",
        "authority": "Council on Energy, Environment and Water (CEEW) & Harvard Dataverse",
        "citation": "CEEW, 'High-frequency residential electricity consumption dataset from Uttar Pradesh, India', Harvard Dataverse, DOI: 10.7910/DVN/GOCHJH (2022).",
        "url": "https://dataverse.harvard.edu/dataset.xhtml?persistentId=doi:10.7910/DVN/GOCHJH",
        "why_used": "Ground-truth sensor data from Indian households reflecting real ceiling fans, desert coolers, power outages, and monsoon humidity rather than synthetic or foreign data.",
    },
    {
        "id": "ridge-regularization",
        "title": "Ridge Regularized Linear Regression (L2 Shrinkage)",
        "category": "Machine Learning Mathematical Formulation",
        "value": "alpha = 1.0, L2 penalty; Test MAE = 0.707 kWh; CPU Latency = 0.27 ms",
        "formula": "min(w) ‖y − Xw‖₂² + α‖w‖₂²   ⟹   ŵ = (XᵀX + αI)⁻¹ Xᵀy",
        "formula_lines": [
            {"label": "Objective", "expr": "min_{w}  ‖y − Xw‖_{2}^{2}  +  α ‖w‖_{2}^{2}"},
            {"label": "Closed-Form", "expr": "ŵ = (X^{T}X + αI)^{−1} X^{T}y"}
        ],
        "formula_note": "y = target kWh · X = 5 lag/calendar features · w = regression weights · α = 1.0 L2 penalty · I = identity matrix.",
        "authority": "Hoerl & Kennard (Technometrics, 1970)",
        "citation": "Hoerl, A. E., & Kennard, R. W. (1970). 'Ridge Regression: Biased Estimation for Nonorthogonal Problems.' Technometrics, 12(1), 55-67.",
        "url": "https://doi.org/10.1080/00401706.1970.10488634",
        "why_used": "Household load has strong autoregressive weekly inertia (lag_1, rolling_mean_7). Tree ensembles partition feature space into step functions and overfit on 620 training days. Ridge shrinks collinear weights smoothly without variance inflation, beating Random Forest by 13.2%.",
    },
    {
        "id": "ks-drift-test",
        "title": "Two-Sample Kolmogorov-Smirnov Statistical Drift Test",
        "category": "Statistical Monitoring Formulation",
        "value": "Significance threshold alpha = 0.05; Detects distribution divergence D = sup |F_ref(x) - F_curr(x)|",
        "formula": "D = supₓ |F₁(x) − F₂(x)|   (drift alerted when p < 0.05)",
        "formula_lines": [
            {"label": "Statistic", "expr": "D = sup_{x} | F_{1}(x) − F_{2}(x) |"}
        ],
        "formula_note": "F₁(x) = baseline training distribution (620d) · F₂(x) = current monitoring window (156d) · Drift flagged at p < 0.05.",
        "authority": "Kolmogorov (1933) & Smirnov (1948)",
        "citation": "Smirnov, N. (1948). 'Table for estimating the goodness of fit of empirical distributions.' Annals of Mathematical Statistics, 19(2), 279-281.",
        "url": "https://projecteuclid.org/journals/annals-of-mathematical-statistics/volume-19/issue-2/Table-for-Estimating-the-Goodness-of-Fit-of-Empirical/10.1214/aoms/1177730256.full",
        "why_used": "Completely non-parametric; makes zero Gaussian assumptions; executes in under 2ms on CPU directly inside API request pipeline to detect seasonal behavioral distribution shifts.",
    },
    {
        "id": "pm-surya-ghar",
        "title": "PM Surya Ghar: Muft Bijli Yojana Central Solar Subsidy Scheme",
        "category": "National Renewable Energy Policy",
        "value": "1 kW: ₹30,000 CFA; 2 kW: ₹60,000 CFA; 3 kW+: ₹78,000 CFA + State UP Subsidy up to ₹30,000",
        "formula": "Total Subsidy = Central CFA (up to ₹78,000) + State Top-up (up to ₹30,000)",
        "formula_lines": [
            {"label": "Subsidy", "expr": "Total Subsidy = Central CFA (up to ₹78,000) + State Top-up (up to ₹30,000)"}
        ],
        "formula_note": "Provides up to ₹1,08,000 total residential rooftop solar subsidy for systems ≥ 3 kW (~360 units/month).",
        "authority": "Ministry of New and Renewable Energy (MNRE), Government of India",
        "citation": "MNRE Notification No. 318/331/2023-Grid Connected Rooftop Solar (Feb 2024 Guidelines).",
        "url": "https://pmsuryaghar.gov.in/",
        "why_used": "Connects ML forecasts to actionable clean energy economics, proving to consumers that high-tier electricity bills achieve solar rooftop payback in under 3.2 years.",
    },
]


def _compute_slabs(units: float, slabs: List[Dict[str, Any]]) -> tuple[float, List[Dict[str, Any]]]:
    rem = units
    prev_limit = 0.0
    breakdown: List[Dict[str, Any]] = []
    energy_charges = 0.0
    for s in slabs:
        capacity = s["max"] - prev_limit
        in_slab = min(rem, capacity)
        if in_slab > 0:
            charge = round(in_slab * s["rate"], 2)
            energy_charges += charge
            breakdown.append({
                "slab_range": s["label"],
                "units_in_slab": round(in_slab, 2),
                "rate_per_unit_inr": s["rate"],
                "charge_inr": charge,
            })
            rem -= in_slab
            prev_limit = s["max"]
        if rem <= 0:
            break
    return round(energy_charges, 2), breakdown


def calculate_indian_electricity_bill(
    monthly_units: float,
    sanctioned_load_kw: float = 1.0,
    state: str = "UP",
) -> Dict[str, Any]:
    """Calculate domestic electricity bill under UPERC (UP) or BESCOM/Gruha Jyothi (KA)."""
    state_code = (state or "UP").strip().upper()

    if state_code in ["KA", "KARNATAKA", "BESCOM"]:
        grid_emission_factor = 0.620
        discom_name = "BESCOM (Karnataka Electricity Regulatory Commission)"
        if monthly_units <= 200.0:
            energy_charges = fixed_charges = duty = total_bill = 0.0
            equivalent_unsubsidized = round(monthly_units * 5.90 + 110.0 * sanctioned_load_kw, 2)
            slab_breakdown = [{
                "slab_range": "0 - 200 Units (Gruha Jyothi Exemption)",
                "units_in_slab": round(monthly_units, 2),
                "rate_per_unit_inr": 0.0,
                "charge_inr": 0.0,
            }]
            subsidy_note = f"Gruha Jyothi Scheme Applied: 100% State Subsidy (Saved Rs {equivalent_unsubsidized})"
        else:
            energy_charges, slab_breakdown = _compute_slabs(
                monthly_units,
                [
                    {"max": 100.0, "rate": 4.75, "label": "0 - 100 Units (BESCOM LT-2)"},
                    {"max": float("inf"), "rate": 7.00, "label": "Above 100 Units (BESCOM LT-2)"},
                ],
            )
            fixed_charges = round(110.0 * max(1.0, sanctioned_load_kw), 2)
            duty = round(energy_charges * 0.09, 2)
            total_bill = round(energy_charges + fixed_charges + duty, 2)
            subsidy_note = "Exceeds 200-unit Gruha Jyothi threshold. Standard BESCOM LT-2 commercial-domestic tariff applied."
    else:
        grid_emission_factor = CEA_GRID_EMISSION_FACTOR
        discom_name = "UPPCL (UPERC Tariff Order LMV-1 Domestic)"
        subsidy_note = "Telescopic progressive slab rates applied under UPERC Rate Schedule LMV-1."
        energy_charges, slab_breakdown = _compute_slabs(
            monthly_units,
            [
                {"max": 100.0, "rate": 3.35, "label": "0 - 100 Units"},
                {"max": 150.0, "rate": 3.85, "label": "101 - 150 Units"},
                {"max": 300.0, "rate": 5.00, "label": "151 - 300 Units"},
                {"max": float("inf"), "rate": 6.50, "label": "Above 300 Units"},
            ],
        )
        fixed_charges = round(110.0 * max(1.0, sanctioned_load_kw), 2)
        duty = round(energy_charges * 0.05, 2)
        total_bill = round(energy_charges + fixed_charges + duty, 2)

    daily_units = round(monthly_units / 30.0, 2)
    effective_rate = round(total_bill / monthly_units, 2) if monthly_units > 0 else 0.0
    monthly_carbon = round(monthly_units * grid_emission_factor, 2)
    daily_carbon = round(daily_units * grid_emission_factor, 2)

    if daily_units <= 3.5:
        grade, score, note = "A+", 95, "Optimal Efficiency"
    elif daily_units <= 5.5:
        grade, score, note = "A", 88, "High Efficiency"
    elif daily_units <= 8.0:
        grade, score, note = "B+", 82, "Moderate Efficiency"
    elif daily_units <= 11.0:
        grade, score, note = "B", 74, "Elevated Seasonal Load"
    else:
        grade, score, note = "C", 62, "Peak Seasonal Load"

    return {
        "monthly_units": round(monthly_units, 2),
        "daily_units": daily_units,
        "state": state_code,
        "discom_name": discom_name,
        "subsidy_note": subsidy_note,
        "slab_breakdown": slab_breakdown,
        "energy_charges_inr": energy_charges,
        "fixed_charges_inr": fixed_charges,
        "electricity_duty_inr": duty,
        "total_bill_inr": total_bill,
        "effective_rate_per_unit": effective_rate,
        "grid_emission_factor": grid_emission_factor,
        "monthly_carbon_kg": monthly_carbon,
        "daily_carbon_kg": daily_carbon,
        "efficiency_grade": grade,
        "efficiency_score": score,
        "efficiency_note": note,
    }


def match_scheme_for_units(monthly_units: float, state: str = "UP") -> Dict[str, Any]:
    """Select tailored Indian government subsidy metadata for a monthly unit volume."""
    state_code = (state or "UP").strip().upper()
    if state_code in ["KA", "KARNATAKA", "BESCOM"]:
        if monthly_units <= 200:
            matched = next(s for s in INDIAN_GOVERNMENT_SCHEMES if s["id"] == "gruha-jyothi")
            advice = "Your consumption is under 200 units/month, qualifying for 100% free electricity under the Karnataka Gruha Jyothi scheme. Register your BESCOM Account ID on the Seva Sindhu portal."
        else:
            matched = INDIAN_GOVERNMENT_SCHEMES[0]
            advice = "Your monthly consumption exceeds the 200-unit Gruha Jyothi limit. A 2-3 kW rooftop solar system under PM Surya Ghar can offset your BESCOM bill completely."
    elif monthly_units >= 250:
        matched = INDIAN_GOVERNMENT_SCHEMES[0]
        advice = "Your monthly consumption exceeds 250 units. A 2.5 to 3 kW rooftop solar system under PM Surya Ghar qualifies for Rs 78,000 Central CFA + Rs 30,000 UP State subsidy, reducing your electricity bill to zero."
    elif monthly_units >= 150:
        matched = INDIAN_GOVERNMENT_SCHEMES[0]
        advice = "A 2 kW rooftop solar system under PM Surya Ghar qualifies for Rs 60,000 Central CFA + Rs 30,000 UP State subsidy (total Rs 90,000), generating ~240 free units per month."
    elif monthly_units >= 80:
        matched = INDIAN_GOVERNMENT_SCHEMES[0]
        advice = "A 1 kW rooftop solar system qualifies for Rs 45,000 combined subsidy (Rs 30,000 Central + Rs 15,000 UP State), providing 120 free units every month."
    else:
        matched = INDIAN_GOVERNMENT_SCHEMES[1]
        advice = "Eligible for UJALA subsidized 5-star BLDC ceiling fans (Rs 1,200) and 9W LED lamps (Rs 70) available at local DISCOM payment counters."

    return {
        "id": matched["id"],
        "name": matched["name"],
        "authority": matched["authority"],
        "headline": matched["headline"],
        "max_subsidy_inr": matched["max_subsidy_inr"],
        "advice": advice,
        "apply_url": matched["apply_url"],
    }


def _make_rec(category: str, title: str, description: str, save_kwh: float, impact_level: str, **extra: Any) -> RecommendationItem:
    return RecommendationItem(
        category=category,
        title=title,
        description=description,
        potential_saving_kwh=save_kwh,
        potential_saving_inr=round(save_kwh * AVERAGE_DOMESTIC_TARIFF_INR, 2),
        co2_reduction_kg=round(save_kwh * CEA_GRID_EMISSION_FACTOR, 2),
        impact_level=impact_level,
        **extra,
    )


def generate_recommendations(
    forecast_kwh: float,
    lag_1: float,
    rolling_mean_7: float,
    month: int,
    day_of_week: int,
) -> List[RecommendationItem]:
    recs: List[RecommendationItem] = []

    if month in [4, 5, 6, 7, 8, 9]:
        if forecast_kwh >= 5.5:
            recs.append(_make_rec(
                "Cooling",
                "Optimize AC Thermostat to 24°C",
                "Raising air conditioner setpoint from 18°C to 24°C cuts compressor run duration by about 6% per degree, saving substantial power without sacrificing comfort.",
                round(min(2.2, forecast_kwh * 0.22), 2),
                "High Impact",
            ))
        else:
            recs.append(_make_rec(
                "Cooling",
                "Natural Cross Ventilation and Fans",
                "Keep evaporative cooler pads clean and utilize high efficiency ceiling fans during evening hours to minimize heavy appliance draw.",
                round(min(1.0, forecast_kwh * 0.18), 2),
                "Medium",
            ))
    elif month in [11, 12, 1, 2]:
        if forecast_kwh >= 4.0:
            recs.append(_make_rec(
                "Heating",
                "Limit Water Geyser to 15 Minute Cycles",
                "Water geysers consume 2000W continuously when left on standby. Turning off power after 15 to 20 minutes prevents wasteful repetitive heating.",
                round(min(1.8, forecast_kwh * 0.25), 2),
                "High Impact",
            ))
        else:
            recs.append(_make_rec(
                "Heating",
                "Passive Solar Room Warming",
                "Keep south facing windows unshaded during afternoon hours to naturally warm living areas and reduce evening space heater requirements.",
                0.6,
                "Quick Win",
            ))

    if rolling_mean_7 > 0 and forecast_kwh > (rolling_mean_7 * 1.15):
        pct_diff = round(((forecast_kwh / rolling_mean_7) - 1) * 100)
        recs.append(_make_rec(
            "Surge Alert",
            "Surge Mitigation and Appliance Check",
            f"Projected consumption is {pct_diff}% above your 7 day average. Check for unattended appliances, refrigerator door seals, or pump overruns.",
            round((forecast_kwh - rolling_mean_7) * 0.6, 2),
            "High Impact",
        ))

    recs.append(_make_rec(
        "Standby",
        "Eliminate Idle Standby Power",
        "Switch off entertainment units, setup boxes, and microwave displays at socket level overnight to eliminate constant 15W to 30W idle drain.",
        0.45,
        "Quick Win",
    ))

    if forecast_kwh >= 5.0:
        recs.append(_make_rec(
            "Government Subsidy",
            "PM Surya Ghar: Muft Bijli Yojana (Rooftop Solar)",
            "Your load qualifies for up to Rs 78,000 Central + Rs 30,000 UP State subsidy for a 2-3 kW rooftop solar system. Generates up to 300 free units/month.",
            round(min(8.0, forecast_kwh * 0.75), 2),
            "High Subsidy",
            scheme_name="PM Surya Ghar: Muft Bijli Yojana",
            subsidy_amount_inr=78000.0,
            apply_url="https://pmsuryaghar.gov.in",
            is_government_scheme=True,
        ))
    else:
        recs.append(_make_rec(
            "Government Scheme",
            "UJALA Subsidized 5-Star BLDC Fans & LEDs",
            "Procure subsidized 5-star BLDC ceiling fans (Rs 1,200) and 9W LED lamps (Rs 70) at your local DISCOM billing counter. Cuts baseline lighting and fan load by 40%.",
            0.8,
            "Immediate Subsidy",
            scheme_name="UJALA Scheme (EESL)",
            subsidy_amount_inr=1600.0,
            apply_url="http://ujala.gov.in",
            is_government_scheme=True,
        ))

    return recs[:4]
