"""
API Tests — D2C Churn Scoring Service
Run with: pytest tests/test_api.py -v
"""

import pytest
from fastapi.testclient import TestClient
import sys, os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ["MODEL_PATH"] = os.path.join(os.path.dirname(__file__), "..", "model.pkl")

from app.main import app

client = TestClient(app)

# ── Reusable payloads ──────────────────────────────────────────────────────

HIGH_RISK_CUSTOMER = {
    "customer_id": "CUST_TEST_HIGH",
    "recency_days": 180,
    "frequency_180d": 1,
    "monetary_180d": 500.0,
    "return_rate_180d": 0.5,
    "avg_discount_pct_180d": 0.55,
    "avg_rating_180d": 2.0,
    "category_diversity_180d": 1,
    "ticket_count_90d": 4,
    "negative_ticket_rate_90d": 0.75,
    "avg_resolution_hours_90d": 60.0,
    "days_since_signup": 200,
    "sessions_30d": 0,
    "product_views_30d": 0,
    "cart_adds_30d": 0,
    "wishlist_adds_30d": 0,
    "abandoned_carts_30d": 0,
    "email_opens_30d": 0,
    "campaign_clicks_30d": 0,
    "last_visit_days_ago": 60,
    "city_tier": "Tier 3",
    "age_group": "45+",
    "acquisition_channel": "Google Search",
    "loyalty_tier": "Not Enrolled",
    "preferred_category": "Skin Care",
    "marketing_consent": "No",
}

LOW_RISK_CUSTOMER = {
    "customer_id": "CUST_TEST_LOW",
    "recency_days": 5,
    "frequency_180d": 8,
    "monetary_180d": 6500.0,
    "return_rate_180d": 0.0,
    "avg_discount_pct_180d": 0.10,
    "avg_rating_180d": 4.8,
    "category_diversity_180d": 4,
    "ticket_count_90d": 0,
    "negative_ticket_rate_90d": 0.0,
    "avg_resolution_hours_90d": 0.0,
    "days_since_signup": 500,
    "sessions_30d": 15,
    "product_views_30d": 40,
    "cart_adds_30d": 8,
    "wishlist_adds_30d": 5,
    "abandoned_carts_30d": 1,
    "email_opens_30d": 10,
    "campaign_clicks_30d": 3,
    "last_visit_days_ago": 1,
    "city_tier": "Tier 1",
    "age_group": "25-34",
    "acquisition_channel": "Organic",
    "loyalty_tier": "Platinum",
    "preferred_category": "Skin Care",
    "marketing_consent": "Yes",
}

MEDIUM_RISK_CUSTOMER = {
    "customer_id": "CUST_TEST_MED",
    "recency_days": 55,
    "frequency_180d": 3,
    "monetary_180d": 1500.0,
    "return_rate_180d": 0.15,
    "avg_discount_pct_180d": 0.30,
    "avg_rating_180d": 3.2,
    "category_diversity_180d": 2,
    "ticket_count_90d": 1,
    "negative_ticket_rate_90d": 0.0,
    "avg_resolution_hours_90d": 10.0,
    "days_since_signup": 300,
    "sessions_30d": 4,
    "product_views_30d": 12,
    "cart_adds_30d": 2,
    "wishlist_adds_30d": 1,
    "abandoned_carts_30d": 1,
    "email_opens_30d": 3,
    "campaign_clicks_30d": 1,
    "last_visit_days_ago": 10,
    "city_tier": "Tier 2",
    "age_group": "35-44",
    "acquisition_channel": "Instagram",
    "loyalty_tier": "Silver",
    "preferred_category": "Hair Care",
    "marketing_consent": "Yes",
}


# ════════════════════════════════════════════════════════════════════════════
# TEST SUITE 1 — Health endpoint
# ════════════════════════════════════════════════════════════════════════════

class TestHealth:

    def test_health_returns_200(self):
        """GET /health must return HTTP 200."""
        resp = client.get("/health")
        assert resp.status_code == 200

    def test_health_status_ok(self):
        """Response body must contain status='ok'."""
        resp = client.get("/health")
        data = resp.json()
        assert data["status"] == "ok"

    def test_health_contains_model_info(self):
        """Response must report model name and threshold."""
        resp = client.get("/health")
        data = resp.json()
        assert "model" in data
        assert "threshold" in data
        assert isinstance(data["threshold"], float)

    def test_health_threshold_in_valid_range(self):
        """Threshold must be a float between 0 and 1."""
        resp = client.get("/health")
        t = resp.json()["threshold"]
        assert 0.0 < t < 1.0


# ════════════════════════════════════════════════════════════════════════════
# TEST SUITE 2 — /predict (single customer)
# ════════════════════════════════════════════════════════════════════════════

class TestPredict:

    def test_predict_high_risk_returns_200(self):
        """POST /predict with high-risk payload returns HTTP 200."""
        resp = client.post("/predict", json=HIGH_RISK_CUSTOMER)
        assert resp.status_code == 200

    def test_predict_low_risk_returns_200(self):
        """POST /predict with low-risk payload returns HTTP 200."""
        resp = client.post("/predict", json=LOW_RISK_CUSTOMER)
        assert resp.status_code == 200

    def test_predict_response_schema(self):
        """Response must include required fields with correct types."""
        resp = client.post("/predict", json=MEDIUM_RISK_CUSTOMER)
        assert resp.status_code == 200
        data = resp.json()
        assert "churn_probability" in data
        assert "predicted_class" in data
        assert "risk_level" in data
        assert "risk_explanation" in data
        assert isinstance(data["churn_probability"], float)
        assert data["predicted_class"] in [0, 1]
        assert data["risk_level"] in ["low", "medium", "high"]

    def test_predict_probability_in_range(self):
        """Churn probability must be between 0 and 1."""
        for payload in [HIGH_RISK_CUSTOMER, LOW_RISK_CUSTOMER, MEDIUM_RISK_CUSTOMER]:
            resp = client.post("/predict", json=payload)
            prob = resp.json()["churn_probability"]
            assert 0.0 <= prob <= 1.0, f"Probability out of range: {prob}"

    def test_predict_high_risk_score_above_low_risk(self):
        """High-risk customer must score higher than low-risk customer."""
        high = client.post("/predict", json=HIGH_RISK_CUSTOMER).json()["churn_probability"]
        low  = client.post("/predict", json=LOW_RISK_CUSTOMER).json()["churn_probability"]
        assert high > low, f"Expected high ({high}) > low ({low})"

    def test_predict_customer_id_echoed(self):
        """customer_id in payload should be echoed in response."""
        resp = client.post("/predict", json=HIGH_RISK_CUSTOMER)
        data = resp.json()
        assert data["customer_id"] == HIGH_RISK_CUSTOMER["customer_id"]

    def test_predict_without_customer_id(self):
        """Prediction should work even without customer_id field."""
        payload = {k: v for k, v in HIGH_RISK_CUSTOMER.items() if k != "customer_id"}
        resp = client.post("/predict", json=payload)
        assert resp.status_code == 200

    def test_predict_risk_explanation_not_empty(self):
        """risk_explanation must be a non-empty string."""
        resp = client.post("/predict", json=HIGH_RISK_CUSTOMER)
        explanation = resp.json()["risk_explanation"]
        assert isinstance(explanation, str)
        assert len(explanation) > 10


# ════════════════════════════════════════════════════════════════════════════
# TEST SUITE 3 — /predict input validation
# ════════════════════════════════════════════════════════════════════════════

class TestPredictValidation:

    def test_missing_required_field_returns_422(self):
        """Omitting a required field must return HTTP 422."""
        payload = {k: v for k, v in MEDIUM_RISK_CUSTOMER.items() if k != "recency_days"}
        resp = client.post("/predict", json=payload)
        assert resp.status_code == 422

    def test_invalid_city_tier_returns_422(self):
        """Invalid city_tier value must return HTTP 422."""
        payload = {**MEDIUM_RISK_CUSTOMER, "city_tier": "Tier 99"}
        resp = client.post("/predict", json=payload)
        assert resp.status_code == 422

    def test_invalid_age_group_returns_422(self):
        """Invalid age_group value must return HTTP 422."""
        payload = {**MEDIUM_RISK_CUSTOMER, "age_group": "100-110"}
        resp = client.post("/predict", json=payload)
        assert resp.status_code == 422

    def test_invalid_marketing_consent_returns_422(self):
        """marketing_consent must be 'Yes' or 'No'."""
        payload = {**MEDIUM_RISK_CUSTOMER, "marketing_consent": "Maybe"}
        resp = client.post("/predict", json=payload)
        assert resp.status_code == 422

    def test_recency_negative_returns_422(self):
        """Negative recency_days must be rejected."""
        payload = {**MEDIUM_RISK_CUSTOMER, "recency_days": -5}
        resp = client.post("/predict", json=payload)
        assert resp.status_code == 422

    def test_return_rate_above_1_returns_422(self):
        """return_rate_180d > 1.0 must be rejected."""
        payload = {**MEDIUM_RISK_CUSTOMER, "return_rate_180d": 1.5}
        resp = client.post("/predict", json=payload)
        assert resp.status_code == 422

    def test_rating_below_1_returns_422(self):
        """avg_rating_180d < 1.0 must be rejected."""
        payload = {**MEDIUM_RISK_CUSTOMER, "avg_rating_180d": 0.5}
        resp = client.post("/predict", json=payload)
        assert resp.status_code == 422

    def test_empty_body_returns_422(self):
        """Empty request body must return HTTP 422."""
        resp = client.post("/predict", json={})
        assert resp.status_code == 422


# ════════════════════════════════════════════════════════════════════════════
# TEST SUITE 4 — /batch_predict
# ════════════════════════════════════════════════════════════════════════════

class TestBatchPredict:

    def test_batch_single_customer(self):
        """Batch with a single customer must return HTTP 200."""
        resp = client.post("/batch_predict", json={"customers": [LOW_RISK_CUSTOMER]})
        assert resp.status_code == 200

    def test_batch_multiple_customers(self):
        """Batch with multiple customers must return correct count."""
        payload = {"customers": [HIGH_RISK_CUSTOMER, LOW_RISK_CUSTOMER, MEDIUM_RISK_CUSTOMER]}
        resp = client.post("/batch_predict", json=payload)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 3
        assert len(data["predictions"]) == 3

    def test_batch_response_schema(self):
        """Batch response must include total, high_risk, medium_risk, low_risk counts."""
        payload = {"customers": [HIGH_RISK_CUSTOMER, LOW_RISK_CUSTOMER]}
        resp = client.post("/batch_predict", json=payload)
        data = resp.json()
        assert "total" in data
        assert "high_risk" in data
        assert "medium_risk" in data
        assert "low_risk" in data
        assert data["total"] == data["high_risk"] + data["medium_risk"] + data["low_risk"]

    def test_batch_risk_counts_sum_to_total(self):
        """Risk level counts must sum to total customers in batch."""
        customers = [HIGH_RISK_CUSTOMER, LOW_RISK_CUSTOMER, MEDIUM_RISK_CUSTOMER]
        resp = client.post("/batch_predict", json={"customers": customers})
        data = resp.json()
        assert data["high_risk"] + data["medium_risk"] + data["low_risk"] == data["total"]

    def test_batch_empty_customers_returns_422(self):
        """Empty customers list must return HTTP 422."""
        resp = client.post("/batch_predict", json={"customers": []})
        assert resp.status_code == 422

    def test_batch_each_prediction_has_required_fields(self):
        """Every prediction in the batch must have all required fields."""
        payload = {"customers": [HIGH_RISK_CUSTOMER, LOW_RISK_CUSTOMER]}
        resp = client.post("/batch_predict", json=payload)
        for pred in resp.json()["predictions"]:
            assert "churn_probability" in pred
            assert "predicted_class" in pred
            assert "risk_level" in pred
            assert "risk_explanation" in pred

    def test_batch_probabilities_all_in_range(self):
        """All probabilities in batch must be between 0 and 1."""
        payload = {"customers": [HIGH_RISK_CUSTOMER, LOW_RISK_CUSTOMER, MEDIUM_RISK_CUSTOMER]}
        resp = client.post("/batch_predict", json=payload)
        for pred in resp.json()["predictions"]:
            assert 0.0 <= pred["churn_probability"] <= 1.0
