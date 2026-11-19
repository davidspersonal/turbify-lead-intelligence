import requests
from bs4 import BeautifulSoup


WEBSITE_URL = "https://www.harriskasten.com/"


def investigate_website(url):

    print("\nSTARTING WEBSITE INVESTIGATION")
    print("=" * 45)

    headers = {
        "User-Agent": "TurbifyLeadIntelligence/0.1"
    }

    try:
        response = requests.get(
            url,
            headers=headers,
            timeout=20
        )

        print("Website:", url)
        print("HTTP Status:", response.status_code)
        print("Final URL:", response.url)

        soup = BeautifulSoup(response.text, "html.parser")

        title = "Not found"

        if soup.title and soup.title.string:
            title = soup.title.string.strip()

        description = soup.find(
            "meta",
            attrs={"name": "description"}
        )

        print("\nPAGE INFORMATION")
        print("-" * 45)
        print("Page Title:", title)

        if description:
            print("Description:", description.get("content", "Not found"))
        else:
            print("Description: Not found")

        print("\nPAGE HEADINGS")

        for heading in soup.find_all(["h1", "h2"])[:5]:
            print("-", heading.get_text(strip=True))

        print("\nWebsite investigation completed!")

    except requests.RequestException as error:
        print("\nCould not access the website.")
        print("Error:", error)


if __name__ == "__main__":
    investigate_website(WEBSITE_URL)