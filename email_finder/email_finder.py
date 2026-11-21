import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from datetime import datetime, timezone
from config.settings import MAX_PAGES_PER_WEBSITE, REQUEST_TIMEOUT, USER_AGENT


EMAIL_PATTERN = re.compile(
    r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b'
)

MAX_PAGES = MAX_PAGES_PER_WEBSITE

CONTACT_KEYWORDS = [
    "contact",
    "about",
    "team",
    "staff",
    "people",
    "leadership",
    "management",
    "directory",
    "company"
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


def investigate_emails(website_url):

    print("\nSTARTING ADVANCED EMAIL DISCOVERY")
    print("=" * 55)

    headers = {
        "User-Agent": "USER_AGENT"
    }

    session = requests.Session()
    session.headers.update(headers)

    visited_pages = set()
    pages_to_visit = [website_url]
    discovered_emails = {}

    while pages_to_visit and len(visited_pages) < MAX_PAGES:

        page_url = pages_to_visit.pop(0)

        if page_url in visited_pages:
            continue

        visited_pages.add(page_url)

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

            # Find visible email addresses.
            page_text = soup.get_text(" ", strip=True)

            emails = EMAIL_PATTERN.findall(page_text)

            # Find email addresses in mailto links.
            for link in soup.find_all("a", href=True):

                href = link["href"]

                if href.lower().startswith("mailto:"):

                    email = href[7:].split("?")[0]

                    emails.extend(
                        EMAIL_PATTERN.findall(email)
                    )

            for email in emails:

                email = email.lower().strip()

                if email not in discovered_emails:

                    discovered_emails[email] = {
                        "source": page_url,
                        "category": classify_email(email),
                        "discovered": datetime.now(
                            timezone.utc
                        ).isoformat()
                    }

            # Discover relevant internal pages.
            current_domain = urlparse(response.url).netloc

            for link in soup.find_all("a", href=True):

                next_url = urljoin(
                    response.url,
                    link["href"]
                )

                parsed_url = urlparse(next_url)

                if parsed_url.scheme not in ["http", "https"]:
                    continue

                if parsed_url.netloc != current_domain:
                    continue

                link_description = (
                    link.get_text(" ", strip=True)
                    + " "
                    + parsed_url.path
                ).lower()

                if any(
                    keyword in link_description
                    for keyword in CONTACT_KEYWORDS
                ):

                    clean_url = parsed_url._replace(
                        query="",
                        fragment=""
                    ).geturl()

                    if clean_url not in visited_pages:
                        if clean_url not in pages_to_visit:
                            pages_to_visit.append(clean_url)

        except requests.RequestException:
            continue

    print("\nEMAIL DISCOVERY RESULTS")
    print("=" * 55)

    for email, details in discovered_emails.items():

        print("\nEmail:", email)
        print("Category:", details["category"])
        print("Source:", details["source"])
        print("Discovered:", details["discovered"])
        print("-" * 45)

    print("\nPAGES VISITED:", len(visited_pages))
    print("UNIQUE EMAILS FOUND:", len(discovered_emails))

    return discovered_emails


if __name__ == "__main__":

    test_website = "https://www.harriskasten.com/"

    investigate_emails(test_website)