"""
TURBIFY LEAD INTELLIGENCE AGENT
Combined website hosting and public email investigation.
"""
import requests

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

from email_finder.email_finder import (
    investigate_emails
)


def investigate_business(domain):

    domain = domain.strip().lower()

    print("\n")
    print("=" * 65)
    print("       TURBIFY LEAD INTELLIGENCE REPORT")
    print("=" * 65)

    print("\nBUSINESS DOMAIN:", domain)

    # STEP 1: Investigate website hosting.

    print("\nSTEP 1: WEBSITE HOSTING INVESTIGATION")
    print("=" * 65)

    website_results = investigate_website_hosting(domain)

    # STEP 2: Investigate the domain's email provider.

    print("\nSTEP 2: EMAIL PROVIDER INVESTIGATION")
    print("=" * 65)

    email_results = detect_email_provider(domain)

    # STEP 3: Discover publicly listed email addresses.

    print("\nSTEP 3: PUBLIC EMAIL DISCOVERY")
    print("=" * 65)

    if domain.startswith(("https://", "http://")):
        base_url = domain.rstrip("/")
        parsed_domain = base_url.split("://", 1)[1]
        candidates = [base_url + "/"]

        if parsed_domain.startswith("www."):
            candidates.append(
                f"https://{parsed_domain[4:]}/"
            )
        else:
            candidates.append(
                f"https://www.{parsed_domain}/"
            )
    else:
        candidates = [
            f"https://{domain}/",
            f"https://www.{domain}/"
        ]

    website_url = None

    for candidate in candidates:
        try:
            response = requests.get(
                candidate,
                timeout=15,
                allow_redirects=True
            )

            if response.status_code == 200:
                website_url = response.url
                print("Accessible website selected:", website_url)
                break

        except requests.RequestException as error:
            print("Website address unavailable:", candidate)
            print("Reason:", error)

    if website_url is None:
        print("No HTTPS homepage passed the connection check.")
        discovered_emails = {}
    else:
        try:
            discovered_emails = investigate_emails(website_url)

        except Exception as error:
            print("\nEmail discovery could not be completed.")
            print("Reason:", error)
            discovered_emails = {}


    generic_count = sum(
        1 for details in discovered_emails.values()
        if details.get("category") == "Generic business email"
    )

    professional_count = sum(
        1 for details in discovered_emails.values()
        if details.get("category") == "Named or other professional email"
    )

    print("\nEMAIL DISCOVERY SUMMARY")
    print("-" * 65)
    print("Unique public email addresses:", len(discovered_emails))
    print("Generic business emails:", generic_count)
    print("Named or other professional emails:", professional_count)
    print("Mailbox verification performed: No")

    # STEP 4: Display combined investigation results.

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

    # STEP 5: Create and save the lead record.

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

    save_lead_to_csv(lead_record)

    print("\nINVESTIGATION COMPLETED")
    print("=" * 65)

    return {
        "website_reachable": website_url is not None,
        "selected_website_url": website_url,

        "domain": domain,
        "website_results": website_results,
        "email_results": email_results,
        "discovered_emails": discovered_emails,
        "lead_record": lead_record
    }


if __name__ == "__main__":

    test_domain = "unionfireco.com"

    investigate_business(test_domain)
