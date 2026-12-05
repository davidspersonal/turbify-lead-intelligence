"""
TURBIFY LEAD INTELLIGENCE AGENT
Separate email reports by provider.
Preserves historical records and prevents duplicates.
"""

import logging
import re

from database.csv_io import CSV_LOCK, atomic_write_csv, read_csv
from database.email_storage import (
    EMAIL_FIELDS,
    build_email_record,
    merge_email_records
)

log = logging.getLogger(__name__)


def create_provider_filename(provider):
    safe_name = re.sub(
        r"[^a-z0-9]+",
        "_",
        provider.lower()
    ).strip("_")

    return f"data/providers/{safe_name}.csv"


def save_provider_reports(emails):

    grouped_emails = {}

    for email, details in emails.items():

        record = build_email_record(
            email, details, default_provider="Other Unknown"
        )

        grouped_emails.setdefault(record["provider"], []).append(record)

    with CSV_LOCK:

        for provider, new_records in grouped_emails.items():

            filename = create_provider_filename(provider)

            _, existing_rows = read_csv(filename)
            rows = merge_email_records(existing_rows, new_records)
            atomic_write_csv(filename, EMAIL_FIELDS, rows)

            log.debug(
                "Provider report saved: %s (%d unique emails)",
                filename, len(rows)
            )
