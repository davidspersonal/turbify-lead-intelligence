
# TURBIFY LEAD INTELLIGENCE AGENT

A Python command-line tool for investigating business websites, identifying potential Turbify hosting infrastructure, and discovering publicly listed business email addresses.

## Features

- Investigates DNS nameservers, IP addresses, and CNAME records.
- Identifies known Turbify hosting indicators.
- Separates Turbify DNS evidence from website hosting evidence.
- Detects email providers using email-domain and MX-record information.
- Discovers publicly listed email addresses on permitted website pages.
- Classifies discovered emails as generic or named/professional.
- Records source URLs, discovery methods, and timestamps.
- Prevents duplicate lead and email records.
- Exports lead, email, and provider information to CSV files.
- Investigates many websites in parallel (default 8 at a time) and resumes interrupted runs.
- Scores every lead from all Turbify evidence (hosting, Turbify mail, nameservers, historical clues).
- Learns candidate new indicators from confirmed leads for you to review.
- Checks website robots.txt rules before crawling permitted pages.

## Requirements

- macOS, Windows, or Linux
- Python 3.10 or newer
- Internet connection
- Git (optional, for version control)

## Installation on macOS

### 1. Open the project folder in Terminal

Navigate to the folder containing this README file.

### 2. Create a virtual environment

```bash
python3 -m venv .venv
```

### 3. Activate the virtual environment

```bash
source .venv/bin/activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

## Running the application

### 1. Add websites to the input list

Open:

`discovery/website_list.txt`

Add one domain per line:

```text
example.com
another-example.com
```

Use domain names, not full page URLs.

### 2. Start the application

From the project folder, with the virtual environment activated:

```bash
python main.py
```

Review the website list and enter `y` when asked to start the investigation.

Enter `n` to cancel.

### Command-line options

| Option | Purpose |
|---|---|
| `--yes`, `-y` | Start without asking (needed for scheduled/unattended runs) |
| `--input FILE` | Use a different domain list |
| `--workers N` | Websites investigated in parallel (default 8) |
| `--resume-days N` | Skip domains investigated within N days (default 7, `0` disables) |
| `--force` | Investigate every domain again |
| `--max-pages N` | Maximum pages crawled per website |
| `--verbose`, `-v` | Show detailed progress on screen |
| `--report-indicators` | List DNS values worth reviewing as new indicators |

Domains may be written as `example.com`, `https://www.example.com/` and so on; they are normalized and de-duplicated automatically. Each finished domain is saved immediately, so if a run stops, run the same command again and it continues with what is left.

Exit codes: `0` finished cleanly, `1` some domains failed, `2` setup problem, `130` interrupted.

### Running automatically

Run `scripts/run_scheduled.sh` on a schedule. One-time setup with cron (runs daily at 07:00):

```bash
crontab -e
0 7 * * * /full/path/to/turbify-lead-intelligence/scripts/run_scheduled.sh
```

On macOS you can use launchd instead: see `scripts/com.turbify.leadintel.plist.example`.

Because of resume, a scheduled run only re-checks domains older than 7 days, so you can keep adding domains to `discovery/website_list.txt` and each run picks up the new ones.

Every push to GitHub also runs the test suite automatically (`.github/workflows/tests.yml`).

### 3. Review the results

The application reports hosting indicators, email provider evidence, website access status, and publicly discovered email addresses.



## Dashboard

```bash
python dashboard.py
```

Opens http://127.0.0.1:8765 in your browser (only reachable from your own computer; needs no extra install).

- **Leads:** every lead ranked by score, with search, priority/status filters and sortable columns. Click a lead to see the evidence, copy its public emails, set a follow-up status (new, contacted, replied, won, not a fit), save notes, or re-check it. **Export CSV** saves the current filtered view.
- **Run:** paste domains and start a run with live progress.
- **Review:** recent runs and possible new indicators.

Follow-up statuses and notes are saved in `data/lead_status.csv`, so they survive re-checks.

## Output files

Investigation results are saved locally in the `data/` directory.

| File or folder | Purpose |
|---|---|
| `data/leads.csv` | Investigated website and hosting lead records |
| `data/discovered_emails.csv` | Publicly discovered email records |
| `data/providers/` | Email provider classification reports |
| `data/lead_status.csv` | Your follow-up status and notes per lead |
| `data/runs/` | One JSON summary per bulk run (counts, failures, top leads) |
| `data/logs/turbify.log` | Detailed rotating log of every run |
| `data/indicator_candidates.csv` | DNS values seen on Turbify-signalled leads that are not yet known indicators |

`discovered_emails.csv` has a `lead_domain` column (the website the email was found on) in addition to `domain` (the email's own domain), so emails can be joined back to leads.

The `data/` directory is excluded from Git so discovered contact information is not uploaded with the project source code.

Back up these files securely if you need to preserve investigation results.

## Understanding hosting classifications

The application uses known DNS and hosting indicators.

- **Strong Turbify hosting candidate:** A recognized Turbify hosting CNAME or Store IP/CNAME indicator was detected.
- **Possible Turbify connection - hosting unconfirmed:** Turbify nameserver evidence was found, but website hosting was not confirmed.
- **Not verified:** No recognized hosting indicator was found.

A Turbify nameserver alone does not prove that a website is hosted by Turbify.

### Lead score and priority

Every lead also gets a `lead_score`, `lead_priority` and a `turbify_signals` list. Each kind of evidence counts once:

| Evidence | Points |
|---|---|
| Turbify Store IP/CNAME or hosting CNAME | 60 |
| Turbify Business Mail MX host | 30 |
| Turbify nameservers | 20 |
| Historical Yahoo reference (any crawled page) | 10 |

Priority: **High** 60+, **Medium** 30+, **Low** 10+, otherwise **None**. A lead with Turbify Business Mail but unconfirmed hosting is a "Possible Turbify connection". Weights live in `config/settings.py`.

### Measuring and improving accuracy

- `python evaluate.py evaluation/labeled_domains.csv` reports precision, recall and misclassified domains for domains you have labelled `turbify` / `not_turbify` (see `evaluation/labeled_domains.example.csv`). Re-run it after any change to indicators or weights.
- `python main.py --report-indicators` lists DNS values that keep appearing on Turbify-signalled leads but are not in the known lists. Nothing is added automatically; review each one and add real indicators to `config/settings.py`.

DNS, domain registration, website hosting, and email hosting are different services.

Historical Yahoo references are supporting clues, not proof of current Turbify hosting.

## Understanding email results

The application records publicly discovered email addresses and their source pages.

Email categories include:

- Generic business email, such as info@ or sales@
- Named or other professional email addresses

Email provider classification uses the email domain and, for custom domains, DNS MX records.

A website with no `robots.txt` (HTTP 404) is treated as having published no restrictions; a `robots.txt` that is forbidden (401/403) or cannot be checked causes that site to be skipped.

An MX record indicates where a domain routes email. It does not prove that an individual mailbox exists.

The application does not perform SMTP mailbox probing. Discovered addresses are therefore not marked as mailbox-verified.

Gmail, Outlook, Yahoo, Google Workspace, Microsoft 365, and Turbify Business Mail classifications should be interpreted as provider indicators, not proof of mailbox ownership.



## Running tests

From the project folder, with the virtual environment activated:

```bash
python -m unittest discover -s tests -v
```

To check Python files for syntax errors:

```bash
python -m compileall -q .
```

## Important limitations

- Hosting detection depends on known infrastructure indicators and can miss providers or infrastructure that changes over time.
- A website may block automated access or return an HTTP error.
- An inaccessible page does not mean that the business has no public email.
- Email discovery is limited to pages the crawler can access and is permitted to visit.
- Public email discovery does not establish that an address is active.
- A successful test run does not guarantee that every website will be investigated successfully.
- Known indicator lists (nameservers, IPs, MX host) are fixed values and can go stale; use `--report-indicators` and `evaluate.py` to spot drift.
- Results are stored in CSV files. This is fine for thousands of leads; move to SQLite if you reach tens of thousands.
- The application is a prototype and has not been independently audited for production deployment.

## Responsible use

Use the tool only for lawful and appropriate research.

- Respect website robots.txt instructions and applicable website terms.
- Do not bypass logins, CAPTCHAs, access controls, or technical restrictions.
- Do not access private email accounts or mailboxes.
- Do not use discovered addresses for unsolicited bulk messaging.
- Apply appropriate privacy, retention, suppression, and opt-out controls.
- Review applicable privacy and electronic marketing laws, including UK GDPR and PECR where relevant.

Public availability of an email address does not automatically authorize marketing communications.

## Project structure

```text
turbify-lead-intelligence/
├── config/
├── database/
├── detection/
├── discovery/
├── email_finder/
├── evaluation/           # Labelled domains for accuracy measurement
├── scripts/              # Scheduled-run helpers
├── tests/
├── utils/                # Shared HTTP, DNS, domain and logging helpers
├── data/                 # Local investigation results; excluded from Git
├── .github/workflows/    # Automatic test run on every push
├── dashboard.py
├── dashboard.html
├── evaluate.py
├── main.py
├── requirements.txt
└── README.md
```

## Current project status

The command-line MVP has completed initial live testing against sample websites. Automated tests cover email classification and extraction, robots.txt handling, the crawler, hosting detection, lead scoring, storage (including concurrent writes), resume/bulk runs and indicator learning, all without needing network access.

Further testing and refinement are required before production use.