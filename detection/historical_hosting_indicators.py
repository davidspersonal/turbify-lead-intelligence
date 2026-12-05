"""
TURBIFY LEAD INTELLIGENCE AGENT
Advanced historical Yahoo website indicator scanner.
"""

from bs4 import BeautifulSoup, Comment


HISTORICAL_HOSTING_INDICATORS = {

    "legacy_yahoo_sitebuilder": {
        "category": "Historical website platform",
        "description": "Yahoo Small Business SiteBuilder reference",
        "strength": "Supporting evidence",
        "patterns": [
    "yahoo sitebuilder",
    "yahoo! sitebuilder",
    "small business sitebuilder",
    "yahoo-sitebuilder",
    "yahoo_sitebuilder",
    "legacy-yahoo-sitebuilder",
    "legacy_yahoo_sitebuilder"
]
    },

    "legacy_yahoo_small_business": {
        "category": "Historical hosting provider",
        "description": "Yahoo Small Business reference",
        "strength": "Supporting evidence",
        "patterns": [
            "yahoo small business",
            "yahoo! small business"
        ]
    },

    "legacy_yahoo_webhosting": {
        "category": "Historical website hosting",
        "description": "Yahoo web hosting reference",
        "strength": "Supporting evidence",
        "patterns": [
            "yahoo web hosting",
            "yahoo! web hosting"
        ]
    }
}


def get_historical_indicators():
    return HISTORICAL_HOSTING_INDICATORS


def extract_website_content(html_content):

    soup = BeautifulSoup(html_content, "html.parser")

    content_sections = []

    # Visible website text
    content_sections.append({
        "type": "Visible website text",
        "content": soup.get_text(" ", strip=True)
    })

    # HTML comments
    comments = soup.find_all(
        string=lambda text: isinstance(text, Comment)
    )

    for comment in comments:
        content_sections.append({
            "type": "HTML comment",
            "content": str(comment)
        })

    # Metadata
    for tag in soup.find_all("meta"):
        content_sections.append({
            "type": "Website metadata",
            "content": str(tag)
        })

    # JavaScript and CSS references
    for tag in soup.find_all(["script", "link"]):
        content_sections.append({
            "type": "JavaScript or CSS reference",
            "content": str(tag)
        })

    return content_sections


def scan_historical_indicators(html_content):

    matches = []
    seen = set()

    content_sections = extract_website_content(html_content)

    for indicator, details in HISTORICAL_HOSTING_INDICATORS.items():

        for pattern in details["patterns"]:

            for section in content_sections:

                if pattern in section["content"].lower():

                    key = (indicator, pattern, section["type"])

                    if key in seen:
                        continue

                    seen.add(key)

                    matches.append({
                        "indicator": indicator,
                        "description": details["description"],
                        "matched_text": pattern,
                        "source_type": section["type"],
                        "strength": details["strength"]
                    })

    return matches


if __name__ == "__main__":

    test_html = """
    <html>
        <head>
            <meta name="generator"
                  content="Yahoo SiteBuilder">
            <script src="legacy-yahoo-sitebuilder.js"></script>
        </head>
        <body>
            <!-- Former Yahoo Small Business website -->

            <footer>
                Built using Yahoo SiteBuilder.
            </footer>
        </body>
    </html>
    """

    print("ADVANCED HISTORICAL YAHOO DETECTION TEST")
    print("=" * 55)

    results = scan_historical_indicators(test_html)

    for result in results:

        print("\nIndicator:", result["indicator"])
        print("Matched phrase:", result["matched_text"])
        print("Source type:", result["source_type"])
        print("Evidence:", result["strength"])

    print("\nTotal matches:", len(results))