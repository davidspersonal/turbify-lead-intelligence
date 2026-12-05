"""
TURBIFY LEAD INTELLIGENCE AGENT
Main application entry point.

Interactive:   python main.py
Unattended:    python main.py --yes
"""

import argparse
import logging
import sys
from pathlib import Path

from config.settings import (
    DEFAULT_RESUME_DAYS,
    DEFAULT_WORKERS,
    LOG_FILE,
    PROJECT_NAME
)
from discovery.bulk_investigator import investigate_multiple_businesses
from utils.logging_setup import setup_logging

log = logging.getLogger("main")

DEFAULT_INPUT = (
    Path(__file__).resolve().parent / "discovery" / "website_list.txt"
)


def parse_args(argv=None):

    parser = argparse.ArgumentParser(
        description="Investigate websites for Turbify hosting indicators "
                    "and public business emails."
    )
    parser.add_argument(
        "--input", "-i", default=str(DEFAULT_INPUT),
        help="text file with one domain per line "
             "(default: discovery/website_list.txt)"
    )
    parser.add_argument(
        "--yes", "-y", action="store_true",
        help="start without asking for confirmation (for scheduled runs)"
    )
    parser.add_argument(
        "--workers", "-w", type=int, default=DEFAULT_WORKERS,
        help=f"websites investigated in parallel (default {DEFAULT_WORKERS})"
    )
    parser.add_argument(
        "--resume-days", type=int, default=DEFAULT_RESUME_DAYS,
        help="skip domains investigated within this many days "
             f"(default {DEFAULT_RESUME_DAYS}; 0 disables)"
    )
    parser.add_argument(
        "--force", action="store_true",
        help="investigate every domain again, ignoring --resume-days"
    )
    parser.add_argument(
        "--max-pages", type=int, default=None,
        help="maximum pages to crawl per website"
    )
    parser.add_argument(
        "--log-file", default=LOG_FILE,
        help=f"log file path (default {LOG_FILE})"
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true",
        help="show detailed progress on screen"
    )
    parser.add_argument(
        "--report-indicators", action="store_true",
        help="list DNS values that often appear on Turbify-signalled "
             "leads but are not in the known-indicator lists, then exit"
    )

    return parser.parse_args(argv)


def load_domains(path):

    with open(path, "r", encoding="utf-8") as file:
        return [
            line.strip()
            for line in file
            if line.strip() and not line.strip().startswith("#")
        ]


def report_indicators():

    from detection.indicator_learning import report_candidates

    candidates = report_candidates()

    if not candidates:
        print("No candidate indicators have been seen on 3 or more "
              "leads yet.")
        return

    print("Values seen on several Turbify-signalled leads but not in "
          "the known lists.")
    print("Review each before adding it to config/settings.py; common "
          "providers (for example big DNS hosts) are expected noise.\n")

    for row in candidates:
        print(f"{row['leads_seen']:>4}  {row['indicator_type']:<13} "
              f"{row['value']}")


def main(argv=None):

    args = parse_args(argv)

    if args.report_indicators:
        report_indicators()
        return 0

    setup_logging(args.log_file, verbose=args.verbose)

    print("=" * 65)
    print(f"       {PROJECT_NAME}")
    print("=" * 65)

    website_file = Path(args.input)

    if not website_file.exists():
        log.error("Website input file was not found: %s", website_file)
        return 2

    domains = load_domains(website_file)

    if not domains:
        log.error("No websites were found in the input file.")
        return 2

    print("\nWEBSITES READY FOR INVESTIGATION:", len(domains))

    if not args.yes:

        if not sys.stdin.isatty():
            log.error("No terminal available to confirm. "
                      "Run with --yes for unattended use.")
            return 2

        for number, domain in enumerate(domains, start=1):
            print(f"{number}. {domain}")

        confirmation = input(
            "\nWould you like to start the investigation? (y/n): "
        ).strip().lower()

        if confirmation not in ("y", "yes"):
            print("\nInvestigation cancelled.")
            return 0

    summary = investigate_multiple_businesses(
        domains,
        workers=args.workers,
        resume_days=args.resume_days,
        force=args.force,
        max_pages=args.max_pages
    )

    print("\nTURBIFY LEAD INTELLIGENCE AGENT FINISHED")
    print("=" * 65)

    if summary["interrupted"]:
        return 130

    return 1 if summary["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
