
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
- Supports investigation of multiple websites in one run.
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

### 3. Review the results

The application reports hosting indicators, email provider evidence, website access status, and publicly discovered email addresses.



## Output files

Investigation results are saved locally in the `data/` directory.

| File or folder | Purpose |
|---|---|
| `data/leads.csv` | Investigated website and hosting lead records |
| `data/discovered_emails.csv` | Publicly discovered email records |
| `data/providers/` | Email provider classification reports |

The `data/` directory is excluded from Git so discovered contact information is not uploaded with the project source code.

Back up these files securely if you need to preserve investigation results.

## Understanding hosting classifications

The application uses known DNS and hosting indicators.

- **Strong Turbify hosting candidate:** A recognized Turbify hosting CNAME or Store IP/CNAME indicator was detected.
- **Possible Turbify connection - hosting unconfirmed:** Turbify nameserver evidence was found, but website hosting was not confirmed.
- **Not verified:** No recognized hosting indicator was found.

A Turbify nameserver alone does not prove that a website is hosted by Turbify.

DNS, domain registration, website hosting, and email hosting are different services.

Historical Yahoo references are supporting clues, not proof of current Turbify hosting.

## Understanding email results

The application records publicly discovered email addresses and their source pages.

Email categories include:

- Generic business email, such as info@ or sales@
- Named or other professional email addresses

Email provider classification uses the email domain and, for custom domains, DNS MX records.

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
python -m compileall -q main.py discovery detection email_finder database tests
```

## Important limitations

- Hosting detection depends on known infrastructure indicators and can miss providers or infrastructure that changes over time.
- A website may block automated access or return an HTTP error.
- An inaccessible page does not mean that the business has no public email.
- Email discovery is limited to pages the crawler can access and is permitted to visit.
- Public email discovery does not establish that an address is active.
- A successful test run does not guarantee that every website will be investigated successfully.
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
├── tests/
├── data/                 # Local investigation results; excluded from Git
├── main.py
├── requirements.txt
└── README.md
```

## Current project status

The command-line MVP has completed initial live testing against sample websites. Automated unit tests cover email classification, email extraction, email provider detection, and lead storage.

Further testing and refinement are required before production use.