"""Orchestrate the CDEBite end-to-end data pipeline."""

import logging
from datetime import timedelta

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.providers.standard.operators.empty import EmptyOperator
from airflow.sdk import DAG

# Location of our application inside Docker.
PROJECT_DIR = "/opt/cdebite"
logger = logging.getLogger(__name__)

# Use our separate Python environment.
PYTHON = f"{PROJECT_DIR}/.venv/bin/python"
DBT = f"{PROJECT_DIR}/.venv/bin/dbt"


# Tell our extractors where to find AWS credentials.
COMMON_ENV = {
    "AWS_CONFIG_FILE": "/run/cdebite/aws/config",
    "AWS_SHARED_CREDENTIALS_FILE": "/run/cdebite/aws/credentials",
    "AWS_EC2_METADATA_DISABLED": "true",
}


def report_failure(context):
    """Record a failed task in the Airflow logs."""

    task = context["task_instance"]

    logger.error(
        "CDEBite pipeline failure: DAG=%s, task=%s, run=%s",
        task.dag_id,
        task.task_id,
        task.run_id,
    )


# Default settings applied to pipeline tasks.
default_args = {
    "owner": "cdebite",
    "retries": 2,
    "retry_delay": timedelta(minutes=3),
    "execution_timeout": timedelta(minutes=45),
    "on_failure_callback": report_failure,
}


with DAG(
    dag_id="cdebite_data_pipeline",
    description="Extract, load, transform and validate CDEBite data",
    start_date=pendulum.datetime(
        2026, 12, 23, tz="Africa/Lagos"
    ),
    schedule="0 6 * * *",
    catchup=False,
    max_active_runs=1,
    default_args=default_args,
    tags=["cdebite", "etl", "snowflake", "dbt"],
) as dag:

    start = EmptyOperator(
        task_id="start_pipeline"
    )

    extract_postgres = BashOperator(
        task_id="extract_postgres",
        bash_command=(
            f"{PYTHON} "
            "-m cdebite.extractors.postgres_extractor"
        ),
        cwd=PROJECT_DIR,
        env=COMMON_ENV,
        append_env=True,
        do_xcom_push=False,
        skip_on_exit_code=None,
    )

    extract_google_sheets = BashOperator(
        task_id="extract_google_sheets",
        bash_command=(
            f"{PYTHON} "
            "-m cdebite.extractors.google_sheets_extractor"
        ),
        cwd=PROJECT_DIR,
        env=COMMON_ENV,
        append_env=True,
        do_xcom_push=False,
        skip_on_exit_code=None,
    )

    extract_s3 = BashOperator(
        task_id="extract_s3",
        bash_command=(
            f"{PYTHON} "
            "-m cdebite.extractors.s3_extractor"
        ),
        cwd=PROJECT_DIR,
        env=COMMON_ENV,
        append_env=True,
        do_xcom_push=False,
        skip_on_exit_code=None,
    )

    load_snowflake = BashOperator(
        task_id="load_snowflake_raw",
        bash_command=f"""
            set -euo pipefail

            export SNOWFLAKE_PRIVATE_KEY_PATH=/run/cdebite/pipeline_key.p8

            export SNOWFLAKE_PRIVATE_KEY_PASSPHRASE="$(
                cat /run/cdebite/pipeline_passphrase
            )"

            {PYTHON} {PROJECT_DIR}/load_snowflake.py
        """,
        cwd=PROJECT_DIR,
        do_xcom_push=False,
        skip_on_exit_code=None,
    )

    run_dbt = BashOperator(
        task_id="run_dbt_build",
        bash_command=f"""
            set -euo pipefail

            export CDEBITE_DBT_PRIVATE_KEY_PATH=/run/cdebite/dbt_key.p8

            export DBT_ENV_SECRET_CDEBITE_KEY_PASSPHRASE="$(
                cat /run/cdebite/dbt_passphrase
            )"

            if [ ! -d dbt_packages/elementary ]; then
                {DBT} deps --profiles-dir .
            fi

            {DBT} build \
                --select package:cdebite \
                --profiles-dir .
        """,
        cwd=f"{PROJECT_DIR}/dbt/cdebite",
        do_xcom_push=False,
        skip_on_exit_code=None,
    )

    end = EmptyOperator(
        task_id="pipeline_completed"
    )

    # Define the order in which our tasks run.
    start >> [
        extract_postgres,
        extract_google_sheets,
        extract_s3,
    ] >> load_snowflake >> run_dbt >> end