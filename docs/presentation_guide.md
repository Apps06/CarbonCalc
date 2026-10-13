# CarbonCalc: Academic Presentation & Demonstration Guide

This guide prepares you for your evaluation review. It provides a tight 5-minute pitch, a step-by-step demonstration sequence, and bulletproof answers to tough faculty questions.

---

## 1. The 5-Minute Elevator Pitch

> *"Good morning, professors. Today we are presenting **CarbonCalc**, an end-to-end MLOps platform for household energy and carbon footprint forecasting based on real-world Indian smart-meter data.*
>
> *Most existing energy projects either use synthetic mock data or foreign datasets from the US or UK, which fail to reflect Indian household habits, seasonal power demand, and appliance usage. We sourced and audited the **Harvard Dataverse CEEW dataset** covering households in Uttar Pradesh, focusing on Meter BR28 in Bareilly, which provides over 827 days of high-fidelity telemetry.*
>
> *We implemented a strict MLOps pipeline: versioning datasets with **DVC**, ensuring zero data leakage through an **80/20 chronological train/test split**, and tracking experiments in **MLflow** across four model tiers: Baseline, Ridge Regression, Random Forest, and Gradient Boosting.*
>
> *Our champion model achieves a **Mean Absolute Error of 0.707 kWh**, outperforming the naive baseline by **77.6%**. We deploy this model through a **FastAPI backend** connected to a custom **glassmorphic dashboard**, translating forecasted electricity directly into daily carbon emissions using the official **CEA India grid emission factor of 0.716 kg CO₂ per kWh**.*
>
> *Let us walk you through the live system."*

---

## 2. Live Demonstration Sequence

Follow this exact sequence during your review:

### Step 1: Start the Application (Terminal)
Open terminal in the project directory:
```bash
python3 run.py
```
*Point out to evaluators:*
- Clean single-command launcher.
- Verifies model existence before starting the ASGI server.
- Starts FastAPI on `http://localhost:8000`.

### Step 2: Open the Web Dashboard (Browser)
Navigate to [http://localhost:8000](http://localhost:8000).
*What to show:*
1. **Metrics Ribbon (Top):**
   - Live Champion Model: `Ridge Regressor`.
   - Forecast Accuracy: `0.707 kWh MAE`.
   - Variance Explained: `R² = 0.304`.
   - Grid Factor: `0.716 kg/kWh (CEA India Baseline)`.
2. **Interactive Simulator (Left Panel):**
   - Click the preset button: **"Summer Peak (May)"**.
   - Notice yesterday's usage is high (10.45 kWh).
   - Click **"Generate Next-Day Forecast"**.
   - Show how the forecast updates dynamically to ~10.4 kWh with 95% confidence bounds.
   - Show the carbon impact badge: ~7.4 kg CO₂e and ~125 tree-days required.
3. **Time-Series Chart (Right Panel):**
   - Show the interactive Chart.js line graph displaying the past 6-day trend connecting into tomorrow's predicted forecast point.
4. **Try Another Preset:**
   - Click **"Winter Moderate (Nov)"** to show how seasonal drop in power consumption is accurately tracked.

### Step 3: Show the MLOps Leaderboard Table (Bottom)
Scroll down to the **MLOps Experiment Registry** table:
*Point out to evaluators:*
- Four distinct model architectures evaluated on the same 156-day chronological test set.
- Mean baseline: MAE 3.153 kWh, R² -3.32.
- Ridge Regression: MAE 0.707 kWh, R² 0.304 (77.6% improvement).
- Tree ensembles (Random Forest at 0.815 kWh, GBR at 0.820 kWh).
- Explain *why* Ridge performed best: domestic load on this meter is strongly governed by recent moving averages, where regularized linear modeling generalizes with zero tree overfitting.

### Step 4: Show Live Code & Tests (Terminal)
If evaluators ask to see tests or code:
```bash
python3 -m pytest tests/ -v
```
Show 10 passing unit tests verifying both model prediction and FastAPI endpoints.

---

## 3. Likely Faculty Questions & Defensible Answers

### Q1: Why did you choose Ridge Regression over complex Deep Learning / LSTM?
> **Answer:**
> *"We followed sound engineering practice: starting with parsimonious, interpretable baselines before justifying complexity. On our tabular daily aggregated time-series with 776 rows, Ridge regression with L2 regularization achieved the lowest out-of-sample MAE (0.707 kWh vs 0.815 kWh for Random Forest). Deep learning models like LSTMs or Transformers require tens of thousands of sequences and risk severe overfitting on small tabular sets without providing tangible gains. Ridge provides mathematical stability, zero lookahead leakage, and microsecond inference latency."*

### Q2: Did you use a random train/test split?
> **Answer:**
> *"No, absolutely not. Random splitting on time-series data is an academic flaw because it introduces lookahead leakage—the model learns future information to predict the past. We enforced a strict chronological 80/20 split: training strictly on the first 620 days (July 2019 to May 2021) and evaluating on the subsequent 156 days (May 2021 to October 2021) as true unseen future observations."*

### Q3: Why is Meter BR28 specifically representative?
> **Answer:**
> *"We audited all 46 meters in Bareilly and 38 in Mathura. Meter BR28 was selected because it had 98.69% continuous temporal coverage (827 out of 838 days) and zero recorded false-zero days. Furthermore, in our audit script `validate_aggregation.py`, we mathematically proved that the daily totals matched the sum of raw 3-minute telemetry with 0.0 kWh error, giving us clean, verified data."*

### Q4: How do you calculate Carbon Footprint from kilowatt-hours?
> **Answer:**
> *"We use the official Central Electricity Authority (CEA) Baseline Carbon Dioxide Emission Database for the Indian Power Sector, which defines the weighted average grid emission factor at approximately 0.716 kg CO₂e per kWh. Multiplying our forecasted electricity by 0.716 yields the daily carbon equivalent."*

### Q5: How is MLOps implemented here?
> **Answer:**
> *"MLOps is implemented across three core pillars:
> 1. **Data Versioning:** DVC versions both the raw CEEW archive and the processed feature datasets.
> 2. **Experiment Tracking:** MLflow tracks all hyperparameters, training sample sizes, temporal bounds, MAE, RMSE, R², and serializes model artifacts.
> 3. **Automated Deployment:** The training script automatically serializes the champion model into `models/champion_model.joblib` and generates `model_metadata.json`, which our FastAPI server serves instantly to the frontend."*
