"""
TURBIFY LEAD INTELLIGENCE AGENT
Email discovery storage and duplicate management.
"""

import json
import logging

from database.csv_io import CSV_LOCK, atomic_write_csv, read_csv

log = logging.getLogger(__name__)

EMAIL_FIELDS = [
    "lead_domain",
    "domain",
    "email",
    "category",
    "provider",
    "provider_status",
    "mx_evidence",
    "provider_confidence",
    "mailbox_verified",
    "source",
    "source_type",
    "source_history",
    "discovered"
]


def build_email_record(email, details, default_provider="Unknown"):
    """Turn one discovered email into a CSV row."""

    return {
        "lead_domain": details.get("lead_domain", ""),
        "domain": email.rsplit("@", 1)[1].lower(),
        "email": email.lower(),
        "category": details.get("category", "Unknown"),
        "provider": details.get("provider", default_provider),
        "provider_status": details.get("provider_status", "Unknown"),
        "mx_evidence": ", ".join(
            details.get("provider_evidence", [])
        ),
        "provider_confidence": details.get(
            "provider_confidence", "Unknown"
        ),
        "mailbox_verified": details.get("mailbox_verified", False),
        "source": details.get("source", ""),
        "source_type": details.get("source_type", ""),
        "source_history": json.dumps(
            details.get("source_history", {}),
            sort_keys=True
        ),
        "discovered": details.get("discovered", "")
    }


def record_key(record):
    """One row per (lead website, email address)."""

    return (
        (record.get("lead_domain") or "").lower(),
        (record.get("email") or "").lower()
    )


def merge_email_records(existing_rows, new_records):
    """Merge new rows into existing rows.

    Rows saved before the lead_domain column existed are adopted by the
    new row for the same email instead of being duplicated.
    """

    merged = {}

    for row in existing_rows:
        if row.get("email"):
            merged[record_key(row)] = row

    for record in new_records:
        merged.pop(("", record["email"]), None)
        merged[record_key(record)] = record

    return list(merged.values())


def save_discovered_emails(emails, filename="data/discovered_emails.csv"):

    new_records = [
        build_email_record(email, details)
        for email, details in emails.items()
    ]

    with CSV_LOCK:
        _, existing_rows = read_csv(filename)
        rows = merge_email_records(existing_rows, new_records)
        atomic_write_csv(filename, EMAIL_FIELDS, rows)

    log.debug(
        "Email storage: %d unique records saved to %s",
        len(rows), filename
    )
