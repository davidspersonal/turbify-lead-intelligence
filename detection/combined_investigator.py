"""
TURBIFY LEAD INTELLIGENCE AGENT
Combined website hosting and public email investigation.
"""

import logging

from database.lead_storage import (
    create_lead_record,
    save_lead_to_csv
)
from detection.email_provider_detector import detect_email_provider
from detection.indicator_learning import record_candidate_indicators
from detection.website_hosting_detector import (
    investigate_website_hosting
)
from email_finder.email_finder import investigate_emails
from utils.domains import normalize_domain
from utils.http import make_session

log = logging.getLogger(__name__)


def _merge_historical(website_results, extra_matches):
    """Add matches from crawled pages, without duplicates."""

    seen = {
        (m["indicator"], m["matched_text"], m["source_type"])
        for m in website_results.get("historical_matches", [])
    }

    for match in extra_matches:
        key = (match["indicator"], match["matched_text"],
               match["source_type"])

        if key not in seen:
            seen.add(key)
            website_results.setdefault(
                "historical_matches", []
            ).append(match)


def investigate_business(
    domain,
    session=None,
    max_pages=None,
    crawl_emails=True,
    save=True
):
    """Investigate one business domain end to end.

    crawl_emails=False skips the page crawl (used for fast accuracy
    evaluation); save=False keeps results out of the CSV files.
    """

    domain = normalize_domain(domain)
    session = session or make_session()

    log.info("[%s] investigation started", domain)

    # STEP 1: website hosting (also downloads the homepage once).
    website_results = investigate_website_hosting(domain, session=session)

    # STEP 2: email provider.
    email_results = detect_email_provider(domain)

    # STEP 3: public emails, reusing the homepage already downloaded.
    final_url = website_results.get("final_url")
    homepage_html = website_results.pop("_homepage_html", None)
    discovered_emails = {}

    website_reachable = website_results.get(
        "website_status", ""
    ).startswith("Reachable")

    if crawl_emails and website_reachable and homepage_html is not None:

        historical = []

        try:
            discovered_emails = investigate_emails(
                final_url,
                session=session,
                lead_domain=domain,
                prefetched={final_url: homepage_html},
                historical_collector=historical,
                max_pages=max_pages,
                save=save
            )
            _merge_historical(website_results, historical)

        except Exception as error:
            log.warning("[%s] email discovery failed: %s", domain, error)

    # STEP 4: score and save the lead.
    lead_record = create_lead_record(
        domain,
        {
            "website_results": website_results,
            "email_results": email_results,
            "discovered_emails": discovered_emails
        }
    )

    if save:
        save_lead_to_csv(lead_record)
        record_candidate_indicators(
            domain,
            website_results,
            email_results,
            lead_record["lead_score"]
        )

    log.info(
        "[%s] done: %s | priority %s (score %s) | %d emails",
        domain,
        lead_record["lead_qualification"],
        lead_record["lead_priority"],
        lead_record["lead_score"],
        len(discovered_emails)
    )

    return {
        "website_reachable": website_reachable,
        "selected_website_url": final_url if website_reachable else None,

        "domain": domain,
        "website_results": website_results,
        "email_results": email_results,
        "discovered_emails": discovered_emails,
        "lead_record": lead_record
    }


if __name__ == "__main__":

    from utils.logging_setup import setup_logging

    setup_logging(log_file=None, verbose=True)
    investigate_business("unionfireco.com", save=False)
