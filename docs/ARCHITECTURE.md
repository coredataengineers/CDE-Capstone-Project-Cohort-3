# CDEBite — end-to-end architecture

![CDEBite Architecture](CDEBite_architecture.png)


## Architecture overview

CDEBite combines operational, event and business data from three source systems. Apache Airflow coordinates Python extraction and loading tasks on a local Docker Compose installation. AWS S3 stores raw data as Parquet, while Snowflake stores and processes the analytical data. dbt defines the transformations, tests, snapshots and business metrics; Snowflake executes the transformation SQL.

### Data sources

| Source | Datasets | Extraction approach |
|---|---:|---|
| Supabase PostgreSQL | 6 | Python/psycopg; watermark-based incremental extraction |
| AWS S3 | 2 | Python/boto3; incremental object extraction and Parquet preparation |
| Google Sheets | 4 | Google Sheets API; content-hash-based extraction |
| **Total** | **12** | |

PostgreSQL provides users, restaurants, orders, order items, payments and couriers. S3 provides app events and driver GPS pings. Google Sheets provides restaurant commission contracts, courier shifts and incentives, support refunds and disputes, and marketing campaigns and promotions.

### Processing flow

1. The Airflow DAG schedules and coordinates extraction from the three sources in parallel.
2. Python prepares and writes Parquet data to the destination S3 raw data lake in Stockholm (eu-north-1).
3. The local Python Snowflake loader issues SQL commands to read the Parquet files through external stages backed by the S3 storage integration, loading the RAW tables.
4. dbt cleans, joins, deduplicates and models the RAW data into STAGING, INTERMEDIATE and MARTS.
5. dbt snapshots track historical changes to restaurants and commission contracts. The snapshot branch is separate from the main transformation path; the diagram does not imply that every mart depends on snapshots.
6. Elementary records data quality and run-observability information. dbt tests are executed as part of the build.
7. The semantic layer defines business metrics over the analytical marts. MetricFlow queries were validated against Snowflake; a dashboard is optional future work.

## Deployment boundaries

| Environment | Responsibility |
|---|---|
| Local Docker Compose | Airflow API server, scheduler, DAG processor, Celery worker, triggerer, PostgreSQL metadata database and Redis broker; Python extractors, loader and dbt CLI |
| AWS cloud | S3 destination data lake, access policies and Terraform remote state |
| Snowflake cloud | Storage integration, external stages, RAW and CONTROL schemas, warehouse compute, transformed data, snapshots and Elementary artifacts |
| GitHub | Source control, automated checks, image build and publishing to GitHub Container Registry |

Airflow and dbt send instructions to Snowflake; Snowflake executes the SQL. The Airflow PostgreSQL metadata database is not the Supabase PostgreSQL business-data source. The destination S3 data lake is separate from the upstream S3 source.

## Orchestration

- DAG: `cdebite_data_pipeline`
- Schedule: daily at 06:00 WAT
- Three parallel extraction tasks; RAW loading waits for all three to succeed.
- RAW loading is followed by dbt build and the completion task.
- Task retry policies and logging are configured; simulated failure recovery and external alert delivery have not been independently demonstrated.
- The local runtime must be running for automatic scheduling to take place.

## Infrastructure, security and delivery

- Terraform manages AWS, Google and Snowflake infrastructure, with remote state stored in S3.
- AWS source and target profiles, Google service account credentials and Snowflake RSA key-pair authentication are supplied at runtime. Credentials are kept outside the image and are not included in this document.
- Separate Snowflake pipeline and dbt roles are used for loading and transformations.
- GitHub Actions automates Python linting/testing, Terraform validation, dbt parsing, secret detection, Docker build and smoke checks. The image is published to GHCR.
- The published image was pulled and successfully executed end-to-end on the existing configured environment. This is not a proof of a completely fresh installation.
- A comprehensive container vulnerability scan is not claimed.

See the [GHCR image demonstration runbook](GHCR_IMAGE_DEMO_RUNBOOK.md) for repeatable pull, validation, execution and restoration steps.

## Validation snapshot

| Measure | Observed result |
|---|---:|
| RAW source datasets | 12 |
| RAW records | 235,793 |
| Parquet files at ingestion reconciliation | 77 |
| Orders in fact table | 15,500 |
| Unique GPS ping facts | 79,241 |
| App session facts | 15,500 |
| dbt models (including 30 Elementary package models) | 73 |
| dbt snapshots | 2 |
| dbt semantic models | 2 |
| dbt metrics | 15 |
| Registry-image end-to-end run | 7/7 successful tasks |

These are historical evidence counts from the project build, not permanent limits. A later run can change them when legitimate source data arrives. Stable counts and unique fact keys were verified on repeated runs with unchanged source data.
