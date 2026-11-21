"""
TURBIFY LEAD INTELLIGENCE AGENT
Website hosting infrastructure investigation.
"""

import requests
import dns.resolver

from bs4 import BeautifulSoup
from config.settings import (
    REQUEST_TIMEOUT,
    USER_AGENT,
    KNOWN_TURBIFY_NAMESERVERS,
    KNOWN_TURBIFY_HOSTING_CNAME_SUFFIXES,
    KNOWN_TURBIFY_STORE_IPS,
    KNOWN_TURBIFY_STORE_CNAME_SUFFIX
)
from detection.historical_hosting_indicators import (
    scan_historical_indicators
)

def investigate_website_hosting(domain):

    domain = domain.strip().lower()
    domain = domain.replace("https://", "")
    domain = domain.replace("http://", "")
    domain = domain.split("/")[0].split(":")[0]

    print("\nWEBSITE HOSTING INVESTIGATION")
    print("=" * 55)
    print("Domain:", domain)

    evidence = {
        "domain": domain,
        "nameservers": [],
        "ip_addresses": [],
        "cname_records": [],
        "turbify_nameserver_matches": [],
        "turbify_hosting_cname_matches": [],
        "store_ip_matches": [],
        "store_cname_matches": [],
        "page_title": None,
        "historical_matches": []
    }

    # STEP 1: DNS nameservers

    print("\nSTEP 1: DNS NAMESERVERS")

    try:
        answers = dns.resolver.resolve(
            domain, "NS", lifetime=REQUEST_TIMEOUT
        )

        for answer in answers:
            nameserver = str(answer.target).lower().rstrip(".")
            if nameserver not in evidence["nameservers"]:
                evidence["nameservers"].append(nameserver)
            print("-", nameserver)

    except dns.exception.DNSException:
        print("Nameserver information unavailable.")
            # Identify known Turbify nameservers

    evidence["turbify_nameserver_matches"] = [
        ns for ns in evidence["nameservers"]
        if ns in KNOWN_TURBIFY_NAMESERVERS
    ]

    if evidence["turbify_nameserver_matches"]:
        print("\nTURBIFY NAMESERVER INDICATORS FOUND:")
        for nameserver in evidence["turbify_nameserver_matches"]:
            print("-", nameserver)

    # STEP 2: DNS IP addresses

    print("\nSTEP 2: WEBSITE IP ADDRESSES")

    try:
        answers = dns.resolver.resolve(
            domain, "A", lifetime=REQUEST_TIMEOUT
        )

        for answer in answers:
            ip_address = str(answer)

            if ip_address not in evidence["ip_addresses"]:
                evidence["ip_addresses"].append(ip_address)

            print("-", ip_address)

    except dns.exception.DNSException:
        print("IP address information unavailable.")

    # Compare IP addresses with known Turbify Store indicators.

    evidence["store_ip_matches"] = [
        ip for ip in evidence["ip_addresses"]
        if ip in KNOWN_TURBIFY_STORE_IPS
    ]

    # STEP 3: DNS CNAME records

    print("\nSTEP 3: DNS CNAME RECORDS")

    domains_to_check = [
        domain,
        "www." + domain
    ]

    for hostname in domains_to_check:

        try:
            answers = dns.resolver.resolve(
                hostname, "CNAME", lifetime=REQUEST_TIMEOUT
            )

            for answer in answers:
                cname = str(answer.target).lower().rstrip(".")

                record = {
                    "hostname": hostname,
                    "target": cname
                }

                if record not in evidence["cname_records"]:
                    evidence["cname_records"].append(record)

                print(hostname, "->", cname)

                if cname.endswith(
                    KNOWN_TURBIFY_STORE_CNAME_SUFFIX
                ):
                    evidence["store_cname_matches"].append(record)

        except dns.exception.DNSException:
            print(hostname, "-> No CNAME record found or available.")
                # Identify known Turbify hosting CNAMEs

    evidence["turbify_hosting_cname_matches"] = [
        record
        for record in evidence["cname_records"]
        if any(
            record["target"].endswith(suffix)
            for suffix in KNOWN_TURBIFY_HOSTING_CNAME_SUFFIXES
        )
    ]

    if evidence["turbify_hosting_cname_matches"]:
        print("\nTURBIFY HOSTING CNAME INDICATORS FOUND:")

        for record in evidence["turbify_hosting_cname_matches"]:
            print(
                record["hostname"],
                "->",
                record["target"]
            )

    # STEP 4: Website response

    print("\nSTEP 4: WEBSITE RESPONSE")

    try:
        response = requests.get(
            "https://" + domain,
            headers={"User-Agent": USER_AGENT},
            timeout=REQUEST_TIMEOUT,
            allow_redirects=True
        )

        print("Final URL:", response.url)
        print("HTTP Status:", response.status_code)

        for header in ["Server", "X-Powered-By"]:
            value = response.headers.get(header)
            if value:
                print(header + ":", value)

        if "text/html" in response.headers.get(
            "Content-Type", ""
        ).lower():

            soup = BeautifulSoup(response.text, "html.parser")
              # Scan website HTML for historical Yahoo references

            historical_matches = scan_historical_indicators(
                response.text
            )

            for match in historical_matches:

                match["source_url"] = response.url

                evidence["historical_matches"].append(match)

            if soup.title:
                evidence["page_title"] = soup.title.get_text(
                    strip=True
                )
                print("Page Title:", evidence["page_title"])

    except requests.RequestException as error:
        print("Website investigation error:", error)

        # STEP 5: Turbify hosting results

    print("\nTURBIFY HOSTING INDICATOR RESULTS")
    print("=" * 55)

    print("Matching Store IP addresses:",
          evidence["store_ip_matches"])

    print("Matching Store CNAME records:",
          evidence["store_cname_matches"])

    print("Matching Turbify nameservers:",
          evidence["turbify_nameserver_matches"])

    print("Matching Turbify hosting CNAMEs:",
          evidence["turbify_hosting_cname_matches"])

    if (
        evidence["store_ip_matches"]
        or evidence["store_cname_matches"]
    ):
        status = "Turbify Store indicator detected"
        classification = "Turbify Store indicator detected"

    elif evidence["turbify_hosting_cname_matches"]:
        status = "Turbify hosting CNAME indicator detected"
        classification = "Strong Turbify hosting indicator detected"

    elif evidence["turbify_nameserver_matches"]:
        status = "Turbify nameserver indicator detected"
        classification = "Turbify DNS detected; website hosting not confirmed"

    else:
        status = "No known Turbify hosting indicator detected"
        classification = "Not verified"

    print("\nRESULT:", status)
    print("General Turbify hosting classification:", classification)
    print("\nHISTORICAL YAHOO HOSTING DETECTION")
    print("-" * 55)

    if evidence["historical_matches"]:

        for match in evidence["historical_matches"]:

            print("\nIndicator:", match["indicator"])
            print("Matched phrase:", match["matched_text"])
            print("Source type:", match["source_type"])
            print("Evidence:", match["strength"])
            print("Source URL:", match["source_url"])

    else:

        print("No historical Yahoo references detected.")

    print(
        "\nTotal historical matches:",
        len(evidence["historical_matches"])
    )

    evidence["store_indicator_status"] = status
    evidence["hosting_classification"] = classification

    return evidence


if __name__ == "__main__":

    investigate_website_hosting("harriskasten.com")