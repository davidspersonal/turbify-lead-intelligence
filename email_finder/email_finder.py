import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse


EMAIL_PATTERN = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b'


def find_emails_on_website(website_url):

    print("\nSTARTING EMAIL DISCOVERY")
    print("=" * 50)

    headers = {
        "User-Agent": "TurbifyLeadIntelligence/0.1"
    }

    discovered_emails = {}

    pages_to_visit = [
        website_url,
        urljoin(website_url, "/contact"),
        urljoin(website_url, "/contact-us"),
        urljoin(website_url, "/about"),
        urljoin(website_url, "/about-us"),
    ]

    for page_url in pages_to_visit:

        try:
            response = requests.get(
                page_url,
                headers=headers,
                timeout=20
            )

            if response.status_code != 200:
                continue

            soup = BeautifulSoup(response.text, "html.parser")

            page_text = soup.get_text(" ", strip=True)

            emails = re.findall(EMAIL_PATTERN, page_text)

            for email in emails:

                email = email.lower()

                if email not in discovered_emails:
                    discovered_emails[email] = page_url

        except requests.RequestException:
            continue

    print("\nEMAIL DISCOVERY RESULTS")
    print("=" * 50)

    if discovered_emails:

        for email, source in discovered_emails.items():
            print("Email:", email)
            print("Found on:", source)
            print("-" * 35)

    else:
        print("No publicly displayed email addresses found.")

    print("\nTotal unique emails:", len(discovered_emails))

    return discovered_emails


if __name__ == "__main__":

    test_website = "https://www.harriskasten.com/"

    find_emails_on_website(test_website)