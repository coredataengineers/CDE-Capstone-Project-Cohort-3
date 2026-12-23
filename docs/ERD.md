# CDEBite — entity relationship diagrams

The editable [Draw.io diagrams](CDEBITE_ERD.drawio) contain two pages: the PostgreSQL physical ERD and the cross-source logical ERD. They are based on the original database constraint and column inspection and the Snowflake RAW column inspection on 23 December 2026.

## 1. PostgreSQL physical ERD

Schema: `cde_capstone_project`.

```mermaid
erDiagram
    direction LR
    USERS ||--o{ ORDERS : places
    RESTAURANTS ||--o{ ORDERS : receives
    COURIERS |o--o{ ORDERS : delivers
    ORDERS ||--o{ ORDER_ITEMS : contains
    ORDERS ||--o{ PAYMENTS : has
```

The database contains six primary keys, five foreign keys and one additional unique constraint on users.email. All six primary key columns are UUIDs and not nullable. The Draw.io page includes all original column names, data types and nullability. `varchar`, `char` and `timestamptz` are abbreviated type names.

| Foreign key | Referenced key | Constraint name | Child may omit parent? |
|---|---|---|---|
| orders.user_id | users.user_id | orders_user_id_fkey | No |
| orders.restaurant_id | restaurants.restaurant_id | orders_restaurant_id_fkey | No |
| orders.courier_id | couriers.courier_id | orders_courier_id_fkey | Yes |
| order_items.order_id | orders.order_id | order_items_order_id_fkey | No |
| payments.order_id | orders.order_id | payments_order_id_fkey | No |

The foreign keys do not require a parent to have any children. Each parent may have zero or many child rows because the foreign key columns are not declared unique. A non-null child foreign key references exactly one parent. A nullable courier ID allows an order to have zero or one assigned courier.

## 2. Unified source-level logical ERD

This page combines the six PostgreSQL entities with the two AWS S3 event datasets and four Google Sheets business datasets. It focuses on relationship identifiers, not every source attribute.

| Dataset | Source | Record identifier |
|---|---|---|
| users | PostgreSQL | user_id |
| restaurants | PostgreSQL | restaurant_id |
| couriers | PostgreSQL | courier_id |
| orders | PostgreSQL | order_id |
| order_items | PostgreSQL | order_item_id |
| payments | PostgreSQL | payment_id |
| app_events | AWS S3 | event_id |
| driver_gps_pings | AWS S3 | ping_id |
| restaurant_commission_contracts | Google Sheets | contract_id |
| courier_shifts_incentives | Google Sheets | shift_id |
| support_refunds_disputes | Google Sheets | ticket_id |
| marketing_campaigns_promos | Google Sheets | campaign_promo_id |

Identifiers for S3 and Sheets are logical record identifiers, not database-declared primary keys. They are not necessarily unique in the RAW landing tables.

### Cross-source relationships

| Dataset | Matching entity | Shared identifier |
|---|---|---|
| app_events | users | user_id |
| app_events | restaurants | restaurant_id |
| app_events | orders | order_id |
| driver_gps_pings | couriers | courier_id |
| driver_gps_pings | orders | order_id |
| restaurant_commission_contracts | restaurants | restaurant_id |
| courier_shifts_incentives | couriers | courier_id |
| support_refunds_disputes | orders | order_id |
| marketing_campaigns_promos | orders | promo_code |
| marketing_campaigns_promos | app_events | promo_code |

Dashed links indicate logical matching fields, not enforced foreign keys. Their optionality and cardinality are intentionally unspecified because the column lists alone do not establish these properties. They also do not prove that every listed logical match is implemented as a dbt join.

### Known source limitations

- The RAW GPS dataset contained 80,073 rows and 79,241 distinct ping IDs. The 832 extra versions are preserved in RAW and deduplicated downstream.
- Support data contains 220 tickets with no matched order. These are retained and flagged; no fictitious order relationship is added.
- Promo-code matching requires validation of code uniqueness, date validity and relevant business rules. It is not shown as a unique PK/FK relationship.
- Restaurant commissions and courier shifts are time-dependent. The appropriate record for an order is determined using the relevant effective or shift periods and business rules; a shared ID alone may produce multiple matches.
- The source does not contain a separate session entity or product/menu table in the inspected datasets, so neither is invented in this ERD.

The dimensional model, marts and dbt lineage are documented separately. These diagrams represent source entities, not the warehouse's fact/dimension design.
