"""
TURBIFY LEAD INTELLIGENCE AGENT
Email provider detection using DNS MX records.
"""

import logging
import time

import dns.exception
import dns.resolver

from config.settings import (
    KNOWN_YAHOO_BUSINESS_MAIL_MX_HOSTS,
    REQUEST_TIMEOUT,
    DNS_RETRIES
)
from utils.domains import normalize_domain

log = logging.getLogger(__name__)

PERSONAL_DOMAINS = {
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


def _failure(domain, status):
    """Result for lookups that could not produce MX records."""

    return {
        "domain": domain,
        "provider": "Unknown",
        "status": status,
        "evidence_source": "Public DNS MX records",
        "mx_records": [],
        "matching_hosts": [],
        "confidence": "Not assessed",
        "mailbox_verified": False
    }


def _lookup_mx(domain):
    """Resolve MX records, retrying temporary DNS failures."""

    last_error = None

    for attempt in range(max(1, DNS_RETRIES)):

        try:
            return dns.resolver.resolve(
                domain, "MX", lifetime=REQUEST_TIMEOUT
            )

        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
            raise

        except dns.exception.DNSException as error:
            last_error = error

            if attempt + 1 < DNS_RETRIES:
                time.sleep(0.5 * (attempt + 1))

    raise last_error


def detect_email_provider(domain):

    domain = normalize_domain(domain)

    log.debug("[%s] checking email provider", domain)

    if domain in PERSONAL_DOMAINS:
        provider, status = PERSONAL_DOMAINS[domain]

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
        answers = _lookup_mx(domain)

        for answer in answers:
            mx_host = str(answer.exchange).lower().rstrip(".")

            if mx_host not in discovered_mx_records:
                discovered_mx_records.append(mx_host)

    except dns.resolver.NXDOMAIN:
        log.debug("[%s] domain does not exist", domain)
        return _failure(domain, "Domain not found")

    except dns.resolver.NoAnswer:
        log.debug("[%s] no MX records", domain)
        return _failure(domain, "No MX records")

    except dns.exception.DNSException as error:
        log.debug("[%s] MX lookup failed: %s", domain, error)
        return _failure(domain, "DNS lookup failed")

    matching_hosts = [
        host
        for host in discovered_mx_records
        if host in KNOWN_YAHOO_BUSINESS_MAIL_MX_HOSTS
    ]

    provider = "Unknown"

    if matching_hosts:
        provider = "Turbify Business Mail"
        status = "Turbify email provider detected"
        confidence = "Strong provider evidence"

    elif any(
        host.endswith((".google.com", ".googlemail.com"))
        or host in ("google.com", "googlemail.com")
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

    log.debug(
        "[%s] email provider: %s (%s)", domain, status, confidence
    )

    return {
        "domain": domain,
        "provider": provider,
        "status": status,
        "evidence_source": "Public DNS MX records",
        "mx_records": discovered_mx_records,
        "matching_hosts": matching_hosts,
        "confidence": confidence,
        "mailbox_verified": False
    }


if __name__ == "__main__":

    from utils.logging_setup import setup_logging

    setup_logging(log_file=None, verbose=True)
    print(detect_email_provider("barleysbrewing.com"))
