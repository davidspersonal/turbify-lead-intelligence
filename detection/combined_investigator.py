"""
TURBIFY LEAD INTELLIGENCE AGENT
Combined website and email investigation.
"""
from database.lead_storage import (
    create_lead_record,
    save_lead_to_csv
)

from detection.website_hosting_detector import (
    investigate_website_hosting
)

from detection.email_provider_detector import (
    detect_email_provider
)


def investigate_business(domain):

    domain = domain.strip().lower()

    print("\n")
    print("=" * 65)
    print("       TURBIFY BUSINESS INTELLIGENCE REPORT")
    print("=" * 65)

    print("\nBUSINESS DOMAIN:", domain)

    # STEP 1: Investigate website hosting

    print("\nSTEP 1: WEBSITE HOSTING INVESTIGATION")
    print("=" * 65)

    website_results = investigate_website_hosting(domain)

    # STEP 2: Investigate email hosting

    print("\nSTEP 2: EMAIL PROVIDER INVESTIGATION")
    print("=" * 65)

    email_results = detect_email_provider(domain)

    # STEP 3: Combined report

    print("\n")
    print("=" * 65)
    print("             COMBINED INVESTIGATION RESULTS")
    print("=" * 65)

    print("\nBUSINESS DOMAIN:", domain)

    print(
        "\nWEBSITE HOSTING:",
        website_results.get(
            "hosting_classification",
            "Not verified"
        )
    )

    print(
        "EMAIL PROVIDER:",
        email_results.get(
            "status",
            "Not assessed"
        )
    )

    print(
        "\nEMAIL EVIDENCE:",
        ", ".join(
            email_results.get("matching_hosts", [])
        ) or "No matching indicators"
    )

    print(
        "EMAIL CONFIDENCE:",
        email_results.get(
            "confidence",
            "Not assessed"
        )
    )
        # STEP 4: Create structured lead record

    lead_record = create_lead_record(
        domain,
        {
            "website_results": website_results,
            "email_results": email_results
        }
    )

    print("\nLEAD RECORD CREATED")
    print("-" * 65)

    for field, value in lead_record.items():
        print(f"{field}: {value}")
        # Save lead permanently to CSV

    save_lead_to_csv(lead_record)

    print("\nINVESTIGATION COMPLETED")
    print("=" * 65)

    return {
        "domain": domain,
        "website_results": website_results,
        "email_results": email_results,
        "lead_record": lead_record
    }


if __name__ == "__main__":

    test_domain = "unionfireco.com"

    investigate_business(test_domain)