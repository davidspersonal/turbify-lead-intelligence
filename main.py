
"""
TURBIFY LEAD INTELLIGENCE AGENT
Main application entry point.
"""

from pathlib import Path

from discovery.bulk_investigator import investigate_multiple_businesses


def main():

    print("=" * 65)
    print("       TURBIFY LEAD INTELLIGENCE AGENT")
    print("=" * 65)

    # Locate the website input file.
    project_folder = Path(__file__).resolve().parent
    website_file = project_folder / "discovery" / "website_list.txt"

    if not website_file.exists():
        print("\nWebsite input file was not found:")
        print(website_file)
        return

    # Load website domains.
    with open(website_file, "r", encoding="utf-8") as file:
        domains = [
            line.strip()
            for line in file
            if line.strip() and not line.strip().startswith("#")
        ]

    if not domains:
        print("\nNo websites were found in the input file.")
        return

    print("\nWEBSITES READY FOR INVESTIGATION:", len(domains))

    for number, domain in enumerate(domains, start=1):
        print(f"{number}. {domain}")

    print("\nThe investigation will check website hosting,")
    print("DNS indicators, email providers and publicly listed emails.")

    confirmation = input(
        "\nWould you like to start the investigation? (y/n): "
    ).strip().lower()

    if confirmation not in ("y", "yes"):
        print("\nInvestigation cancelled.")
        return

    investigate_multiple_businesses(domains)

    print("\nTURBIFY LEAD INTELLIGENCE AGENT FINISHED")
    print("=" * 65)


if __name__ == "__main__":
    main()
