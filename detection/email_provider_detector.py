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

    personal_domains = {
        "gmail.com": ("Gmail", "Personal Gmail domain detected"),
        "googlemail.com": ("Gmail", "Personal Gmail domain detected"),
        "outlook.com": ("Outlook", "Personal Microsoft email domain detected"),
        "hotmail.com": ("Outlook", "Personal Microsoft email domain detected"),
        "live.com": ("Outlook", "Personal Microsoft email domain detected"),
        "msn.com": ("Outlook", "Personal Microsoft email domain detected"),
        "yahoo.com": ("Yahoo Mail", "Personal Yahoo email domain detected"),
        "ymail.com": ("Yahoo Mail", "Personal Yahoo email domain detected"),
        "rocketmail.com": ("Yahoo Mail", "Personal Yahoo email domain detected"),
    }

    if domain in personal_domains:
        provider, status = personal_domains[domain]

        print("\\nDETECTION RESULT")
        print("-" * 55)
        print("Status:", status)
        print("Evidence source: Email domain classification")
        print("Confidence: Domain match")

        return {
            "domain": domain,
            "provider": provider,
            "status": status,
            "evidence_source": "Email domain classification",
            "mx_records": [],
            "matching_hosts": [],
            "confidence": "Domain match",
            "mailbox_verified": False
        }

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

    provider = "Unknown"

    # Personal email domains
    if domain in ["gmail.com", "googlemail.com"]:
        provider = "Gmail"
        status = "Personal Gmail domain detected"
        confidence = "Domain match"

    elif domain in ["outlook.com", "hotmail.com", "live.com", "msn.com"]:
        provider = "Outlook"
        status = "Personal Microsoft email domain detected"
        confidence = "Domain match"

    elif domain in ["yahoo.com", "ymail.com", "rocketmail.com"]:
        provider = "Yahoo Mail"
        status = "Personal Yahoo email domain detected"
        confidence = "Domain match"

    # Business email hosting
    elif matching_hosts:
        provider = "Turbify Business Mail"
        status = "Turbify email provider detected"
        confidence = "Strong provider evidence"

    elif any(
        host.endswith(".google.com") or host == "google.com"
        for host in discovered_mx_records
    ):
        provider = "Google Workspace"
        status = "Google Workspace detected"
        confidence = "Strong provider evidence"

    elif any(
        host.endswith(".mail.protection.outlook.com")
        for host in discovered_mx_records
    ):
        provider = "Microsoft 365"
        status = "Microsoft 365 detected"
        confidence = "Strong provider evidence"

    elif any(
        "yahoodns.net" in host or "yahoo.com" in host
        for host in discovered_mx_records
    ):
        provider = "Yahoo Business Email"
        status = "Yahoo email hosting detected"
        confidence = "Provider evidence found"

    else:
        status = "No recognised email provider detected"
        confidence = "Unknown provider"

    print("\nDETECTION RESULT")
    print("-" * 55)
    print("Status:", status)
    print(
    "Evidence:",
    ", ".join(matching_hosts or discovered_mx_records)
    if discovered_mx_records else "No matching indicators"
)
    print("Evidence source: Public DNS MX records")
    print("Confidence:", confidence)

    result = {
    "domain": domain,
    "provider": provider,
    "status": status,
    "evidence_source": "Public DNS MX records",
    "mx_records": discovered_mx_records,
    "matching_hosts": matching_hosts,
    "confidence": confidence,
    "mailbox_verified": False
}

    return result


if __name__ == "__main__":
    test_domain = "barleysbrewing.com"
    detect_email_provider(test_domain)