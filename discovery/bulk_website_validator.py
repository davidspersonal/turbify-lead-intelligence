import csv
import socket
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config.settings import REQUEST_TIMEOUT, USER_AGENT
INPUT_FILE = ROOT / "data/test_batches/datalegion_500_domains.txt"
OUTPUT_FILE = ROOT / "data/test_batches/datalegion_500_validation.csv"

def check_website(domain):
    result = {
        "domain": domain,
        "dns_resolves": False,
        "reachable": False,
        "tested_url": "",
        "final_url": "",
        "http_status": "",
        "error": "",
    }

    try:
        socket.getaddrinfo(domain, None)
        result["dns_resolves"] = True
    except OSError as exc:
        result["error"] = f"DNS: {exc}"
        return result

    headers = {"User-Agent": USER_AGENT}

    for scheme in ("https", "http"):
        url = f"{scheme}://{domain}"

        try:
            response = requests.get(
                url,
                headers=headers,
                timeout=8,
                allow_redirects=True,
                stream=True,
            )

            result["reachable"] = True
            result["tested_url"] = url
            result["final_url"] = response.url
            result["http_status"] = response.status_code
            response.close()
            return result

        except requests.RequestException as exc:
            result["error"] = str(exc)

    return result


def main():
    if not INPUT_FILE.exists():
        print(f"Input file not found: {INPUT_FILE}")
        return

    domains = [
        line.strip().lower()
        for line in INPUT_FILE.read_text().splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]

    domains = list(dict.fromkeys(domains))
    print(f"Checking {len(domains)} unique domains...")
    print("This checks website availability only; it does not search for emails.")

    results = [None] * len(domains)

    with ThreadPoolExecutor(max_workers=3) as executor:
        jobs = {
            executor.submit(check_website, domain): index
            for index, domain in enumerate(domains)
        }

        completed = 0
        for future in as_completed(jobs):
            index = jobs[future]
            results[index] = future.result()
            completed += 1
            if completed % 25 == 0 or completed == len(domains):
                print(f"Checked {completed}/{len(domains)}")

    fields = [
        "domain",
        "dns_resolves",
        "reachable",
        "tested_url",
        "final_url",
        "http_status",
        "error",
    ]

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(results)

    dns_count = sum(row["dns_resolves"] for row in results)
    reachable_count = sum(row["reachable"] for row in results)

    print("\nValidation complete.")
    print(f"Total domains: {len(results)}")
    print(f"Domains resolving in DNS: {dns_count}")
    print(f"Websites responding: {reachable_count}")
    print(f"Results saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
