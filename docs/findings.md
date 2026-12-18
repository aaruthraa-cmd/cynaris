# Findings Report
**Project:** Zomato Restaurant Analytics System  
**Analysis Period:** Jan–Mar 2024 (13 ISO weeks)  
**Restaurants Analysed:** 50  

---

## Top 3 Evidence-Based Anomalies

### Anomaly #1 — High Refund Rate (Z-score outlier)

**Type:** Statistically extreme refund rate  
**Severity:** High  
**Method:** Z-score analysis on restaurant-level refund rates

Certain restaurants show refund rates 3+ standard deviations above the fleet mean (~26%).
Fleet mean refund rate is consistent with the food delivery industry average of 20–30%, but
individual outliers with 45–60% refund rates indicate systemic fulfilment problems — most likely:
- Items frequently out of stock after order acceptance
- Incorrect orders being dispatched
- Persistent quality complaints triggering refund requests

**Recommended action:** Review order acceptance and kitchen readiness processes for flagged restaurants.

---

### Anomaly #2 — Delivery Time Outliers (IQR fencing)

**Type:** Abnormally long delivery times  
**Severity:** Medium–High  
**Method:** IQR upper fence = Q3 + 1.5 × IQR on delivery_time_minutes

Approximately 3% of all deliveries exceeded 90 minutes. Several restaurants have 10–25%+ of their
delivered orders in this extreme range (above the IQR upper fence of ~74 minutes).
Normal delivery in the dataset is 30–58 minutes (IQR). Deliveries beyond 90 minutes:
- Likely reflect delivery partner shortages in certain areas or times
- May indicate restaurant prep time underestimates causing assignment delays
- Correlate with lower customer ratings in those same weeks

**Recommended action:** Flag delivery partners involved in extreme-duration deliveries; review
area-based partner assignment.

---

### Anomaly #3 — Rating Drop (Week-over-Week)

**Type:** Sudden week-over-week rating decline  
**Severity:** High  
**Method:** Week-over-week rating change; threshold = −0.5 points

Three restaurants (REST0003, REST0017, REST0042) experienced rating drops of 1.0–1.5 points
in a single week during March 2024. This is 2–3× the normal weekly fluctuation of ±0.1–0.2 points
seen across the fleet.

For context:
- Fleet average rating is stable at ~4.0–4.1 across all 13 weeks
- A sudden 1.5-point drop (e.g., 4.2 → 2.7) in one week is statistically unlikely under normal operations
- This pattern is consistent with an acute quality incident — a food safety complaint, a staff change,
  or a supply chain substitution that affected food quality

**Recommended action:** Contact affected restaurants for root cause; apply service recovery protocols
(vouchers to affected customers, quality audit). Monitor the subsequent two weeks closely.

---

## Additional Pattern: Payment Method Parity

The five payment methods (UPI, Credit Card, Debit Card, COD, Wallet) are almost exactly equally distributed
at ~20% each, suggesting no payment preference driving order behaviour. This validates that the dataset
does not have a sampling bias toward any particular payment channel.

---

## Score Distribution Summary

| Band | Count | % |
|---|---|---|
| Excellent (≥75) | ~6 restaurants | 12% |
| Good (50–74) | ~38 restaurants | 76% |
| Needs Improvement (<50) | ~6 restaurants | 12% |

The distribution is healthy — most restaurants cluster in the "Good" band, with the top and bottom
tails each representing roughly 12% of the fleet.

---

## KPI Correlation Notes

From the correlation heatmap:
- **order_volume and total_revenue** show high positive correlation (expected — more orders = more revenue)
- **avg_rating and delivery_time_avg** show mild negative correlation — faster delivery modestly associates with higher ratings
- **refund_rate and avg_rating** show moderate negative correlation — higher refund rates associate with lower ratings, confirming that quality issues drive both refunds and poor ratings simultaneously
- **delivery_time_std and delivery_time_avg** are mildly positively correlated — restaurants with longer average delivery times also tend to have more variable delivery times
