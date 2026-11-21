
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse

from config.settings import REQUEST_TIMEOUT, USER_AGENT


def investigate_website(url):

    print("\nSTARTING WEBSITE INVESTIGATION")
    print("=" * 55)

    headers = {
        "User-Agent": USER_AGENT
    }

    try:
        response = requests.get(
            url,
            headers=headers,
            timeout=REQUEST_TIMEOUT,
            allow_redirects=True
        )

        print("\nWEBSITE INFORMATION")
        print("-" * 55)

        print("Original URL:", url)
        print("Final URL:", response.url)
        print("HTTP Status:", response.status_code)
        print("Website Hostname:", urlparse(response.url).hostname)
        print("Redirects followed:", len(response.history))

        if response.history:
            print("\nREDIRECT HISTORY")
            for redirect in response.history:
                print(redirect.status_code, "->", redirect.url)

        if not response.ok:
            print("\nWebsite returned an HTTP error.")
            return

        content_type = response.headers.get("Content-Type", "")

        print("Content Type:", content_type)

        if "text/html" not in content_type.lower():
            print("\nThis website did not return an HTML page.")
            return

        soup = BeautifulSoup(response.text, "html.parser")

        title = "Not found"

        if soup.title and soup.title.string:
            title = soup.title.string.strip()

        description = soup.find(
            "meta",
            attrs={"name": "description"}
        )

        print("\nPAGE INFORMATION")
        print("-" * 55)

        print("Page Title:", title)

        if description:
            print(
                "Description:",
                description.get("content", "Not found")
            )
        else:
            print("Description: Not found")

        print("\nPAGE HEADINGS")

        for heading in soup.find_all(["h1", "h2"])[:5]:
            print("-", heading.get_text(" ", strip=True))

        print("\nWebsite investigation completed!")

    except requests.Timeout:
        print("\nThe website took too long to respond.")

    except requests.RequestException as error:
        print("\nCould not access the website.")
        print("Error:", error)


if __name__ == "__main__":

    WEBSITE_URL = "https://www.harriskasten.com/"

    investigate_website(WEBSITE_URL)
