"""
TURBIFY LEAD INTELLIGENCE AGENT
Email discovery storage and duplicate management.
"""

import csv
import os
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


def save_discovered_emails(emails, filename="data/discovered_emails.csv"):

    os.makedirs(os.path.dirname(filename), exist_ok=True)

    existing_emails = {}

    # Load existing email records
    if os.path.isfile(filename):

        with open(filename, "r", newline="", encoding="utf-8") as csvfile:

            reader = csv.DictReader(csvfile)

            for record in reader:
                key = record["email"].lower()
                existing_emails[key] = record

    # Add or update discovered emails
    for email, details in emails.items():

        record = {
            "domain": email.rsplit("@", 1)[1].lower(),
            "email": email.lower(),
            "category": details.get("category", "Unknown"),
            "provider": details.get("provider", "Unknown"),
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

        existing_emails[record["email"]] = record

    # Save all records
    with open(filename, "w", newline="", encoding="utf-8") as csvfile:

        writer = csv.DictWriter(
            csvfile,
            fieldnames=EMAIL_FIELDS
        )

        writer.writeheader()
        writer.writerows(existing_emails.values())

    print("\nEMAIL STORAGE RESULTS")
    print("-" * 45)
    print("Unique email records:", len(existing_emails))
    print("Saved to:", filename)