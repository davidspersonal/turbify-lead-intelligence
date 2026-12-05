"""
TURBIFY LEAD INTELLIGENCE AGENT
Learns which DNS values co-occur with confirmed Turbify signals.

Nothing is added to the known-indicator lists automatically (a wrong
indicator would pollute every future result). Instead, values seen on
leads that already show Turbify evidence are counted in a CSV that a
person reviews with:  python main.py --report-indicators
"""

import logging
from datetime import datetime, timezone

from config.settings import (
    INDICATOR_CANDIDATES_FILE,
    KNOWN_TURBIFY_HOSTING_CNAME_SUFFIXES,
    KNOWN_TURBIFY_NAMESERVERS,
    KNOWN_TURBIFY_STORE_CNAME_SUFFIX,
    KNOWN_TURBIFY_STORE_IPS,
    KNOWN_YAHOO_BUSINESS_MAIL_MX_HOSTS
)
from database.csv_io import CSV_LOCK, atomic_write_csv, read_csv

log = logging.getLogger(__name__)

FIELDS = [
    "indicator_type", "value", "leads_seen",
    "domains", "first_seen", "last_seen"
]

MAX_DOMAINS_KEPT = 200


def _unknown_values(website, email):
    """Yield (type, value) pairs not already in the known lists."""

    for nameserver in website.get("nameservers", []):
        if nameserver not in KNOWN_TURBIFY_NAMESERVERS:
            yield "nameserver", nameserver

    for ip in website.get("ip_addresses", []):
        if ip not in KNOWN_TURBIFY_STORE_IPS:
            yield "ip_address", ip

    for record in website.get("cname_records", []):
        target = record["target"]

        known = target.endswith(KNOWN_TURBIFY_STORE_CNAME_SUFFIX) or any(
            target.endswith(suffix)
            for suffix in KNOWN_TURBIFY_HOSTING_CNAME_SUFFIXES
        )

        if not known:
            yield "cname_target", target

    for host in email.get("mx_records", []):
        if host not in KNOWN_YAHOO_BUSINESS_MAIL_MX_HOSTS:
            yield "mx_host", host


def record_candidate_indicators(
    domain, website, email, score, filename=INDICATOR_CANDIDATES_FILE
):
    """Count unknown DNS values for a lead that shows Turbify evidence.

    Only leads with a score of 30 or more are used, so the log is not
    filled with values from unrelated websites.
    """

    if score < 30:
        return 0

    now = datetime.now(timezone.utc).isoformat()
    changed = 0

    with CSV_LOCK:

        _, rows = read_csv(filename)
        index = {
            (row["indicator_type"], row["value"]): row for row in rows
        }

        for indicator_type, value in set(_unknown_values(website, email)):

            row = index.get((indicator_type, value))

            if row is None:
                row = {
                    "indicator_type": indicator_type,
                    "value": value,
                    "leads_seen": "0",
                    "domains": "",
                    "first_seen": now,
                    "last_seen": now
                }
                rows.append(row)
                index[(indicator_type, value)] = row

            domains = [d for d in row["domains"].split(";") if d]

            if domain in domains:
                continue

            domains.append(domain)
            row["domains"] = ";".join(domains[-MAX_DOMAINS_KEPT:])
            row["leads_seen"] = str(int(row["leads_seen"]) + 1)
            row["last_seen"] = now
            changed += 1

        if changed:
            atomic_write_csv(filename, FIELDS, rows)

    return changed


def report_candidates(minimum_leads=3, filename=INDICATOR_CANDIDATES_FILE):
    """Return candidate rows seen on at least `minimum_leads` leads,
    most common first."""

    _, rows = read_csv(filename)

    candidates = [
        row for row in rows if int(row["leads_seen"]) >= minimum_leads
    ]
    candidates.sort(key=lambda row: -int(row["leads_seen"]))

    return candidates
