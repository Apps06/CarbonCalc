# Dataset Card: CEEW Mathura & Bareilly Smart-Meter Dataset

## 1. Dataset Description

- **Dataset Name:** What Smart Meters Can Tell Us: Insights on Electricity Supply and Use in Mathura and Bareilly Households
- **Publisher:** Council on Energy, Environment and Water (CEEW)
- **Host Institution:** Harvard Dataverse
- **Persistent Identifier (DOI):** [doi:10.7910/DVN/GOCHJH](https://dataverse.harvard.edu/dataset.xhtml?persistentId=doi:10.7910/DVN/GOCHJH)
- **Publication Year:** 2022
- **Data Collection Period:** May 2019 to October 2021
- **Geographic Coverage:** Bareilly and Mathura, Uttar Pradesh, India

---

## 2. Context & Motivation

### Why Was This Dataset Chosen?
Most academic projects on smart-meter energy modeling use foreign datasets such as the London SmartMeter dataset (UK) or Pecan Street (USA). However:
1. **Grid Reliability Differences:** Indian power distribution networks face unique load-shedding, voltage fluctuation, and temperature profiles that foreign datasets do not exhibit.
2. **Appliance Ownership Patterns:** Indian households exhibit distinct diurnal load profiles driven by ceiling fans, desert coolers, immersion heaters, and monsoon humidity rather than centralized HVAC systems.
3. **Local Relevance:** Grounding the MLOps pipeline in real Uttar Pradesh smart-meter data provides genuine academic credibility for Indian engineering reviews.

---

## 3. Meter Selection Rationale: Why Bareilly BR28?

The CEEW dataset provides time-series data for 46 meters in Bareilly and 38 meters in Mathura. Prior to modeling, an exhaustive audit was performed using `src/audit_dataset.py` and `src/check_meter_coverage.py`.

### Selection Criteria
1. **Completeness & Continuity:**
   - Meter **BR28** recorded **827 observed daily readings out of 838 possible days** between July 17, 2019 and October 31, 2021.
   - This represents a **98.69% completeness rate**, the highest in the Bareilly cohort.
2. **Absence of False Zeroes:**
   - Unlike several meters that suffered sensor power cuts or disconnects (e.g., BR09 had 136 zero-reading days), BR28 recorded **0 zero-consumption days**.
3. **Mathematical Aggregation Validation:**
   - Raw smart-meter logs are captured at high frequency (every 3 minutes).
   - In `src/validate_aggregation.py`, daily totals computed from raw 3-minute readings were cross-checked against the published aggregated daily totals for overlapping periods in 2020 and 2021.
   - The result was an exact mathematical match (**0.0 kWh difference**).

---

## 4. Dataset Preprocessing Pipeline

The preprocessing workflow is governed by `src/preprocess.py` and versioned via DVC (`data/processed/bareilly_br28_daily.csv.dvc`):

1. **Extraction & Filtering:** Filter raw Bareilly aggregate data to isolate meter `BR28`.
2. **Date Typing & Sorting:** Parse calendar strings to standard ISO `YYYY-MM-DD` timestamps and sort chronologically.
3. **Data Quality Integrity Checks:**
   - Verifies zero duplicate dates.
   - Verifies zero negative consumption readings.
   - Ensures zero missing cells in the output record table.
4. **Calendar Continuity:**
   - The 11 missing calendar dates across the 2+ year period are treated as missing observations (`NaN`) rather than artificially padded with zeros, preventing distortion of moving-window features.

---

## 5. Feature Engineering Schema

Feature extraction is managed by `src/prepare_features.py` and produces `data/processed/br28_features.csv`:

| Feature Name | Origin / Formula | Type | Rationale |
| :--- | :--- | :--- | :--- |
| `lag_1` | $y_{t-1}$ | Numeric (float) | Previous day's energy consumption. Primary autoregressive indicator. |
| `lag_7` | $y_{t-7}$ | Numeric (float) | Same weekday in the previous week. Captures weekly cyclical routines. |
| `rolling_mean_7` | $\frac{1}{7}\sum_{i=1}^{7} y_{t-i}$ | Numeric (float) | Trailing 7-day average. Dampens anomalous single-day fluctuations. |
| `day_of_week` | `date.weekday()` | Categorical (int 0–6) | Differentiates weekday office schedules from weekend domestic occupancy. |
| `month` | `date.month` | Categorical (int 1–12) | Captures weather seasons (extreme North Indian summers vs temperate winters). |
| `target_kwh` | $y_t$ | Target (float) | Actual total electricity consumption on prediction date $t$. |

---

## 6. Ethical & Privacy Considerations

- **Anonymization:** The dataset has been fully anonymized by CEEW. Household identifiers are masked with pseudonymous codes (e.g., `BR28`, `MH43`), with no personally identifiable information (names, street addresses, billing account numbers).
- **Academic Fair Use:** The dataset is released for non-commercial research and academic evaluation under Harvard Dataverse open data provisions.
