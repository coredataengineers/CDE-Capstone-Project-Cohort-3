# CDEBite | Unified Food Delivery Data Platform

An end-to-end data engineering platform that unifies transactional, application, courier and commercial data from three independent source systems into a trusted, analytics-ready Snowflake warehouse.

**Built by:** Salome Gabriel (Sallie25) — Consulting Data Engineer, solo implementation.

**Project scope:** CDEBite food delivery operations across Lisbon, Porto, Braga and Coimbra, Portugal.

**Implementation evidence:** December 2026.

| 12 datasets | 235,793 raw rows | 77 Parquet files | 43 project dbt models | 15 business metrics |
|---|---|---|---|---|

## Table of contents

- [Business problem](#business-problem)
- [Architecture](#architecture)
- [Technology stack](#technology-stack)
- [Data sources and profiling](#data-sources-and-profiling)
- [Data cleaning and transformation](#data-cleaning-and-transformation)
- [Warehouse and dimensional modeling](#warehouse-and-dimensional-modeling)
- [Incremental ingestion and orchestration](#incremental-ingestion-and-orchestration)
- [Data quality and validation](#data-quality-and-validation)
- [Business insights](#business-insights)
- [Repository structure](#repository-structure)
- [Setup and reproduction](#setup-and-reproduction)
- [CI/CD and published image](#cicd-and-published-image)
- [Security and limitations](#security-and-limitations)
- [Supporting documentation](#supporting-documentation)

## Business problem

CDEBite connects customers, restaurants and delivery couriers through a food delivery application. Its data is distributed across a relational database, cloud event files and manually maintained spreadsheets. This makes it difficult to reconcile payments, estimate order profitability, understand delivery delays and measure marketing performance.

The platform addresses four business questions:

| Problem | What the platform provides |
|---|---|
| Unclear order profitability | Order-level payment attempts, refunds, applicable commissions and estimated courier costs |
| Unexplained delivery delays | Order lifecycle durations, courier GPS readings and restaurant performance summaries |
| Unverified marketing performance | Session-level funnel milestones, promo-code usage and repeat-order analysis |
| Inconsistent reporting | Typed, standardized data, deduplicated current records, history, data tests and documented metrics |

The goal is to create a dependable data foundation for Finance, Operations, Marketing and downstream analytics. The original requirements are in [the project brief](docs/project_description.md). The brief has conflicting headquarters references; the implementation focuses on the specified Portuguese operational cities.

## Architecture

![CDEBite implemented architecture](docs/CDEBite_architecture.png)

[Architecture explanation](docs/ARCHITECTURE.md)

The platform follows an extract, load and transform (ELT) approach:

1. Apache Airflow triggers three Python extraction tasks in parallel.
2. Extractors write raw Parquet data with ingestion metadata to a single destination S3 data lake in Stockholm, Sweden (`eu-north-1`).
3. Snowflake reads the landed files through external stages using a storage integration. The local Python loader issues `COPY INTO` commands to load the RAW tables.
4. dbt instructs Snowflake to clean, deduplicate, enrich and model the data in STAGING, INTERMEDIATE and MARTS.
5. Snapshots track changes to restaurants and commission contracts; Elementary records data-quality and run artifacts.
6. The dbt semantic layer defines reusable business metrics over the facts. MetricFlow and SQL provide analytics access.

Airflow and the Python runtime are local Docker containers; raw storage and the Snowflake warehouse are in the cloud. Snowflake SQL executes in the virtual warehouse, not on the laptop. Snowflake is hosted in AWS Cape Town; the original S3 data source is in Frankfurt, separate from the destination lake. The Airflow metadata PostgreSQL database is separate from the Supabase business database.

## Technology stack

| Tool | Responsibility and reason for selection |
|---|---|
| Python 3.13, uv | Custom extraction and loading; repeatable dependency installation through a lockfile |
| psycopg | Read-only PostgreSQL source connectivity |
| boto3, PyArrow | AWS S3 access, Parquet preparation and metadata-aware ingestion |
| Google Sheets API | Programmatic extraction of manually maintained business data |
| Amazon S3 | Durable raw object storage; Parquet supports typed, columnar analytics |
| Snowflake | Central cloud analytical warehouse; separates storage from compute |
| dbt Core 1.12.8, dbt-snowflake 1.12.6 | Version-controlled SQL transformations, tests, snapshots and metrics |
| Elementary | dbt data-quality/run observability artifacts |
| MetricFlow | Consistent semantic metric queries |
| Apache Airflow 3.4.0 | Scheduled workflow dependencies, parallel extraction, retries and task logging |
| PostgreSQL 16, Redis 7.2 | Airflow metadata database and Celery task broker |
| Docker, Docker Compose | Reproducible local runtime and containerized application |
| Terraform | Repeatable AWS, Google and Snowflake infrastructure configuration and remote state |
| GitHub Actions, GHCR | Automated checks, image build and registry delivery |
| Ruff, pytest | Python linting and automated unit tests |
| Draw.io | Editable architecture, ERD, dimensional modeling and lineage documentation |

## Data sources and profiling

Before transformation, reusable profilers inspected source schemas, data types, row counts, nullable columns and Parquet metadata. The PostgreSQL inspection confirmed six source tables, six primary keys, five foreign keys and one unique email constraint. Google Sheets were inspected independently rather than assumed to follow a relational database schema.

### Source inventory

These are historical reconciliation counts from the implemented pipeline; subsequent legitimate source updates can change them.

| Source system | Dataset | RAW rows |
|---|---|---:|
| Supabase PostgreSQL | users | 2,000 |
| Supabase PostgreSQL | restaurants | 120 |
| Supabase PostgreSQL | couriers | 150 |
| Supabase PostgreSQL | orders | 15,500 |
| Supabase PostgreSQL | order_items | 38,754 |
| Supabase PostgreSQL | payments | 17,327 |
| AWS S3 Parquet | app_events | 77,490 |
| AWS S3 Parquet | driver_gps_pings | 80,073 |
| Google Sheets | restaurant_commission_contracts | 240 |
| Google Sheets | courier_shifts_incentives | 3,472 |
| Google Sheets | support_refunds_disputes | 662 |
| Google Sheets | marketing_campaigns_promos | 5 |
| **Total** | **12 datasets** | **235,793** |

### What profiling and validation revealed

| Observation | Why it matters |
|---|---|
| PostgreSQL IDs are UUIDs and monetary fields use decimal types. Some relationships and lifecycle timestamps are optional. | Preserve identifier integrity, monetary precision and meaningful missing values. |
| An order can have multiple item lines and payment attempts; 17,327 payment records exist for 15,500 orders. | Counting payment attempts as orders or summing failed attempts as collected money would distort reporting. |
| The four business spreadsheets contain text-based inputs representing dates, timestamps, percentages and monetary values. | Native numeric and date comparisons require controlled type conversion. |
| GPS data contains 80,073 rows but only 79,241 distinct ping IDs. | 832 extra versions could overcount courier activity if treated as distinct pings. |
| 220 of 662 support tickets have an order ID that cannot be matched to the order dataset. | An unmatched ticket must not be silently attached to another order. |
| Contract terms and courier compensation vary by effective date or shift period. | Matching only on restaurant or courier ID is insufficient for cost estimation. |
| Promo code alone does not establish a unique campaign relationship. | Campaign validity and business context require consideration. |
| App events are individual actions rather than one row per session. | Funnel performance requires grouping events into sessions. |

The pipeline was designed to guard against inconsistent casing, whitespace, blank strings, malformed spreadsheet conversions, repeated file loads and late-arriving source events. A guard does not imply that every possible issue was observed in the data. Source values are not edited in place.

## Data cleaning and transformation

The RAW layer preserves source values and repeated versions for auditability. Cleaning is performed downstream in dbt; it does not rewrite the source databases or spreadsheets.

| Cleaning or transformation | Implemented treatment |
|---|---|
| Extra whitespace | Applied `TRIM` to identifiers, names, email, phone and selected descriptive fields. |
| Blank text | Applied `NULLIF(TRIM(value), '')` to turn blank strings into real NULL values. |
| Inconsistent casing | Lowercased emails, city, status, vehicle, cuisine, platform and other selected categorical fields; uppercased payment currency codes. |
| Identifiers | Standardized ID text without inventing IDs or relationships; kept source UUID semantics. |
| Spreadsheet amounts and rates | Used `TRY_TO_DECIMAL(..., 18, 4)` to type commissions, fees, refunds, discounts, minimum subtotals and courier rates. |
| Spreadsheet dates and timestamps | Used `TRY_TO_DATE` and `TRY_TO_TIMESTAMP_NTZ` for contract, campaign, shift and support fields. |
| Conversion failures | Kept original `*_raw` fields alongside converted values so nonblank unparseable inputs can be tested. The conversion test passed on the recorded build. |
| Missing optional data | Preserved NULLs instead of filling missing courier assignments, lifecycle times or costs with invented values. |
| Repeated source IDs | Current-record models select the retained version per business identifier; source-record counts and RAW history support investigation. |
| GPS repetitions | Deduplicated by ping ID in the current-record/fact flow; 79,241 unique GPS facts remained. |
| Payment retries | Aggregated attempts by order; kept failed and successful counts and amounts separate. Currency-aware reporting avoids mixing currencies. |
| Support refunds | Matched tickets to orders, preserved unmatched tickets with an `is_order_matched` flag and excluded unmatched amounts from order refund summaries. |
| One-to-many detail | Aggregated order items, payments and refunds before enriching the order fact to preserve one row per order. |
| Historical contract and shift rules | Used relevant IDs and periods to match commission contracts and courier shifts; kept match counts and missing-cost estimates visible. |
| Delivery lifecycle | Derived preparation, transit and total delivery durations from order milestones. |
| Event processing | Consolidated app events into session-level funnel milestones, flags and counts. |
| Historical tracking | Used SCD Type 2 snapshots to preserve restaurant and commission-contract versions. |

Ingestion adds load timestamps; S3 objects retain source key/last-modified metadata, and Snowflake loading tracks source file, row number, file content key and load timestamp. These fields support auditing and incremental processing.

See the actual [staging models](dbt/cdebite/models/staging/), [intermediate models](dbt/cdebite/models/intermediate/) and [mart models](dbt/cdebite/models/marts/) for exact SQL rules.

## Warehouse and dimensional modeling

Snowflake database: `CDEBITE_DB`. Compute warehouse: `CDEBITE_WH` (X-Small, 60-second auto-suspend configured).

| Schema | Responsibility |
|---|---|
| RAW | 12 landed datasets with source metadata |
| CONTROL | Loading and processing metadata |
| STAGING | 12 standardization models |
| INTERMEDIATE | 18 current-record and business-logic models |
| MARTS | 13 dimensions, facts and reporting models |
| SNAPSHOTS | 2 SCD Type 2 snapshots |
| ELEMENTARY | Package-managed data-quality/observability artifacts |

There are 43 project dbt models and 30 Elementary package models (73 discovered in total). Two snapshots, two semantic models and 15 metrics were configured.

### Fact and dimension design

| Fact | Grain | Observed rows |
|---|---|---:|
| fct_orders | One row per order | 15,500 |
| fct_driver_gps_pings | One row per unique GPS ping | 79,241 |
| fct_app_sessions | One row per app session | 15,500 |
| fct_support_tickets | One row per support ticket | 662 |

Dimensions: `dim_users`, `dim_restaurants`, `dim_couriers`, `dim_campaigns`, `dim_date`, and `dim_metric_date`.

Reporting marts: `mart_daily_restaurant_performance`, `mart_marketing_funnel`, and `mart_promo_performance`.

Snapshots: `restaurant_snapshot` and `restaurant_commission_snapshot`. The semantic time spine is generated independently in `dim_metric_date`.

The physical PostgreSQL relationships and cross-source logical matches are documented separately from dbt dependency lineage. Do not join multiple detail facts directly to the order fact without controlling their grain.

- [Source ERDs](docs/ERD.md)
- [Dimensional model and reporting marts](docs/DIMENSIONAL_MODEL.md)
- [dbt lineage — 55 distinct direct dependencies](docs/DBT_LINEAGE.md)

### Data dictionary

The [complete data dictionary](docs/DATA_DICTIONARY.md) covers all **57 business objects and 831 column entries** across RAW, STAGING, INTERMEDIATE, MARTS and SNAPSHOTS. It includes actual Snowflake data types, nullability, table grain, logical keys, column meanings, metadata fields and metric definitions. Internal Elementary and CONTROL tables are outside the business dictionary.

The dictionary distinguishes dbt-tested grain keys from enforced database constraints. Column descriptions are documented from the project design and should be maintained alongside the SQL and YAML as models evolve.

## Incremental ingestion and orchestration

| Source | Incremental mechanism |
|---|---|
| PostgreSQL | Persistent watermark (bookmark) for new/updated records using the configured source timestamp fields. |
| Upstream S3 | Discover and extract new objects and preserve source metadata. |
| Google Sheets | Read sheet content, calculate a content hash and skip uploading an unchanged sheet. |
| Snowflake RAW | File-aware `COPY INTO` loading and metadata support avoidance of repeated loading. |
| dbt marts | Incremental GPS and app-session facts merge using their unique identifiers. |

Incremental extraction is polling-based, not log-based CDC. Source deletes and all late-arrival scenarios have not been exercised.

Airflow DAG: `cdebite_data_pipeline`. Schedule: daily at **06:00 WAT**. CeleryExecutor coordinates the worker, with three extraction tasks eligible to run in parallel.

```mermaid
flowchart LR
    A[start_pipeline] --> B[extract_postgres]
    A --> C[extract_s3]
    A --> D[extract_google_sheets]
    B --> E[load_snowflake_raw]
    C --> E
    D --> E
    E --> F[run_dbt_build]
    F --> G[pipeline_completed]
```

Loading waits for all extractions to succeed, dbt runs after loading, and the completion task waits for dbt. Retries, retry delay, task timeout, single active DAG run and task logging are configured. Failure callback logging is configured; delivery of an external alert and simulated failure recovery have not been independently demonstrated.

Local Airflow must remain running for the schedule to execute.

## Data quality and validation

| Check | Recorded evidence |
|---|---|
| Python lint | Ruff passed |
| Python automated tests | 14 passed, 1 intentionally skipped live AWS test |
| Terraform | Formatting and validation passed in CI for all four directories |
| dbt parsing | Successful in CI; live warehouse credentials not used for CI parsing |
| dbt build | 165 discovered data tests; 2 known warning-level exceptions, no errors |
| dbt build summary (project selection) | PASS=210, WARN=2, ERROR=0, SKIP=0, TOTAL=212 (includes models, snapshots and other build resources, not just tests) |
| Row reconciliation | 12 RAW tables, 235,793 rows, 77 Parquet files |
| Fact grain | Orders 15,500/15,500 unique; GPS 79,241/79,241; sessions 15,500/15,500 |
| Repeated runs | Unchanged raw counts and unique fact counts confirmed |
| Scheduled execution | Successful run completed in 1 minute 7 seconds |
| Published GHCR image | All seven DAG tasks passed in 1 minute 35 seconds |

The two dbt warnings are intentionally visible in staging: repeated GPS ping identifiers (832 additional versions) and unmatched support order IDs (220). They are handled downstream without discarding RAW evidence. A passing build with warnings is not a claim that all source data is flawless.

Generic tests check uniqueness, non-null values, relationships and accepted categories. Custom tests check staging row count preservation and Google Sheets conversions. Elementary provides additional observability artifacts.

## Business insights

Results recorded on 23 December 2026:

| Metric | Observed value |
|---|---:|
| Total orders | 15,500 |
| Delivered orders | 12,402 |
| Cancelled orders | 1,098 |
| Delivery completion rate | 80.01% |
| Cancellation rate | 7.08% |
| Successful EUR payments | €1,104,276.18 |
| Average delivered order value | 76.38 |
| Average delivery duration | 47.86 minutes |
| Estimated contribution before peak bonuses | -103,387.31 |
| Orders with contribution estimate | 2,261 |
| Contribution coverage | 18.23% |
| App sessions | 15,500 |
| App-open sessions | 15,495 |
| Converted sessions | 15,495 |
| Modeled conversion rate | 100% |

**Recommendations:**

- Investigate courier shift coverage and actual cost allocation: the negative contribution estimate is only for 2,261 delivered orders, not a company-wide profit result. Peak bonuses are excluded.
- Investigate delivery delays by comparing preparation and transit durations by restaurant, city and time. No service-level target was given, so an average duration alone does not prove delays.
- Validate event collection and abandoned sessions before accepting the unusually high 100% app conversion rate.
- Resolve unmatched support order IDs and use matched refunds for order-level reporting. Failed payment attempts are not collected funds.

All 15 metrics returned SQL results. Twelve matched the previously recorded benchmarks available for comparison; three still require exact earlier MetricFlow outputs for full cross-engine reconciliation. See [KPI validation, SQL and recommendations](docs/KPI_VALIDATION.md).

## Repository structure

Main tracked components (abridged; generated files and private credentials omitted):

```text
.
├── .github/workflows/           # Automated CI and delivery workflow
├── airflow/
│   └── dags/cdebite_pipeline.py # Orchestration
├── dbt/cdebite/
│   ├── models/
│   │   ├── staging/
│   │   ├── intermediate/
│   │   └── marts/
│   ├── snapshots/
│   ├── tests/
│   ├── macros/
│   └── dbt_project.yml
├── docs/                        # Technical and business documentation
├── scripts/
│   ├── dbt_auth.sh               # dbt authentication helper
│   └── load_snowflake.py         # Standalone warehouse loader
├── src/cdebite/
│   ├── config/                  # Settings and dataset registry
│   ├── extractors/              # PostgreSQL, S3, Google Sheets
│   ├── loaders/                 # S3 and Snowflake loading
│   ├── profiling/               # Source and Parquet inspection
│   └── utils/                   # Connections and watermark
├── terraform/
│   ├── state_bucket/
│   ├── aws/
│   ├── google/
│   └── snowflake/
├── tests/
├── .env.example
├── .dockerignore
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
├── uv.lock
└── README.md
```

## Setup and reproduction

This section describes the configured Linux environment and how to reproduce the pipeline. A fresh deployment needs its own authorized cloud accounts, source permissions, IAM trust configuration, backend settings, credentials and local mount paths. It is not a one-command public demo with embedded credentials.

### 1. Prerequisites and clone

Install Git, uv (Python 3.13), Terraform, AWS CLI, Docker Engine and Docker Compose. Access to the original capstone sources must be authorized; cloning the repository does not grant access.

```bash
git clone https://github.com/Sallie25/CDEbite-food-delivery-unified-data-platform.git
cd CDEbite-food-delivery-unified-data-platform

uv sync --locked
```

Prepare the local configuration without overwriting an existing working file:

```bash
test -e .env || cp .env.example .env
chmod 600 .env
```

Use [the environment template](.env.example), [settings](src/cdebite/config/settings.py) and Compose configuration to provide the required variables and file paths. Values must belong to your own authorized environment.

| Configuration | Requirement |
|---|---|
| Source AWS profile | Read access to the original S3 objects and SSM parameter; implemented name `cde-source` |
| Target AWS profile | Access to the destination S3 data lake, Terraform state and related resources; implemented name `personal-target` |
| Supabase | SSM credentials retrieved with decryption; official TLS CA certificate |
| Google | Four sheets copied to a private Google account; authorize the service account on them and supply its credential file |
| Snowflake loader | Account, warehouse, database, RAW schema, pipeline user/role, encrypted private key and passphrase |
| dbt | Separate dbt identity, role, key/passphrase and local `dbt/cdebite/profiles.yml` |
| Airflow | Private `airflow/.env` with deployment settings, host UID, project directory and Fernet key |

Do not store actual credentials, private keys, passphrases or state files in Git. Update all host bind-mount paths to match the new machine. Do not print the rendered Compose configuration or environment when it includes secrets.

Inspect source access privately before writing any data:

```bash
aws configure list-profiles

uv run python -m cdebite.profiling.inspect_postgres
uv run python -m cdebite.profiling.postgres_profiler
uv run python -m cdebite.profiling.inspect_google_sheets
uv run python -m cdebite.profiling.s3_profiler
```

### 2. Provision the cloud infrastructure (new authorized deployment only)

The existing deployed environment does not require reapplying Terraform merely to run the pipeline.

Terraform directories serve distinct purposes:

1. `terraform/state_bucket/` — bootstrap the secure S3 state bucket, then migrate the state to the configured backend as appropriate.
2. `terraform/aws/` — create destination S3 and Snowflake read-access IAM resources.
3. `terraform/google/` — provision Google service account infrastructure; share the private sheets with that account.
4. `terraform/snowflake/` — create the storage integration, database, schemas, warehouse, service identities, roles, stages and permissions.

For a new environment, configure the bucket names, backend, region, project inputs and credentials in each directory. The AWS/Snowflake integration requires a staged trust setup: provision the required IAM role/integration, obtain Snowflake's storage AWS identity and external ID, update authorized AWS trust, and verify stage access before loading. The original environment also required an AWS organization policy exception for the specific Snowflake read role. Do not broaden permissions to bypass access policies.

A review cycle in each directory, after its prerequisites and backend exist, is:

```bash
# Example from the repository root; repeat in the relevant directory.
cd terraform/aws

terraform init
terraform fmt -check
terraform validate
terraform plan
```

Review the plan and cost implications before running `terraform apply` in that directory. Follow the dependency order above, adapting the bootstrap and trust steps to the environment. Never apply against another person's existing infrastructure or copy production state to a new account.

Return to the project root before application commands.

### 3. Run the pipeline components manually (optional)

These commands assume the configured local credentials can access the provisioned services. They perform actual data reads/writes. Do not run alongside an active Airflow pipeline.

```bash
uv run python -m cdebite.extractors.postgres_extractor
uv run python -m cdebite.extractors.s3_extractor
uv run python -m cdebite.extractors.google_sheets_extractor

uv run python scripts/load_snowflake.py
```

Configure the local dbt profile and secure authentication using the project's `scripts/dbt_auth.sh` helper (review it before sourcing it). In the dbt directory:

```bash
cd dbt/cdebite

uv run dbt deps
uv run dbt debug --profiles-dir .
uv run dbt parse --profiles-dir .
uv run dbt build --select package:cdebite --profiles-dir .
```

For local exploration of the transformations and dependency graph:

```bash
uv run dbt docs generate --profiles-dir .
uv run dbt docs serve --profiles-dir .
```

The standalone MetricFlow environment is separate from the Python 3.13 application runtime (Python 3.12 was used in the verified semantic-layer setup). The SQL reproduction queries are available in [KPI validation](docs/KPI_VALIDATION.md).

### 4. Run through Airflow and Docker

From the repository root, prepare the private Airflow environment file and local folders. On a new setup, configure the host UID, project directory and a unique Fernet key; on an existing setup, preserve the original Fernet key and metadata database. Make sure mounts point to the required configuration and secrets described above.

```bash
mkdir -p airflow/dags airflow/config airflow/logs airflow/plugins

docker compose --env-file airflow/.env config --quiet
docker compose --env-file airflow/.env build airflow-worker

# Initialize the metadata database for a new deployment.
docker compose --env-file airflow/.env up airflow-init

docker compose --env-file airflow/.env up -d
docker compose --env-file airflow/.env ps
```

Open [Airflow](http://localhost:8082), sign in using the configured private Airflow credentials, find `cdebite_data_pipeline`, and trigger a run. Confirm that all seven tasks succeed. Enable the schedule only when the environment is ready.

Use the validation SQL in the [GHCR runbook](docs/GHCR_IMAGE_DEMO_RUNBOOK.md) and [KPI report](docs/KPI_VALIDATION.md) to verify warehouse results. Pause the DAG when it should not schedule new runs.

### 5. Development checks

From the repository root:

```bash
uv run ruff check src/ tests/ scripts/ airflow/dags/
uv run pytest -q -rs tests/
terraform fmt -check -recursive terraform/
```

The intentionally opt-in live AWS test is skipped by default. Use an authorized isolated test environment if enabling it.

## CI/CD and published image

GitHub Actions automates Ruff, pytest, dbt parse, Terraform formatting/validation in four directories, and secret detection. After successful checks, it builds the Airflow image and runs smoke tests. Publishing is performed for the main branch using GitHub Container Registry.

The Docker image packages the Python code, loader, dbt project and Airflow DAG. The app dependencies are installed in an isolated uv environment; Airflow continues using its own runtime. Secrets are injected or mounted at runtime, not baked into the image.

| Artifact | Value |
|---|---|
| Registry image | `ghcr.io/sallie25/cdebite-airflow` |
| Historical successfully tested tag | `8b88310266c968cd5050b70f7052c7370e02279d` |
| Historical manifest digest | `sha256:31928d49f7a149430e88669f94f6373a8ee68d424d4b001ec1bfb22e48ab688d` |

[View GitHub Actions](https://github.com/Sallie25/CDEbite-food-delivery-unified-data-platform/actions)

To pull the exact historically tested image:

```bash
docker pull ghcr.io/sallie25/cdebite-airflow:8b88310266c968cd5050b70f7052c7370e02279d
```

The [published image deployment and validation runbook](docs/GHCR_IMAGE_DEMO_RUNBOOK.md) explains how to smoke-test the image, use a temporary Compose configuration to run its packaged DAG and loader, preserve the existing metadata volume, validate Snowflake results, and restore the original environment.

This test was successful on the previously configured environment, not an independent fresh-machine installation.

## Security and limitations

**Implemented practices**

- AWS source and target access are separated; the source PostgreSQL connection retrieves credentials from SSM and uses TLS certificate verification with read-only transactions.
- Terraform manages cloud infrastructure and remote state in S3. Snowflake stage access uses a storage integration rather than embedding AWS keys in SQL.
- Separate Snowflake service identities and roles support loading and transformation using encrypted RSA keys.
- Runtime credentials remain outside the image and repository. Git secret detection passed in CI; this is not proof of zero secrets or vulnerabilities.
- Restrict access to personal identifiers, contact details, geographical coordinates and transaction references; customer personal contact data is not included in the user dimension.
- The Snowflake virtual warehouse is configured to auto-suspend to limit idle compute.

**Scope and next improvements**

- Airflow orchestration is local. A deployed cloud scheduler with durable infrastructure, backups, monitoring and external alert delivery would improve production availability.
- External failure notification and simulated retry/recovery scenarios need further testing.
- Repeated unchanged-data execution was validated; changed and late-arriving records, deletes and snapshot changes require additional controlled test scenarios.
- Full image vulnerability scanning is not claimed. The image build, dependency checks and smoke tests passed, and a system package was patched; a comprehensive scan was not completed successfully.
- Terraform bootstrap used privileged administration where necessary; further reduce privileges and move runtime passphrase handling to a managed secret store for a production deployment.
- Correct missing cost mappings and unmatched support IDs before using incomplete estimates as company-wide profitability figures. Further validate the unusually high app conversion rate.
- Business outputs are BI-ready, but an interactive dashboard is not required by the original brief and is outside the demonstrated implementation.

## Supporting documentation

| Document | Contents |
|---|---|
| [Project brief](docs/project_description.md) | Original business scenario and deliverables |
| [Architecture](docs/ARCHITECTURE.md) | Data flow, deployment boundaries and technology decisions |
| [Source ERDs](docs/ERD.md) | PostgreSQL constraints and unified cross-source relationships |
| [Dimensional model](docs/DIMENSIONAL_MODEL.md) | Fact grain, dimensions, reports and semantic model |
| [dbt lineage](docs/DBT_LINEAGE.md) | Actual source-to-model dependencies |
| [Data dictionary](docs/DATA_DICTIONARY.md) | All 831 column entries, types, meanings and keys |
| [KPI validation](docs/KPI_VALIDATION.md) | Metric SQL, results, limitations and recommendations |
| [GHCR deployment runbook](docs/GHCR_IMAGE_DEMO_RUNBOOK.md) | Published image pull, checks, execution and environment restoration |
| [Project tracker](docs/PROJECT_TRACKER.md) | Original planning and milestone history |

---

Built as a solo data engineering capstone implementation by Salome Gabriel.
