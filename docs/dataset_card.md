# Dataset Notes: CEEW Smart-Meter Data (Bareilly and Mathura)

**Source:** [Council on Energy, Environment and Water (CEEW)](https://www.ceew.in/)
**DOI:** [10.7910/DVN/GOCHJH](https://dataverse.harvard.edu/dataset.xhtml?persistentId=doi:10.7910/DVN/GOCHJH)
**Collection period:** May 2019 to October 2021
**Location:** Bareilly and Mathura, Uttar Pradesh, India

## Why This Dataset

We specifically wanted an Indian smart-meter dataset. Most comparable datasets available online (London SmartMeter, Pecan Street, REDD) are from the UK or US, which don't reflect Indian grid conditions, local seasonal patterns, or appliance usage (ceiling fans, desert coolers, etc.). The CEEW dataset is one of the very few high-quality publicly available Indian residential meter datasets.

## Meter Selection: BR28

The dataset covers 46 meters in Bareilly and 38 in Mathura. We ran an audit (`src/audit_dataset.py`, `src/check_meter_coverage.py`) to find the best meter to model on. The criteria were:

1. Coverage: how many days out of the total 838-day span actually had readings
2. No false zeroes: some meters showed long stretches of 0 kWh, likely due to sensor disconnects, not genuine zero consumption
3. Verified aggregation: the raw 3-minute readings should sum to the published daily totals

BR28 came out on top: 827 observed days (~98.7% of the 838-day window), zero false-zero days, and when we re-aggregated from the raw 3-minute files, the daily totals matched exactly (0.0 kWh mean and max error, see `src/validate_aggregation.py`).

## Preprocessing

Handled in `src/preprocess.py`, output versioned via DVC at `data/processed/bareilly_br28_daily.csv`.

Steps:
1. Filter the raw Bareilly aggregates to meter BR28 only
2. Parse dates, sort chronologically
3. Check for duplicates, negatives, and nulls (none found for BR28)
4. The 11 missing calendar dates across the 2+ year window are left as NaN rather than being filled with zeros, since filling with zeros would distort the rolling-window features

## Feature Engineering

Defined in `src/prepare_features.py`, produces `data/processed/br28_features.csv`.

| Feature | Description |
|---|---|
| lag_1 | Previous day's consumption (kWh) |
| lag_7 | Consumption same weekday last week (kWh) |
| rolling_mean_7 | 7-day trailing average ending on t-1 |
| day_of_week | 0 = Monday, 6 = Sunday |
| month | 1 to 12, captures seasonal variation |
| target_kwh | Actual consumption on day t (what we predict) |

All features are derived from dates strictly before the prediction date, no leakage.

## Privacy

The CEEW dataset is fully anonymised. Household IDs are pseudonymous codes (BR28, MH43, etc.), no names, addresses, or billing details are included. Published for non-commercial academic use under Harvard Dataverse open-data terms.
