"""Registry of CDEBite datasets and their Snowflake stages."""

RAW_DATASETS = {
    # PostgreSQL datasets
    "users": "POSTGRES_STAGE",
    "restaurants": "POSTGRES_STAGE",
    "orders": "POSTGRES_STAGE",
    "order_items": "POSTGRES_STAGE",
    "payments": "POSTGRES_STAGE",
    "couriers": "POSTGRES_STAGE",

    # Google Sheets datasets
    "restaurant_commission_contracts": "GOOGLE_SHEETS_STAGE",
    "courier_shifts_incentives": "GOOGLE_SHEETS_STAGE",
    "support_refunds_disputes": "GOOGLE_SHEETS_STAGE",
    "marketing_campaigns_promos": "GOOGLE_SHEETS_STAGE",

    # S3 datasets
    "app_events": "S3_STAGE",
    "driver_gps_pings": "S3_STAGE",
}