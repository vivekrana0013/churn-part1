"""
D2C Customer Churn Scoring API
Part 4 — FastAPI Churn Scoring Service

Endpoints:
  GET  /health          — liveness check
  POST /predict         — single customer churn score
  POST /batch_predict   — multiple customers churn scores
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator, model_validator
from typing import List, Optional, Annotated
import pickle
import numpy as np
import os

# ── Load model artifact ────────────────────────────────────────────────────
MODEL_PATH = os.getenv("MODEL_PATH", "../model.pkl")

try:
    with open(MODEL_PATH, "rb") as f:
        _artifact = pickle.load(f)
    _model        = _artifact["model"]
    _le_dict      = _artifact["le_dict"]
    _feature_cols = _artifact["feature_cols"]
    _threshold    = _artifact["threshold"]
    _cat_cols     = _artifact["cat_cols"]
    _model_loaded = True
    _load_error   = None
except Exception as e:
    _model_loaded = False
    _load_error   = str(e)

# ── FastAPI app ────────────────────────────────────────────────────────────
app = FastAPI(
    title="D2C Churn Scoring API",
    description=(
        "Internal CRM service for predicting 60-day customer churn risk. "
        "Use predictions to prioritise retention outreach — not to deny service."
    ),
    version="1.0.0",
)

# ── Pydantic schemas ───────────────────────────────────────────────────────

VALID_CITY_TIERS       = {"Tier 1", "Tier 2", "Tier 3"}
VALID_AGE_GROUPS       = {"18-24", "25-34", "35-44", "45+"}
VALID_CONSENT          = {"Yes", "No"}
VALID_CHANNELS         = {"Google Search", "Instagram", "Influencer", "Referral", "Marketplace", "Organic"}
VALID_LOYALTY          = {"Silver", "Gold", "Platinum", "Not Enrolled"}
VALID_CATEGORIES       = {"Skin Care", "Hair Care", "Makeup", "Fragrance", "Wellness", "Baby Care"}


class CustomerFeatures(BaseModel):
    """Feature payload for one customer. All values must reflect state on or before the snapshot date."""

    customer_id: Optional[str] = None

    # RFM & order behaviour
    recency_days:             int   = Field(..., ge=0,   le=3650)
    frequency_180d:           int   = Field(..., ge=0,   le=500)
    monetary_180d:            float = Field(..., ge=0.0)
    return_rate_180d:         float = Field(..., ge=0.0, le=1.0)
    avg_discount_pct_180d:    float = Field(..., ge=0.0, le=1.0)
    avg_rating_180d:          float = Field(..., ge=1.0, le=5.0)
    category_diversity_180d:  int   = Field(..., ge=1,   le=10)

    # Support
    ticket_count_90d:         int   = Field(..., ge=0, le=50)
    negative_ticket_rate_90d: float = Field(..., ge=0.0, le=1.0)
    avg_resolution_hours_90d: float = Field(..., ge=0.0)

    # Tenure
    days_since_signup:        int   = Field(..., ge=0, le=3650)

    # Web / app activity (last 30 days)
    sessions_30d:             int   = Field(..., ge=0, le=500)
    product_views_30d:        int   = Field(..., ge=0, le=1000)
    cart_adds_30d:            int   = Field(..., ge=0, le=200)
    wishlist_adds_30d:        int   = Field(..., ge=0, le=200)
    abandoned_carts_30d:      int   = Field(..., ge=0, le=200)
    email_opens_30d:          int   = Field(..., ge=0, le=200)
    campaign_clicks_30d:      int   = Field(..., ge=0, le=200)
    last_visit_days_ago:      int   = Field(..., ge=0, le=3650)

    # Customer profile (categorical)
    city_tier:           str = Field(...)
    age_group:           str = Field(...)
    acquisition_channel: str = Field(...)
    loyalty_tier:        str = Field(...)
    preferred_category:  str = Field(...)
    marketing_consent:   str = Field(...)

    @field_validator("city_tier")
    @classmethod
    def validate_city_tier(cls, v):
        if v not in VALID_CITY_TIERS:
            raise ValueError(f"city_tier must be one of {VALID_CITY_TIERS}")
        return v

    @field_validator("age_group")
    @classmethod
    def validate_age_group(cls, v):
        if v not in VALID_AGE_GROUPS:
            raise ValueError(f"age_group must be one of {VALID_AGE_GROUPS}")
        return v

    @field_validator("marketing_consent")
    @classmethod
    def validate_marketing_consent(cls, v):
        if v not in VALID_CONSENT:
            raise ValueError(f"marketing_consent must be one of {VALID_CONSENT}")
        return v

    @field_validator("acquisition_channel")
    @classmethod
    def validate_acquisition_channel(cls, v):
        if v not in VALID_CHANNELS:
            raise ValueError(f"acquisition_channel must be one of {VALID_CHANNELS}")
        return v

    @field_validator("loyalty_tier")
    @classmethod
    def validate_loyalty_tier(cls, v):
        if v not in VALID_LOYALTY:
            raise ValueError(f"loyalty_tier must be one of {VALID_LOYALTY}")
        return v

    @field_validator("preferred_category")
    @classmethod
    def validate_preferred_category(cls, v):
        if v not in VALID_CATEGORIES:
            raise ValueError(f"preferred_category must be one of {VALID_CATEGORIES}")
        return v


class ChurnPrediction(BaseModel):
    customer_id:       Optional[str]
    churn_probability: float
    predicted_class:   int
    risk_level:        str
    risk_explanation:  str


class BatchPredictRequest(BaseModel):
    customers: List[CustomerFeatures] = Field(..., min_length=1, max_length=500)


class BatchPredictResponse(BaseModel):
    predictions:  List[ChurnPrediction]
    total:        int
    high_risk:    int
    medium_risk:  int
    low_risk:     int


# ── Helper functions ───────────────────────────────────────────────────────

def _encode_features(customer: CustomerFeatures) -> np.ndarray:
    """Convert a CustomerFeatures object into a model-ready numpy array."""
    row = {
        "recency_days":             customer.recency_days,
        "frequency_180d":           customer.frequency_180d,
        "monetary_180d":            customer.monetary_180d,
        "return_rate_180d":         customer.return_rate_180d,
        "avg_discount_pct_180d":    customer.avg_discount_pct_180d,
        "avg_rating_180d":          customer.avg_rating_180d,
        "category_diversity_180d":  customer.category_diversity_180d,
        "ticket_count_90d":         customer.ticket_count_90d,
        "negative_ticket_rate_90d": customer.negative_ticket_rate_90d,
        "avg_resolution_hours_90d": customer.avg_resolution_hours_90d,
        "days_since_signup":        customer.days_since_signup,
        "sessions_30d":             customer.sessions_30d,
        "product_views_30d":        customer.product_views_30d,
        "cart_adds_30d":            customer.cart_adds_30d,
        "wishlist_adds_30d":        customer.wishlist_adds_30d,
        "abandoned_carts_30d":      customer.abandoned_carts_30d,
        "email_opens_30d":          customer.email_opens_30d,
        "campaign_clicks_30d":      customer.campaign_clicks_30d,
        "last_visit_days_ago":      customer.last_visit_days_ago,
        "city_tier":                customer.city_tier,
        "age_group":                customer.age_group,
        "acquisition_channel":      customer.acquisition_channel,
        "loyalty_tier":             customer.loyalty_tier,
        "preferred_category":       customer.preferred_category,
        "marketing_consent":        customer.marketing_consent,
    }
    for col in _cat_cols:
        le  = _le_dict[col]
        val = row[col]
        row[col] = int(le.transform([val])[0]) if val in le.classes_ else 0

    return np.array([row[col] for col in _feature_cols], dtype=float).reshape(1, -1)


def _build_explanation(customer: CustomerFeatures, prob: float) -> str:
    """Generate a plain-English risk explanation based on key feature values."""
    signals = []
    if customer.recency_days > 90:
        signals.append(f"no purchase in {customer.recency_days} days")
    if customer.last_visit_days_ago > 20:
        signals.append(f"last site visit {customer.last_visit_days_ago} days ago")
    if customer.sessions_30d <= 1:
        signals.append("very low web engagement (≤1 session in 30 days)")
    if customer.ticket_count_90d >= 3:
        signals.append(f"{customer.ticket_count_90d} support tickets in 90 days")
    if customer.negative_ticket_rate_90d > 0.5:
        signals.append("majority of support tickets have negative sentiment")
    if customer.return_rate_180d > 0.3:
        signals.append(f"high return rate ({customer.return_rate_180d:.0%})")
    if customer.avg_discount_pct_180d > 0.4:
        signals.append(f"heavy discount usage ({customer.avg_discount_pct_180d:.0%} avg)")
    if customer.frequency_180d == 0:
        signals.append("no orders in the last 180 days")
    if customer.loyalty_tier == "Not Enrolled":
        signals.append("not enrolled in loyalty programme")

    if not signals:
        return ("Customer shows strong engagement signals — low churn risk."
                if prob < 0.35 else
                "Borderline profile; monitor for inactivity over the next 30 days.")
    return "Risk indicators: " + "; ".join(signals) + "."


def _risk_level(prob: float) -> str:
    if prob >= 0.65:
        return "high"
    elif prob >= 0.35:
        return "medium"
    return "low"


def _predict_one(customer: CustomerFeatures) -> ChurnPrediction:
    features = _encode_features(customer)
    prob     = float(_model.predict_proba(features)[0, 1])
    pred     = int(prob >= _threshold)
    return ChurnPrediction(
        customer_id=customer.customer_id,
        churn_probability=round(prob, 4),
        predicted_class=pred,
        risk_level=_risk_level(prob),
        risk_explanation=_build_explanation(customer, prob),
    )


# ── Endpoints ──────────────────────────────────────────────────────────────

@app.get("/health", tags=["Health"])
def health_check():
    """Liveness check — confirms the API and model are ready."""
    if not _model_loaded:
        raise HTTPException(status_code=503, detail=f"Model not loaded: {_load_error}")
    return {
        "status":    "ok",
        "model":     "GradientBoostingClassifier",
        "threshold": _threshold,
        "features":  len(_feature_cols),
    }


@app.post("/predict", response_model=ChurnPrediction, tags=["Scoring"])
def predict(customer: CustomerFeatures):
    """
    Predict churn risk for a **single customer**.

    Returns:
    - `churn_probability` — float 0.0–1.0
    - `predicted_class`   — 1 (churn) or 0 (retained)
    - `risk_level`        — low / medium / high
    - `risk_explanation`  — plain-English explanation of key risk drivers
    """
    if not _model_loaded:
        raise HTTPException(status_code=503, detail="Model not loaded.")
    try:
        return _predict_one(customer)
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Prediction error: {str(e)}")


@app.post("/batch_predict", response_model=BatchPredictResponse, tags=["Scoring"])
def batch_predict(request: BatchPredictRequest):
    """
    Predict churn risk for a **batch of customers** (1–500 per request).

    Returns individual predictions plus a summary count by risk level.
    """
    if not _model_loaded:
        raise HTTPException(status_code=503, detail="Model not loaded.")
    try:
        predictions = [_predict_one(c) for c in request.customers]
        risk_counts = {"high": 0, "medium": 0, "low": 0}
        for p in predictions:
            risk_counts[p.risk_level] += 1
        return BatchPredictResponse(
            predictions=predictions,
            total=len(predictions),
            high_risk=risk_counts["high"],
            medium_risk=risk_counts["medium"],
            low_risk=risk_counts["low"],
        )
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Batch prediction error: {str(e)}")
