"""
TURBIFY LEAD INTELLIGENCE AGENT
Polite public email discovery for one website.
"""

import logging
import re
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import (
    CRAWL_DELAY,
    EARLY_STOP_PAGES_WITHOUT_NEW_EMAILS,
    MAX_PAGES_PER_WEBSITE,
    MAX_ROBOTS_CRAWL_DELAY,
    NOISE_EMAIL_DOMAINS,
    NOISE_EMAIL_LOCAL_PARTS,
    USER_AGENT
)
from database.email_storage import save_discovered_emails
from database.provider_reports import save_provider_reports
from detection.email_provider_detector import detect_email_provider
from detection.historical_hosting_indicators import (
    scan_historical_indicators
)
from utils.http import HTTP_TIMEOUT, make_session

log = logging.getLogger(__name__)

# Shared by every worker thread, so each email domain's MX lookup
# happens once per run instead of once per website.
_PROVIDER_CACHE = {}
_PROVIDER_CACHE_LOCK = threading.Lock()


def clear_provider_cache():
    with _PROVIDER_CACHE_LOCK:
        _PROVIDER_CACHE.clear()


def get_provider_details(email_domain):
    with _PROVIDER_CACHE_LOCK:
        cached = _PROVIDER_CACHE.get(email_domain)

    if cached is not None:
        return cached

    details = detect_email_provider(email_domain)

    with _PROVIDER_CACHE_LOCK:
        _PROVIDER_CACHE[email_domain] = details

    return details


EMAIL_PATTERN = re.compile(
    r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b'
)

OBFUSCATED_EMAIL_PATTERN = re.compile(
    r'([A-Za-z0-9._%+-]+)\s*'
    r'(?:\[at\]|\(at\)|\sat\s)'
    r'\s*([A-Za-z0-9.-]+)\s*'
    r'(?:\[dot\]|\(dot\)|\sdot\s)'
    r'\s*([A-Za-z]{2,})',
    re.IGNORECASE
)

INVALID_FILE_EXTENSIONS = (
    ".png", ".jpg", ".jpeg", ".gif",
    ".svg", ".webp", ".avif", ".ico",
    ".bmp", ".tif", ".tiff",
    ".css", ".js", ".woff", ".woff2"
)

_HEX_LOCAL_PART = re.compile(r"^[0-9a-f]{24,}$")


def extract_emails_from_text(text):
    """Find standard and commonly obfuscated email addresses."""

    invalid_extensions = {
        "png", "jpg", "jpeg", "gif", "webp", "svg",
        "ico", "bmp", "tif", "tiff"
    }

    emails = {
        email.lower()
        for email in EMAIL_PATTERN.findall(text)
        if email.rsplit(".", 1)[-1].lower() not in invalid_extensions
    }

    matches = OBFUSCATED_EMAIL_PATTERN.findall(text)

    for username, domain, extension in matches:
        if extension.lower() not in invalid_extensions:
            email = f"{username}@{domain}.{extension}"
            emails.add(email.lower())

    return emails


def is_noise_email(email):
    """True for tracking tokens, placeholders and no-reply addresses
    that are not real public contact addresses."""

    local_part, _, email_domain = email.lower().rpartition("@")

    if email_domain.endswith(INVALID_FILE_EXTENSIONS):
        return True

    if any(
        email_domain == noise or email_domain.endswith("." + noise)
        for noise in NOISE_EMAIL_DOMAINS
    ):
        return True

    if local_part in NOISE_EMAIL_LOCAL_PARTS:
        return True

    if _HEX_LOCAL_PART.match(local_part):
        return True

    return False


# Pages that provide strong clues about business activities

INDUSTRY_PAGE_KEYWORDS = [
    "services",
    "products",
    "solutions",
    "industries",
    "what-we-do",
    "expertise",
    "capabilities",
    "about",
    "company"
]

# Pages that may identify business owners and decision-makers

LEADERSHIP_PAGE_KEYWORDS = [
    "leadership",
    "management",
    "executives",
    "team",
    "directors",
    "founders",
    "owners",
    "president",
    "about"
]
CONTACT_KEYWORDS = [
    "contact",
    "about",
    "about-us",
    "team",
    "staff",
    "people",
    "leadership",
    "management",
    "directory",
    "company",
    "services",
    "products",
    "solutions",
    "industries",
    "what-we-do",
    "our-work",
    "portfolio",
    "expertise",
    "capabilities",
    "locations",
    "careers",
    "executives",
    "board-of-directors",
    "leadership-team"
]

GENERIC_PREFIXES = [
    "info", "contact", "hello", "office",
    "sales", "support", "service", "help",
    "admin", "accounts", "billing",
    "marketing", "orders", "careers",
    "jobs", "enquiries", "inquiries"
]


def classify_email(email):

    prefix = email.split("@")[0].lower()

    if prefix in GENERIC_PREFIXES:
        return "Generic business email"

    return "Named or other professional email"


class RobotsPolicy:
    """What robots.txt allows for one website.

    mode 'rules'     - robots.txt was read; follow its rules.
    mode 'allow_all' - the site has no robots.txt (404/410/other 4xx),
                       which means no restrictions were published.
    mode 'deny_all'  - robots.txt exists but access is forbidden
                       (401/403) or could not be checked (errors, 5xx);
                       stay out to be safe.
    """

    def __init__(self, mode, parser=None, reason=""):
        self.mode = mode
        self.parser = parser
        self.reason = reason

    def allows(self, url, user_agent):
        if self.mode == "allow_all":
            return True

        if self.mode == "deny_all":
            return False

        return self.parser.can_fetch(user_agent, url)

    def crawl_delay(self, user_agent):
        if self.mode != "rules":
            return None

        delay = self.parser.crawl_delay(user_agent)

        if delay is None:
            return None

        return min(float(delay), MAX_ROBOTS_CRAWL_DELAY)


def load_robots_rules(website_url, user_agent, session=None):
    """Download and interpret robots.txt once for a website."""

    parsed = urlparse(website_url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    client = session or requests

    try:
        response = client.get(
            robots_url,
            headers={"User-Agent": user_agent},
            timeout=HTTP_TIMEOUT
        )

    except requests.RequestException as error:
        log.info("robots.txt could not be checked (%s): %s",
                 robots_url, error)
        return RobotsPolicy("deny_all", reason=f"unreachable: {error}")

    status = response.status_code

    if status == 200:
        parser = RobotFileParser()
        parser.parse(response.text.splitlines())
        log.debug("robots.txt rules loaded: %s", robots_url)
        return RobotsPolicy("rules", parser=parser)

    if status in (401, 403):
        log.info("robots.txt forbidden (HTTP %s): %s", status, robots_url)
        return RobotsPolicy("deny_all", reason=f"HTTP {status}")

    if 400 <= status < 500 and status != 429:
        log.debug("No robots.txt (HTTP %s); no restrictions published: %s",
                  status, robots_url)
        return RobotsPolicy("allow_all", reason=f"HTTP {status}")

    log.info("robots.txt unavailable (HTTP %s); skipping crawl: %s",
             status, robots_url)
    return RobotsPolicy("deny_all", reason=f"HTTP {status}")


def can_crawl_page(policy, page_url, user_agent):
    """Check permission using already-loaded robots.txt rules."""

    if policy is None:
        return False

    return policy.allows(page_url, user_agent)


def collect_page_emails(soup):
    """Return {email: set(source types)} for one parsed page."""

    email_sources = {}

    def record_email_matches(text, source_type):
        for found_email in extract_emails_from_text(text):
            email_sources.setdefault(
                found_email.lower().strip(), set()
            ).add(source_type)

    # 1. Visible page text.
    record_email_matches(soup.get_text(" ", strip=True), "visible_text")

    # 2. Meaningful HTML attributes.
    allowed_attributes = {
        "content", "data-email", "data-contact-email", "data-contact",
        "data-mail", "email", "aria-label", "title"
    }

    for tag in soup.find_all(True):

        for attribute_name, attribute_value in tag.attrs.items():

            attribute_name = attribute_name.lower()

            if attribute_name not in allowed_attributes:
                continue

            if isinstance(attribute_value, list):
                attribute_value = " ".join(
                    str(item) for item in attribute_value
                )

            if tag.name == "meta" and attribute_name == "content":
                source_type = "html_metadata"
            elif attribute_name.startswith("data-"):
                source_type = "html_data_attribute"
            else:
                source_type = "html_attribute"

            record_email_matches(str(attribute_value), source_type)

    # 3. Structured data in JSON-LD.
    for script in soup.find_all("script", type="application/ld+json"):
        record_email_matches(
            script.string or script.get_text(), "json_ld"
        )

    # 4. mailto links.
    for link in soup.find_all("a", href=True):

        href = link["href"]

        if href.lower().startswith("mailto:"):
            address = href[7:].split("?")[0]

            for found_email in EMAIL_PATTERN.findall(address):
                email_sources.setdefault(
                    found_email.lower().strip(), set()
                ).add("mailto_link")

    return email_sources


PRIORITY_KEYWORDS = [
    "contact", "about", "team", "staff",
    "people", "leadership", "management"
]

SECONDARY_KEYWORDS = [
    "services", "products", "solutions",
    "locations", "expertise", "capabilities",
    "careers", "directory", "company", "what-we-do"
]

TERTIARY_KEYWORDS = [
    "our-work", "portfolio", "projects",
    "testimonials", "gallery", "resources",
    "faq", "frequently-asked-questions"
]


def find_candidate_pages(soup, base_url, visited_pages, pages_to_visit):
    """Return [(priority, url)] for useful same-site links."""

    current_domain = urlparse(base_url).netloc.lower()
    candidates = []

    for link in soup.find_all("a", href=True):

        next_url = urljoin(base_url, link["href"])
        parsed_url = urlparse(next_url)

        if parsed_url.scheme not in ["http", "https"]:
            continue

        if parsed_url.netloc.lower() != current_domain:
            continue

        path_parts = [
            part.lower()
            for part in parsed_url.path.strip("/").split("/")
            if part
        ]

        # Skip individual project pages with numeric IDs.
        if (
            len(path_parts) >= 2
            and path_parts[0] == "projects"
            and path_parts[1][:1].isdigit()
        ):
            continue

        # Skip URLs containing repeated path sections.
        if any(
            path_parts[index] == path_parts[index + 1]
            for index in range(len(path_parts) - 1)
        ):
            continue

        clean_url = parsed_url._replace(query="", fragment="").geturl()

        if clean_url in visited_pages or clean_url in pages_to_visit:
            continue

        link_description = (
            link.get_text(" ", strip=True) + " " + parsed_url.path
        ).lower()

        if any(k in link_description for k in PRIORITY_KEYWORDS):
            priority = 0
        elif any(k in link_description for k in SECONDARY_KEYWORDS):
            priority = 1
        elif any(k in link_description for k in TERTIARY_KEYWORDS):
            priority = 2
        else:
            continue

        candidates.append((priority, clean_url))

    candidates.sort(key=lambda item: item[0])
    return candidates


def investigate_emails(
    website_url,
    session=None,
    lead_domain=None,
    prefetched=None,
    historical_collector=None,
    max_pages=None,
    save=True
):
    """Crawl one website politely and return {email: details}.

    session              reuse an existing HTTP session
    lead_domain          the lead this website belongs to (stored with
                         every email so results can be joined to leads)
    prefetched           {url: html} pages already downloaded, so the
                         homepage is not requested a second time
    historical_collector list that receives historical-Yahoo matches
                         found on every crawled page
    max_pages            overrides MAX_PAGES_PER_WEBSITE
    save                 write the CSV reports (disable for tests)
    """

    max_pages = max_pages or MAX_PAGES_PER_WEBSITE
    session = session or make_session()
    prefetched = prefetched or {}
    lead_domain = (lead_domain or urlparse(website_url).netloc).lower()

    log.info("[%s] discovering public emails", lead_domain)

    policy = load_robots_rules(website_url, USER_AGENT, session)

    delay = max(CRAWL_DELAY, policy.crawl_delay(USER_AGENT) or 0)

    visited_pages = set()
    pages_to_visit = [website_url]
    page_priorities = {website_url: 0}
    discovered_emails = {}
    pages_fetched = 0
    pages_without_new_emails = 0
    made_request = False

    while pages_to_visit and len(visited_pages) < max_pages:

        pages_to_visit.sort(key=lambda url: page_priorities.get(url, 2))
        page_url = pages_to_visit.pop(0)

        if page_url in visited_pages:
            continue

        visited_pages.add(page_url)

        if not can_crawl_page(policy, page_url, USER_AGENT):
            log.debug("[%s] robots.txt disallows (%s): %s",
                      lead_domain, policy.mode, page_url)
            continue

        if page_url in prefetched:
            html = prefetched[page_url]
            base_url = page_url

        else:
            if made_request:
                time.sleep(delay)

            made_request = True

            try:
                response = session.get(page_url, timeout=HTTP_TIMEOUT)
            except requests.RequestException as error:
                log.debug("[%s] fetch failed %s: %s",
                          lead_domain, page_url, error)
                continue

            if response.status_code != 200:
                continue

            if "text/html" not in response.headers.get(
                "Content-Type", ""
            ):
                continue

            html = response.text
            base_url = response.url

        pages_fetched += 1
        soup = BeautifulSoup(html, "html.parser")

        if historical_collector is not None:
            for match in scan_historical_indicators(html):
                match["source_url"] = page_url
                historical_collector.append(match)

        new_on_this_page = 0

        for email, source_types in collect_page_emails(soup).items():

            email = email.lower().strip()

            if is_noise_email(email):
                continue

            if email not in discovered_emails:

                email_domain = email.rsplit("@", 1)[1]
                provider_details = get_provider_details(email_domain)

                discovered_emails[email] = {
                    "lead_domain": lead_domain,
                    "source": page_url,
                    "source_type": ", ".join(sorted(source_types)),
                    "source_history": {
                        page_url: sorted(source_types)
                    },
                    "category": classify_email(email),
                    "discovered": datetime.now(timezone.utc).isoformat(),
                    "provider": provider_details.get(
                        "provider", "Unknown"
                    ),
                    "provider_status": provider_details.get(
                        "status", "Unknown"
                    ),
                    "provider_evidence": (
                        provider_details.get("matching_hosts")
                        or provider_details.get("mx_records", [])
                    ),
                    "provider_confidence": provider_details.get(
                        "confidence", "Unknown"
                    ),
                    "mailbox_verified": provider_details.get(
                        "mailbox_verified", False
                    )
                }
                new_on_this_page += 1

            else:
                history = discovered_emails[email]["source_history"]
                history[page_url] = sorted(
                    set(history.get(page_url, [])).union(source_types)
                )
                discovered_emails[email]["source_type"] = ", ".join(
                    sorted({
                        source_type
                        for methods in history.values()
                        for source_type in methods
                    })
                )

        for priority, clean_url in find_candidate_pages(
            soup, base_url, visited_pages, pages_to_visit
        ):
            if clean_url not in pages_to_visit:
                pages_to_visit.append(clean_url)
                page_priorities[clean_url] = priority

        if new_on_this_page:
            pages_without_new_emails = 0
        else:
            pages_without_new_emails += 1

        if pages_without_new_emails >= EARLY_STOP_PAGES_WITHOUT_NEW_EMAILS:
            log.debug("[%s] early stop after %d pages without new emails",
                      lead_domain, pages_without_new_emails)
            break

    log.info(
        "[%s] emails: %d found, %d pages fetched (robots: %s)",
        lead_domain, len(discovered_emails), pages_fetched, policy.mode
    )

    if save and discovered_emails:
        save_provider_reports(discovered_emails)
        save_discovered_emails(discovered_emails)

    return discovered_emails


if __name__ == "__main__":

    from utils.logging_setup import setup_logging

    setup_logging(log_file=None, verbose=True)
    investigate_emails("https://www.harriskasten.com/")
