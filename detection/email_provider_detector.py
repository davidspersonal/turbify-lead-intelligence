"""
TURBIFY LEAD INTELLIGENCE AGENT
Email provider detection using DNS MX records.
"""

import dns.resolver

from config.settings import (
    KNOWN_YAHOO_BUSINESS_MAIL_MX_HOSTS,
    REQUEST_TIMEOUT
)


def detect_email_provider(domain):

    print("\nEMAIL PROVIDER INVESTIGATION")
    print("=" * 55)

    domain = domain.strip().lower()
    domain = domain.replace("https://", "")
    domain = domain.replace("http://", "")
    domain = domain.split("/")[0]

    print("Domain:", domain)

    discovered_mx_records = []

    try:
        answers = dns.resolver.resolve(
            domain,
            "MX",
            lifetime=REQUEST_TIMEOUT
        )

        for answer in answers:
            mx_host = str(answer.exchange).lower().rstrip(".")

            if mx_host not in discovered_mx_records:
                discovered_mx_records.append(mx_host)

        print("\nUNIQUE MX RECORDS FOUND:")

        for mx_host in discovered_mx_records:
            print("-", mx_host)

    except dns.resolver.NXDOMAIN:
        print("\nDomain does not exist.")
        return {
            "domain": domain,
            "status": "Domain not found",
            "mx_records": [],
            "matching_hosts": [],
            "confidence": "Not assessed"
        }

    except dns.resolver.NoAnswer:
        print("\nNo MX records were found.")
        return {
            "domain": domain,
            "status": "No MX records",
            "mx_records": [],
            "matching_hosts": [],
            "confidence": "Not assessed"
        }

    except dns.exception.DNSException as error:
        print("\nDNS lookup failed:", error)
        return {
            "domain": domain,
            "status": "DNS lookup failed",
            "mx_records": [],
            "matching_hosts": [],
            "confidence": "Not assessed"
        }

    matching_hosts = [
        host
        for host in discovered_mx_records
        if host in KNOWN_YAHOO_BUSINESS_MAIL_MX_HOSTS
    ]

    if matching_hosts:
        status = "TURBIFY BUSINESS MAIL INDICATOR DETECTED"
        confidence = "Strong email-provider evidence — not independently verified"
    else:
        status = "No known Turbify email indicator detected"
        confidence = "No matching indicator found"

    print("\nDETECTION RESULT")
    print("-" * 55)
    print("Status:", status)
    print(
        "Evidence:",
        ", ".join(matching_hosts) if matching_hosts else "No matching indicators"
    )
    print("Evidence source: Public DNS MX records")
    print("Confidence:", confidence)

    result = {
        "domain": domain,
        "status": status,
        "evidence_source": "Public DNS MX records",
        "mx_records": discovered_mx_records,
        "matching_hosts": matching_hosts,
        "confidence": confidence
    }

    return result


if __name__ == "__main__":
    test_domain = "barleysbrewing.com"
    detect_email_provider(test_domain)