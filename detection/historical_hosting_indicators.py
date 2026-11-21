"""
TURBIFY LEAD INTELLIGENCE AGENT
Historical Yahoo Small Business hosting indicators.

These indicators are clues, not automatic proof of hosting.
"""

HISTORICAL_HOSTING_INDICATORS = {

    "legacy_yahoo_sitebuilder": {
        "category": "Historical website platform",
        "description": "References to Yahoo Small Business SiteBuilder",
        "strength": "Supporting evidence"
    },

    "legacy_yahoo_small_business": {
        "category": "Historical hosting provider",
        "description": "References to Yahoo Small Business hosting",
        "strength": "Supporting evidence"
    },

    "legacy_yahoo_webhosting": {
        "category": "Historical website hosting",
        "description": "References to Yahoo web hosting services",
        "strength": "Supporting evidence"
    }

}


def get_historical_indicators():

    return HISTORICAL_HOSTING_INDICATORS


if __name__ == "__main__":

    print("HISTORICAL HOSTING INDICATORS")
    print("=" * 50)

    for indicator, details in get_historical_indicators().items():

        print("\nIndicator:", indicator)
        print("Category:", details["category"])
        print("Description:", details["description"])
        print("Strength:", details["strength"])