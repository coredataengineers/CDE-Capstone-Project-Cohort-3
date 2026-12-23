# CDEBite — dimensional model

Open the [editable dimensional model](CDEBITE_DIMENSIONAL_MODEL.drawio) in Draw.io. Page 1 shows facts and dimensions. Page 2 shows reporting marts and the business metrics.

A **fact** records something that happened, such as an order or GPS ping. A **dimension** describes something, such as a customer or restaurant. **Grain** means what one row represents.

The warehouse contains several fact tables, not just one star. The orders fact has a star-like structure; the other facts record different business activities. Together they form a multi-fact dimensional model.

## Facts

| Table | One row represents | Tested unique, non-null key | Historical rows |
|---|---|---|---:|
| fct_orders | One order | order_id | 15,500 |
| fct_app_sessions | One app session | session_id | 15,500 |
| fct_driver_gps_pings | One unique GPS ping | ping_id | 79,241 |
| fct_support_tickets | One support ticket | ticket_id | 662 |

The orders fact combines order details with summarized items, payments, refunds, commissions and courier costs. These are combined at order level rather than keeping a separate row for each item or payment attempt. This helps prevent orders from being counted more than once.

GPS and app sessions use incremental models. The other two facts are table models. The counts are the observed validation baseline, not fixed limits.

## Dimensions

| Table | One row represents | Tested unique, non-null key | Purpose |
|---|---|---|---|
| dim_users | One user | user_id | Understand customers |
| dim_restaurants | One restaurant | restaurant_id | Describe restaurants and cuisines |
| dim_couriers | One courier | courier_id | Describe couriers and vehicle types |
| dim_date | One observed order date | date_day | Group orders by calendar date |
| dim_campaigns | One campaign/promo record | campaign_promo_id | Describe promotional offers |
| dim_metric_date | One calendar date in the metric date list | date_day | Support date-based MetricFlow queries |

The normal date dimension is built from the orders fact. The metric date dimension is a separate date list (time spine) for the semantic layer. They have different jobs.

## Matching fields for analysis

| Fact | Dimension or related fact | Matching column |
|---|---|---|
| fct_orders | dim_users | user_id |
| fct_orders | dim_restaurants | restaurant_id |
| fct_orders | dim_couriers | courier_id |
| fct_orders | dim_date | order_date = date_day |
| fct_driver_gps_pings | dim_couriers | courier_id |
| fct_driver_gps_pings | fct_orders | order_id |
| fct_support_tickets | fct_orders | order_id |
| fct_orders | dim_campaigns | promo_code (check dates and matching rows first) |

These are matching fields for analysis, not declared foreign key constraints in Snowflake. The supplied dbt tests establish unique non-null keys, but the displayed test definitions do not establish all relationships. The dashed lines in the diagram indicate possible analytical joins, not a guarantee that every row matches.

The session fact does not contain user_id, restaurant_id or order_id, so the diagram does not connect it to those dimensions. It has its own session date and can be queried by time through the semantic layer.

Do not join detailed GPS or support facts directly to orders when summing order amounts. One order can have several pings or support tickets, so the same order amount may be repeated. Summarize them to order level before joining. Support tickets with unmatched orders are retained and flagged. Promo codes are not demonstrated to be unique in dim_campaigns; use date and business rules before joining.

## Reporting marts

| Model | One row represents | Key checked by dbt | Reads from |
|---|---|---|---|
| mart_daily_restaurant_performance | One restaurant on one order date | order_date + restaurant_id | fct_orders, dim_restaurants |
| mart_marketing_funnel | One session date | session_date | fct_app_sessions |
| mart_promo_performance | One promo code | promo_code | fct_orders |

Reporting marts summarize data so it is easier to answer business questions. The daily restaurant mart uses a left join to the restaurant dimension. The other two reporting marts read their corresponding facts. The daily restaurant mart has a combined-column uniqueness test rather than a separately tested primary key on each column.

## Semantic layer

MetricFlow reads the metric definitions on the orders and app sessions facts. The orders fact defines 11 metrics; the session fact defines four. The date list supports grouping metrics by time.

The metric definitions include order counts, cancellation rate, delivery completion rate, successful EUR payments, average delivered order value, average delivery minutes, estimated contribution and coverage, app session counts and app conversion rate.

The contribution estimate is available only where the required cost information could be matched. It is not a complete profit measure.

## Scope

The diagrams are based on the Snowflake column inspection, model descriptions, dbt test YAML and model reference output supplied on 23 December 2026. They describe the analytical design. Full source-to-model dependencies will be documented separately in the dbt lineage.
