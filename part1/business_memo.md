# Business Memo

**To:** Product, Marketing & Customer Success Leadership  
**From:** Data Analytics Team  
**Date:** September 30, 2025  
**Subject:** Data-Backed Findings Before the Retention Campaign Launch  

---

## Executive Summary

Before launching any retention campaign, our analysis of 2,400 customers across orders, support interactions, and web behaviour has surfaced five high-priority risk patterns that the company must address. Sending blanket discounts without acting on these root causes will burn budget with limited long-term impact.

---

## Finding 1 — Nearly Half the Customer Base Is at Risk

**47.0% of all 2,400 customers churned in the 60 days following the September 30 snapshot.** This is not a fringe problem — it is a structural retention failure. The churn rate is broadly similar across train (47.0%), validation (43.8%), and test (50.0%) splits, indicating the problem is stable and not a seasonal anomaly.

**Action required:** Retention must be treated as an always-on programme, not a quarterly campaign.

---

## Finding 2 — Recency Is the Strongest Early Warning Signal

The median days since last order is **125 days for churned customers vs. 32 days for retained customers.** A customer who has not ordered in the past 60–90 days is already showing strong churn signals. By the time they cross 120 days of inactivity, the probability of voluntary return drops significantly.

**Action required:** Build a real-time recency alert — flag any customer who reaches 45 days of inactivity for immediate outreach before they cross the 90-day threshold.

---

## Finding 3 — Digital Disengagement Precedes Churn

Churned customers average **4.0 web/app sessions in the last 30 days vs. 6.7 for retained customers.** More strikingly, churned customers last visited the site an average of **26.6 days ago**, compared to only **9.8 days** for non-churned customers. Customers who abandon their cart without purchasing are exhibiting a measurable warning sign.

**Action required:** Trigger automated cart abandonment flows and re-engagement nudges when a previously active customer shows zero sessions for 14+ consecutive days.

---

## Finding 4 — Non-Enrolled Loyalty Customers Churn at a Disproportionate Rate

**57.75% of our customer base (1,386 customers) has never enrolled in the loyalty programme.** Customers not enrolled in any loyalty tier churn at **48.3%**. This is the single largest addressable segment. The company is spending on acquisition without a mechanism to retain the majority of the users it acquires.

**Action required:** Introduce a frictionless, zero-threshold loyalty onboarding step at first order confirmation. Even a "starter" tier with minimal perks can reduce this gap.

---

## Finding 5 — Google Search & Instagram Customers Churn at the Highest Rate

Customers acquired via **Google Search (50.4%)** and **Instagram (49.9%)** churn at the highest rates among all acquisition channels. In contrast, **Organic (39.8%)** and **Referral (42.2%)** customers show meaningfully better retention. This suggests paid acquisition is bringing in price-sensitive or low-intent customers who are not converting to loyal buyers.

**Action required:** The marketing team should re-evaluate CAC-to-LTV ratios for paid channels. Budget should shift toward referral and community-driven acquisition, which produces customers with stronger long-term retention.

---

## What Must Be Investigated Before Campaign Launch

1. **Root-cause of high-ticket issue types:** Customers raising `product_reaction` and `wrong_item` tickets churn at the highest rates (44.8% and 44.6% respectively). Are these fulfilment errors or product quality issues? The answer changes whether the fix is operational or product-driven.

2. **Effectiveness of past campaigns:** Customers who received a `welcome_offer` campaign still churn at nearly the same rate as those who received nothing. Campaign ROI must be measured before the next round of budget allocation.

3. **Discount dependency risk:** Customers with higher average discount percentages do not show significantly lower churn rates. The company may be training a segment of discount-sensitive customers who will not buy at full price. This segment needs a different strategy, not a larger discount.

4. **Newly acquired customers:** Customers who signed up within the last 60–90 days have had fewer interactions and limited purchase history. A separate early-lifecycle retention track (week-1 welcome, week-4 education, day-60 loyalty nudge) should be designed before the general campaign launches.

---

## Conclusion

The data shows that churn is driven by **inactivity signals, weak loyalty infrastructure, and channel-level acquisition mismatches** — not simply price sensitivity. A successful retention campaign must target the right customers (early-stage inactive, non-enrolled) through the right channels (web re-engagement, loyalty onboarding) with the right message (brand value, product education) before reaching for discounts.

We recommend prioritising the **45-day inactivity cohort** and the **non-loyalty-enrolled segment** as the first two targets for the upcoming campaign.
