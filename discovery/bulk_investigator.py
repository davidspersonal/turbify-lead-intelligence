"""
TURBIFY LEAD INTELLIGENCE AGENT
Bulk website investigation and results summary.
"""

from detection.combined_investigator import investigate_business


def investigate_multiple_businesses(domains):

    print("\n")
    print("=" * 65)
    print("       TURBIFY BULK INVESTIGATION")
    print("=" * 65)

    total = len(domains)
    completed = 0
    failed = 0
    reachable = 0
    hosting_candidates = 0
    websites_with_emails = 0
    total_emails = 0

    print("Total websites submitted:", total)

    for number, domain in enumerate(domains, start=1):

        domain = domain.strip()

        if not domain:
            continue

        print("\n")
        print("=" * 65)
        print(f"INVESTIGATING WEBSITE {number} OF {total}")
        print("DOMAIN:", domain)
        print("=" * 65)

        try:
            results = investigate_business(domain)
            completed += 1

            if results.get("website_reachable"):
                reachable += 1

            lead_record = results.get("lead_record", {})

            if lead_record.get("lead_qualification") == (
                "Strong Turbify hosting candidate"
            ):
                hosting_candidates += 1

            discovered_emails = results.get(
                "discovered_emails", {}
            )

            email_count = len(discovered_emails)
            total_emails += email_count

            if email_count > 0:
                websites_with_emails += 1

        except Exception as error:
            failed += 1
            print("\nINVESTIGATION FAILED")
            print("Domain:", domain)
            print("Error:", error)

    print("\n")
    print("=" * 65)
    print("       BULK INVESTIGATION SUMMARY")
    print("=" * 65)

    print("Websites submitted:", total)
    print("Investigations completed:", completed)
    print("Investigations failed:", failed)
    print("HTTPS homepages reachable:", reachable)
    print("Strong Turbify hosting candidates:", hosting_candidates)
    print("Websites with public emails found:", websites_with_emails)
    print("Total unique public emails discovered:", total_emails)

    print("\nBULK INVESTIGATION FINISHED")
    print("=" * 65)


if __name__ == "__main__":

    website_file = "discovery/website_list.txt"

    with open(website_file, "r", encoding="utf-8") as file:
        domains = [
            line.strip()
            for line in file
            if line.strip()
        ]

    if not domains:
        print("No websites found in the input file.")

    else:
        investigate_multiple_businesses(domains)
