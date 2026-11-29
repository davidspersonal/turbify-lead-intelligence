
"""
TURBIFY LEAD INTELLIGENCE AGENT
Lead storage and record management.
"""

from datetime import datetime, timezone
import csv
import os


def create_lead_record(domain, investigation_results):

    website = investigation_results.get("website_results", {})
    email = investigation_results.get("email_results", {})

    hosting_classification = website.get(
        "hosting_classification",
        "Not verified"
    )

    if hosting_classification in (
        "Strong Turbify hosting indicator detected",
        "Turbify Store indicator detected"
    ):
        qualification = "Strong Turbify hosting candidate"

    elif "Turbify DNS detected" in hosting_classification:
        qualification = (
            "Possible Turbify connection - hosting unconfirmed"
        )

    else:
        qualification = "Not verified"

    lead = {
        "domain": domain,
        "date_investigated": datetime.now(
            timezone.utc
        ).isoformat(),

        "lead_qualification": qualification,

        "website_hosting": hosting_classification,

        "website_status": website.get(
            "website_status",
            "Not checked"
        ),

        "website_http_status": website.get(
            "website_http_status",
            ""
        ),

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
        )
    }

    return lead


def save_lead_to_csv(lead, filename="data/leads.csv"):

    directory = os.path.dirname(filename)

    if directory:
        os.makedirs(directory, exist_ok=True)

    leads = []
    existing_fields = []

    if os.path.isfile(filename):

        with open(
            filename, "r", newline="", encoding="utf-8"
        ) as csvfile:

            reader = csv.DictReader(csvfile)
            existing_fields = reader.fieldnames or []
            leads = list(reader)

    # Preserve existing columns and add any new fields.

    fieldnames = list(existing_fields)

    for field in lead.keys():
        if field not in fieldnames:
            fieldnames.append(field)

    # Find existing domain without creating a duplicate.

    domain = lead["domain"].strip().lower()
    domain_found = False

    for index, existing_lead in enumerate(leads):

        existing_domain = existing_lead.get(
            "domain", ""
        ).strip().lower()

        if existing_domain == domain:

            updated_lead = existing_lead.copy()
            updated_lead.update(lead)

            leads[index] = updated_lead
            domain_found = True
            break

    if not domain_found:
        leads.append(lead)

    with open(
        filename, "w", newline="", encoding="utf-8"
    ) as csvfile:

        writer = csv.DictWriter(
            csvfile,
            fieldnames=fieldnames,
            extrasaction="ignore"
        )

        writer.writeheader()
        writer.writerows(leads)

    if domain_found:
        print("\nEXISTING LEAD UPDATED")
    else:
        print("\nNEW LEAD SAVED")

    print("File:", filename)
    print("Total unique leads:", len(leads))


if __name__ == "__main__":

    print("LEAD STORAGE MODULE")
    print("=" * 45)
    print("Lead record creation is ready.")
