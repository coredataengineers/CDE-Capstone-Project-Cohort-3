# Start with the official Apache Airflow image.
FROM apache/airflow:3.4.0

# Update the previously identified vulnerable system package.
USER root

RUN apt-get update \
    && apt-get install -y \
        --no-install-recommends \
        --no-remove \
        --allow-change-held-packages \
        linux-libc-dev=6.12.122-1+deb13u0+dhi0 \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

USER airflow

# Bring our uv package manager into the image.
COPY --from=ghcr.io/astral-sh/uv:0.13.13 /uv /uvx /usr/local/bin/

# Create a separate folder for the CDEBite application.
USER root

RUN mkdir -p /opt/cdebite \
    && chown airflow:0 /opt/cdebite \
    && chmod 775 /opt/cdebite

USER airflow

WORKDIR /opt/cdebite

# Tell uv where to create our project's virtual environment.
ENV UV_PROJECT_ENVIRONMENT=/opt/cdebite/.venv
ENV UV_LINK_MODE=copy

# Copy our dependency configuration.
COPY --chown=airflow:0 pyproject.toml uv.lock README.md ./

# Copy our Python application.
COPY --chown=airflow:0 src/ ./src/

# Install the exact dependencies recorded in uv.lock.
RUN uv sync --locked --no-dev --no-editable --python 3.13

# Copy our dbt transformation project.
COPY --chown=airflow:0 dbt/cdebite/ ./dbt/cdebite/

# Copy our standalone pipeline scripts.
COPY --chown=airflow:0 scripts/ ./scripts/

# Preserve the Snowflake loader path used by our existing DAG.
COPY --chown=airflow:0 scripts/load_snowflake.py ./load_snowflake.py

# Package our Airflow DAG inside the image.
COPY --chown=airflow:0 airflow/dags/ /opt/airflow/dags/

# Allow Airflow's container user to access the project.
RUN chmod -R g=u /opt/cdebite

# Return to Airflow's normal working directory.
WORKDIR /opt/airflow