# CDEBite — Business KPI Validation

**Validation date:** 23 December 2026

**Warehouse:** CDEBITE_DB, Snowflake

## Purpose and method

CDEBite defines 15 metrics across the order and app-session semantic models. To independently check these calculations, the same business definitions were expressed in SQL and executed against the warehouse facts, without relying on the semantic layer to generate the queries.

This checks calculations on the modeled facts, not the correctness of every upstream source record. The results below are from the supplied Snowflake output, and the available previously recorded benchmark values are shown separately. Twelve metrics agree with those benchmarks at the displayed precision. Three metrics returned successfully in SQL but their earlier MetricFlow numeric outputs were not supplied for direct comparison in this validation record.

## 1. Order metrics

| Metric | Snowflake SQL result | Previously recorded benchmark | Reconciliation |
|---|---:|---:|---|
| total_orders | 15,500 | 15,500 | Match |
| delivered_orders | 12,402 | 12,402 | Match |
| cancelled_orders | 1,098 | 1,098 | Match |
| successful_payments_eur | €1,104,276.18 | €1,104,276.18 | Match |
| average_delivered_order_value | 76.38 | Not available | SQL result recorded |
| average_delivery_minutes | 47.86 min | Not available | SQL result recorded |
| estimated_matched_contribution | -103,387.31 | Not available | SQL result recorded |
| orders_with_contribution | 2,261 | 2,261 | Match |
| cancellation_rate | 7.08% | 7.08% | Match |
| delivery_completion_rate | 80.01% | 80.01% | Match |
| contribution_coverage | 18.23% | 18.23% | Match |

The order amounts are interpreted in the EUR business context of the supplied dataset. Only the successful-payments metric explicitly applies a single-currency EUR filter. Ratios are displayed as percentages, rather than decimal fractions.

## 2. App funnel metrics

| Metric | Snowflake SQL result | Previously recorded benchmark | Reconciliation |
|---|---:|---:|---|
| total_app_sessions | 15,500 | 15,500 | Match |
| app_open_sessions | 15,495 | 15,495 | Match |
| converted_sessions | 15,495 | 15,495 | Match |
| app_conversion_rate | 100.00% | 100.00% | Match |

## 3. Business interpretation and recommendations

### Order completion and delivery

- 12,402 of 15,500 orders are delivered (80.01%).
- 1,098 orders are cancelled (7.08%). The remaining 2,000 orders are in other statuses (12.90%, rounded).
- The average modeled delivered order value is 76.38 and the average delivery duration is 47.86 minutes.

Recommendation: Analyze preparation and transit durations separately by restaurant, city, and time of day using the order and restaurant performance marts. Investigate cancellation reasons where reliable supporting data is available. No delivery-time SLA was supplied; the average alone does not establish whether deliveries are late.

### Payments and order contribution

- Successful payments total EUR 1,104,276.18. Successful payments are not the same as company revenue or profit.
- Estimated contribution before peak bonuses totals -103,387.31, across 2,261 orders with usable estimates.
- Average estimated contribution among these orders is approximately -45.73 per order.
- Contribution coverage is 18.23% of delivered orders. The other 10,141 delivered orders (81.77%) do not have an estimate under the current metric.
- The negative result is a signal to investigate, not proof that the whole business operates at a loss. The estimate excludes potential peak bonuses and does not establish actual net profit.

Recommendation: Improve courier shift and order matching coverage and confirm cost allocation assumptions. Compare the estimates with actual payroll, commissions and refunds before making profitability decisions. Report coverage alongside the contribution metric.

### Marketing and funnel

- 15,495 of 15,500 sessions are flagged as having opened the app.
- The modeled funnel has 15,495 converted sessions, producing a reported 100% conversion rate using app-open sessions as the denominator.
- Five sessions are not flagged as opened.
- The unusually high conversion rate warrants investigation. It may reflect dataset coverage, event collection or the modeled funnel rules; the cause is not established.

Recommendation: Inspect missing app-open events, session-level funnel ordering, and whether abandoned sessions are represented. Validate promo effectiveness by comparing first and repeat order usage; the current results alone do not establish a causal marketing impact.

### Data reliability

Two previously observed limitations should be considered when interpreting business results:

- Raw GPS records: 80,073; current GPS fact records: 79,241 distinct pings. The additional 832 raw versions are not counted as extra unique pings.
- Of 662 support records, 220 have unmatched order IDs. Retain and flag these records; do not silently allocate their refunds to existing orders.

## 4. Reproduce the validation

Run the following read-only queries using an authorized Snowflake role with SELECT access to the marts. These queries reproduce the independent SQL validation performed on 23 December 2026.

### Order metrics

```sql
SELECT
    COUNT(order_id) AS total_orders,
    SUM(IFF(is_delivered, 1, 0)) AS delivered_orders,
    SUM(IFF(is_cancelled, 1, 0)) AS cancelled_orders,
    ROUND(SUM(
        CASE
            WHEN currency = 'EUR' AND currency_count = 1
            THEN successful_payment_amount
        END
    ), 2) AS successful_payments_eur,
    ROUND(AVG(
        CASE WHEN is_delivered THEN total_amount END
    ), 2) AS average_delivered_order_value,
    ROUND(AVG(
        CASE WHEN is_delivered THEN total_delivery_minutes END
    ), 2) AS average_delivery_minutes,
    ROUND(SUM(
        estimated_contribution_before_peak_bonus
    ), 2) AS estimated_matched_contribution,
    COUNT(
        estimated_contribution_before_peak_bonus
    ) AS orders_with_contribution,
    ROUND(
        100.0 * SUM(IFF(is_cancelled, 1, 0))
        / NULLIF(COUNT(order_id), 0), 2
    ) AS cancellation_rate_pct,
    ROUND(
        100.0 * SUM(IFF(is_delivered, 1, 0))
        / NULLIF(COUNT(order_id), 0), 2
    ) AS delivery_completion_rate_pct,
    ROUND(
        100.0 * COUNT(estimated_contribution_before_peak_bonus)
        / NULLIF(SUM(IFF(is_delivered, 1, 0)), 0), 2
    ) AS contribution_coverage_pct
FROM CDEBITE_DB.MARTS.FCT_ORDERS;
```

### App metrics

```sql
SELECT
    COUNT(session_id) AS total_app_sessions,
    SUM(IFF(opened_app, 1, 0)) AS app_open_sessions,
    SUM(IFF(completed_funnel, 1, 0)) AS converted_sessions,
    ROUND(
        100.0 * SUM(IFF(completed_funnel, 1, 0))
        / NULLIF(SUM(IFF(opened_app, 1, 0)), 0), 2
    ) AS app_conversion_rate_pct
FROM CDEBITE_DB.MARTS.FCT_APP_SESSIONS;
```

For complete cross-engine reconciliation, run the same 15 metrics through the configured MetricFlow environment. Compare numeric values at the same decimal precision and multiply ratios by 100 when comparing to the displayed percentages. Confirm the earlier numeric outputs for the three metrics marked "SQL result recorded" rather than assuming a cross-engine match.

## 5. Validation summary

- SQL results obtained: 15/15 metrics.
- Agreement with available recorded benchmarks: 12/12.
- Remaining independent cross-engine comparisons: 3.
- Business data limitations: low contribution coverage, unusually high observed conversion, unmatched support orders and repeated GPS versions.

The platform makes these results and limitations visible for investigation. Validating a calculation does not automatically establish that its source data is complete or representative.

Related documentation: [Data dictionary](DATA_DICTIONARY.md) and [dbt lineage](DBT_LINEAGE.md).
