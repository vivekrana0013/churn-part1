# Part 4 — FastAPI Churn Scoring Service

## D2C Customer Churn Intelligence Capstone

A production-ready internal API that loads the trained churn model and exposes endpoints for the CRM team to score individual and batches of customers.

---

## Repository Structure

```
part4/
├── app/
│   └── main.py             # FastAPI application (all endpoints)
├── tests/
│   └── test_api.py         # 27 API test cases (4 test classes)
├── model.pkl               # Trained GradientBoostingClassifier + preprocessing
├── monitoring_plan.md      # Post-deployment monitoring & responsible-use policy
├── requirements.txt
├── Dockerfile              # Optional Docker setup
└── README.md
```

---

## Setup & Run

### 1. Clone and install
```bash
git clone <this-repo-url>
cd part4
python3 -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Confirm model file is present
```
part4/model.pkl    ← must exist before starting the API
```

If `model.pkl` is missing, train and save it by running `churn_model.ipynb` from Part 3 and copying the output here.

### 3. Start the API
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API will be available at: `http://localhost:8000`  
Interactive docs (Swagger UI): `http://localhost:8000/docs`  
Alternative docs (ReDoc): `http://localhost:8000/redoc`

### 4. Run tests
```bash
pytest tests/test_api.py -v
```
Expected: **27 passed**

---

## Docker (Optional)

```bash
# Build
docker build -t churn-api .

# Run
docker run -p 8000:8000 churn-api
```

---

## Endpoints

### `GET /health`
Confirms the API and model are loaded and ready.

**Sample request:**
```bash
curl http://localhost:8000/health
```

**Sample response:**
```json
{
  "status": "ok",
  "model": "GradientBoostingClassifier",
  "threshold": 0.29,
  "features": 25
}
```

---

### `POST /predict`
Scores a single customer and returns churn probability, class, risk level, and explanation.

**Sample request:**
```bash
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": "CUST00001",
    "recency_days": 107,
    "frequency_180d": 3,
    "monetary_180d": 1250.0,
    "return_rate_180d": 0.10,
    "avg_discount_pct_180d": 0.25,
    "avg_rating_180d": 3.5,
    "category_diversity_180d": 2,
    "ticket_count_90d": 1,
    "negative_ticket_rate_90d": 0.0,
    "avg_resolution_hours_90d": 4.5,
    "days_since_signup": 365,
    "sessions_30d": 3,
    "product_views_30d": 10,
    "cart_adds_30d": 1,
    "wishlist_adds_30d": 0,
    "abandoned_carts_30d": 1,
    "email_opens_30d": 2,
    "campaign_clicks_30d": 0,
    "last_visit_days_ago": 15,
    "city_tier": "Tier 1",
    "age_group": "25-34",
    "acquisition_channel": "Instagram",
    "loyalty_tier": "Silver",
    "preferred_category": "Skin Care",
    "marketing_consent": "Yes"
  }'
```

**Sample response:**
```json
{
  "customer_id": "CUST00001",
  "churn_probability": 0.7234,
  "predicted_class": 1,
  "risk_level": "high",
  "risk_explanation": "Risk indicators: no purchase in 107 days; last site visit 15 days ago."
}
```

---

### `POST /batch_predict`
Scores multiple customers in one request. Returns individual predictions plus a summary.

**Sample request:**
```bash
curl -X POST http://localhost:8000/batch_predict \
  -H "Content-Type: application/json" \
  -d '{
    "customers": [
      { ...customer_1_payload... },
      { ...customer_2_payload... }
    ]
  }'
```

**Sample response:**
```json
{
  "predictions": [
    {
      "customer_id": "CUST00001",
      "churn_probability": 0.7234,
      "predicted_class": 1,
      "risk_level": "high",
      "risk_explanation": "Risk indicators: no purchase in 107 days."
    },
    {
      "customer_id": "CUST00002",
      "churn_probability": 0.1123,
      "predicted_class": 0,
      "risk_level": "low",
      "risk_explanation": "Customer shows strong engagement signals — low churn risk."
    }
  ],
  "total": 2,
  "high_risk": 1,
  "medium_risk": 0,
  "low_risk": 1
}
```

---

## Input Validation Rules

| Field | Constraint |
|---|---|
| `recency_days` | Integer, 0–3650 |
| `return_rate_180d` | Float, 0.0–1.0 |
| `avg_discount_pct_180d` | Float, 0.0–1.0 |
| `avg_rating_180d` | Float, 1.0–5.0 |
| `city_tier` | "Tier 1" / "Tier 2" / "Tier 3" |
| `age_group` | "18-24" / "25-34" / "35-44" / "45+" |
| `marketing_consent` | "Yes" / "No" |
| `acquisition_channel` | Google Search / Instagram / Influencer / Referral / Marketplace / Organic |
| `loyalty_tier` | Silver / Gold / Platinum / Not Enrolled |
| `preferred_category` | Skin Care / Hair Care / Makeup / Fragrance / Wellness / Baby Care |

Any violation returns HTTP **422 Unprocessable Entity** with a detailed error message.

---

## Risk Level Thresholds

| Risk Level | Probability Range | Recommended Action |
|---|---|---|
| `low` | 0.00 – 0.34 | No immediate action needed |
| `medium` | 0.35 – 0.64 | Monitor; low-cost re-engagement |
| `high` | 0.65 – 1.00 | Priority outreach |

**Decision threshold:** 0.29 (customers scoring ≥ 0.29 are classified as `predicted_class = 1`)

---

## Model Notes

- **Model:** GradientBoostingClassifier (scikit-learn)
- **Training data:** `rfm_modeling_snapshot.csv` snapshot date 2025-09-30
- **Test ROC-AUC:** 0.862 | **Recall:** 0.893 | **F1:** 0.785
- **All features use data ≤ 2025-09-30** (no post-snapshot leakage)
- See `model_card.md` in Part 3 for full documentation

---

## Monitoring

See `monitoring_plan.md` for:
- API health metrics and thresholds
- Prediction distribution monitoring
- Feature drift detection
- Business outcome tracking
- Retraining triggers
- Responsible use policy
