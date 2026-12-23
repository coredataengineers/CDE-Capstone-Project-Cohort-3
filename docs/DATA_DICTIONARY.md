# CDEBite — Data Dictionary

**Platform:** CDEBite Food Delivery Unified Data Platform
**Warehouse:** Snowflake / CDEBITE_DB
**Metadata captured:** 23 December 2026

This document explains what each business table or view contains, what one row represents (its **grain**), and what each column means. It covers the 12 raw sources, all 43 CDEBite dbt models and both snapshots. Internal Elementary tables and the CONTROL schema are outside this business dictionary.

## How to use this document

- **Type** and **Nullable** are taken directly from the supplied Snowflake information-schema export. TEXT lengths and NUMBER precision/scale are preserved.
- **Nullable = YES** means the warehouse column allows NULL. It does not mean that the data actually contains NULL or that a dbt not-null test allows it. The export reports 828 nullable and 3 non-nullable column entries.
- **Grain key** identifies the intended row in the modeled dataset. It is not a claim that Snowflake enforces a primary-key constraint. Raw and staging source identifiers may repeat.
- **Logical match** marks a shared business field used to relate datasets; it is not an enforced foreign key or proof that a direct dbt join exists. Promo codes are not guaranteed unique. Use campaign dates and applicable rules where required.
- The export contained no column comments. Plain-English descriptions below are authored from the known project design, source schema, model names and metric configuration; exact SQL expressions, timestamp conventions, and edge cases should be confirmed in the dbt SQL before using these descriptions as formal data contracts.
- No customer names, emails, phone numbers, payment references or coordinates are included as data values. Access to those fields should be restricted appropriately.

## Coverage

| Schema | Objects | Columns |
|---|---:|---:|
| [RAW](#raw) | 12 | 186 |
| [STAGING](#staging) | 12 | 200 |
| [INTERMEDIATE](#intermediate) | 18 | 255 |
| [SNAPSHOTS](#snapshots) | 2 | 42 |
| [MARTS](#marts) | 13 | 148 |
| **Total** | **57** | **831** |

## Business keys and data-quality rules

- PostgreSQL source PKs verified: users.user_id, couriers.courier_id, restaurants.restaurant_id, orders.order_id, order_items.order_item_id and payments.payment_id. users.email has a unique constraint. PostgreSQL enforces the foreign keys from orders to users, restaurants and couriers, and from order items and payments to orders. Courier assignment is optional.
- Cross-source IDs in S3 and Google Sheets are matching fields rather than enforced PostgreSQL foreign keys.
- Raw data retains versions. The current-record intermediate models select current rows. GPS raw contains 80,073 rows; the GPS fact contains 79,241 distinct pings (832 extra raw versions).
- Support tickets with unknown orders are preserved and flagged: 220 unmatched tickets were observed. Do not treat them as matched order refunds.
- Use ORDER_ID for order-level summaries; joining orders directly to many payment attempts, items, GPS pings or support tickets can multiply order totals. Aggregate the detail first.
- DIM_DATE is derived from order dates; DIM_METRIC_DATE is generated independently. In analysis, the time spine can align dates with FCT_ORDERS.ORDER_DATE and FCT_APP_SESSIONS.SESSION_DATE.
- Snapshots preserve historical versions of restaurants and commission contracts. DBT_SCD_ID is the intended version identifier; use the natural business ID and validity dates when retrieving history.
- Payment amounts with multiple currencies must not be summed as one currency. The semantic EUR payment metric includes single-currency EUR orders.
- Contribution is an estimate for orders with sufficient matching data and excludes potential peak bonuses. It is not net profit; report estimate coverage alongside contribution.

## Semantic layer: 15 business metrics

These definitions follow the supplied semantic model YAML. The two semantic models read FCT_ORDERS and FCT_APP_SESSIONS. Ratios below are fractions unless presented as percentages.

| Metric | Definition |
|---|---|
| total_orders | Count of order IDs. |
| delivered_orders | Count of orders flagged delivered. |
| cancelled_orders | Count of orders flagged cancelled. |
| successful_payments_eur | Sum of successful_payment_amount where currency = EUR and currency_count = 1. |
| average_delivered_order_value | Average total_amount for delivered orders. |
| average_delivery_minutes | Average total_delivery_minutes for delivered orders. |
| estimated_matched_contribution | Sum of estimated_contribution_before_peak_bonus. |
| orders_with_contribution | Count of non-null estimated_contribution_before_peak_bonus values. |
| cancellation_rate | cancelled_orders / total_orders. |
| delivery_completion_rate | delivered_orders / total_orders. |
| contribution_coverage | orders_with_contribution / delivered_orders. |
| total_app_sessions | Count of session IDs. |
| app_open_sessions | Count of sessions flagged opened_app. |
| converted_sessions | Count of sessions flagged completed_funnel. |
| app_conversion_rate | converted_sessions / app_open_sessions. |

See [dbt lineage](DBT_LINEAGE.md) for the model dependencies. For the actual calculation logic and tests, see the SQL and YAML files in `dbt/cdebite/models/` and `dbt/cdebite/snapshots/`.

## Table inventory and columns

## RAW

### RAW.APP_EVENTS

App actions recorded during customer sessions. Source: AWS S3.

**Grain:** One landed source record for a app event; repeated versions can exist.

**Source identifier:** `EVENT_ID`
**Columns:** 23

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `APP_VERSION` | `TEXT(16777216)` | YES | — | Version of the app. |
| 2 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the entity or activity. |
| 3 | `_SOURCE_KEY` | `TEXT(16777216)` | YES | Load / audit | Path or object key of the original S3 file. |
| 4 | `_SOURCE_LAST_MODIFIED` | `TIMESTAMP_LTZ` | YES | Load / audit | Last-modified time of the original S3 object. |
| 5 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the order. |
| 6 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the restaurant. |
| 7 | `EVENT_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | Identifier of an app event. May repeat in different source versions. |
| 8 | `SESSION_ID` | `TEXT(16777216)` | YES | — | Identifier of a user's app session. |
| 9 | `USER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the customer account. |
| 10 | `DAY` | `NUMBER(38,0)` | YES | — | Day recorded in the source file partition. |
| 11 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 12 | `EVENT_PROPERTIES` | `TEXT(16777216)` | YES | — | Additional details about the app event. |
| 13 | `YEAR` | `NUMBER(38,0)` | YES | — | Year recorded in the source file partition. |
| 14 | `MONTH` | `NUMBER(38,0)` | YES | — | Month recorded in the source file partition. |
| 15 | `PROMO_CODE` | `TEXT(16777216)` | YES | Logical match (not unique) | Promotion code recorded for the order, event or campaign. |
| 16 | `DEVICE_PLATFORM` | `TEXT(16777216)` | YES | — | Operating platform of the device used in the app. |
| 17 | `EVENT_NAME` | `TEXT(16777216)` | YES | — | Name or type of action recorded in the app. |
| 18 | `EVENT_TIMESTAMP` | `TIMESTAMP_LTZ` | YES | — | Time when the app action occurred. |
| 19 | `INGESTED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the source system ingested the app event. |
| 20 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 21 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 22 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 23 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |

### RAW.COURIERS

Courier account and vehicle details. Source: PostgreSQL.

**Grain:** One landed source record for a courier; repeated versions can exist.

**Source identifier:** `COURIER_ID`
**Columns:** 11

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `COURIER_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | Identifier of the delivery courier. May repeat in different source versions. |
| 2 | `FULL_NAME` | `TEXT(16777216)` | YES | — | Person's full name (personal data). |
| 3 | `PHONE_NUMBER` | `TEXT(16777216)` | YES | — | Person's phone number (personal data). |
| 4 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the entity or activity. |
| 5 | `VEHICLE_TYPE` | `TEXT(16777216)` | YES | — | Type of vehicle used by the courier. |
| 6 | `CREATED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when this record was created in its source system. |
| 7 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 8 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 9 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 10 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 11 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |

### RAW.COURIER_SHIFTS_INCENTIVES

Shift schedules, hourly pay and potential bonuses. Source: Google Sheets.

**Grain:** One landed source record for a courier shift; repeated versions can exist.

**Source identifier:** `SHIFT_ID`
**Columns:** 13

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `SHIFT_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | Identifier of the courier work shift. May repeat in different source versions. |
| 2 | `COURIER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the delivery courier. |
| 3 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the entity or activity. |
| 4 | `VEHICLE_TYPE` | `TEXT(16777216)` | YES | — | Type of vehicle used by the courier. |
| 5 | `SHIFT_START_TS` | `TEXT(16777216)` | YES | — | Start time of the courier's work shift. |
| 6 | `SHIFT_END_TS` | `TEXT(16777216)` | YES | — | End time of the courier's work shift. |
| 7 | `BASE_HOURLY_RATE` | `TEXT(16777216)` | YES | — | Base courier pay per hour. |
| 8 | `PEAK_BONUS_PER_ORDER` | `TEXT(16777216)` | YES | — | Additional pay rate per qualifying order during a peak period. |
| 9 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 10 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 11 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 12 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 13 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |

### RAW.DRIVER_GPS_PINGS

Courier locations and movement readings. Source: AWS S3.

**Grain:** One landed source record for a GPS reading; repeated versions can exist.

**Source identifier:** `PING_ID`
**Columns:** 22

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `SPEED_KMH` | `FLOAT` | YES | — | Courier speed in kilometres per hour. |
| 2 | `HEADING_DEG` | `FLOAT` | YES | — | Direction of travel in degrees. |
| 3 | `BATTERY_PCT` | `NUMBER(38,0)` | YES | — | Device battery level as a percentage. |
| 4 | `YEAR` | `NUMBER(38,0)` | YES | — | Year recorded in the source file partition. |
| 5 | `MONTH` | `NUMBER(38,0)` | YES | — | Month recorded in the source file partition. |
| 6 | `DAY` | `NUMBER(38,0)` | YES | — | Day recorded in the source file partition. |
| 7 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 8 | `_SOURCE_KEY` | `TEXT(16777216)` | YES | Load / audit | Path or object key of the original S3 file. |
| 9 | `_SOURCE_LAST_MODIFIED` | `TIMESTAMP_LTZ` | YES | Load / audit | Last-modified time of the original S3 object. |
| 10 | `ACCURACY_M` | `FLOAT` | YES | — | Estimated location accuracy in metres. |
| 11 | `COURIER_STATUS` | `TEXT(16777216)` | YES | — | Courier activity status recorded with the GPS reading. |
| 12 | `LATITUDE` | `FLOAT` | YES | — | North-south coordinate in decimal degrees. Sensitive location data. |
| 13 | `LONGITUDE` | `FLOAT` | YES | — | East-west coordinate in decimal degrees. Sensitive location data. |
| 14 | `PING_TIMESTAMP` | `TIMESTAMP_LTZ` | YES | — | Time when the GPS reading was recorded. |
| 15 | `RECEIVED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the GPS reading was received by the source system. |
| 16 | `PING_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | Identifier of the GPS location reading. May repeat in different source versions. |
| 17 | `COURIER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the delivery courier. |
| 18 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the order. |
| 19 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 20 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 21 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 22 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |

### RAW.MARKETING_CAMPAIGNS_PROMOS

Promotion rules, discount values and dates. Source: Google Sheets.

**Grain:** One landed source record for a campaign or promotion record; repeated versions can exist.

**Source identifier:** `CAMPAIGN_PROMO_ID`
**Columns:** 14

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `CAMPAIGN_PROMO_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | Identifier of the marketing campaign or promotion record. May repeat in different source versions. |
| 2 | `CAMPAIGN_NAME` | `TEXT(16777216)` | YES | — | Name of the marketing campaign. |
| 3 | `PROMO_CODE` | `TEXT(16777216)` | YES | Logical match (not unique) | Promotion code recorded for the order, event or campaign. |
| 4 | `DISCOUNT_TYPE` | `TEXT(16777216)` | YES | — | Type of discount, such as percentage or fixed amount. |
| 5 | `DISCOUNT_VALUE` | `TEXT(16777216)` | YES | — | Discount value; its meaning depends on DISCOUNT_TYPE. |
| 6 | `MIN_ORDER_SUBTOTAL` | `TEXT(16777216)` | YES | — | Minimum order subtotal required to qualify for the offer. |
| 7 | `START_DATE` | `TEXT(16777216)` | YES | — | Date when the campaign or promotion starts. |
| 8 | `END_DATE` | `TEXT(16777216)` | YES | — | Date when the campaign or promotion ends. |
| 9 | `TARGET_CITY` | `TEXT(16777216)` | YES | — | City targeted by the campaign. |
| 10 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 11 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 12 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 13 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 14 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |

### RAW.ORDERS

Customer orders, amounts and delivery milestones. Source: PostgreSQL.

**Grain:** One landed source record for a order; repeated versions can exist.

**Source identifier:** `ORDER_ID`
**Columns:** 23

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `ORDER_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | Identifier of the order. May repeat in different source versions. |
| 2 | `USER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the customer account. |
| 3 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the restaurant. |
| 4 | `DELIVERY_LATITUDE` | `NUMBER(9,6)` | YES | — | Latitude of the order's delivery location (sensitive location data). |
| 5 | `DELIVERY_LONGITUDE` | `NUMBER(9,6)` | YES | — | Longitude of the order's delivery location (sensitive location data). |
| 6 | `COURIER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the delivery courier. |
| 7 | `PROMO_CODE` | `TEXT(16777216)` | YES | Logical match (not unique) | Promotion code recorded for the order, event or campaign. |
| 8 | `ORDER_STATUS` | `TEXT(16777216)` | YES | — | Current order status, such as placed, preparing, picked up, delivered or cancelled. |
| 9 | `SUBTOTAL_AMOUNT` | `NUMBER(10,2)` | YES | — | Order subtotal before the separately recorded delivery fee and discount. |
| 10 | `DELIVERY_FEE` | `NUMBER(10,2)` | YES | — | Delivery charge recorded for the order. |
| 11 | `DISCOUNT_AMOUNT` | `NUMBER(10,2)` | YES | — | Discount amount recorded for the order. |
| 12 | `TOTAL_AMOUNT` | `NUMBER(10,2)` | YES | — | Final order amount recorded by the order system. |
| 13 | `PLACED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the order was placed. |
| 14 | `PREPARING_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the order began preparation. |
| 15 | `PICKED_UP_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the courier picked up the order. |
| 16 | `DELIVERED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the order was delivered. |
| 17 | `CANCELLED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the order was cancelled, if applicable. |
| 18 | `UPDATED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the record was last updated in its source system. |
| 19 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 20 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 21 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 22 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 23 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |

### RAW.ORDER_ITEMS

Food and drink items purchased in each order. Source: PostgreSQL.

**Grain:** One landed source record for a order item line; repeated versions can exist.

**Source identifier:** `ORDER_ITEM_ID`
**Columns:** 13

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `UNIT_PRICE` | `NUMBER(10,2)` | YES | — | Price per item unit. |
| 2 | `LINE_TOTAL` | `NUMBER(10,2)` | YES | — | Total monetary amount recorded for the order line. |
| 3 | `ORDER_ITEM_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | Identifier of an individual order line. May repeat in different source versions. |
| 4 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the order. |
| 5 | `ITEM_NAME` | `TEXT(16777216)` | YES | — | Name of the food or drink item. |
| 6 | `CREATED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when this record was created in its source system. |
| 7 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 8 | `ITEM_CATEGORY` | `TEXT(16777216)` | YES | — | Category of the item. |
| 9 | `QUANTITY` | `NUMBER(38,0)` | YES | — | Number of units ordered on the order line. |
| 10 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 11 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 12 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 13 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |

### RAW.PAYMENTS

Payment attempts and their outcomes. Source: PostgreSQL.

**Grain:** One landed source record for a payment attempt; repeated versions can exist.

**Source identifier:** `PAYMENT_ID`
**Columns:** 15

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `PROVIDER_TXN_REF` | `TEXT(16777216)` | YES | — | Transaction reference supplied by the payment provider (restricted operational data). |
| 2 | `ATTEMPT_NUMBER` | `NUMBER(38,0)` | YES | — | Sequence number of the payment attempt. |
| 3 | `CREATED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when this record was created in its source system. |
| 4 | `UPDATED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the record was last updated in its source system. |
| 5 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 6 | `PAYMENT_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | Identifier of the payment record. May repeat in different source versions. |
| 7 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the order. |
| 8 | `PAYMENT_METHOD` | `TEXT(16777216)` | YES | — | Method used for the payment. |
| 9 | `PAYMENT_STATUS` | `TEXT(16777216)` | YES | — | Outcome or current state of the payment attempt. |
| 10 | `AMOUNT` | `NUMBER(10,2)` | YES | — | Monetary amount recorded for the payment attempt. |
| 11 | `CURRENCY` | `TEXT(16777216)` | YES | — | Currency code associated with the payment or order payment summary. |
| 12 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 13 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 14 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 15 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |

### RAW.RESTAURANTS

Restaurant profile and operating details. Source: PostgreSQL.

**Grain:** One landed source record for a restaurant; repeated versions can exist.

**Source identifier:** `RESTAURANT_ID`
**Columns:** 16

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | Identifier of the restaurant. May repeat in different source versions. |
| 2 | `RESTAURANT_NAME` | `TEXT(16777216)` | YES | — | Name of the restaurant. |
| 3 | `CUISINE_TYPE` | `TEXT(16777216)` | YES | — | Type of food served by the restaurant. |
| 4 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the entity or activity. |
| 5 | `STREET_ADDRESS` | `TEXT(16777216)` | YES | — | Restaurant's street address. |
| 6 | `LATITUDE` | `NUMBER(9,6)` | YES | — | North-south coordinate in decimal degrees. |
| 7 | `LONGITUDE` | `NUMBER(9,6)` | YES | — | East-west coordinate in decimal degrees. |
| 8 | `AVG_PREP_TIME_MINS` | `NUMBER(38,0)` | YES | — | Average food preparation time recorded for the restaurant, in minutes. |
| 9 | `IS_ACTIVE` | `BOOLEAN` | YES | — | Whether the restaurant is active. |
| 10 | `CREATED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when this record was created in its source system. |
| 11 | `UPDATED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the record was last updated in its source system. |
| 12 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 13 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 14 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 15 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 16 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |

### RAW.RESTAURANT_COMMISSION_CONTRACTS

Commission rates, fees and contract dates. Source: Google Sheets.

**Grain:** One landed source record for a commission contract; repeated versions can exist.

**Source identifier:** `CONTRACT_ID`
**Columns:** 12

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `CONTRACT_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | Identifier of the restaurant commission contract. May repeat in different source versions. |
| 2 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the restaurant. |
| 3 | `RESTAURANT_NAME` | `TEXT(16777216)` | YES | — | Name of the restaurant. |
| 4 | `COMMISSION_PCT` | `TEXT(16777216)` | YES | — | Commission percentage specified in the contract. |
| 5 | `ONBOARDING_FEE` | `TEXT(16777216)` | YES | — | Onboarding fee specified in the restaurant contract. |
| 6 | `EFFECTIVE_FROM` | `TEXT(16777216)` | YES | — | Date from which the commission contract applies. |
| 7 | `EFFECTIVE_TO` | `TEXT(16777216)` | YES | — | Date when the commission contract ends, if specified. |
| 8 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 9 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 10 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 11 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 12 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |

### RAW.SUPPORT_REFUNDS_DISPUTES

Support cases, refund amounts and statuses. Source: Google Sheets.

**Grain:** One landed source record for a support ticket; repeated versions can exist.

**Source identifier:** `TICKET_ID`
**Columns:** 11

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `TICKET_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | Identifier of the support ticket. May repeat in different source versions. |
| 2 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the order. |
| 3 | `REASON` | `TEXT(16777216)` | YES | — | Reason recorded for the support ticket or refund. |
| 4 | `REFUND_AMOUNT` | `TEXT(16777216)` | YES | — | Refund amount recorded for the support ticket. |
| 5 | `STATUS` | `TEXT(16777216)` | YES | — | Status of the support ticket or refund request. |
| 6 | `CREATED_AT` | `TEXT(16777216)` | YES | — | Time when this record was created in its source system. |
| 7 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 8 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 9 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 10 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 11 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |

### RAW.USERS

Customer account details. Source: PostgreSQL.

**Grain:** One landed source record for a customer account; repeated versions can exist.

**Source identifier:** `USER_ID`
**Columns:** 13

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `USER_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | Identifier of the customer account. May repeat in different source versions. |
| 2 | `FULL_NAME` | `TEXT(16777216)` | YES | — | Person's full name (personal data). |
| 3 | `EMAIL` | `TEXT(16777216)` | YES | — | Customer email address (personal data). |
| 4 | `PHONE_NUMBER` | `TEXT(16777216)` | YES | — | Person's phone number (personal data). |
| 5 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the entity or activity. |
| 6 | `SIGNUP_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the customer account was created. |
| 7 | `ACCOUNT_STATUS` | `TEXT(16777216)` | YES | — | Status of the customer account. |
| 8 | `UPDATED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the record was last updated in its source system. |
| 9 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 10 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 11 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 12 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 13 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |


## STAGING

### STAGING.STG_APP_EVENTS

Cleans and standardizes app events.

**Grain:** One standardized source record for a app event; repeated versions can exist.

**Source identifier:** `EVENT_ID`
**Columns:** 23

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `EVENT_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | Identifier of an app event. May repeat in different source versions. |
| 2 | `SESSION_ID` | `TEXT(16777216)` | YES | — | Identifier of a user's app session. |
| 3 | `USER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the customer account. |
| 4 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the order. |
| 5 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the restaurant. |
| 6 | `EVENT_NAME` | `TEXT(16777216)` | YES | — | Name or type of action recorded in the app. |
| 7 | `EVENT_TIMESTAMP` | `TIMESTAMP_LTZ` | YES | — | Time when the app action occurred. |
| 8 | `INGESTED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the source system ingested the app event. |
| 9 | `PROMO_CODE` | `TEXT(16777216)` | YES | Logical match (not unique) | Promotion code recorded for the order, event or campaign. |
| 10 | `DEVICE_PLATFORM` | `TEXT(16777216)` | YES | — | Operating platform of the device used in the app. |
| 11 | `APP_VERSION` | `TEXT(16777216)` | YES | — | Version of the app. |
| 12 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the entity or activity. |
| 13 | `EVENT_PROPERTIES` | `TEXT(16777216)` | YES | — | Additional details about the app event. |
| 14 | `YEAR` | `NUMBER(38,0)` | YES | — | Year recorded in the source file partition. |
| 15 | `MONTH` | `NUMBER(38,0)` | YES | — | Month recorded in the source file partition. |
| 16 | `DAY` | `NUMBER(38,0)` | YES | — | Day recorded in the source file partition. |
| 17 | `_SOURCE_KEY` | `TEXT(16777216)` | YES | Load / audit | Path or object key of the original S3 file. |
| 18 | `_SOURCE_LAST_MODIFIED` | `TIMESTAMP_LTZ` | YES | Load / audit | Last-modified time of the original S3 object. |
| 19 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 20 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 21 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 22 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 23 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |

### STAGING.STG_COURIERS

Cleans and standardizes couriers.

**Grain:** One standardized source record for a courier; repeated versions can exist.

**Source identifier:** `COURIER_ID`
**Columns:** 11

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `COURIER_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | Identifier of the delivery courier. May repeat in different source versions. |
| 2 | `FULL_NAME` | `TEXT(16777216)` | YES | — | Person's full name (personal data). |
| 3 | `PHONE_NUMBER` | `TEXT(16777216)` | YES | — | Person's phone number (personal data). |
| 4 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the entity or activity. |
| 5 | `VEHICLE_TYPE` | `TEXT(16777216)` | YES | — | Type of vehicle used by the courier. |
| 6 | `CREATED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when this record was created in its source system. |
| 7 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 8 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 9 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 10 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 11 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |

### STAGING.STG_COURIER_SHIFTS_INCENTIVES

Cleans and standardizes courier shifts incentives.

**Grain:** One standardized source record for a courier shift; repeated versions can exist.

**Source identifier:** `SHIFT_ID`
**Columns:** 17

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `SHIFT_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | Identifier of the courier work shift. May repeat in different source versions. |
| 2 | `COURIER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the delivery courier. |
| 3 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the entity or activity. |
| 4 | `VEHICLE_TYPE` | `TEXT(16777216)` | YES | — | Type of vehicle used by the courier. |
| 5 | `SHIFT_START_TS` | `TIMESTAMP_NTZ` | YES | — | Start time of the courier's work shift. |
| 6 | `SHIFT_END_TS` | `TIMESTAMP_NTZ` | YES | — | End time of the courier's work shift. |
| 7 | `BASE_HOURLY_RATE` | `NUMBER(18,4)` | YES | — | Base courier pay per hour. |
| 8 | `PEAK_BONUS_PER_ORDER` | `NUMBER(18,4)` | YES | — | Additional pay rate per qualifying order during a peak period. |
| 9 | `SHIFT_START_TS_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of SHIFT_START_TS; retained to help identify parsing or data-quality problems. |
| 10 | `SHIFT_END_TS_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of SHIFT_END_TS; retained to help identify parsing or data-quality problems. |
| 11 | `BASE_HOURLY_RATE_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of BASE_HOURLY_RATE; retained to help identify parsing or data-quality problems. |
| 12 | `PEAK_BONUS_PER_ORDER_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of PEAK_BONUS_PER_ORDER; retained to help identify parsing or data-quality problems. |
| 13 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 14 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 15 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 16 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 17 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |

### STAGING.STG_DRIVER_GPS_PINGS

Cleans and standardizes driver gps pings.

**Grain:** One standardized source record for a GPS reading; repeated versions can exist.

**Source identifier:** `PING_ID`
**Columns:** 22

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `PING_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | Identifier of the GPS location reading. May repeat in different source versions. |
| 2 | `COURIER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the delivery courier. |
| 3 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the order. |
| 4 | `PING_TIMESTAMP` | `TIMESTAMP_LTZ` | YES | — | Time when the GPS reading was recorded. |
| 5 | `RECEIVED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the GPS reading was received by the source system. |
| 6 | `LATITUDE` | `FLOAT` | YES | — | North-south coordinate in decimal degrees. Sensitive location data. |
| 7 | `LONGITUDE` | `FLOAT` | YES | — | East-west coordinate in decimal degrees. Sensitive location data. |
| 8 | `SPEED_KMH` | `FLOAT` | YES | — | Courier speed in kilometres per hour. |
| 9 | `HEADING_DEG` | `FLOAT` | YES | — | Direction of travel in degrees. |
| 10 | `ACCURACY_M` | `FLOAT` | YES | — | Estimated location accuracy in metres. |
| 11 | `COURIER_STATUS` | `TEXT(16777216)` | YES | — | Courier activity status recorded with the GPS reading. |
| 12 | `BATTERY_PCT` | `NUMBER(38,0)` | YES | — | Device battery level as a percentage. |
| 13 | `YEAR` | `NUMBER(38,0)` | YES | — | Year recorded in the source file partition. |
| 14 | `MONTH` | `NUMBER(38,0)` | YES | — | Month recorded in the source file partition. |
| 15 | `DAY` | `NUMBER(38,0)` | YES | — | Day recorded in the source file partition. |
| 16 | `_SOURCE_KEY` | `TEXT(16777216)` | YES | Load / audit | Path or object key of the original S3 file. |
| 17 | `_SOURCE_LAST_MODIFIED` | `TIMESTAMP_LTZ` | YES | Load / audit | Last-modified time of the original S3 object. |
| 18 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 19 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 20 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 21 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 22 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |

### STAGING.STG_MARKETING_CAMPAIGNS_PROMOS

Cleans and standardizes marketing campaigns promos.

**Grain:** One standardized source record for a campaign or promotion record; repeated versions can exist.

**Source identifier:** `CAMPAIGN_PROMO_ID`
**Columns:** 18

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `CAMPAIGN_PROMO_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | Identifier of the marketing campaign or promotion record. May repeat in different source versions. |
| 2 | `CAMPAIGN_NAME` | `TEXT(16777216)` | YES | — | Name of the marketing campaign. |
| 3 | `PROMO_CODE` | `TEXT(16777216)` | YES | Logical match (not unique) | Promotion code recorded for the order, event or campaign. |
| 4 | `DISCOUNT_TYPE` | `TEXT(16777216)` | YES | — | Type of discount, such as percentage or fixed amount. |
| 5 | `DISCOUNT_VALUE` | `NUMBER(18,4)` | YES | — | Discount value; its meaning depends on DISCOUNT_TYPE. |
| 6 | `MIN_ORDER_SUBTOTAL` | `NUMBER(18,4)` | YES | — | Minimum order subtotal required to qualify for the offer. |
| 7 | `START_DATE` | `DATE` | YES | — | Date when the campaign or promotion starts. |
| 8 | `END_DATE` | `DATE` | YES | — | Date when the campaign or promotion ends. |
| 9 | `TARGET_CITY` | `TEXT(16777216)` | YES | — | City targeted by the campaign. |
| 10 | `DISCOUNT_VALUE_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of DISCOUNT_VALUE; retained to help identify parsing or data-quality problems. |
| 11 | `MIN_ORDER_SUBTOTAL_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of MIN_ORDER_SUBTOTAL; retained to help identify parsing or data-quality problems. |
| 12 | `START_DATE_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of START_DATE; retained to help identify parsing or data-quality problems. |
| 13 | `END_DATE_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of END_DATE; retained to help identify parsing or data-quality problems. |
| 14 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 15 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 16 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 17 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 18 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |

### STAGING.STG_ORDERS

Cleans and standardizes orders.

**Grain:** One standardized source record for a order; repeated versions can exist.

**Source identifier:** `ORDER_ID`
**Columns:** 23

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `ORDER_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | Identifier of the order. May repeat in different source versions. |
| 2 | `USER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the customer account. |
| 3 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the restaurant. |
| 4 | `DELIVERY_LATITUDE` | `NUMBER(9,6)` | YES | — | Latitude of the order's delivery location (sensitive location data). |
| 5 | `DELIVERY_LONGITUDE` | `NUMBER(9,6)` | YES | — | Longitude of the order's delivery location (sensitive location data). |
| 6 | `COURIER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the delivery courier. |
| 7 | `PROMO_CODE` | `TEXT(16777216)` | YES | Logical match (not unique) | Promotion code recorded for the order, event or campaign. |
| 8 | `ORDER_STATUS` | `TEXT(16777216)` | YES | — | Current order status, such as placed, preparing, picked up, delivered or cancelled. |
| 9 | `SUBTOTAL_AMOUNT` | `NUMBER(10,2)` | YES | — | Order subtotal before the separately recorded delivery fee and discount. |
| 10 | `DELIVERY_FEE` | `NUMBER(10,2)` | YES | — | Delivery charge recorded for the order. |
| 11 | `DISCOUNT_AMOUNT` | `NUMBER(10,2)` | YES | — | Discount amount recorded for the order. |
| 12 | `TOTAL_AMOUNT` | `NUMBER(10,2)` | YES | — | Final order amount recorded by the order system. |
| 13 | `PLACED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the order was placed. |
| 14 | `PREPARING_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the order began preparation. |
| 15 | `PICKED_UP_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the courier picked up the order. |
| 16 | `DELIVERED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the order was delivered. |
| 17 | `CANCELLED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the order was cancelled, if applicable. |
| 18 | `UPDATED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the record was last updated in its source system. |
| 19 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 20 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 21 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 22 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 23 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |

### STAGING.STG_ORDER_ITEMS

Cleans and standardizes order items.

**Grain:** One standardized source record for a order item line; repeated versions can exist.

**Source identifier:** `ORDER_ITEM_ID`
**Columns:** 13

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `ORDER_ITEM_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | Identifier of an individual order line. May repeat in different source versions. |
| 2 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the order. |
| 3 | `ITEM_NAME` | `TEXT(16777216)` | YES | — | Name of the food or drink item. |
| 4 | `ITEM_CATEGORY` | `TEXT(16777216)` | YES | — | Category of the item. |
| 5 | `QUANTITY` | `NUMBER(38,0)` | YES | — | Number of units ordered on the order line. |
| 6 | `UNIT_PRICE` | `NUMBER(10,2)` | YES | — | Price per item unit. |
| 7 | `LINE_TOTAL` | `NUMBER(10,2)` | YES | — | Total monetary amount recorded for the order line. |
| 8 | `CREATED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when this record was created in its source system. |
| 9 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 10 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 11 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 12 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 13 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |

### STAGING.STG_PAYMENTS

Cleans and standardizes payments.

**Grain:** One standardized source record for a payment attempt; repeated versions can exist.

**Source identifier:** `PAYMENT_ID`
**Columns:** 15

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `PAYMENT_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | Identifier of the payment record. May repeat in different source versions. |
| 2 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the order. |
| 3 | `PAYMENT_METHOD` | `TEXT(16777216)` | YES | — | Method used for the payment. |
| 4 | `PAYMENT_STATUS` | `TEXT(16777216)` | YES | — | Outcome or current state of the payment attempt. |
| 5 | `AMOUNT` | `NUMBER(10,2)` | YES | — | Monetary amount recorded for the payment attempt. |
| 6 | `CURRENCY` | `TEXT(16777216)` | YES | — | Currency code associated with the payment or order payment summary. |
| 7 | `PROVIDER_TXN_REF` | `TEXT(16777216)` | YES | — | Transaction reference supplied by the payment provider (restricted operational data). |
| 8 | `ATTEMPT_NUMBER` | `NUMBER(38,0)` | YES | — | Sequence number of the payment attempt. |
| 9 | `CREATED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when this record was created in its source system. |
| 10 | `UPDATED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the record was last updated in its source system. |
| 11 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 12 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 13 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 14 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 15 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |

### STAGING.STG_RESTAURANTS

Cleans and standardizes restaurants.

**Grain:** One standardized source record for a restaurant; repeated versions can exist.

**Source identifier:** `RESTAURANT_ID`
**Columns:** 16

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | Identifier of the restaurant. May repeat in different source versions. |
| 2 | `RESTAURANT_NAME` | `TEXT(16777216)` | YES | — | Name of the restaurant. |
| 3 | `CUISINE_TYPE` | `TEXT(16777216)` | YES | — | Type of food served by the restaurant. |
| 4 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the entity or activity. |
| 5 | `STREET_ADDRESS` | `TEXT(16777216)` | YES | — | Restaurant's street address. |
| 6 | `LATITUDE` | `NUMBER(9,6)` | YES | — | North-south coordinate in decimal degrees. |
| 7 | `LONGITUDE` | `NUMBER(9,6)` | YES | — | East-west coordinate in decimal degrees. |
| 8 | `AVG_PREP_TIME_MINS` | `NUMBER(38,0)` | YES | — | Average food preparation time recorded for the restaurant, in minutes. |
| 9 | `IS_ACTIVE` | `BOOLEAN` | YES | — | Whether the restaurant is active. |
| 10 | `CREATED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when this record was created in its source system. |
| 11 | `UPDATED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the record was last updated in its source system. |
| 12 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 13 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 14 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 15 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 16 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |

### STAGING.STG_RESTAURANT_COMMISSION_CONTRACTS

Cleans and standardizes restaurant commission contracts.

**Grain:** One standardized source record for a commission contract; repeated versions can exist.

**Source identifier:** `CONTRACT_ID`
**Columns:** 16

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `CONTRACT_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | Identifier of the restaurant commission contract. May repeat in different source versions. |
| 2 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the restaurant. |
| 3 | `RESTAURANT_NAME` | `TEXT(16777216)` | YES | — | Name of the restaurant. |
| 4 | `COMMISSION_PCT` | `NUMBER(18,4)` | YES | — | Commission percentage specified in the contract. |
| 5 | `ONBOARDING_FEE` | `NUMBER(18,4)` | YES | — | Onboarding fee specified in the restaurant contract. |
| 6 | `EFFECTIVE_FROM` | `DATE` | YES | — | Date from which the commission contract applies. |
| 7 | `EFFECTIVE_TO` | `DATE` | YES | — | Date when the commission contract ends, if specified. |
| 8 | `COMMISSION_PCT_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of COMMISSION_PCT; retained to help identify parsing or data-quality problems. |
| 9 | `ONBOARDING_FEE_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of ONBOARDING_FEE; retained to help identify parsing or data-quality problems. |
| 10 | `EFFECTIVE_FROM_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of EFFECTIVE_FROM; retained to help identify parsing or data-quality problems. |
| 11 | `EFFECTIVE_TO_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of EFFECTIVE_TO; retained to help identify parsing or data-quality problems. |
| 12 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 13 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 14 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 15 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 16 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |

### STAGING.STG_SUPPORT_REFUNDS_DISPUTES

Cleans and standardizes support refunds disputes.

**Grain:** One standardized source record for a support ticket; repeated versions can exist.

**Source identifier:** `TICKET_ID`
**Columns:** 13

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `TICKET_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | Identifier of the support ticket. May repeat in different source versions. |
| 2 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the order. |
| 3 | `REASON` | `TEXT(16777216)` | YES | — | Reason recorded for the support ticket or refund. |
| 4 | `REFUND_AMOUNT` | `NUMBER(18,4)` | YES | — | Refund amount recorded for the support ticket. |
| 5 | `STATUS` | `TEXT(16777216)` | YES | — | Status of the support ticket or refund request. |
| 6 | `CREATED_AT` | `TIMESTAMP_NTZ` | YES | — | Time when this record was created in its source system. |
| 7 | `REFUND_AMOUNT_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of REFUND_AMOUNT; retained to help identify parsing or data-quality problems. |
| 8 | `CREATED_AT_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of CREATED_AT; retained to help identify parsing or data-quality problems. |
| 9 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 10 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 11 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 12 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 13 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |

### STAGING.STG_USERS

Cleans and standardizes users.

**Grain:** One standardized source record for a customer account; repeated versions can exist.

**Source identifier:** `USER_ID`
**Columns:** 13

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `USER_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | Identifier of the customer account. May repeat in different source versions. |
| 2 | `FULL_NAME` | `TEXT(16777216)` | YES | — | Person's full name (personal data). |
| 3 | `EMAIL` | `TEXT(16777216)` | YES | — | Customer email address (personal data). |
| 4 | `PHONE_NUMBER` | `TEXT(16777216)` | YES | — | Person's phone number (personal data). |
| 5 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the entity or activity. |
| 6 | `SIGNUP_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the customer account was created. |
| 7 | `ACCOUNT_STATUS` | `TEXT(16777216)` | YES | — | Status of the customer account. |
| 8 | `UPDATED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the record was last updated in its source system. |
| 9 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 10 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 11 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 12 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 13 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |


## INTERMEDIATE

### INTERMEDIATE.INT_APP_EVENTS_CURRENT

Selects current records from the standardized app events.

**Grain:** One current record per app event.

**Intended grain key:** `EVENT_ID`
**Columns:** 24

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `EVENT_ID` | `TEXT(16777216)` | YES | Grain key | Identifier of an app event. |
| 2 | `SESSION_ID` | `TEXT(16777216)` | YES | — | Identifier of a user's app session. |
| 3 | `USER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the customer account. |
| 4 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the order. |
| 5 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the restaurant. |
| 6 | `EVENT_NAME` | `TEXT(16777216)` | YES | — | Name or type of action recorded in the app. |
| 7 | `EVENT_TIMESTAMP` | `TIMESTAMP_LTZ` | YES | — | Time when the app action occurred. |
| 8 | `INGESTED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the source system ingested the app event. |
| 9 | `PROMO_CODE` | `TEXT(16777216)` | YES | Logical match (not unique) | Promotion code recorded for the order, event or campaign. |
| 10 | `DEVICE_PLATFORM` | `TEXT(16777216)` | YES | — | Operating platform of the device used in the app. |
| 11 | `APP_VERSION` | `TEXT(16777216)` | YES | — | Version of the app. |
| 12 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the entity or activity. |
| 13 | `EVENT_PROPERTIES` | `TEXT(16777216)` | YES | — | Additional details about the app event. |
| 14 | `YEAR` | `NUMBER(38,0)` | YES | — | Year recorded in the source file partition. |
| 15 | `MONTH` | `NUMBER(38,0)` | YES | — | Month recorded in the source file partition. |
| 16 | `DAY` | `NUMBER(38,0)` | YES | — | Day recorded in the source file partition. |
| 17 | `_SOURCE_KEY` | `TEXT(16777216)` | YES | Load / audit | Path or object key of the original S3 file. |
| 18 | `_SOURCE_LAST_MODIFIED` | `TIMESTAMP_LTZ` | YES | Load / audit | Last-modified time of the original S3 object. |
| 19 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 20 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 21 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 22 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 23 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |
| 24 | `SOURCE_RECORD_COUNT` | `NUMBER(18,0)` | YES | Load / audit | Number of source records for the same identifier considered by the current-record model. |

### INTERMEDIATE.INT_COURIERS_CURRENT

Selects current records from the standardized couriers.

**Grain:** One current record per courier.

**Intended grain key:** `COURIER_ID`
**Columns:** 12

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `COURIER_ID` | `TEXT(16777216)` | YES | Grain key | Identifier of the delivery courier. |
| 2 | `FULL_NAME` | `TEXT(16777216)` | YES | — | Person's full name (personal data). |
| 3 | `PHONE_NUMBER` | `TEXT(16777216)` | YES | — | Person's phone number (personal data). |
| 4 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the entity or activity. |
| 5 | `VEHICLE_TYPE` | `TEXT(16777216)` | YES | — | Type of vehicle used by the courier. |
| 6 | `CREATED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when this record was created in its source system. |
| 7 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 8 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 9 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 10 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 11 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |
| 12 | `SOURCE_RECORD_COUNT` | `NUMBER(18,0)` | YES | Load / audit | Number of source records for the same identifier considered by the current-record model. |

### INTERMEDIATE.INT_COURIER_SHIFTS_INCENTIVES_CURRENT

Selects current records from the standardized courier shifts incentives.

**Grain:** One current record per courier shift.

**Intended grain key:** `SHIFT_ID`
**Columns:** 18

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `SHIFT_ID` | `TEXT(16777216)` | YES | Grain key | Identifier of the courier work shift. |
| 2 | `COURIER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the delivery courier. |
| 3 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the entity or activity. |
| 4 | `VEHICLE_TYPE` | `TEXT(16777216)` | YES | — | Type of vehicle used by the courier. |
| 5 | `SHIFT_START_TS` | `TIMESTAMP_NTZ` | YES | — | Start time of the courier's work shift. |
| 6 | `SHIFT_END_TS` | `TIMESTAMP_NTZ` | YES | — | End time of the courier's work shift. |
| 7 | `BASE_HOURLY_RATE` | `NUMBER(18,4)` | YES | — | Base courier pay per hour. |
| 8 | `PEAK_BONUS_PER_ORDER` | `NUMBER(18,4)` | YES | — | Additional pay rate per qualifying order during a peak period. |
| 9 | `SHIFT_START_TS_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of SHIFT_START_TS; retained to help identify parsing or data-quality problems. |
| 10 | `SHIFT_END_TS_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of SHIFT_END_TS; retained to help identify parsing or data-quality problems. |
| 11 | `BASE_HOURLY_RATE_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of BASE_HOURLY_RATE; retained to help identify parsing or data-quality problems. |
| 12 | `PEAK_BONUS_PER_ORDER_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of PEAK_BONUS_PER_ORDER; retained to help identify parsing or data-quality problems. |
| 13 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 14 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 15 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 16 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 17 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |
| 18 | `SOURCE_RECORD_COUNT` | `NUMBER(18,0)` | YES | Load / audit | Number of source records for the same identifier considered by the current-record model. |

### INTERMEDIATE.INT_DRIVER_GPS_PINGS_CURRENT

Selects current records from the standardized driver gps pings.

**Grain:** One current record per GPS reading.

**Intended grain key:** `PING_ID`
**Columns:** 23

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `PING_ID` | `TEXT(16777216)` | YES | Grain key | Identifier of the GPS location reading. |
| 2 | `COURIER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the delivery courier. |
| 3 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the order. |
| 4 | `PING_TIMESTAMP` | `TIMESTAMP_LTZ` | YES | — | Time when the GPS reading was recorded. |
| 5 | `RECEIVED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the GPS reading was received by the source system. |
| 6 | `LATITUDE` | `FLOAT` | YES | — | North-south coordinate in decimal degrees. Sensitive location data. |
| 7 | `LONGITUDE` | `FLOAT` | YES | — | East-west coordinate in decimal degrees. Sensitive location data. |
| 8 | `SPEED_KMH` | `FLOAT` | YES | — | Courier speed in kilometres per hour. |
| 9 | `HEADING_DEG` | `FLOAT` | YES | — | Direction of travel in degrees. |
| 10 | `ACCURACY_M` | `FLOAT` | YES | — | Estimated location accuracy in metres. |
| 11 | `COURIER_STATUS` | `TEXT(16777216)` | YES | — | Courier activity status recorded with the GPS reading. |
| 12 | `BATTERY_PCT` | `NUMBER(38,0)` | YES | — | Device battery level as a percentage. |
| 13 | `YEAR` | `NUMBER(38,0)` | YES | — | Year recorded in the source file partition. |
| 14 | `MONTH` | `NUMBER(38,0)` | YES | — | Month recorded in the source file partition. |
| 15 | `DAY` | `NUMBER(38,0)` | YES | — | Day recorded in the source file partition. |
| 16 | `_SOURCE_KEY` | `TEXT(16777216)` | YES | Load / audit | Path or object key of the original S3 file. |
| 17 | `_SOURCE_LAST_MODIFIED` | `TIMESTAMP_LTZ` | YES | Load / audit | Last-modified time of the original S3 object. |
| 18 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 19 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 20 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 21 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 22 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |
| 23 | `SOURCE_RECORD_COUNT` | `NUMBER(18,0)` | YES | Load / audit | Number of source records for the same identifier considered by the current-record model. |

### INTERMEDIATE.INT_MARKETING_CAMPAIGNS_PROMOS_CURRENT

Selects current records from the standardized marketing campaigns promos.

**Grain:** One current record per campaign or promotion record.

**Intended grain key:** `CAMPAIGN_PROMO_ID`
**Columns:** 19

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `CAMPAIGN_PROMO_ID` | `TEXT(16777216)` | YES | Grain key | Identifier of the marketing campaign or promotion record. |
| 2 | `CAMPAIGN_NAME` | `TEXT(16777216)` | YES | — | Name of the marketing campaign. |
| 3 | `PROMO_CODE` | `TEXT(16777216)` | YES | Logical match (not unique) | Promotion code recorded for the order, event or campaign. |
| 4 | `DISCOUNT_TYPE` | `TEXT(16777216)` | YES | — | Type of discount, such as percentage or fixed amount. |
| 5 | `DISCOUNT_VALUE` | `NUMBER(18,4)` | YES | — | Discount value; its meaning depends on DISCOUNT_TYPE. |
| 6 | `MIN_ORDER_SUBTOTAL` | `NUMBER(18,4)` | YES | — | Minimum order subtotal required to qualify for the offer. |
| 7 | `START_DATE` | `DATE` | YES | — | Date when the campaign or promotion starts. |
| 8 | `END_DATE` | `DATE` | YES | — | Date when the campaign or promotion ends. |
| 9 | `TARGET_CITY` | `TEXT(16777216)` | YES | — | City targeted by the campaign. |
| 10 | `DISCOUNT_VALUE_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of DISCOUNT_VALUE; retained to help identify parsing or data-quality problems. |
| 11 | `MIN_ORDER_SUBTOTAL_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of MIN_ORDER_SUBTOTAL; retained to help identify parsing or data-quality problems. |
| 12 | `START_DATE_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of START_DATE; retained to help identify parsing or data-quality problems. |
| 13 | `END_DATE_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of END_DATE; retained to help identify parsing or data-quality problems. |
| 14 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 15 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 16 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 17 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 18 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |
| 19 | `SOURCE_RECORD_COUNT` | `NUMBER(18,0)` | YES | Load / audit | Number of source records for the same identifier considered by the current-record model. |

### INTERMEDIATE.INT_ORDERS_CURRENT

Selects current records from the standardized orders.

**Grain:** One current record per order.

**Intended grain key:** `ORDER_ID`
**Columns:** 24

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `ORDER_ID` | `TEXT(16777216)` | YES | Grain key | Identifier of the order. |
| 2 | `USER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the customer account. |
| 3 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the restaurant. |
| 4 | `DELIVERY_LATITUDE` | `NUMBER(9,6)` | YES | — | Latitude of the order's delivery location (sensitive location data). |
| 5 | `DELIVERY_LONGITUDE` | `NUMBER(9,6)` | YES | — | Longitude of the order's delivery location (sensitive location data). |
| 6 | `COURIER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the delivery courier. |
| 7 | `PROMO_CODE` | `TEXT(16777216)` | YES | Logical match (not unique) | Promotion code recorded for the order, event or campaign. |
| 8 | `ORDER_STATUS` | `TEXT(16777216)` | YES | — | Current order status, such as placed, preparing, picked up, delivered or cancelled. |
| 9 | `SUBTOTAL_AMOUNT` | `NUMBER(10,2)` | YES | — | Order subtotal before the separately recorded delivery fee and discount. |
| 10 | `DELIVERY_FEE` | `NUMBER(10,2)` | YES | — | Delivery charge recorded for the order. |
| 11 | `DISCOUNT_AMOUNT` | `NUMBER(10,2)` | YES | — | Discount amount recorded for the order. |
| 12 | `TOTAL_AMOUNT` | `NUMBER(10,2)` | YES | — | Final order amount recorded by the order system. |
| 13 | `PLACED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the order was placed. |
| 14 | `PREPARING_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the order began preparation. |
| 15 | `PICKED_UP_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the courier picked up the order. |
| 16 | `DELIVERED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the order was delivered. |
| 17 | `CANCELLED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the order was cancelled, if applicable. |
| 18 | `UPDATED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the record was last updated in its source system. |
| 19 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 20 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 21 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 22 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 23 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |
| 24 | `SOURCE_RECORD_COUNT` | `NUMBER(18,0)` | YES | Load / audit | Number of source records for the same identifier considered by the current-record model. |

### INTERMEDIATE.INT_ORDER_COMMISSIONS

Finds applicable restaurant contracts and estimates commission.

**Grain:** One row per order represented by the commission model.

**Intended grain key:** `ORDER_ID`
**Columns:** 5

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `ORDER_ID` | `TEXT(16777216)` | YES | Grain key | Identifier of the order. |
| 2 | `MATCHING_CONTRACT_COUNT` | `NUMBER(18,0)` | NO | — | Number of commission contracts that match the order's restaurant and applicable date. |
| 3 | `CONTRACT_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the restaurant commission contract. |
| 4 | `COMMISSION_PCT` | `NUMBER(18,4)` | YES | — | Commission percentage specified in the contract. |
| 5 | `ESTIMATED_COMMISSION_AMOUNT` | `NUMBER(35,2)` | YES | — | Estimated restaurant commission for the order under the matching contract. |

### INTERMEDIATE.INT_ORDER_COURIER_COSTS

Matches orders to shifts and estimates courier costs.

**Grain:** One row per order represented by the courier cost model.

**Intended grain key:** `ORDER_ID`
**Columns:** 6

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `ORDER_ID` | `TEXT(16777216)` | YES | Grain key | Identifier of the order. |
| 2 | `MATCHING_SHIFT_COUNT` | `NUMBER(18,0)` | NO | — | Number of courier shifts matching the order under the cost model's time rules. |
| 3 | `SHIFT_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the courier work shift. |
| 4 | `DELIVERED_ORDERS_IN_SHIFT` | `NUMBER(13,0)` | YES | — | Number of delivered orders assigned to the shift by the cost model. |
| 5 | `ESTIMATED_BASE_COURIER_COST` | `NUMBER(38,4)` | YES | — | Estimated share of the courier's base shift pay allocated to the order. |
| 6 | `POTENTIAL_PEAK_BONUS` | `NUMBER(18,4)` | YES | — | Potential additional peak-period courier bonus; not confirmed actual pay. |

### INTERMEDIATE.INT_ORDER_ITEMS_CURRENT

Selects current records from the standardized order items.

**Grain:** One current record per order item line.

**Intended grain key:** `ORDER_ITEM_ID`
**Columns:** 14

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `ORDER_ITEM_ID` | `TEXT(16777216)` | YES | Grain key | Identifier of an individual order line. |
| 2 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the order. |
| 3 | `ITEM_NAME` | `TEXT(16777216)` | YES | — | Name of the food or drink item. |
| 4 | `ITEM_CATEGORY` | `TEXT(16777216)` | YES | — | Category of the item. |
| 5 | `QUANTITY` | `NUMBER(38,0)` | YES | — | Number of units ordered on the order line. |
| 6 | `UNIT_PRICE` | `NUMBER(10,2)` | YES | — | Price per item unit. |
| 7 | `LINE_TOTAL` | `NUMBER(10,2)` | YES | — | Total monetary amount recorded for the order line. |
| 8 | `CREATED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when this record was created in its source system. |
| 9 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 10 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 11 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 12 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 13 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |
| 14 | `SOURCE_RECORD_COUNT` | `NUMBER(18,0)` | YES | Load / audit | Number of source records for the same identifier considered by the current-record model. |

### INTERMEDIATE.INT_ORDER_ITEMS_SUMMARY

Combines item lines into order-level counts and totals.

**Grain:** One row per order with item records.

**Intended grain key:** `ORDER_ID`
**Columns:** 4

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `ORDER_ID` | `TEXT(16777216)` | YES | Grain key | Identifier of the order. |
| 2 | `ORDER_LINE_COUNT` | `NUMBER(18,0)` | YES | — | Number of order item lines belonging to the order. |
| 3 | `TOTAL_ITEMS` | `NUMBER(38,0)` | YES | — | Total quantity of items in the order. |
| 4 | `ITEMS_SUBTOTAL` | `NUMBER(22,2)` | YES | — | Sum of the recorded item line amounts for the order. |

### INTERMEDIATE.INT_ORDER_PAYMENTS

Summarizes payment attempts, outcomes and amounts by order.

**Grain:** One row per order with payment records.

**Intended grain key:** `ORDER_ID`
**Columns:** 8

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `ORDER_ID` | `TEXT(16777216)` | YES | Grain key | Identifier of the order. |
| 2 | `PAYMENT_ATTEMPTS` | `NUMBER(18,0)` | YES | — | Number of payment attempt records for the order. |
| 3 | `SUCCESSFUL_ATTEMPTS` | `NUMBER(13,0)` | YES | — | Number of successful payment attempts for the order. |
| 4 | `FAILED_ATTEMPTS` | `NUMBER(13,0)` | YES | — | Number of failed payment attempts for the order. |
| 5 | `SUCCESSFUL_PAYMENT_AMOUNT` | `NUMBER(22,2)` | YES | — | Sum of amounts on successful payment attempts. |
| 6 | `FAILED_ATTEMPT_AMOUNT` | `NUMBER(22,2)` | YES | — | Sum of amounts on failed attempts; not collected cash. |
| 7 | `CURRENCY_COUNT` | `NUMBER(18,0)` | YES | — | Number of distinct currencies found in the order's payment records. |
| 8 | `CURRENCY` | `TEXT(16777216)` | YES | — | Currency code associated with the payment or order payment summary. |

### INTERMEDIATE.INT_ORDER_REFUNDS

Summarizes matched support refunds at order level.

**Grain:** One row per order with included refund records.

**Intended grain key:** `ORDER_ID`
**Columns:** 5

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `ORDER_ID` | `TEXT(16777216)` | YES | Grain key | Identifier of the order. |
| 2 | `SUPPORT_TICKET_COUNT` | `NUMBER(18,0)` | YES | — | Number of support tickets included in the order refund summary. |
| 3 | `APPROVED_REFUND_AMOUNT` | `NUMBER(30,4)` | YES | — | Total refund amount from approved tickets included in the order summary. |
| 4 | `PENDING_REFUND_AMOUNT` | `NUMBER(30,4)` | YES | — | Total refund amount from pending tickets included in the order summary. |
| 5 | `MISSING_APPROVED_REFUND_AMOUNTS` | `NUMBER(13,0)` | YES | — | Number of approved refund records missing a usable amount. |

### INTERMEDIATE.INT_PAYMENTS_CURRENT

Selects current records from the standardized payments.

**Grain:** One current record per payment attempt.

**Intended grain key:** `PAYMENT_ID`
**Columns:** 16

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `PAYMENT_ID` | `TEXT(16777216)` | YES | Grain key | Identifier of the payment record. |
| 2 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the order. |
| 3 | `PAYMENT_METHOD` | `TEXT(16777216)` | YES | — | Method used for the payment. |
| 4 | `PAYMENT_STATUS` | `TEXT(16777216)` | YES | — | Outcome or current state of the payment attempt. |
| 5 | `AMOUNT` | `NUMBER(10,2)` | YES | — | Monetary amount recorded for the payment attempt. |
| 6 | `CURRENCY` | `TEXT(16777216)` | YES | — | Currency code associated with the payment or order payment summary. |
| 7 | `PROVIDER_TXN_REF` | `TEXT(16777216)` | YES | — | Transaction reference supplied by the payment provider (restricted operational data). |
| 8 | `ATTEMPT_NUMBER` | `NUMBER(38,0)` | YES | — | Sequence number of the payment attempt. |
| 9 | `CREATED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when this record was created in its source system. |
| 10 | `UPDATED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the record was last updated in its source system. |
| 11 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 12 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 13 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 14 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 15 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |
| 16 | `SOURCE_RECORD_COUNT` | `NUMBER(18,0)` | YES | Load / audit | Number of source records for the same identifier considered by the current-record model. |

### INTERMEDIATE.INT_RESTAURANTS_CURRENT

Selects current records from the standardized restaurants.

**Grain:** One current record per restaurant.

**Intended grain key:** `RESTAURANT_ID`
**Columns:** 17

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Grain key | Identifier of the restaurant. |
| 2 | `RESTAURANT_NAME` | `TEXT(16777216)` | YES | — | Name of the restaurant. |
| 3 | `CUISINE_TYPE` | `TEXT(16777216)` | YES | — | Type of food served by the restaurant. |
| 4 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the entity or activity. |
| 5 | `STREET_ADDRESS` | `TEXT(16777216)` | YES | — | Restaurant's street address. |
| 6 | `LATITUDE` | `NUMBER(9,6)` | YES | — | North-south coordinate in decimal degrees. |
| 7 | `LONGITUDE` | `NUMBER(9,6)` | YES | — | East-west coordinate in decimal degrees. |
| 8 | `AVG_PREP_TIME_MINS` | `NUMBER(38,0)` | YES | — | Average food preparation time recorded for the restaurant, in minutes. |
| 9 | `IS_ACTIVE` | `BOOLEAN` | YES | — | Whether the restaurant is active. |
| 10 | `CREATED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when this record was created in its source system. |
| 11 | `UPDATED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the record was last updated in its source system. |
| 12 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 13 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 14 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 15 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 16 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |
| 17 | `SOURCE_RECORD_COUNT` | `NUMBER(18,0)` | YES | Load / audit | Number of source records for the same identifier considered by the current-record model. |

### INTERMEDIATE.INT_RESTAURANT_COMMISSION_CONTRACTS_CURRENT

Selects current records from the standardized restaurant commission contracts.

**Grain:** One current record per commission contract.

**Intended grain key:** `CONTRACT_ID`
**Columns:** 17

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `CONTRACT_ID` | `TEXT(16777216)` | YES | Grain key | Identifier of the restaurant commission contract. |
| 2 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the restaurant. |
| 3 | `RESTAURANT_NAME` | `TEXT(16777216)` | YES | — | Name of the restaurant. |
| 4 | `COMMISSION_PCT` | `NUMBER(18,4)` | YES | — | Commission percentage specified in the contract. |
| 5 | `ONBOARDING_FEE` | `NUMBER(18,4)` | YES | — | Onboarding fee specified in the restaurant contract. |
| 6 | `EFFECTIVE_FROM` | `DATE` | YES | — | Date from which the commission contract applies. |
| 7 | `EFFECTIVE_TO` | `DATE` | YES | — | Date when the commission contract ends, if specified. |
| 8 | `COMMISSION_PCT_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of COMMISSION_PCT; retained to help identify parsing or data-quality problems. |
| 9 | `ONBOARDING_FEE_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of ONBOARDING_FEE; retained to help identify parsing or data-quality problems. |
| 10 | `EFFECTIVE_FROM_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of EFFECTIVE_FROM; retained to help identify parsing or data-quality problems. |
| 11 | `EFFECTIVE_TO_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of EFFECTIVE_TO; retained to help identify parsing or data-quality problems. |
| 12 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 13 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 14 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 15 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 16 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |
| 17 | `SOURCE_RECORD_COUNT` | `NUMBER(18,0)` | YES | Load / audit | Number of source records for the same identifier considered by the current-record model. |

### INTERMEDIATE.INT_SUPPORT_REFUNDS_DISPUTES_CURRENT

Selects current records from the standardized support refunds disputes.

**Grain:** One current record per support ticket.

**Intended grain key:** `TICKET_ID`
**Columns:** 14

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `TICKET_ID` | `TEXT(16777216)` | YES | Grain key | Identifier of the support ticket. |
| 2 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the order. |
| 3 | `REASON` | `TEXT(16777216)` | YES | — | Reason recorded for the support ticket or refund. |
| 4 | `REFUND_AMOUNT` | `NUMBER(18,4)` | YES | — | Refund amount recorded for the support ticket. |
| 5 | `STATUS` | `TEXT(16777216)` | YES | — | Status of the support ticket or refund request. |
| 6 | `CREATED_AT` | `TIMESTAMP_NTZ` | YES | — | Time when this record was created in its source system. |
| 7 | `REFUND_AMOUNT_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of REFUND_AMOUNT; retained to help identify parsing or data-quality problems. |
| 8 | `CREATED_AT_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of CREATED_AT; retained to help identify parsing or data-quality problems. |
| 9 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 10 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 11 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 12 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 13 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |
| 14 | `SOURCE_RECORD_COUNT` | `NUMBER(18,0)` | YES | Load / audit | Number of source records for the same identifier considered by the current-record model. |

### INTERMEDIATE.INT_SUPPORT_REFUNDS_ENRICHED

Matches tickets to orders, retaining and flagging unmatched tickets.

**Grain:** One row per current support ticket.

**Intended grain key:** `TICKET_ID`
**Columns:** 15

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `TICKET_ID` | `TEXT(16777216)` | YES | Grain key | Identifier of the support ticket. |
| 2 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the order. |
| 3 | `REASON` | `TEXT(16777216)` | YES | — | Reason recorded for the support ticket or refund. |
| 4 | `REFUND_AMOUNT` | `NUMBER(18,4)` | YES | — | Refund amount recorded for the support ticket. |
| 5 | `STATUS` | `TEXT(16777216)` | YES | — | Status of the support ticket or refund request. |
| 6 | `CREATED_AT` | `TIMESTAMP_NTZ` | YES | — | Time when this record was created in its source system. |
| 7 | `REFUND_AMOUNT_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of REFUND_AMOUNT; retained to help identify parsing or data-quality problems. |
| 8 | `CREATED_AT_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of CREATED_AT; retained to help identify parsing or data-quality problems. |
| 9 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 10 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 11 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 12 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 13 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |
| 14 | `SOURCE_RECORD_COUNT` | `NUMBER(18,0)` | NO | Load / audit | Number of source records for the same identifier considered by the current-record model. |
| 15 | `IS_ORDER_MATCHED` | `BOOLEAN` | YES | — | Whether the support ticket's order ID matches an available order. |

### INTERMEDIATE.INT_USERS_CURRENT

Selects current records from the standardized users.

**Grain:** One current record per customer account.

**Intended grain key:** `USER_ID`
**Columns:** 14

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `USER_ID` | `TEXT(16777216)` | YES | Grain key | Identifier of the customer account. |
| 2 | `FULL_NAME` | `TEXT(16777216)` | YES | — | Person's full name (personal data). |
| 3 | `EMAIL` | `TEXT(16777216)` | YES | — | Customer email address (personal data). |
| 4 | `PHONE_NUMBER` | `TEXT(16777216)` | YES | — | Person's phone number (personal data). |
| 5 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the entity or activity. |
| 6 | `SIGNUP_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the customer account was created. |
| 7 | `ACCOUNT_STATUS` | `TEXT(16777216)` | YES | — | Status of the customer account. |
| 8 | `UPDATED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the record was last updated in its source system. |
| 9 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 10 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 11 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 12 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 13 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |
| 14 | `SOURCE_RECORD_COUNT` | `NUMBER(18,0)` | YES | Load / audit | Number of source records for the same identifier considered by the current-record model. |


## SNAPSHOTS

### SNAPSHOTS.RESTAURANT_COMMISSION_SNAPSHOT

Tracks changes to commission contracts over time.

**Grain:** One row per historical commission contract version.

**Intended grain key:** `DBT_SCD_ID`
**Columns:** 21

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `CONTRACT_ID` | `TEXT(16777216)` | YES | Business ID | Identifier of the restaurant commission contract. |
| 2 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the restaurant. |
| 3 | `RESTAURANT_NAME` | `TEXT(16777216)` | YES | — | Name of the restaurant. |
| 4 | `COMMISSION_PCT` | `NUMBER(18,4)` | YES | — | Commission percentage specified in the contract. |
| 5 | `ONBOARDING_FEE` | `NUMBER(18,4)` | YES | — | Onboarding fee specified in the restaurant contract. |
| 6 | `EFFECTIVE_FROM` | `DATE` | YES | — | Date from which the commission contract applies. |
| 7 | `EFFECTIVE_TO` | `DATE` | YES | — | Date when the commission contract ends, if specified. |
| 8 | `COMMISSION_PCT_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of COMMISSION_PCT; retained to help identify parsing or data-quality problems. |
| 9 | `ONBOARDING_FEE_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of ONBOARDING_FEE; retained to help identify parsing or data-quality problems. |
| 10 | `EFFECTIVE_FROM_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of EFFECTIVE_FROM; retained to help identify parsing or data-quality problems. |
| 11 | `EFFECTIVE_TO_RAW` | `TEXT(16777216)` | YES | — | Original unconverted value of EFFECTIVE_TO; retained to help identify parsing or data-quality problems. |
| 12 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 13 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 14 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 15 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 16 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |
| 17 | `SOURCE_RECORD_COUNT` | `NUMBER(18,0)` | YES | Load / audit | Number of source records for the same identifier considered by the current-record model. |
| 18 | `DBT_SCD_ID` | `TEXT(32)` | YES | Grain key | dbt-generated identifier for a stored historical version of a record. |
| 19 | `DBT_UPDATED_AT` | `TIMESTAMP_NTZ` | YES | Snapshot metadata | Update timestamp recorded by dbt for the snapshot version. |
| 20 | `DBT_VALID_FROM` | `TIMESTAMP_NTZ` | YES | Snapshot metadata | Timestamp from which this historical version is valid. |
| 21 | `DBT_VALID_TO` | `TIMESTAMP_NTZ` | YES | Snapshot metadata | Timestamp when the version stops being valid; an open version has no closing timestamp. |

### SNAPSHOTS.RESTAURANT_SNAPSHOT

Tracks changes to restaurant attributes over time.

**Grain:** One row per historical restaurant version.

**Intended grain key:** `DBT_SCD_ID`
**Columns:** 21

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Business ID | Identifier of the restaurant. |
| 2 | `RESTAURANT_NAME` | `TEXT(16777216)` | YES | — | Name of the restaurant. |
| 3 | `CUISINE_TYPE` | `TEXT(16777216)` | YES | — | Type of food served by the restaurant. |
| 4 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the entity or activity. |
| 5 | `STREET_ADDRESS` | `TEXT(16777216)` | YES | — | Restaurant's street address. |
| 6 | `LATITUDE` | `NUMBER(9,6)` | YES | — | North-south coordinate in decimal degrees. |
| 7 | `LONGITUDE` | `NUMBER(9,6)` | YES | — | East-west coordinate in decimal degrees. |
| 8 | `AVG_PREP_TIME_MINS` | `NUMBER(38,0)` | YES | — | Average food preparation time recorded for the restaurant, in minutes. |
| 9 | `IS_ACTIVE` | `BOOLEAN` | YES | — | Whether the restaurant is active. |
| 10 | `CREATED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when this record was created in its source system. |
| 11 | `UPDATED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the record was last updated in its source system. |
| 12 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Timestamp added by the ingestion process. |
| 13 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Source file name or path recorded by the Snowflake load. |
| 14 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Position of the record in its source file. |
| 15 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake metadata identifying the source file content. |
| 16 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Time recorded by the Snowflake loading process. |
| 17 | `SOURCE_RECORD_COUNT` | `NUMBER(18,0)` | YES | Load / audit | Number of source records for the same identifier considered by the current-record model. |
| 18 | `DBT_SCD_ID` | `TEXT(32)` | YES | Grain key | dbt-generated identifier for a stored historical version of a record. |
| 19 | `DBT_UPDATED_AT` | `TIMESTAMP_NTZ` | YES | Snapshot metadata | Update timestamp recorded by dbt for the snapshot version. |
| 20 | `DBT_VALID_FROM` | `TIMESTAMP_NTZ` | YES | Snapshot metadata | Timestamp from which this historical version is valid. |
| 21 | `DBT_VALID_TO` | `TIMESTAMP_NTZ` | YES | Snapshot metadata | Timestamp when the version stops being valid; an open version has no closing timestamp. |


## MARTS

### MARTS.DIM_CAMPAIGNS

Describes marketing campaigns and promotions.

**Grain:** One row per campaign/promotion identifier.

**Intended grain key:** `CAMPAIGN_PROMO_ID`
**Columns:** 9

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `CAMPAIGN_PROMO_ID` | `TEXT(16777216)` | YES | Grain key | Identifier of the marketing campaign or promotion record. |
| 2 | `CAMPAIGN_NAME` | `TEXT(16777216)` | YES | — | Name of the marketing campaign. |
| 3 | `PROMO_CODE` | `TEXT(16777216)` | YES | Logical match (not unique) | Promotion code recorded for the order, event or campaign. |
| 4 | `DISCOUNT_TYPE` | `TEXT(16777216)` | YES | — | Type of discount, such as percentage or fixed amount. |
| 5 | `DISCOUNT_VALUE` | `NUMBER(18,4)` | YES | — | Discount value; its meaning depends on DISCOUNT_TYPE. |
| 6 | `MIN_ORDER_SUBTOTAL` | `NUMBER(18,4)` | YES | — | Minimum order subtotal required to qualify for the offer. |
| 7 | `START_DATE` | `DATE` | YES | — | Date when the campaign or promotion starts. |
| 8 | `END_DATE` | `DATE` | YES | — | Date when the campaign or promotion ends. |
| 9 | `TARGET_CITY` | `TEXT(16777216)` | YES | — | City targeted by the campaign. |

### MARTS.DIM_COURIERS

Describes courier city, vehicle and creation date.

**Grain:** One row per courier.

**Intended grain key:** `COURIER_ID`
**Columns:** 4

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `COURIER_ID` | `TEXT(16777216)` | YES | Grain key | Identifier of the delivery courier. |
| 2 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the entity or activity. |
| 3 | `VEHICLE_TYPE` | `TEXT(16777216)` | YES | — | Type of vehicle used by the courier. |
| 4 | `CREATED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when this record was created in its source system. |

### MARTS.DIM_DATE

Calendar attributes derived from order dates.

**Grain:** One row per distinct order date.

**Intended grain key:** `DATE_DAY`
**Columns:** 8

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `DATE_DAY` | `DATE` | YES | Grain key | Calendar date represented by the date dimension or metric time spine. |
| 2 | `CALENDAR_YEAR` | `NUMBER(4,0)` | YES | — | Year of the calendar date. |
| 3 | `CALENDAR_QUARTER` | `NUMBER(2,0)` | YES | — | Quarter of the calendar year, from 1 to 4. |
| 4 | `CALENDAR_MONTH` | `NUMBER(2,0)` | YES | — | Month number in the calendar year. |
| 5 | `MONTH_NAME` | `TEXT(3)` | YES | — | Name of the calendar month. |
| 6 | `DAY_OF_MONTH` | `NUMBER(2,0)` | YES | — | Day number within the month. |
| 7 | `DAY_NAME` | `TEXT(3)` | YES | — | Name of the day of the week. |
| 8 | `IS_WEEKEND` | `BOOLEAN` | YES | — | Whether the date falls on the weekend. |

### MARTS.DIM_METRIC_DATE

Independent daily time spine for the semantic layer.

**Grain:** One row per generated calendar date.

**Intended grain key:** `DATE_DAY`
**Columns:** 1

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `DATE_DAY` | `DATE` | YES | Grain key | Calendar date represented by the date dimension or metric time spine. |

### MARTS.DIM_RESTAURANTS

Describes restaurant profile and preparation time.

**Grain:** One row per restaurant.

**Intended grain key:** `RESTAURANT_ID`
**Columns:** 9

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Grain key | Identifier of the restaurant. |
| 2 | `RESTAURANT_NAME` | `TEXT(16777216)` | YES | — | Name of the restaurant. |
| 3 | `CUISINE_TYPE` | `TEXT(16777216)` | YES | — | Type of food served by the restaurant. |
| 4 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the entity or activity. |
| 5 | `LATITUDE` | `NUMBER(9,6)` | YES | — | North-south coordinate in decimal degrees. |
| 6 | `LONGITUDE` | `NUMBER(9,6)` | YES | — | East-west coordinate in decimal degrees. |
| 7 | `AVG_PREP_TIME_MINS` | `NUMBER(38,0)` | YES | — | Average food preparation time recorded for the restaurant, in minutes. |
| 8 | `IS_ACTIVE` | `BOOLEAN` | YES | — | Whether the restaurant is active. |
| 9 | `CREATED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when this record was created in its source system. |

### MARTS.DIM_USERS

Describes customer city, signup and account status.

**Grain:** One row per user.

**Intended grain key:** `USER_ID`
**Columns:** 4

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `USER_ID` | `TEXT(16777216)` | YES | Grain key | Identifier of the customer account. |
| 2 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the entity or activity. |
| 3 | `SIGNUP_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the customer account was created. |
| 4 | `ACCOUNT_STATUS` | `TEXT(16777216)` | YES | — | Status of the customer account. |

### MARTS.FCT_APP_SESSIONS

Summarizes app events and funnel milestones.

**Grain:** One row per app session.

**Intended grain key:** `SESSION_ID`
**Columns:** 14

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `SESSION_ID` | `TEXT(16777216)` | YES | Grain key | Identifier of a user's app session. |
| 2 | `SESSION_DATE` | `DATE` | YES | — | Date assigned to the app session for reporting. |
| 3 | `EVENT_COUNT` | `NUMBER(18,0)` | YES | — | Number of app events included in the session. |
| 4 | `LAST_SOURCE_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Most recent source-load timestamp used by the incremental fact. |
| 5 | `APP_OPENED_AT` | `TIMESTAMP_LTZ` | YES | — | Recorded time of the app-open milestone in the session. |
| 6 | `RESTAURANT_VIEWED_AT` | `TIMESTAMP_LTZ` | YES | — | Recorded time of the restaurant-view milestone in the session. |
| 7 | `ITEM_ADDED_AT` | `TIMESTAMP_LTZ` | YES | — | Recorded time of the item-added milestone in the session. |
| 8 | `CHECKOUT_STARTED_AT` | `TIMESTAMP_LTZ` | YES | — | Recorded time of the checkout-start milestone in the session. |
| 9 | `ORDER_PLACED_AT` | `TIMESTAMP_LTZ` | YES | — | Recorded time of the order-placed milestone in the session. |
| 10 | `OPENED_APP` | `BOOLEAN` | YES | — | Whether the session reached the app-open stage. |
| 11 | `REACHED_RESTAURANT` | `BOOLEAN` | YES | — | Whether the session reached the restaurant-view stage. |
| 12 | `REACHED_CART` | `BOOLEAN` | YES | — | Whether the session reached the cart stage. |
| 13 | `REACHED_CHECKOUT` | `BOOLEAN` | YES | — | Whether the session reached the checkout stage. |
| 14 | `COMPLETED_FUNNEL` | `BOOLEAN` | YES | — | Whether the session meets the modeled funnel completion rules. |

### MARTS.FCT_DRIVER_GPS_PINGS

Stores deduplicated courier location readings.

**Grain:** One row per GPS ping.

**Intended grain key:** `PING_ID`
**Columns:** 14

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `PING_ID` | `TEXT(16777216)` | YES | Grain key | Identifier of the GPS location reading. |
| 2 | `COURIER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the delivery courier. |
| 3 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the order. |
| 4 | `PING_TIMESTAMP` | `TIMESTAMP_LTZ` | YES | — | Time when the GPS reading was recorded. |
| 5 | `RECEIVED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the GPS reading was received by the source system. |
| 6 | `LATITUDE` | `FLOAT` | YES | — | North-south coordinate in decimal degrees. Sensitive location data. |
| 7 | `LONGITUDE` | `FLOAT` | YES | — | East-west coordinate in decimal degrees. Sensitive location data. |
| 8 | `SPEED_KMH` | `FLOAT` | YES | — | Courier speed in kilometres per hour. |
| 9 | `HEADING_DEG` | `FLOAT` | YES | — | Direction of travel in degrees. |
| 10 | `ACCURACY_M` | `FLOAT` | YES | — | Estimated location accuracy in metres. |
| 11 | `COURIER_STATUS` | `TEXT(16777216)` | YES | — | Courier activity status recorded with the GPS reading. |
| 12 | `BATTERY_PCT` | `NUMBER(38,0)` | YES | — | Device battery level as a percentage. |
| 13 | `SOURCE_RECORD_COUNT` | `NUMBER(18,0)` | YES | Load / audit | Number of source records for the same identifier considered by the current-record model. |
| 14 | `LAST_SOURCE_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Most recent source-load timestamp used by the incremental fact. |

### MARTS.FCT_ORDERS

Combines order, item, payment, refund, commission and courier cost measures.

**Grain:** One row per order.

**Intended grain key:** `ORDER_ID`
**Columns:** 44

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `ORDER_ID` | `TEXT(16777216)` | YES | Grain key | Identifier of the order. |
| 2 | `USER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the customer account. |
| 3 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the restaurant. |
| 4 | `COURIER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the delivery courier. |
| 5 | `PROMO_CODE` | `TEXT(16777216)` | YES | Logical match (not unique) | Promotion code recorded for the order, event or campaign. |
| 6 | `ORDER_STATUS` | `TEXT(16777216)` | YES | — | Current order status, such as placed, preparing, picked up, delivered or cancelled. |
| 7 | `ORDER_DATE` | `DATE` | YES | Logical match | Calendar date assigned to the order for reporting. |
| 8 | `PLACED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the order was placed. |
| 9 | `PREPARING_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the order began preparation. |
| 10 | `PICKED_UP_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the courier picked up the order. |
| 11 | `DELIVERED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the order was delivered. |
| 12 | `CANCELLED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the order was cancelled, if applicable. |
| 13 | `SUBTOTAL_AMOUNT` | `NUMBER(10,2)` | YES | — | Order subtotal before the separately recorded delivery fee and discount. |
| 14 | `DELIVERY_FEE` | `NUMBER(10,2)` | YES | — | Delivery charge recorded for the order. |
| 15 | `DISCOUNT_AMOUNT` | `NUMBER(10,2)` | YES | — | Discount amount recorded for the order. |
| 16 | `TOTAL_AMOUNT` | `NUMBER(10,2)` | YES | — | Final order amount recorded by the order system. |
| 17 | `ORDER_LINE_COUNT` | `NUMBER(18,0)` | YES | — | Number of order item lines belonging to the order. |
| 18 | `TOTAL_ITEMS` | `NUMBER(38,0)` | YES | — | Total quantity of items in the order. |
| 19 | `ITEMS_SUBTOTAL` | `NUMBER(22,2)` | YES | — | Sum of the recorded item line amounts for the order. |
| 20 | `PAYMENT_ATTEMPTS` | `NUMBER(18,0)` | YES | — | Number of payment attempt records for the order. |
| 21 | `SUCCESSFUL_PAYMENT_ATTEMPTS` | `NUMBER(13,0)` | YES | — | Number of successful payment attempts for the order. |
| 22 | `FAILED_PAYMENT_ATTEMPTS` | `NUMBER(13,0)` | YES | — | Number of failed payment attempts for the order. |
| 23 | `SUCCESSFUL_PAYMENT_AMOUNT` | `NUMBER(22,2)` | YES | — | Sum of amounts on successful payment attempts. |
| 24 | `CURRENCY` | `TEXT(16777216)` | YES | — | Currency code associated with the payment or order payment summary. |
| 25 | `CURRENCY_COUNT` | `NUMBER(18,0)` | YES | — | Number of distinct currencies found in the order's payment records. |
| 26 | `SUPPORT_TICKET_COUNT` | `NUMBER(18,0)` | YES | — | Number of support tickets included in the order refund summary. |
| 27 | `APPROVED_REFUND_AMOUNT` | `NUMBER(30,4)` | YES | — | Total refund amount from approved tickets included in the order summary. |
| 28 | `PENDING_REFUND_AMOUNT` | `NUMBER(30,4)` | YES | — | Total refund amount from pending tickets included in the order summary. |
| 29 | `MISSING_APPROVED_REFUND_AMOUNTS` | `NUMBER(13,0)` | YES | — | Number of approved refund records missing a usable amount. |
| 30 | `CONTRACT_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the restaurant commission contract. |
| 31 | `COMMISSION_PCT` | `NUMBER(18,4)` | YES | — | Commission percentage specified in the contract. |
| 32 | `MATCHING_CONTRACT_COUNT` | `NUMBER(18,0)` | YES | — | Number of commission contracts that match the order's restaurant and applicable date. |
| 33 | `ESTIMATED_COMMISSION_AMOUNT` | `NUMBER(35,2)` | YES | — | Estimated restaurant commission for the order under the matching contract. |
| 34 | `SHIFT_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the courier work shift. |
| 35 | `MATCHING_SHIFT_COUNT` | `NUMBER(18,0)` | YES | — | Number of courier shifts matching the order under the cost model's time rules. |
| 36 | `ESTIMATED_BASE_COURIER_COST` | `NUMBER(38,4)` | YES | — | Estimated share of the courier's base shift pay allocated to the order. |
| 37 | `POTENTIAL_PEAK_BONUS` | `NUMBER(18,4)` | YES | — | Potential additional peak-period courier bonus; not confirmed actual pay. |
| 38 | `IS_DELIVERED` | `BOOLEAN` | YES | — | Whether the order is classified as delivered. |
| 39 | `IS_CANCELLED` | `BOOLEAN` | YES | — | Whether the order is classified as cancelled. |
| 40 | `PREPARATION_MINUTES` | `NUMBER(24,6)` | YES | — | Modeled time spent in food preparation, in minutes. |
| 41 | `TRANSIT_MINUTES` | `NUMBER(24,6)` | YES | — | Modeled delivery travel time, in minutes. |
| 42 | `TOTAL_DELIVERY_MINUTES` | `NUMBER(24,6)` | YES | — | Modeled total time to deliver an order, in minutes. |
| 43 | `PAYMENT_RECONCILIATION_DIFFERENCE` | `NUMBER(23,2)` | YES | — | Difference between the recorded order value and successful payment amount, under the reconciliation rules. |
| 44 | `ESTIMATED_CONTRIBUTION_BEFORE_PEAK_BONUS` | `NUMBER(38,2)` | YES | — | Estimated order contribution before potential peak bonuses; not actual net profit. |

### MARTS.FCT_SUPPORT_TICKETS

Contains support details, refund amount and order-match flag.

**Grain:** One row per support ticket.

**Intended grain key:** `TICKET_ID`
**Columns:** 7

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `TICKET_ID` | `TEXT(16777216)` | YES | Grain key | Identifier of the support ticket. |
| 2 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | Identifier of the order. |
| 3 | `REASON` | `TEXT(16777216)` | YES | — | Reason recorded for the support ticket or refund. |
| 4 | `REFUND_AMOUNT` | `NUMBER(18,4)` | YES | — | Refund amount recorded for the support ticket. |
| 5 | `STATUS` | `TEXT(16777216)` | YES | — | Status of the support ticket or refund request. |
| 6 | `CREATED_AT` | `TIMESTAMP_NTZ` | YES | — | Time when this record was created in its source system. |
| 7 | `IS_ORDER_MATCHED` | `BOOLEAN` | YES | — | Whether the support ticket's order ID matches an available order. |

### MARTS.MART_DAILY_RESTAURANT_PERFORMANCE

Restaurant-level daily financial and delivery performance.

**Grain:** One row per restaurant per order date.

**Intended grain key:** `ORDER_DATE + RESTAURANT_ID`
**Columns:** 17

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `ORDER_DATE` | `DATE` | YES | Grain key | Calendar date assigned to the order for reporting. |
| 2 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the entity or activity. |
| 3 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Grain key | Identifier of the restaurant. |
| 4 | `RESTAURANT_NAME` | `TEXT(16777216)` | YES | — | Name of the restaurant. |
| 5 | `CUISINE_TYPE` | `TEXT(16777216)` | YES | — | Type of food served by the restaurant. |
| 6 | `TOTAL_ORDERS` | `NUMBER(18,0)` | YES | — | Number of orders in the restaurant-date reporting group. |
| 7 | `DELIVERED_ORDERS` | `NUMBER(13,0)` | YES | — | Number of delivered orders in the reporting group. |
| 8 | `CANCELLED_ORDERS` | `NUMBER(13,0)` | YES | — | Number of cancelled orders in the reporting group. |
| 9 | `CANCELLATION_RATE_PCT` | `NUMBER(23,2)` | YES | — | Cancelled orders as a percentage of total orders. |
| 10 | `DELIVERED_ORDER_VALUE` | `NUMBER(22,2)` | YES | — | Sum of order values for delivered orders. |
| 11 | `SUCCESSFUL_PAYMENTS_EUR` | `NUMBER(34,2)` | YES | — | Sum of successful payment amounts for eligible single-currency EUR orders. |
| 12 | `APPROVED_REFUNDS` | `NUMBER(38,4)` | YES | — | Total approved refund amount included in the restaurant-date report. |
| 13 | `AVG_PREPARATION_MINUTES` | `NUMBER(38,12)` | YES | — | Average modeled preparation duration, in minutes. |
| 14 | `AVG_TRANSIT_MINUTES` | `NUMBER(38,12)` | YES | — | Average modeled transit duration, in minutes. |
| 15 | `AVG_DELIVERY_MINUTES` | `NUMBER(38,12)` | YES | — | Average modeled total delivery duration, in minutes. |
| 16 | `ORDERS_WITH_CONTRIBUTION_ESTIMATE` | `NUMBER(18,0)` | YES | — | Count of orders with a usable contribution estimate. |
| 17 | `ESTIMATED_CONTRIBUTION_MATCHED_ORDERS` | `NUMBER(38,2)` | YES | — | Sum of estimated contribution for orders with a usable estimate. |

### MARTS.MART_MARKETING_FUNNEL

Daily app funnel counts and conversion rate.

**Grain:** One row per session date.

**Intended grain key:** `SESSION_DATE`
**Columns:** 8

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `SESSION_DATE` | `DATE` | YES | Grain key | Date assigned to the app session for reporting. |
| 2 | `TOTAL_SESSIONS` | `NUMBER(18,0)` | YES | — | Count of app sessions in the reporting date. |
| 3 | `APP_OPEN_SESSIONS` | `NUMBER(13,0)` | YES | — | Count of sessions that reached the app-open stage. |
| 4 | `RESTAURANT_VIEW_SESSIONS` | `NUMBER(13,0)` | YES | — | Count of sessions reaching the restaurant-view stage. |
| 5 | `CART_SESSIONS` | `NUMBER(13,0)` | YES | — | Count of sessions reaching the cart stage. |
| 6 | `CHECKOUT_SESSIONS` | `NUMBER(13,0)` | YES | — | Count of sessions reaching the checkout stage. |
| 7 | `CONVERTED_SESSIONS` | `NUMBER(13,0)` | YES | — | Count of sessions that completed the modeled funnel. |
| 8 | `CONVERSION_RATE_PCT` | `NUMBER(23,2)` | YES | — | Converted sessions as a percentage of app-open sessions. |

### MARTS.MART_PROMO_PERFORMANCE

Promo usage, discounts and order value.

**Grain:** One row per promo code.

**Intended grain key:** `PROMO_CODE`
**Columns:** 9

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `PROMO_CODE` | `TEXT(16777216)` | YES | Grain key | Promotion code recorded for the order, event or campaign. |
| 2 | `DELIVERED_PROMO_ORDERS` | `NUMBER(18,0)` | YES | — | Count of delivered orders with this promo code. |
| 3 | `UNIQUE_CUSTOMERS` | `NUMBER(18,0)` | YES | — | Count of distinct customers in this promo-code group. |
| 4 | `FIRST_ORDER_USAGES` | `NUMBER(13,0)` | YES | — | Count of promo uses classified as a customer's first order by the model. |
| 5 | `REPEAT_ORDER_USAGES` | `NUMBER(13,0)` | YES | — | Count of promo uses classified as repeat orders by the model. |
| 6 | `TOTAL_DISCOUNT` | `NUMBER(22,2)` | YES | — | Sum of order discounts included in the promo report. |
| 7 | `TOTAL_ORDER_VALUE` | `NUMBER(22,2)` | YES | — | Sum of order values included in the promo report. |
| 8 | `ORDERS_WITH_CONTRIBUTION_ESTIMATE` | `NUMBER(18,0)` | YES | — | Count of orders with a usable contribution estimate. |
| 9 | `ESTIMATED_CONTRIBUTION_MATCHED_ORDERS` | `NUMBER(38,2)` | YES | — | Sum of estimated contribution for orders with a usable estimate. |

## Keeping the dictionary up to date

After adding or changing a model, rerun the metadata query in Snowflake and compare its output with this dictionary. Update descriptions from the model SQL and YAML at the same time. The following read-only query was used to obtain the physical column definitions:

```sql
SELECT TABLE_SCHEMA, TABLE_NAME, ORDINAL_POSITION, COLUMN_NAME,
       DATA_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH,
       NUMERIC_PRECISION, NUMERIC_SCALE, COMMENT
FROM CDEBITE_DB.INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_SCHEMA IN ('RAW', 'STAGING', 'INTERMEDIATE', 'MARTS', 'SNAPSHOTS')
ORDER BY TABLE_SCHEMA, TABLE_NAME, ORDINAL_POSITION;
```
