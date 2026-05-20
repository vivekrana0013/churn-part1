# Monitoring Plan — D2C Churn Scoring API

**Service:** `/predict` and `/batch_predict` endpoints  
**Model:** GradientBoostingClassifier v1.0  
**Snapshot Date:** 2025-09-30  
**Owner:** Data & Analytics Team  

---

## 1. What to Monitor and Why

Deploying a model is not the end of the process — it is the beginning of an operational responsibility. This plan defines what the retention team and engineering team must track after deployment to ensure the API continues to produce reliable, fair, and business-aligned predictions.

---

## 2. API Health & Reliability

| Metric | Threshold | Frequency | Alert Action |
|---|---|---|---|
| API uptime (% requests returning 2xx/4xx) | > 99.5% | Real-time | Page on-call engineer |
| Response latency (p95) | < 500ms for `/predict` | Real-time | Alert if sustained > 2s |
| Error rate (5xx responses) | < 0.5% of requests | Real-time | Page on-call engineer |
| Invalid input rate (422 responses) | < 5% of requests | Daily | Alert CRM team if spike |

**Tool suggestions:** Prometheus + Grafana, AWS CloudWatch, or Datadog.

**Why it matters:** A slow or broken API means the CRM team works from stale or missing scores, leading to wrong retention prioritisation.

---

## 3. Prediction Distribution Monitoring

| Metric | What to Track | Frequency | Alert Threshold |
|---|---|---|---|
| Mean churn probability | Rolling 7-day mean across all scored customers | Weekly | Alert if shifts > ±10% from baseline (0.47) |
| % customers flagged as high-risk | Proportion with `risk_level = "high"` | Weekly | Alert if > 65% or < 25% |
| Predicted churn rate | `predicted_class = 1` / total scored | Weekly | Alert if shifts > ±15% from training churn rate |
| Risk level distribution | High / Medium / Low breakdown | Weekly | Alert if any bucket collapses to 0% |

**Why it matters:** If the predicted churn rate suddenly jumps to 80%, either customer behaviour has genuinely shifted (investigate) or a data pipeline bug is sending corrupted features (fix immediately).

**Baseline reference values (from training):**
- Mean churn probability: ~0.47
- High-risk (prob ≥ 0.65): ~35% of customers
- Medium-risk (0.35–0.65): ~30% of customers
- Low-risk (prob < 0.35): ~35% of customers

---

## 4. Feature Distribution Drift (Data Drift)

Feature drift occurs when the statistical distribution of input data changes from what the model was trained on. This can silently degrade model accuracy without any obvious error.

| Feature | Monitoring Method | Drift Signal |
|---|---|---|
| `recency_days` | Track weekly mean and 75th percentile | Alert if mean shifts > 20 days from training mean |
| `monetary_180d` | Track weekly median | Alert if median shifts > 15% |
| `sessions_30d` | Track weekly mean | Alert if mean drops below 2.0 or above 10.0 |
| `last_visit_days_ago` | Track weekly mean | Alert if mean increases > 5 days week-over-week |
| `ticket_count_90d` | Track weekly mean | Alert if mean > 2.0 (operational issue signal) |
| Categorical distributions | Compare weekly frequency of each category | Alert if any category proportion shifts > 10 pp |

**Statistical methods to use:**
- **Numeric features:** Population Stability Index (PSI > 0.2 = significant drift)
- **Categorical features:** Chi-squared test on frequency distributions
- **Simple baseline:** Track weekly means and percentiles in a dashboard

**Recommended tooling:** EvidentlyAI (open source), WhyLogs, or a simple pandas-based weekly comparison job.

---

## 5. Business Outcome Tracking

The ultimate measure of model quality is whether the retention actions it drives actually prevent churn.

| Metric | How to Measure | Frequency | Target |
|---|---|---|---|
| **Campaign save rate** | % of model-flagged customers who did NOT churn after receiving retention campaign | Per 60-day window | > 20% save rate vs. no-intervention baseline |
| **False negative rate (actual)** | % of confirmed churners who were NOT flagged by the model | Per 60-day window | < 15% |
| **ROC-AUC on fresh cohort** | Re-evaluate model on each new cohort's ground truth after the target window closes | Quarterly | > 0.80 |
| **Revenue recovered** | INR value of customers who were flagged, received outreach, and did not churn | Per 60-day window | Track and trend |
| **Campaign over-targeting rate** | % of campaign budget spent on non-churners (FP rate × campaign cost) | Per campaign | < 40% of total budget |

**How to implement:** After each 60-day window closes, join the model's predictions (logged at scoring time) against the actual order data to compute ground truth. Compare to model's predictions from that window.

---

## 6. Retraining Triggers

Retrain the model when any of the following conditions are met:

| Trigger | Condition |
|---|---|
| **Performance degradation** | ROC-AUC on a fresh cohort drops below 0.80 |
| **Recall degradation** | Actual false negative rate exceeds 20% on a fresh cohort |
| **Severe drift** | PSI > 0.25 on `recency_days` or `monetary_180d` |
| **Business change** | Major product line launch, pricing restructure, or new acquisition channel added |
| **Calendar trigger** | Minimum quarterly retraining regardless of other signals |
| **Seasonality event** | Retrain after major seasonal spike (e.g., Diwali, year-end) to prevent over-indexing on seasonal behaviour |

**Retraining process:**
1. Pull fresh data for the most recent 12–18 months
2. Use the same feature engineering pipeline from `churn_model.ipynb`
3. Re-evaluate on a held-out cohort before replacing the production model
4. Update `model.pkl` and `metrics.json`, and version both files (e.g., `model_v2_20260101.pkl`)
5. Run full test suite (`pytest tests/test_api.py`) before deploying new model

---

## 7. Logging Requirements

Every scoring request should be logged with:

```json
{
  "timestamp":        "2025-10-01T10:30:00Z",
  "customer_id":      "CUST00042",
  "churn_probability": 0.7823,
  "predicted_class":  1,
  "risk_level":       "high",
  "model_version":    "v1.0",
  "request_source":   "crm_tool"
}
```

Logs must be retained for at least 6 months to support:
- Post-hoc model evaluation
- Audit trails for retention decisions
- Debugging if predictions appear incorrect

---

## 8. Responsible Use Note

### How the API output SHOULD be used
- As **one input** in a retention decision, alongside segment context, support history, and campaign history
- To **prioritise** which customers receive proactive outreach when budget is limited
- To **size** retention campaign cohorts — e.g., "flag all customers above 0.65 probability this week"
- To **trigger** automated low-cost actions (cart abandonment emails, loyalty nudges) for medium-risk customers

### How the API output MUST NOT be used
- **Do not deny service** to customers with a high churn probability. A prediction of likely churn does not justify reducing product access, support priority, or delivery speed for that customer.
- **Do not use scores as a permanent label.** Churn probability changes with behaviour. A customer flagged as high-risk today may become a Champion in 60 days. Scores must be refreshed regularly.
- **Do not discriminate by demographic proxy.** `age_group`, `city_tier`, and `acquisition_channel` are used as predictive features but must not be used to offer different prices or service levels to different demographic groups.
- **Do not share raw scores externally.** Churn probability scores are internal operational tools. Do not expose them to customers, partners, or third parties.
- **Do not over-automate.** High-risk scores for high-value customers (> ₹5,000 monetary) should trigger a human review step, not a fully automated campaign. The business stakes are too high for a fully automated decision.
- **Do not ignore model uncertainty.** Customers near the threshold (0.25–0.40 probability) are in the model's uncertain zone. Do not treat a 0.31 score as definitively "not churning."

### Escalation Path
If the retention team believes the API is producing systematically wrong outputs (e.g., flagging an entire city tier incorrectly), escalate to the Data team immediately. Do not adjust individual scores manually — fix the root cause.
