"""
TURBIFY LEAD INTELLIGENCE AGENT
Website hosting infrastructure investigation.
"""

import logging

import requests
from bs4 import BeautifulSoup

from config.settings import (
    KNOWN_TURBIFY_HOSTING_CNAME_SUFFIXES,
    KNOWN_TURBIFY_NAMESERVERS,
    KNOWN_TURBIFY_STORE_CNAME_SUFFIX,
    KNOWN_TURBIFY_STORE_IPS
)
from detection.historical_hosting_indicators import (
    scan_historical_indicators
)
from utils.dns_utils import resolve_records
from utils.domains import normalize_domain
from utils.http import HTTP_TIMEOUT, make_session

log = logging.getLogger(__name__)


def _homepage_candidates(domain):
    """Addresses to try, best first: HTTPS before HTTP, bare domain
    before www."""

    return [
        f"https://{domain}",
        f"https://www.{domain}",
        f"http://{domain}",
        f"http://www.{domain}"
    ]


def _fetch_homepage(domain, session):
    """Try each candidate address until one answers successfully.

    Returns (response, error). When every address fails, the first
    HTTP error response is returned if there was one.
    """

    first_error_response = None
    last_error = None

    for url in _homepage_candidates(domain):

        try:
            response = session.get(
                url,
                timeout=HTTP_TIMEOUT,
                allow_redirects=True
            )

        except requests.RequestException as error:
            last_error = str(error)
            log.debug("[%s] %s unavailable: %s", domain, url, error)
            continue

        if response.ok:
            return response, None

        if first_error_response is None:
            first_error_response = response

    if first_error_response is not None:
        return first_error_response, None

    return None, last_error


def investigate_website_hosting(domain, session=None):

    domain = normalize_domain(domain)
    session = session or make_session()

    log.info("[%s] checking website hosting", domain)

    evidence = {
        "domain": domain,
        "nameservers": [],
        "ip_addresses": [],
        "www_ip_addresses": [],
        "cname_records": [],
        "turbify_nameserver_matches": [],
        "turbify_hosting_cname_matches": [],
        "store_ip_matches": [],
        "store_cname_matches": [],
        "historical_matches": [],
        "page_title": None,
        "dns_errors": [],
        "website_status": "Not checked",
        "website_http_status": None,
        "website_error": None,
        "final_url": None,
        "_homepage_html": None
    }

    def lookup(hostname, record_type):
        values, error = resolve_records(hostname, record_type)

        if error and not values:
            evidence["dns_errors"].append({
                "record_type": record_type,
                "hostname": hostname,
                "error": error
            })

        return values

    # STEP 1: DNS nameservers

    evidence["nameservers"] = lookup(domain, "NS")

    evidence["turbify_nameserver_matches"] = [
        ns for ns in evidence["nameservers"]
        if ns in KNOWN_TURBIFY_NAMESERVERS
    ]

    # STEP 2: IP addresses for the bare domain AND for www.

    apex_ips = lookup(domain, "A")
    www_ips = lookup("www." + domain, "A")

    evidence["www_ip_addresses"] = www_ips
    evidence["ip_addresses"] = list(dict.fromkeys(apex_ips + www_ips))

    evidence["store_ip_matches"] = [
        ip for ip in evidence["ip_addresses"]
        if ip in KNOWN_TURBIFY_STORE_IPS
    ]

    # STEP 3: CNAME records

    for hostname in (domain, "www." + domain):

        for cname in lookup(hostname, "CNAME"):

            record = {"hostname": hostname, "target": cname}

            if record not in evidence["cname_records"]:
                evidence["cname_records"].append(record)

            if cname.endswith(KNOWN_TURBIFY_STORE_CNAME_SUFFIX):
                evidence["store_cname_matches"].append(record)

    evidence["turbify_hosting_cname_matches"] = [
        record
        for record in evidence["cname_records"]
        if any(
            record["target"].endswith(suffix)
            for suffix in KNOWN_TURBIFY_HOSTING_CNAME_SUFFIXES
        )
    ]

    # STEP 4: Website response (HTTPS, then HTTP, with and without www)

    response, error = _fetch_homepage(domain, session)

    if response is None:
        evidence["website_status"] = "Connection error"
        evidence["website_error"] = error

    else:
        evidence["website_http_status"] = response.status_code
        evidence["final_url"] = response.url

        if not response.ok:
            evidence["website_status"] = "HTTP error"
            evidence["website_error"] = f"HTTP {response.status_code}"

        elif "text/html" in response.headers.get(
            "Content-Type", ""
        ).lower():

            evidence["website_status"] = "Reachable"
            evidence["_homepage_html"] = response.text

            soup = BeautifulSoup(response.text, "html.parser")

            for match in scan_historical_indicators(response.text):
                match["source_url"] = response.url
                evidence["historical_matches"].append(match)

            if soup.title:
                evidence["page_title"] = soup.title.get_text(strip=True)

        else:
            evidence["website_status"] = "Reachable; non-HTML"

    # STEP 5: Classification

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
        classification = (
            "Turbify DNS detected; website hosting not confirmed"
        )

    else:
        status = "No known Turbify hosting indicator detected"
        classification = "Not verified"

    evidence["store_indicator_status"] = status
    evidence["hosting_classification"] = classification

    log.info(
        "[%s] hosting: %s | website: %s",
        domain, classification, evidence["website_status"]
    )
    log.debug(
        "[%s] nameservers=%s ips=%s cnames=%s dns_errors=%d",
        domain,
        evidence["nameservers"],
        evidence["ip_addresses"],
        evidence["cname_records"],
        len(evidence["dns_errors"])
    )

    return evidence


if __name__ == "__main__":

    from utils.logging_setup import setup_logging

    setup_logging(log_file=None, verbose=True)
    investigate_website_hosting("harriskasten.com")
