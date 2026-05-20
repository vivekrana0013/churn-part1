# Data Quality Report — D2C Churn Capstone

**Snapshot Date:** 2025-09-30  
**Prepared By:** Part 1 — EDA & Data Audit  
**Dataset Universe:** 2,400 customers  

---

## 1. File-Level Summary

| File | Rows | Columns | Join Key | Issues Found |
|---|---|---|---|---|
| `customers.csv` | 2,400 | 9 | `customer_id` | Missing `loyalty_tier` (1,386), `skin_type` (401) |
| `orders.csv` | 10,009 | 10 | `customer_id` | 12 `_DUP` records, 80 null ratings, outlier `gross_amount`, post-snapshot rows |
| `support_tickets.csv` | 1,921 | 8 | `customer_id` | 1,153 customers have zero tickets (expected) |
| `web_events_snapshot.csv` | 2,400 | 10 | `customer_id` | No nulls; all customers represented |
| `churn_labels.csv` | 2,400 | 4 | `customer_id` | No nulls; clean |
| `rfm_modeling_snapshot.csv` | 2,400 | 29 | `customer_id` | `loyalty_tier` nulls inherited from customers |
| `intervention_history.csv` | 2,400 | 5 | `customer_id` | No nulls; all customers represented |

---

## 2. Missing Values

### `customers.csv`

| Column | Null Count | Null % | Impact | Recommended Treatment |
|---|---|---|---|---|
| `loyalty_tier` | 1,386 | 57.75% | High — majority of customers have no loyalty enrolment | Treat as a separate category: `"Not Enrolled"`. Do **not** impute. |
| `skin_type` | 401 | 16.71% | Medium — self-reported field, may be missing at random | Can impute with `"Unknown"` for categorical models; exclude from distance-based models |

### `orders.csv`

| Column | Null Count | Null % | Impact | Recommended Treatment |
|---|---|---|---|---|
| `rating` | 80 | 0.80% | Low — small proportion | Use median imputation or exclude from rating averages |

### All Other Files

No missing values detected.

---

## 3. Duplicate & Duplicate-Like Records

### `orders.csv` — `_DUP` Order IDs

- **Count:** 12 records with `order_id` ending in `_DUP`
- **Examples:** `ORD000050_DUP`, `ORD000123_DUP` (etc.)
- **Nature:** These simulate real-world deduplication challenges. The `_DUP` records appear to be second entries for the same logical order.
- **Impact:** Including these records would inflate frequency, monetary, and order-count features for affected customers.
- **Recommendation:** Drop rows where `order_id` ends in `_DUP` before computing any customer-level aggregates.

### `customers.csv` — Duplicate `customer_id`

- **Count:** 0 duplicate customer IDs. All 2,400 records are unique.

---

## 4. Invalid & Unusual Values

### `orders.csv` — `gross_amount` Outliers

| Statistic | Value (INR) |
|---|---|
| 25th percentile | ₹432.85 |
| Median | ₹597.06 |
| 75th percentile | ₹907.43 |
| **Maximum** | **₹24,789.38** |

- Values above ₹5,000 are approximately 3× the interquartile range above the 75th percentile and constitute a small tail.
- **Recommendation:** Flag orders above ₹10,000 for review. For feature engineering, use **winsorization** at the 99th percentile rather than removal, to preserve customer count.

### `orders.csv` — `discount_pct`

- Range: 0.0 to 0.70 (70% discount)
- No values outside [0, 1] detected. Considered valid.

### `orders.csv` — `delivery_days`

- Range: 1 to 11 days. Reasonable for D2C logistics.

### `support_tickets.csv` — `sentiment_score`

- Range: –1.0 to +1.0 as documented. No out-of-range values.

---

## 5. Post-Snapshot Data Leakage Risk

This is the **most critical** data quality issue for modeling.

| Detail | Value |
|---|---|
| Total orders in `orders.csv` | 10,009 |
| Orders on or before snapshot (2025-09-30) | **8,137** |
| Orders after snapshot (2025-10-01 onward) | **1,872** |
| Date range of post-snapshot orders | 2025-10-01 to 2025-11-29 |

**Risk:** These 1,872 post-snapshot rows are the rows used to *define* the churn labels. If a modeler accidentally aggregates over the full `orders.csv` without filtering by `order_date <= 2025-09-30`, they will introduce direct target leakage — the model will "know" whether a customer bought post-snapshot.

**Recommendation:** Always filter `orders['order_date'] <= '2025-09-30'` before computing any feature from `orders.csv`.

---

## 6. Join / Key Issues

All files share `customer_id` as the primary key. A left join from `customers.csv` (2,400 rows) to each file is clean:

| Join | Result |
|---|---|
| customers → churn_labels | 2,400 : 2,400 — perfect |
| customers → web_events_snapshot | 2,400 : 2,400 — perfect |
| customers → intervention_history | 2,400 : 2,400 — perfect |
| customers → orders (pre-snapshot only) | 2,400 → 8,137 order rows (many-to-one) |
| customers → support_tickets | 1,247 customers have ≥ 1 ticket; 1,153 have zero (expected per data dictionary) |

**Action Required:** Customers with no support tickets must be assigned 0 for ticket count features — not treated as missing.

---

## 7. Date Consistency

| File | Date Column | Min | Max | Issues |
|---|---|---|---|---|
| `customers.csv` | `signup_date` | 2024-01-01 | 2025-09-15 | No customer signed up after snapshot — ✅ |
| `orders.csv` | `order_date` | 2024-01-09 | 2025-11-29 | Post-snapshot rows present — ⚠️ filter required |
| `support_tickets.csv` | `ticket_date` | 2024-01-13 | 2025-09-30 | All within or at snapshot — ✅ |
| `web_events_snapshot.csv` | `snapshot_date` | 2025-09-30 | 2025-09-30 | Single date — ✅ |

---

## 8. Summary of Issues & Priority

| Priority | Issue | File | Action |
|---|---|---|---|
| 🔴 Critical | Post-snapshot order rows | `orders.csv` | Filter `order_date <= 2025-09-30` **always** |
| 🔴 Critical | `_DUP` order records | `orders.csv` | Drop before aggregation |
| 🟡 Medium | `loyalty_tier` missing (58%) | `customers.csv` | Encode as `"Not Enrolled"` category |
| 🟡 Medium | `gross_amount` outliers | `orders.csv` | Winsorize at 99th percentile |
| 🟢 Low | `skin_type` missing (17%) | `customers.csv` | Encode as `"Unknown"` |
| 🟢 Low | `rating` null (80 rows) | `orders.csv` | Exclude nulls from rating averages |
