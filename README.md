# Churn Part 1

This repository contains Part 1 of the customer churn intelligence capstone project: the data audit, exploratory data analysis, and business understanding for a D2C churn prediction use case.

## Project summary

- **Goal:** Analyze customer behavior and data quality to support churn prediction for the 60-day window from 2025-10-01 to 2025-11-29.
- **Dataset:** 2,400 customers and seven supporting CSV files.
- **Key focus:** prevent leakage by using only historical data up to the snapshot date `2025-09-30` for feature computation.

## Repository structure

- `part1/`
  - Data audit and EDA notebooks.
  - Contains `eda_audit.ipynb`, data quality findings, charts, and a business memo.
  - Includes the supporting dataset in `part1/data/`.

## How to use

1. Open `part1/eda_audit.ipynb` to run the data audit and exploratory analysis.
2. Verify the dataset files in `part1/data/` and update the `DATA_DIR` path in the notebook only if you move the data later.

## Notes

- This repository is intentionally scoped to Part 1 only.
- All relevant data for Part 1 is stored inside `part1/data/`.
