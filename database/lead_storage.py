"""
TURBIFY LEAD INTELLIGENCE AGENT
Lead storage and record management.
"""

from datetime import datetime, timezone
import csv
import os


def create_lead_record(domain, investigation_results):

    website = investigation_results.get(
        "website_results", {}
    )

    email = investigation_results.get(
        "email_results", {}
    )

    lead = {
        "domain": domain,
        "date_investigated": datetime.now(
            timezone.utc
        ).isoformat(),

        "website_hosting": website.get(
            "hosting_classification",
            "Not verified"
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

    os.makedirs(os.path.dirname(filename), exist_ok=True)

    leads = []

    # Load existing records

    if os.path.isfile(filename):

        with open(filename, "r", newline="", encoding="utf-8") as csvfile:

            reader = csv.DictReader(csvfile)
            leads = list(reader)

    # Check whether this domain already exists

    domain_found = False

    for index, existing_lead in enumerate(leads):

        if existing_lead["domain"].lower() == lead["domain"].lower():

            leads[index] = lead
            domain_found = True
            break

    # Add new domain if it does not exist

    if not domain_found:
        leads.append(lead)

    # Save all records

    with open(filename, "w", newline="", encoding="utf-8") as csvfile:

        writer = csv.DictWriter(
            csvfile,
            fieldnames=lead.keys()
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