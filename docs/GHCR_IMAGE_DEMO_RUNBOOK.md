# CDEBite — Pull, Test and Run the Published Docker Image

**Purpose:** Demonstrate that the CDEBite data pipeline works using a Docker image downloaded from GitHub Container Registry (GHCR), rather than rebuilding it from local source code.

**Owner:** Salome Gabriel (Sallie25)
**First successful end-to-end registry test:** 23 December 2026, approximately 11:15–11:17 AM WAT; 7/7 tasks succeeded in 1 minute 35 seconds.
**Suggested repository location for this document:** `docs/GHCR_IMAGE_DEMO_RUNBOOK.md`

---

## 1. Before you begin

This runbook is written for Bash on the existing CDEBite Linux environment. Run the steps in order. Do not paste the entire document into a terminal.

You need:

- Docker Engine and Docker Compose.
- The CDEBite repository and its original working `docker-compose.yml`.
- A working local Airflow environment, including PostgreSQL (Airflow's metadata database) and Redis.
- The original local image, `cdebite-airflow:3.4.0`, so you can restore the environment.
- The project `.env`, `airflow/.env`, valid AWS source and target profiles, Google service account credentials, PostgreSQL CA certificate, Snowflake pipeline and dbt private keys/passphrases, and dbt profile. Keep these private.
- Access to the source systems, S3 destination and Snowflake infrastructure.

This is **a test on an already configured installation**, not a fresh-install guide for a new machine. A new engineer must first set up their own authorized infrastructure, credentials, file paths and Airflow database. The image alone cannot supply those prerequisites.

### What the test changes

It temporarily replaces the five Airflow service containers with containers using the published GHCR image. It reuses the existing Airflow metadata database, Redis, configuration, logs and credentials.

It does not intentionally replace PostgreSQL or Redis, recreate the AWS or Snowflake infrastructure, or modify the original Compose file. The pipeline will make its normal reads and writes to the data platform, so use only an authorized environment and be mindful of cloud compute charges.

**Never use** `docker compose down -v`, `docker system prune -a --volumes`, or `terraform destroy` as part of this demo.

---

## 2. Check the original environment

Open a terminal in the project root:

```bash
cd ~/CDE-Capstone-Project-Cohort-3
```

If the local folder was renamed, use the actual path instead. Renaming a GitHub repository does not automatically rename your local folder.

```bash
git status --short --branch
docker compose version

docker compose --env-file airflow/.env -f docker-compose.yml config --quiet
docker compose --env-file airflow/.env -f docker-compose.yml config --images
docker compose --env-file airflow/.env -f docker-compose.yml ps

docker image inspect cdebite-airflow:3.4.0 --format '{{.Id}}'
```

Confirm that the five Airflow containers are healthy and use the local image, and PostgreSQL and Redis are healthy. If this is not your original setup, stop and investigate. If the original local image is missing, restore/build it using the original project instructions before continuing.

Record the database container IDs and original Compose checksum for comparison later:

```bash
docker inspect --format '{{.Name}} {{.Id}}' \
    cdebite-postgres-1 cdebite-redis-1

sha256sum docker-compose.yml
docker system df
```

Save the outputs privately. The Compose project name used throughout this guide is `cdebite`.

---

## 3. Pause the DAG before replacing containers

1. Open [http://localhost:8082](http://localhost:8082).
2. Find `cdebite_data_pipeline`.
3. Note whether the DAG is currently paused or unpaused, so you can restore that setting at the end.
4. Switch the DAG off (paused).
5. Open **DAG Runs** and confirm there are no running or queued runs. Allow any existing run to finish before continuing.

If the DAG disappears from the list after pausing, clear the **Paused state: Active Dags** filter and verify the toggle is off.

Pausing stops automatic scheduling; it does not cancel a task that is already running or delete execution history.

Optional: run the SQL in section 9 now to capture a before-test baseline.

---

## 4. Pull the published image from GHCR

Use the exact version that was successfully tested:

```bash
export CDEBITE_AIRFLOW_IMAGE="ghcr.io/sallie25/cdebite-airflow:8b88310266c968cd5050b70f7052c7370e02279d"

docker manifest inspect "$CDEBITE_AIRFLOW_IMAGE" > /dev/null

docker pull "$CDEBITE_AIRFLOW_IMAGE"

docker image inspect "$CDEBITE_AIRFLOW_IMAGE" \
    --format 'Image ID: {{.Id}} | Digests: {{json .RepoDigests}}'
```

Expected digest for the original tested pull:

```text
sha256:31928d49f7a149430e88669f94f6373a8ee68d424d4b001ec1bfb22e48ab688d
```

A digest identifies exact image content. A tag is a name that can be updated. If reproducing the historical test and the digest has changed, stop and verify the intended artifact.

To demo a newer published release, deliberately substitute its confirmed commit tag. The `latest` tag can change. Do not blindly use `git rev-parse HEAD` unless that commit was published by CI/CD.

If the GHCR package is still public, a Docker Hub token is not needed to pull it. If access changes, use an authorized GHCR login; never expose tokens on screen.

### Where was it downloaded?

```bash
docker image ls ghcr.io/sallie25/cdebite-airflow
docker info --format '{{.DockerRootDir}}'
docker system df
```

Docker manages the downloaded image layers in its own storage (which can also involve a separate containerd store). It is not downloaded as a regular file into the project directory. Do not manually delete files from Docker storage.

---

## 5. Smoke-test the image by itself

A smoke test is a quick check that the necessary components are present and can load. This command runs a temporary container, without the project's local source-file mounts or live credentials. It does not execute the data pipeline.

```bash
docker run --rm \
    --entrypoint bash \
    "$CDEBITE_AIRFLOW_IMAGE" \
    -ec '
        echo "===== PYTHON DEPENDENCIES ====="
        /opt/cdebite/.venv/bin/python -c "
import cdebite
import boto3
import psycopg
import pyarrow
import snowflake.connector
print(\"Python dependencies available\")
"

        echo "===== AIRFLOW ====="
        airflow version

        echo "===== DBT ====="
        /opt/cdebite/.venv/bin/dbt --version

        echo "===== PACKAGED FILES ====="
        ls -l /opt/airflow/dags/cdebite_pipeline.py
        ls -l /opt/cdebite/scripts/load_snowflake.py
        ls -l /opt/cdebite/load_snowflake.py
        ls -l /opt/cdebite/dbt/cdebite/dbt_project.yml

        echo "===== SYSTEM PACKAGE ====="
        dpkg-query -W linux-libc-dev

        echo "===== ALL IMAGE CHECKS PASSED ====="
    '
```

For the tested release, expect Airflow 3.4.0, dbt Core 1.12.8, dbt Snowflake adapter 1.12.6 and Linux headers 6.12.122-1+deb13u0+dhi0. A later release may have different versions.

Stop if the command fails. Checking a package version is not a full vulnerability scan.

---

## 6. Create and edit a temporary Compose file

Keep the original configuration intact.

```bash
cp -i docker-compose.yml docker-compose.registry-test.yml
code docker-compose.registry-test.yml
```

If prompted to overwrite an existing copy, decline unless you have confirmed it is an obsolete test file.

### Change A: use the registry image

Find:

```yaml
image: cdebite-airflow:3.4.0
```

Replace with:

```yaml
image: ${CDEBITE_AIRFLOW_IMAGE}
```

Keep the original project name `cdebite` and the remaining services, networks and volumes. The `build:` configuration can remain because the startup command will explicitly prevent a build.

### Change B: remove every local DAG bind mount

Find and remove **both** entries if present, including the worker-specific one:

```yaml
- ${AIRFLOW_PROJ_DIR:-.}/dags:/opt/airflow/dags
- ./airflow/dags:/opt/airflow/dags
```

These entries may be in separate sections: one in the shared Airflow configuration and another specifically under `airflow-worker`.

### Change C: remove the local loader bind mount

Remove the volume entry whose **container destination** is:

```text
/opt/cdebite/load_snowflake.py
```

Do not delete the script from your laptop. We only want to remove the temporary Compose reference to the host copy.

### Keep runtime mounts

Leave the configuration, logs, plugins, AWS credentials, project environment file, Google service account JSON, PostgreSQL certificate, Snowflake keys/passphrase files and dbt profile mounts unchanged.

If an updated version of Compose mounts other local Python, dbt, or application code over packaged paths, review those mounts too before claiming the test uses only packaged application code. Do not remove runtime credential mounts.

### Validate the temporary configuration

```bash
grep -nE '/opt/airflow/dags|/opt/cdebite/load_snowflake.py' \
    docker-compose.registry-test.yml
```

For the tested configuration, no matching mount lines should remain.

```bash
docker compose --env-file airflow/.env \
    -f docker-compose.registry-test.yml config --quiet

docker compose --env-file airflow/.env \
    -f docker-compose.registry-test.yml config --images

git diff -- docker-compose.yml
```

The Airflow services should reference the chosen GHCR tag. PostgreSQL should still be `postgres:16` and Redis should still be `redis:7.2-bookworm` for the original setup. The original Compose file should remain unchanged.

Do not display the entire resolved Compose configuration in a public demo, since it may contain sensitive values.

---

## 7. Replace only the Airflow containers

Double-check that the DAG is paused, no runs are active or queued, and PostgreSQL and Redis are healthy.

```bash
docker compose \
    --env-file airflow/.env \
    -f docker-compose.registry-test.yml \
    up -d \
    --no-build \
    --pull never \
    --no-deps \
    --force-recreate \
    airflow-apiserver \
    airflow-scheduler \
    airflow-dag-processor \
    airflow-worker \
    airflow-triggerer
```

| Option | Meaning |
|---|---|
| `-d` | Run in the background. |
| `--no-build` | Do not build a local image. |
| `--pull never` | Use the previously downloaded image. |
| `--no-deps` | Do not start or recreate dependency services. |
| `--force-recreate` | Replace the selected containers. |

### Verify service health and image identity

```bash
docker compose --env-file airflow/.env \
    -f docker-compose.registry-test.yml ps

for service in airflow-apiserver airflow-scheduler airflow-dag-processor airflow-worker airflow-triggerer; do
    docker inspect --format '{{.Name}} | {{.Config.Image}} | {{.Image}}' \
        "cdebite-${service}-1"
done

docker image inspect "$CDEBITE_AIRFLOW_IMAGE" --format '{{.Id}}'

docker inspect --format '{{.Name}} {{.Id}}' \
    cdebite-postgres-1 cdebite-redis-1
```

Wait until all seven services show healthy. All five Airflow containers should use the GHCR image with the same image ID as the downloaded image. Compare PostgreSQL and Redis IDs with section 2: they should be unchanged.

### Verify actual mounts and packaged code

```bash
for service in airflow-worker airflow-dag-processor; do
    echo "===== $service ====="
    docker inspect --format '{{range .Mounts}}{{println .Type .Destination}}{{end}}' \
        "cdebite-${service}-1"
done

docker exec cdebite-airflow-worker-1 ls -l \
    /opt/airflow/dags/cdebite_pipeline.py \
    /opt/cdebite/load_snowflake.py

docker exec cdebite-airflow-dag-processor-1 ls -l \
    /opt/airflow/dags/cdebite_pipeline.py
```

Neither worker nor DAG processor should have a local application mount over the packaged DAG or loader paths. Check the list for other mounts hiding packaged application code. Expected credential mounts are allowed.

**If the worker still uses a local DAG mount:** edit only the temporary Compose file to remove its remaining worker-specific entry, validate the file again, then recreate just the worker:

```bash
docker compose --env-file airflow/.env \
    -f docker-compose.registry-test.yml \
    up -d --no-build --pull never --no-deps --force-recreate airflow-worker
```

Repeat the health and mount checks before proceeding.

---

## 8. Run the end-to-end demo

1. Open [http://localhost:8082](http://localhost:8082).
2. Find `cdebite_data_pipeline` (clear any Active Dags filter if necessary).
3. Confirm no run is active or queued.
4. Unpause the DAG.
5. Check again for a run that may have been scheduled automatically; if none is active, click **Trigger** once. If one starts automatically, let it finish before deciding whether another manual run is needed.
6. Open the new run in Graph view and wait until all seven tasks are green.

Expected flow:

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

The three extraction tasks can run in parallel. Snowflake loading waits for all of them to succeed. dbt then transforms and tests the data.

Capture evidence:

- The GHCR image tag and healthy container status.
- The new run ID, timestamps, duration and all seven green tasks.
- The dbt build summary from the `run_dbt_build` task log.
- The source extraction and RAW load summaries, showing whether files/records were new or skipped.

Do not expose credentials, keys, passphrases or sensitive log content in screenshots.

If any task fails, inspect that task's logs, and do not claim success or repeatedly trigger runs. Pause the DAG and wait for any remaining run to reach a terminal state before restoring the environment.

---

## 9. Verify the data in Snowflake

Open a Snowflake SQL worksheet using an authorized read role with access to RAW and MARTS. These queries only read data.

### RAW dataset reconciliation

```sql
SELECT 'USERS' AS DATASET, COUNT(*) AS TOTAL_ROWS FROM CDEBITE_DB.RAW.USERS
UNION ALL SELECT 'RESTAURANTS', COUNT(*) FROM CDEBITE_DB.RAW.RESTAURANTS
UNION ALL SELECT 'ORDERS', COUNT(*) FROM CDEBITE_DB.RAW.ORDERS
UNION ALL SELECT 'ORDER_ITEMS', COUNT(*) FROM CDEBITE_DB.RAW.ORDER_ITEMS
UNION ALL SELECT 'PAYMENTS', COUNT(*) FROM CDEBITE_DB.RAW.PAYMENTS
UNION ALL SELECT 'COURIERS', COUNT(*) FROM CDEBITE_DB.RAW.COURIERS
UNION ALL SELECT 'RESTAURANT_COMMISSION_CONTRACTS', COUNT(*) FROM CDEBITE_DB.RAW.RESTAURANT_COMMISSION_CONTRACTS
UNION ALL SELECT 'COURIER_SHIFTS_INCENTIVES', COUNT(*) FROM CDEBITE_DB.RAW.COURIER_SHIFTS_INCENTIVES
UNION ALL SELECT 'SUPPORT_REFUNDS_DISPUTES', COUNT(*) FROM CDEBITE_DB.RAW.SUPPORT_REFUNDS_DISPUTES
UNION ALL SELECT 'MARKETING_CAMPAIGNS_PROMOS', COUNT(*) FROM CDEBITE_DB.RAW.MARKETING_CAMPAIGNS_PROMOS
UNION ALL SELECT 'APP_EVENTS', COUNT(*) FROM CDEBITE_DB.RAW.APP_EVENTS
UNION ALL SELECT 'DRIVER_GPS_PINGS', COUNT(*) FROM CDEBITE_DB.RAW.DRIVER_GPS_PINGS;
```

Historical baseline (23 December 2026):

| Dataset | Rows |
|---|---:|
| USERS | 2,000 |
| RESTAURANTS | 120 |
| ORDERS | 15,500 |
| ORDER_ITEMS | 38,754 |
| PAYMENTS | 17,327 |
| COURIERS | 150 |
| RESTAURANT_COMMISSION_CONTRACTS | 240 |
| COURIER_SHIFTS_INCENTIVES | 3,472 |
| SUPPORT_REFUNDS_DISPUTES | 662 |
| MARKETING_CAMPAIGNS_PROMOS | 5 |
| APP_EVENTS | 77,490 |
| DRIVER_GPS_PINGS | 80,073 |
| **Total** | **235,793** |

### Verify the fact table grain and duplicate keys

```sql
SELECT
    'ORDERS' AS DATASET,
    COUNT(*) AS TOTAL_ROWS,
    COUNT(DISTINCT ORDER_ID) AS UNIQUE_RECORDS,
    COUNT(*) - COUNT(DISTINCT ORDER_ID) AS EXCESS_OR_NULL_KEYS
FROM CDEBITE_DB.MARTS.FCT_ORDERS
UNION ALL
SELECT 'GPS_PINGS', COUNT(*), COUNT(DISTINCT PING_ID),
    COUNT(*) - COUNT(DISTINCT PING_ID)
FROM CDEBITE_DB.MARTS.FCT_DRIVER_GPS_PINGS
UNION ALL
SELECT 'APP_SESSIONS', COUNT(*), COUNT(DISTINCT SESSION_ID),
    COUNT(*) - COUNT(DISTINCT SESSION_ID)
FROM CDEBITE_DB.MARTS.FCT_APP_SESSIONS;
```

| Dataset | Historical rows | Unique records | Excess or null keys |
|---|---:|---:|---:|
| ORDERS | 15,500 | 15,500 | 0 |
| GPS_PINGS | 79,241 | 79,241 | 0 |
| APP_SESSIONS | 15,500 | 15,500 | 0 |

The GPS RAW dataset retains 832 extra source versions. The downstream model deduplicates them, so the difference between 80,073 raw rows and 79,241 unique GPS facts is expected.

If new source data has arrived, counts may legitimately change. Compare against the before-test baseline and extraction/load logs rather than insisting the historical numbers must always match. Stable row counts and unique keys support safe reruns on unchanged data; they do not by themselves prove every payload stayed identical or prove handling of new and late-arriving data.

---

## 10. Restore the original working setup

Do this after the demo, or if you need to roll back a failed demo. Keep the temporary file until restoration is confirmed.

1. Pause the DAG again.
2. Verify no DAG runs are running or queued.
3. Verify the original local image still exists.

```bash
docker image inspect cdebite-airflow:3.4.0 --format '{{.Id}}'
docker compose --env-file airflow/.env -f docker-compose.yml config --quiet
```

Use the original file to replace only the five Airflow containers:

```bash
docker compose \
    --env-file airflow/.env \
    -f docker-compose.yml \
    up -d \
    --no-build \
    --pull never \
    --no-deps \
    --force-recreate \
    airflow-apiserver \
    airflow-scheduler \
    airflow-dag-processor \
    airflow-worker \
    airflow-triggerer
```

### Verify restoration before cleanup

```bash
docker compose --env-file airflow/.env -f docker-compose.yml ps

for service in airflow-apiserver airflow-scheduler airflow-dag-processor airflow-worker airflow-triggerer; do
    docker inspect --format '{{.Name}} | {{.Config.Image}}' \
        "cdebite-${service}-1"
done

docker inspect --format '{{.Name}} {{.Id}}' \
    cdebite-postgres-1 cdebite-redis-1

docker inspect --format '{{range .Mounts}}{{println .Destination}}{{end}}' \
    cdebite-airflow-worker-1

sha256sum docker-compose.yml
git status --short --branch
```

Confirm:

- All seven services return to healthy status.
- The five Airflow containers again use `cdebite-airflow:3.4.0`.
- The original local DAG and loader mounts return, as defined by your original Compose file.
- PostgreSQL and Redis IDs match the original IDs.
- The original Compose checksum still matches.
- Airflow shows the original DAG and previous execution history, including the demo run.

Restore the original DAG pause setting only after these checks. If you want to stop future automatic runs or avoid unnecessary cloud compute, leave it paused intentionally.

---

## 11. Clean up only the temporary test resources

After successful restoration, remove the temporary file:

```bash
rm -i docker-compose.registry-test.yml
```

### Optional: remove the downloaded local image

You do not have to delete it. Keeping it can make later demos faster but takes disk space.

First ensure the image is not used by any container (including stopped containers):

```bash
docker ps -a --filter "ancestor=$CDEBITE_AIRFLOW_IMAGE" \
    --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}'

docker image ls ghcr.io/sallie25/cdebite-airflow
```

If no containers are listed and you want to remove the downloaded tag, run:

```bash
docker image rm "$CDEBITE_AIRFLOW_IMAGE"
unset CDEBITE_AIRFLOW_IMAGE

docker system df
docker compose --env-file airflow/.env -f docker-compose.yml ps
git status --short --branch
```

Do not force image removal if Docker reports a conflict; investigate first. If other tags or images share the layers, disk savings can be smaller than the displayed image size.

This only removes the specified local image/tag. It does not remove the GHCR package, the local development image, AWS or Snowflake data, or Airflow history.

Do not commit the temporary Compose file or credentials. Save this runbook under `docs/` in your repository and commit only the intended documentation changes.

---

## 12. Demo completion checklist

- [ ] Original environment checked and DAG paused before replacement.
- [ ] Published image pulled using the intended release tag and digest checked.
- [ ] Standalone image smoke tests passed.
- [ ] Temporary Compose file validated and all relevant local source mounts removed.
- [ ] All five Airflow containers use the published image and are healthy.
- [ ] PostgreSQL and Redis remained unchanged.
- [ ] End-to-end run shows all seven tasks succeeded.
- [ ] RAW and MARTS validation results captured and explained.
- [ ] Original environment restored and healthy.
- [ ] Temporary configuration cleaned up; local registry image removed only if desired.
- [ ] Evidence saved without exposing secrets.

## Notes and limitations

- The published image was tested successfully on the existing CDEBite installation, not on a completely new machine with no prior setup.
- The original CI/CD checks include Python quality checks, dbt parsing, Terraform validation, Git secret detection and Docker build/smoke tests. Trivy was removed by agreement; a comprehensive image vulnerability or embedded-secret scan is not claimed.
- The successful historical run and image version are recorded here; the Snowflake reconciliation and restoration steps are instructions for each demo, not a claim that those subsequent steps had already been completed when this runbook was written.

## Docker reference

- [Docker Compose up](https://docs.docker.com/reference/cli/docker/compose/up/)
- [Docker image removal](https://docs.docker.com/reference/cli/docker/image/rm/)
- [Docker volumes](https://docs.docker.com/engine/storage/volumes/)
