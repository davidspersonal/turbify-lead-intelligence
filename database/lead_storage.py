"""
TURBIFY LEAD INTELLIGENCE AGENT
Lead storage and record management.
"""

import logging
from datetime import datetime, timezone

from config.settings import POSSIBLE_CONNECTION_MIN_SCORE
from database.csv_io import CSV_LOCK, atomic_write_csv, read_csv
from detection.lead_scoring import (
    STRONG_HOSTING_CLASSIFICATIONS,
    score_lead
)
from utils.domains import normalize_domain

log = logging.getLogger(__name__)


def create_lead_record(domain, investigation_results):

    domain = normalize_domain(domain) or str(domain).strip().lower()

    website = investigation_results.get("website_results", {})
    email = investigation_results.get("email_results", {})
    discovered_emails = investigation_results.get(
        "discovered_emails", {}
    )

    hosting_classification = website.get(
        "hosting_classification",
        "Not verified"
    )

    score, priority, signals = score_lead(website, email)

    if hosting_classification in STRONG_HOSTING_CLASSIFICATIONS:
        qualification = "Strong Turbify hosting candidate"

    elif (
        "Turbify DNS detected" in hosting_classification
        or score >= POSSIBLE_CONNECTION_MIN_SCORE
    ):
        qualification = (
            "Possible Turbify connection - hosting unconfirmed"
        )

    else:
        qualification = "Not verified"

    generic_count = sum(
        1 for details in discovered_emails.values()
        if details.get("category") == "Generic business email"
    )

    lead = {
        "domain": domain,
        "date_investigated": datetime.now(
            timezone.utc
        ).isoformat(),

        "lead_qualification": qualification,
        "lead_score": score,
        "lead_priority": priority,
        "turbify_signals": ", ".join(signals),

        "website_hosting": hosting_classification,

        "website_status": website.get(
            "website_status",
            "Not checked"
        ),

        "website_http_status": website.get(
            "website_http_status",
            ""
        ),

        "website_final_url": website.get("final_url") or "",

        "website_nameservers": ", ".join(
            website.get("nameservers", [])
        ),

        "website_ip_addresses": ", ".join(
            website.get("ip_addresses", [])
        ),

        "website_cname_evidence": "; ".join(
            record["hostname"] + " -> " + record["target"]
            for record in website.get(
                "turbify_hosting_cname_matches", []
            )
        ),

        "website_dns_errors": "; ".join(
            f"{item['record_type']} {item['hostname']}: {item['error']}"
            for item in website.get("dns_errors", [])
        ),

        "website_error": website.get(
            "website_error",
            ""
        ) or "",

        "email_hosting": email.get(
            "status",
            "Not assessed"
        ),

        "email_mx_evidence": ", ".join(
            email.get("matching_hosts", [])
        ),

        "email_confidence": email.get(
            "confidence",
            "Not assessed"
        ),

        "public_emails_found": len(discovered_emails),
        "generic_emails_found": generic_count,
        "named_emails_found": len(discovered_emails) - generic_count
    }

    return lead


def save_lead_to_csv(lead, filename="data/leads.csv"):
    """Insert or update one lead. Safe to call from many threads."""

    domain = normalize_domain(lead["domain"]) or (
        lead["domain"].strip().lower()
    )
    lead = dict(lead)
    lead["domain"] = domain

    with CSV_LOCK:

        existing_fields, leads = read_csv(filename)

        # Preserve existing columns and add any new fields.
        fieldnames = list(existing_fields)

        for field in lead.keys():
            if field not in fieldnames:
                fieldnames.append(field)

        domain_found = False

        for index, existing_lead in enumerate(leads):

            existing_domain = normalize_domain(
                existing_lead.get("domain", "")
            ) or existing_lead.get("domain", "").strip().lower()

            if existing_domain == domain:

                updated_lead = existing_lead.copy()
                updated_lead.update(lead)

                leads[index] = updated_lead
                domain_found = True
                break

        if not domain_found:
            leads.append(lead)

        atomic_write_csv(filename, fieldnames, leads)

    log.info(
        "[%s] lead %s in %s (%d total)",
        domain,
        "updated" if domain_found else "saved",
        filename,
        len(leads)
    )


if __name__ == "__main__":

    print("LEAD STORAGE MODULE")
    print("=" * 45)
    print("Lead record creation is ready.")
