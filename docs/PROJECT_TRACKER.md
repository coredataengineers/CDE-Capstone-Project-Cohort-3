# CDEBite Unified Data Platform - Solo Project Tracker

- **Project Name:** CDEBite Unified Data Platform (CDE Capstone Cohort 3 - Solo Build)
- **Start Date:** 2026-12-10
- **Target Finish:** 2026-12-17 (Buffer: Dec 16-17)
- **Hard Deadline:** 2026-12-23 (Emergency Reserve: Dec 18-23)
- **Days Left (as of 2026-12-12):** 5 days
- **Daily Schedule:** 4:00-9:00 AM + 1:00-3:00 PM (7 hrs/day); Mon/Tue on-site workdays: 2:00-7:00 AM (5 hrs/day)

## Master Task Tracker
| ID | Step | Milestone | Planned Date | Est. Hrs | Status | Evidence | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 0.1 | Project story, checklist & clarifications | M0 | 2026-12-10 | 1.0 | Done | Reviewed brief & 4 Google Sheets | Verified tab names & dirty UUIDs |
| 0.2 | Architecture walkthrough & diagram | M0 | 2026-12-11 | 1.5 | Done | Approved 4-layer diagram | Save PNG/SVG into `docs/` |
| 0.3 | Git auth (`gh`), `.gitignore`, `.env.example`, `uv` & folders | M0 | 2026-12-12 | 1.5 | Done | Confirmed M0 complete | Secrets blocked before commit |
| 1.1 | Read Terraform AWS & Snowflake docs | M1 | 2026-12-12 | 0.5 | In progress | - | S3, remote backend, IAM, Snowflake |
| 1.2 | Provision S3 state bucket, Raw S3 bucket & IAM policy (`terraform/`) | M1 | 2026-12-12 | 2.0 | Not started | - | Least-privilege S3 + SSM `eu-central-1` |
| 1.3 | Provision Snowflake DW, DB & schemas (`RAW`, `STAGING`, `INTERMEDIATE`, `MARTS`) | M1 | 2026-12-12 | 1.5 | Not started | - | `X-SMALL`, `auto_suspend = 60` |
| 2.1 | Core config (`pydantic-settings`), logging & S3 Parquet loader (`_loaded_at`) | M2 | 2026-12-12 | 2.0 | Not started | - | Shared by all 3 extractors |
| 2.2 | Lane 1: Supabase Postgres extractor (SQLAlchemy ORM + SSM) | M2 | 2026-12-13 | 2.5 | Not started | - | 6 tables, incremental watermarks |
| 2.3 | Lane 2: CDEBite S3 Parquet extractor (`boto3` + lookback window) | M2 | 2026-12-13 | 2.0 | Not started | - | `App_Events` & `Driver_gps_pings` |
| 2.4 | Lane 3: Google Sheets extractor (`gspread` raw strings) | M2 | 2026-12-13 | 2.0 | Not started | - | 4 copied sheets + Service Account |
| 2.5 | `pytest` unit tests & fixtures (`tests/`) | M2 | 2026-12-13 | 1.5 | Not started | - | Mock S3/SSM/Sheets |
| 3.1 | Snowflake External Stage & `COPY INTO` `RAW` tables | M3 | 2026-12-14 | 1.5 | Not started | - | Idempotent Parquet load |
| 3.2 | dbt `sources.yml` (freshness) + `staging` models (contracts + generic tests) | M3 | 2026-12-14 | 3.0 | Not started | - | Incremental + `enforce_schema_contract` |
| 3.3 | dbt `intermediate` models (`unique_key`) + 2 custom singular tests | M3 | 2026-12-14 | 2.5 | Not started | - | Deduplicate retries & join entities |
| 3.4 | dbt `marts` (contracts + `unique_key`), `metrics` & `SCD` snapshots | M3 | 2026-12-15 | 3.0 | Not started | - | Strict `sources->staging->int->marts->metrics/SCD` |
| 4.1 | Airflow DAG (`dags/cdebite_elt_dag.py`) with retries, idempotency & alerts | M4 | 2026-12-15 | 2.5 | Not started | - | Orchestrates extract -> load -> dbt |
| 4.2 | Production `Dockerfile` & local `docker-compose.yml` verification | M4 | 2026-12-15 | 1.5 | Not started | - | Packages Python, Airflow & dbt |
| 4.3 | GitHub Actions CI (`ruff` + `pytest`) & CD (build & push to Docker Hub) | M4 | 2026-12-16 | 1.5 | Not started | - | Encrypted GitHub Secrets |
| 5.1 | Bonus business insights queries & recommendations | M5 | 2026-12-16 | 1.5 | Not started | - | Profitability, delays, promo retention |
| 5.2 | Complete `README.md`, architecture diagram export & `dbt docs` | M5 | 2026-12-16 | 3.0 | Not started | - | Setup, env vars, limits, troubleshooting |
| 5.3 | Executive presentation slides | M5 | 2026-12-17 | 2.5 | Not started | - | Management deck |
| 5.4 | Final secrets audit (`git log` / `.gitignore` check) & submission | M5 | 2026-12-17 | 1.0 | Not started | - | Verify zero secrets & submit repo link |

## Daily Log
- **2026-12-10 - 2026-12-11:** Completed brief analysis, inspected 4 Google Sheets, finalized 4-layer architecture diagram.
- **2026-12-12:** M0 complete; initialized solo `docs/PROJECT_TRACKER.md` and started M1 (Terraform).

## Blockers & Risks
- **Mon/Tue On-Site Workdays (Dec 14-15):** Capped at 5 hrs/day (`2:00-7:00 AM`); staying on pace over Sat-Sun keeps M3 and M4 safe.

## Scope-Cut List (Emergency Only - Never Drop Mandatory Items)
1. Bonus business insights queries/charts (Item 5.1)
2. Extra presentation visual polish (Item 5.3)
3. Non-core analytical helper models beyond core star schema