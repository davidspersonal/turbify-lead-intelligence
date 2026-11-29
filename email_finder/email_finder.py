from urllib.robotparser import RobotFileParser

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import re
import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from datetime import datetime, timezone
from config.settings import MAX_PAGES_PER_WEBSITE, REQUEST_TIMEOUT, USER_AGENT, CRAWL_DELAY
from detection.email_provider_detector import detect_email_provider
from database.email_storage import save_discovered_emails
from database.provider_reports import save_provider_reports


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

MAX_PAGES = MAX_PAGES_PER_WEBSITE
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



def load_robots_rules(website_url, user_agent):
    """Download and parse robots.txt once for a website."""

    parsed = urlparse(website_url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"

    robot_parser = RobotFileParser()
    robot_parser.set_url(robots_url)

    try:
        response = requests.get(
            robots_url,
            headers={"User-Agent": user_agent},
            timeout=REQUEST_TIMEOUT
        )

        if response.status_code != 200:
            print(f"Cannot confirm crawling permission: {robots_url}")
            return None

        robot_parser.parse(response.text.splitlines())
        print(f"Robots.txt rules loaded successfully: {robots_url}")
        return robot_parser

    except requests.RequestException as error:
        print(f"Could not check robots.txt: {error}")
        return None


def can_crawl_page(robot_parser, page_url, user_agent):
    """Check permission using already-loaded robots.txt rules."""

    if robot_parser is None:
        print(f"Permission unknown; skipping: {page_url}")
        return False

    allowed = robot_parser.can_fetch(user_agent, page_url)

    if allowed:
        print(f"ALLOWED by robots.txt: {page_url}")
    else:
        print(f"DISALLOWED by robots.txt: {page_url}")

    return allowed


def investigate_emails(website_url):

    print("\nSTARTING ADVANCED EMAIL DISCOVERY")
    print("=" * 55)

    headers = {
    "User-Agent": USER_AGENT
}

    session = requests.Session()
    session.headers.update(headers)

    # Load website crawling rules once per investigation.
    robot_parser = load_robots_rules(website_url, USER_AGENT)

    visited_pages = set()
    pages_to_visit = [website_url]
    page_priorities = {website_url: 0}
    discovered_emails = {}
    provider_cache = {}

    while pages_to_visit and len(visited_pages) < MAX_PAGES:
        if visited_pages:
            time.sleep(CRAWL_DELAY)


        # Always visit the highest-priority waiting page next.
        pages_to_visit.sort(
            key=lambda url: page_priorities.get(url, 2)
        )
        page_url = pages_to_visit.pop(0)

        if page_url in visited_pages:
            continue

        visited_pages.add(page_url)

        if not can_crawl_page(robot_parser, page_url, USER_AGENT):
            print(f"Skipping page: crawling permission not confirmed: {page_url}")
            continue

        try:
            response = session.get(
                page_url,
                timeout=REQUEST_TIMEOUT
            )

            if response.status_code != 200:
                continue

            if "text/html" not in response.headers.get(
                "Content-Type", ""
            ):
                continue

            soup = BeautifulSoup(
                response.text,
                "html.parser"
            )

            # Store each email together with its discovery method.
            email_sources = {}

            def record_email_matches(text, source_type):

                for found_email in extract_emails_from_text(text):

                    normalized_email = found_email.lower().strip()

                    email_sources.setdefault(
                        normalized_email, set()
                    ).add(source_type)

            # 1. Find emails in visible page text.
            page_text = soup.get_text(" ", strip=True)

            record_email_matches(
                page_text,
                "visible_text"
            )

            # 2. Search meaningful HTML attributes.
            allowed_attributes = {
                "content",
                "data-email",
                "data-contact-email",
                "data-contact",
                "data-mail",
                "email",
                "aria-label",
                "title"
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

                    if (
                        tag.name == "meta"
                        and attribute_name == "content"
                    ):
                        source_type = "html_metadata"

                    elif attribute_name.startswith("data-"):
                        source_type = "html_data_attribute"

                    else:
                        source_type = "html_attribute"

                    record_email_matches(
                        str(attribute_value),
                        source_type
                    )

            # 3. Search structured data stored in JSON-LD.
            for script in soup.find_all(
                "script",
                type="application/ld+json"
            ):

                structured_data = script.string or script.get_text()

                record_email_matches(
                    structured_data,
                    "json_ld"
                )

            # 4. Find email addresses in mailto links.
            for link in soup.find_all("a", href=True):

                href = link["href"]

                if href.lower().startswith("mailto:"):

                    email = href[7:].split("?")[0]

                    for found_email in EMAIL_PATTERN.findall(email):

                        normalized_email = found_email.lower().strip()

                        email_sources.setdefault(
                            normalized_email, set()
                        ).add("mailto_link")
            # Process each unique email only once per page.
            for email, source_types in email_sources.items():

                email = email.lower().strip()

                email_domain = email.rsplit("@", 1)[1]

                # Reject common placeholder domains.
                placeholder_domains = {
                    "example.com",
                    "example.org",
                    "example.net"
                }

                if email_domain in placeholder_domains:
                    continue

                # Reject image and other technical file extensions.
                invalid_file_extensions = (
                    ".png", ".jpg", ".jpeg", ".gif",
                    ".svg", ".webp", ".avif", ".ico",
                    ".bmp", ".tif", ".tiff",
                    ".css", ".js", ".woff", ".woff2"
                )

                if email_domain.endswith(invalid_file_extensions):
                    continue

                if email_domain not in provider_cache:
                    provider_cache[email_domain] = detect_email_provider(email_domain)

                provider_details = provider_cache[email_domain]

                if email not in discovered_emails:

                    discovered_emails[email] = {
                        "source": page_url,
                        "source_type": ", ".join(sorted(source_types)),
                        "source_history": {
                            page_url: sorted(source_types)
                        },
                        "category": classify_email(email),
                        "discovered": datetime.now(
                            timezone.utc
                        ).isoformat(),
                        "provider": provider_details.get("provider", "Unknown"),
                        "provider_status": provider_details.get("status", "Unknown"),
                        "provider_evidence": (
                            provider_details.get("matching_hosts")
                            or provider_details.get("mx_records", [])
                        ),
                        "provider_confidence": provider_details.get("confidence", "Unknown"),
                        "mailbox_verified": provider_details.get("mailbox_verified", False)
                    }

                else:

                    discovered_emails[email]["source_history"].setdefault(
                        page_url, []
                    )

                    discovered_emails[email]["source_history"][page_url] = sorted(
                        set(
                            discovered_emails[email]["source_history"][page_url]
                        ).union(source_types)
                    )

                    discovered_emails[email]["source_type"] = ", ".join(
                        sorted({
                            source_type
                            for methods in discovered_emails[email]["source_history"].values()
                            for source_type in methods
                        })
                    )

            # Discover relevant internal pages, including footer links.
            current_domain = urlparse(response.url).netloc.lower()

            priority_keywords = [
                "contact", "about", "team", "staff",
                "people", "leadership", "management"
            ]

            secondary_keywords = [
                "services", "products", "solutions",
                "locations", "expertise", "capabilities",
                "careers", "directory", "company", "what-we-do"
            ]

            tertiary_keywords = [
                "our-work", "portfolio", "projects",
                "testimonials", "gallery", "resources",
                "faq", "frequently-asked-questions"
            ]

            candidate_pages = []

            # Examine links throughout the page, including its footer.
            for link in soup.find_all("a", href=True):

                next_url = urljoin(response.url, link["href"])
                parsed_url = urlparse(next_url)

                if parsed_url.scheme not in ["http", "https"]:
                    continue

                if parsed_url.netloc.lower() != current_domain:
                    continue

                # Skip URLs containing repeated path sections.
                path_parts = [
                    part.lower()
                    for part in parsed_url.path.strip("/").split("/")
                    if part
                ]

                # Skip individual project pages with numeric IDs.
                # Keep the main Projects page and general information pages.
                if (
                    len(path_parts) >= 2
                    and path_parts[0] == "projects"
                    and path_parts[1][:1].isdigit()
                ):
                    continue

                if any(
                    path_parts[index] == path_parts[index + 1]
                    for index in range(len(path_parts) - 1)
                ):
                    continue

                clean_url = parsed_url._replace(
                    query="",
                    fragment=""
                ).geturl()

                if clean_url in visited_pages:
                    continue

                if clean_url in pages_to_visit:
                    continue

                link_description = (
                    link.get_text(" ", strip=True)
                    + " "
                    + parsed_url.path
                ).lower()

                if any(
                    keyword in link_description
                    for keyword in priority_keywords
                ):
                    priority = 0

                elif any(
                    keyword in link_description
                    for keyword in secondary_keywords
                ):
                    priority = 1

                elif any(
                    keyword in link_description
                    for keyword in tertiary_keywords
                ):
                    priority = 2

                else:
                    continue

                candidate_pages.append((priority, clean_url))

            # Visit important contact and people pages first.
            candidate_pages.sort(key=lambda item: item[0])

            for priority, clean_url in candidate_pages:

                if clean_url not in pages_to_visit:
                    pages_to_visit.append(clean_url)
                    page_priorities[clean_url] = priority

        except requests.RequestException:
            continue

    print("\nEMAIL DISCOVERY RESULTS")
    print("=" * 55)

    for email, details in discovered_emails.items():

        print("\nEmail:", email)
        print("Category:", details["category"])
        print("Source:", details["source"])
        print("Discovery method:", details.get("source_type", "Unknown"))
        print("Discovered:", details["discovered"])
        print("Provider:", details.get("provider", "Unknown"))
        print("Provider status:", details.get("provider_status", "Unknown"))
        print("MX evidence:", ", ".join(details.get("provider_evidence", [])) or "None")
        print("Provider confidence:", details.get("provider_confidence", "Unknown"))
        print("Mailbox verified:", details.get("mailbox_verified", False))

        print("-" * 45)

    print("\nPAGES VISITED:", len(visited_pages))
    print("UNIQUE EMAILS FOUND:", len(discovered_emails))

    save_provider_reports(discovered_emails)
    save_discovered_emails(discovered_emails)

    return discovered_emails


if __name__ == "__main__":

    test_website = "https://www.harriskasten.com/"

    investigate_emails(test_website)
