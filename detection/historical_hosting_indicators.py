"""
TURBIFY LEAD INTELLIGENCE AGENT
Historical Yahoo Small Business website indicators.
"""

HISTORICAL_HOSTING_INDICATORS = {

    "legacy_yahoo_sitebuilder": {
        "category": "Historical website platform",
        "description": "Yahoo Small Business SiteBuilder reference",
        "strength": "Supporting evidence",
        "patterns": [
            "yahoo sitebuilder",
            "yahoo! sitebuilder",
            "small business sitebuilder"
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


def scan_historical_indicators(html_content):

    matches = []

    page_content = html_content.lower()

    for indicator, details in HISTORICAL_HOSTING_INDICATORS.items():

        for pattern in details["patterns"]:

            if pattern in page_content:

                matches.append({
                    "indicator": indicator,
                    "description": details["description"],
                    "matched_text": pattern,
                    "strength": details["strength"]
                })

    return matches


if __name__ == "__main__":

    test_html = """
    <html>
        <footer>
            Former Yahoo Small Business website.
            Built using Yahoo SiteBuilder.
        </footer>
    </html>
    """

    print("HISTORICAL YAHOO DETECTION TEST")
    print("=" * 50)

    results = scan_historical_indicators(test_html)

    for result in results:
        print("\nIndicator:", result["indicator"])
        print("Description:", result["description"])
        print("Matched text:", result["matched_text"])
        print("Strength:", result["strength"])

    print("\nTotal matches:", len(results))