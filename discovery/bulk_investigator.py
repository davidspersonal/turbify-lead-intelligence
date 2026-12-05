"""
TURBIFY LEAD INTELLIGENCE AGENT
Parallel bulk investigation with resume support and a run summary.
"""

import json
import logging
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone

from config.settings import (
    DEFAULT_RESUME_DAYS,
    DEFAULT_WORKERS,
    LEADS_FILE,
    RUNS_DIR
)
from database.csv_io import read_csv
from detection.combined_investigator import investigate_business
from utils.domains import is_valid_domain, normalize_domain

log = logging.getLogger(__name__)

STRONG = "Strong Turbify hosting candidate"


def prepare_domains(raw_domains):
    """Normalize, validate and de-duplicate, keeping input order.

    Returns (domains, invalid_entries).
    """

    domains = []
    invalid = []
    seen = set()

    for raw in raw_domains:

        if not str(raw).strip():
            continue

        domain = normalize_domain(raw)

        if not is_valid_domain(domain):
            invalid.append(str(raw).strip())
            continue

        if domain not in seen:
            seen.add(domain)
            domains.append(domain)

    return domains, invalid


def recently_investigated(resume_days, filename=LEADS_FILE, now=None):
    """Domains whose lead was saved within the last `resume_days`."""

    if not resume_days or resume_days <= 0:
        return set()

    cutoff = (now or datetime.now(timezone.utc)) - timedelta(
        days=resume_days
    )

    _, rows = read_csv(filename)
    recent = set()

    for row in rows:
        try:
            investigated = datetime.fromisoformat(
                row.get("date_investigated", "")
            )
        except ValueError:
            continue

        if investigated.tzinfo is None:
            investigated = investigated.replace(tzinfo=timezone.utc)

        if investigated >= cutoff:
            recent.add(normalize_domain(row.get("domain", "")))

    return recent


def _investigate_one(domain, max_pages):
    return investigate_business(domain, max_pages=max_pages)


def investigate_multiple_businesses(
    domains,
    workers=DEFAULT_WORKERS,
    resume_days=DEFAULT_RESUME_DAYS,
    force=False,
    max_pages=None,
    leads_file=LEADS_FILE,
    runs_dir=RUNS_DIR,
    investigator=_investigate_one
):
    """Investigate many domains in parallel and return a summary dict.

    Every finished domain is saved immediately, so an interrupted run
    can be started again and will skip what is already done.
    """

    started = datetime.now(timezone.utc)

    domains, invalid = prepare_domains(domains)

    for entry in invalid:
        log.warning("Ignoring invalid domain: %r", entry)

    skipped = []

    if not force:
        recent = recently_investigated(resume_days, leads_file)
        skipped = [d for d in domains if d in recent]
        domains = [d for d in domains if d not in recent]

    total = len(domains)
    workers = max(1, min(workers, total or 1))

    log.info(
        "Bulk run: %d to investigate, %d skipped (recent), %d invalid, "
        "%d workers",
        total, len(skipped), len(invalid), workers
    )

    summary = {
        "started": started.isoformat(),
        "submitted": total + len(skipped) + len(invalid),
        "skipped_recent": skipped,
        "invalid_entries": invalid,
        "investigated": total,
        "completed": 0,
        "failed": 0,
        "failures": [],
        "reachable": 0,
        "strong_candidates": [],
        "high_priority": [],
        "possible_connections": [],
        "websites_with_emails": 0,
        "total_emails": 0,
        "interrupted": False
    }

    executor = ThreadPoolExecutor(
        max_workers=workers, thread_name_prefix="worker"
    )
    futures = {}

    try:
        for domain in domains:
            futures[executor.submit(
                investigator, domain, max_pages
            )] = domain

        for number, future in enumerate(as_completed(futures), start=1):

            domain = futures[future]

            try:
                results = future.result()

            except Exception as error:
                summary["failed"] += 1
                summary["failures"].append(
                    {"domain": domain, "error": str(error)}
                )
                log.error("[%d/%d] %s FAILED: %s",
                          number, total, domain, error)
                continue

            summary["completed"] += 1

            if results.get("website_reachable"):
                summary["reachable"] += 1

            lead = results.get("lead_record", {})
            qualification = lead.get("lead_qualification")

            if qualification == STRONG:
                summary["strong_candidates"].append(domain)

            elif qualification and qualification.startswith("Possible"):
                summary["possible_connections"].append(domain)

            if lead.get("lead_priority") == "High":
                summary["high_priority"].append(domain)

            email_count = len(results.get("discovered_emails", {}))
            summary["total_emails"] += email_count

            if email_count:
                summary["websites_with_emails"] += 1

            log.info(
                "[%d/%d] %s -> %s (score %s), %d emails",
                number, total, domain, qualification,
                lead.get("lead_score"), email_count
            )

    except KeyboardInterrupt:
        summary["interrupted"] = True
        log.warning("Interrupted. Finished domains are saved; run again "
                    "to continue where this stopped.")
        executor.shutdown(wait=False, cancel_futures=True)

    else:
        executor.shutdown(wait=True)

    summary["finished"] = datetime.now(timezone.utc).isoformat()
    summary["duration_seconds"] = round(
        (datetime.now(timezone.utc) - started).total_seconds(), 1
    )

    summary["summary_file"] = _write_summary(summary, runs_dir, started)
    _log_summary(summary)

    return summary


def _write_summary(summary, runs_dir, started):

    try:
        os.makedirs(runs_dir, exist_ok=True)
        path = os.path.join(
            runs_dir, f"run_{started.strftime('%Y%m%d_%H%M%S')}.json"
        )

        with open(path, "w", encoding="utf-8") as file:
            json.dump(summary, file, indent=2)

        return path

    except OSError as error:
        log.warning("Could not write run summary: %s", error)
        return None


def _log_summary(summary):

    log.info("=" * 60)
    log.info("BULK INVESTIGATION SUMMARY")
    log.info("Submitted: %d | investigated: %d | skipped (recent): %d",
             summary["submitted"], summary["investigated"],
             len(summary["skipped_recent"]))
    log.info("Completed: %d | failed: %d | homepages reachable: %d",
             summary["completed"], summary["failed"],
             summary["reachable"])
    log.info("Strong Turbify hosting candidates: %d",
             len(summary["strong_candidates"]))
    log.info("High-priority leads: %d",
             len(summary["high_priority"]))
    log.info("Possible Turbify connections: %d",
             len(summary["possible_connections"]))
    log.info("Websites with public emails: %d (%d emails)",
             summary["websites_with_emails"], summary["total_emails"])
    log.info("Duration: %ss", summary["duration_seconds"])

    if summary.get("summary_file"):
        log.info("Run summary saved: %s", summary["summary_file"])

    log.info("=" * 60)


if __name__ == "__main__":

    from utils.logging_setup import setup_logging

    setup_logging()

    with open("discovery/website_list.txt", encoding="utf-8") as file:
        entries = [
            line.strip() for line in file
            if line.strip() and not line.strip().startswith("#")
        ]

    if entries:
        investigate_multiple_businesses(entries)
    else:
        print("No websites found in the input file.")
