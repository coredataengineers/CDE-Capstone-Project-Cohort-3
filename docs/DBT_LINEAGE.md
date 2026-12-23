# CDEBite — dbt data lineage

Data lineage shows where data comes from and which models use it. It helps us trace an incorrect result back to its source.

The diagram was built from the CDEBite dbt manifest (`target/manifest.json`, 23 December 2026). An arrow points from the input to the model that reads it. These arrows are dependencies, not foreign keys or one-to-many relationships.

## Editable diagram

[Open the Draw.io diagram](CDEBITE_DBT_LINEAGE.drawio) in diagrams.net. It has three pages:

1. Order and financial lineage.
2. Dimensions, history and order reports.
3. App sessions, GPS and metric dates.

Some models appear on multiple pages so the connections are easier to follow. They are not extra models.

## Model inventory

| Layer | Count |
|---|---:|
| Raw sources | 12 |
| Staging models | 12 |
| Intermediate models | 18 |
| Marts (facts, dimensions and reporting tables) | 13 |
| Snapshots | 2 |
| Total CDEBite models | 43 |
| Total CDEBite models and snapshots | 45 |

The diagram contains 55 distinct direct dependency arrows. It excludes package-owned models such as Elementary and does not draw individual data tests or semantic metrics.

## 1. From raw data to current records

Every source has a staging model and a current-record intermediate model.

| Source system | Raw dataset | Staging model | Current-record model |
|---|---|---|---|
| PostgreSQL | users | stg_users | int_users_current |
| PostgreSQL | restaurants | stg_restaurants | int_restaurants_current |
| PostgreSQL | couriers | stg_couriers | int_couriers_current |
| PostgreSQL | orders | stg_orders | int_orders_current |
| PostgreSQL | order_items | stg_order_items | int_order_items_current |
| PostgreSQL | payments | stg_payments | int_payments_current |
| Google Sheets | restaurant_commission_contracts | stg_restaurant_commission_contracts | int_restaurant_commission_contracts_current |
| Google Sheets | courier_shifts_incentives | stg_courier_shifts_incentives | int_courier_shifts_incentives_current |
| Google Sheets | support_refunds_disputes | stg_support_refunds_disputes | int_support_refunds_disputes_current |
| Google Sheets | marketing_campaigns_promos | stg_marketing_campaigns_promos | int_marketing_campaigns_promos_current |
| AWS S3 | app_events | stg_app_events | int_app_events_current |
| AWS S3 | driver_gps_pings | stg_driver_gps_pings | int_driver_gps_pings_current |

## 2. Intermediate business models

| Model | Direct inputs | Purpose |
|---|---|---|
| int_order_items_summary | int_order_items_current | Summarize order items |
| int_order_payments | int_payments_current | Summarize payments by order |
| int_support_refunds_enriched | int_support_refunds_disputes_current, int_orders_current | Match support tickets to orders |
| int_order_refunds | int_support_refunds_enriched | Summarize refunds by order |
| int_order_commissions | int_orders_current, int_restaurant_commission_contracts_current | Calculate restaurant commissions |
| int_order_courier_costs | int_orders_current, int_courier_shifts_incentives_current | Estimate courier costs |

## 3. Facts, dimensions and reports

| Model | Direct inputs | What it represents |
|---|---|---|
| fct_orders | int_orders_current, int_order_items_summary, int_order_payments, int_order_refunds, int_order_commissions, int_order_courier_costs | One row per order |
| fct_support_tickets | int_support_refunds_enriched | One row per support ticket |
| fct_driver_gps_pings | stg_driver_gps_pings, int_driver_gps_pings_current | One row per GPS ping |
| fct_app_sessions | stg_app_events, int_app_events_current | One row per app session |
| dim_users | int_users_current | One row per user |
| dim_restaurants | int_restaurants_current | One row per restaurant |
| dim_couriers | int_couriers_current | One row per courier |
| dim_campaigns | int_marketing_campaigns_promos_current | One row per campaign/promo identifier |
| dim_date | fct_orders | Dates found in the orders |
| dim_metric_date | None | Independently generated date table for time-based metrics |
| mart_daily_restaurant_performance | fct_orders, dim_restaurants | One row per restaurant per order date |
| mart_marketing_funnel | fct_app_sessions | One row per session date |
| mart_promo_performance | fct_orders | One row per promo code |

## 4. Historical records

| Snapshot | Direct input | Purpose |
|---|---|---|
| restaurant_snapshot | int_restaurants_current | Keep previous restaurant versions when attributes change |
| restaurant_commission_snapshot | int_restaurant_commission_contracts_current | Keep previous commission contract versions when attributes change |

These are slowly changing dimension type 2 (SCD2) snapshots.

## 5. Semantic metrics

The semantic layer defines 15 metrics across two semantic models: order metrics based on `fct_orders` and app funnel metrics based on `fct_app_sessions`. The generated `dim_metric_date` serves as the metric time spine.

The semantic layer is described here separately because the supplied manifest listing covers only model and snapshot dependencies. Its date associations are not direct SQL model dependency arrows.

## 6. How to inspect the lineage again

From the repository root:

```bash
cd dbt/cdebite
ls -lh target/manifest.json
uv run python - <<'PY'
import json
from pathlib import Path

manifest = json.loads(Path("target/manifest.json").read_text())

for node in manifest["nodes"].values():
    if node["package_name"] != "cdebite":
        continue
    if node["resource_type"] not in ("model", "snapshot"):
        continue
    print(f"\n{node['name']}")
    for parent in node.get("depends_on", {}).get("nodes", []):
        print(f"  <- {parent}")
PY
```

To view the graph in dbt documentation, generate and serve the docs using your existing dbt configuration and authorized Snowflake connection:

```bash
uv run dbt docs generate --profiles-dir .
uv run dbt docs serve --profiles-dir .
```

Use the lineage view to follow any model back to its inputs. The commands for extracting dependencies only read the local manifest; generating documentation may connect to Snowflake.
