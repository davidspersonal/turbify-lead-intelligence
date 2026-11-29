"""
TURBIFY LEAD INTELLIGENCE AGENT
Separate email reports by provider.
Preserves historical records and prevents duplicates.
"""

import csv
import os
import re
import json


EMAIL_FIELDS = [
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


def create_provider_filename(provider):
    safe_name = re.sub(
        r"[^a-z0-9]+",
        "_",
        provider.lower()
    ).strip("_")

    return f"data/providers/{safe_name}.csv"


def save_provider_reports(emails):

    os.makedirs("data/providers", exist_ok=True)

    grouped_emails = {}

    for email, details in emails.items():

        provider = details.get(
            "provider",
            "Other Unknown"
        )

        grouped_emails.setdefault(provider, {})

        record = {
            "domain": email.rsplit("@", 1)[1].lower(),
            "email": email.lower(),
            "category": details.get("category", "Unknown"),
            "provider": provider,
            "provider_status": details.get("provider_status", "Unknown"),
            "mx_evidence": ", ".join(
                details.get("provider_evidence", [])
            ),
            "provider_confidence": details.get(
                "provider_confidence", "Unknown"
            ),
            "mailbox_verified": details.get(
                "mailbox_verified", False
            ),
            "source": details.get("source", ""),
            "source_type": details.get("source_type", ""),
            "source_history": json.dumps(
                details.get("source_history", {}),
                sort_keys=True
            ),
            "discovered": details.get("discovered", "")
        }

        grouped_emails[provider][record["email"]] = record

    for provider, new_records in grouped_emails.items():

        filename = create_provider_filename(provider)

        existing_records = {}

        if os.path.isfile(filename):

            with open(filename, "r", newline="", encoding="utf-8") as csvfile:

                reader = csv.DictReader(csvfile)

                for old_record in reader:
                    old_email = old_record.get("email", "").lower()

                    if old_email:
                        existing_records[old_email] = old_record

        # Add new records or update existing email records.
        existing_records.update(new_records)

        with open(filename, "w", newline="", encoding="utf-8") as csvfile:

            writer = csv.DictWriter(
                csvfile,
                fieldnames=EMAIL_FIELDS
            )

            writer.writeheader()
            writer.writerows(existing_records.values())

        print(
            f"Provider report saved: {filename} "
            f"({len(existing_records)} unique emails)"
        )
