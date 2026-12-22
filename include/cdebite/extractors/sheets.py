"""Full-refresh extraction of the four Google Sheets trackers.

Every cell is read as the text Sheets displays (FORMATTED_VALUE), so a column
never mixes date serial numbers with strings. Typing happens in dbt.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any

import gspread
import pyarrow as pa

from cdebite.aws import session
from cdebite.config import Settings
from cdebite.raw_writer import add_metadata, normalise_columns, write_parquet

log = logging.getLogger(__name__)


def extract_sheet(entity: str, batch_id: str, settings: Settings) -> dict[str, Any]:
    sheet_id = settings.sheet_ids.get(entity)
    if not sheet_id:
        raise ValueError(f"Set SHEET_ID_{entity.upper()} in .env")

    client = gspread.service_account(filename=settings.google_sa_key_path)
    worksheet = client.open_by_key(sheet_id).get_worksheet(0)
    values = worksheet.get_all_values(value_render_option="FORMATTED_VALUE")
    if not values:
        raise ValueError(f"Sheet {entity} is empty")

    header, *rows = values
    width = len(header)
    rows = [(r + [""] * width)[:width] for r in rows if any(c.strip() for c in r)]
    columns = {
        (h or f"column_{i}"): pa.array([r[i] for r in rows], type=pa.string())
        for i, h in enumerate(header)
    }
    table = add_metadata(normalise_columns(pa.table(columns)), batch_id, "google_sheets", entity)

    tgt = session(settings.target_aws_profile, settings.aws_region)
    load_date = datetime.now(UTC).date().isoformat()
    key = f"{settings.raw_prefix}/sheets/{entity}/load_date={load_date}/{batch_id}.parquet"
    write_parquet(tgt, settings.raw_bucket, key, table)
    log.info("sheets.%s: %d rows -> %s", entity, table.num_rows, key)
    return {"entity": entity, "key": key, "rows": table.num_rows}
