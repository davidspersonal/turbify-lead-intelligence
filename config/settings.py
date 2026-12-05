"""
TURBIFY LEAD INTELLIGENCE AGENT
Central project settings.
"""

# Website crawling settings
MAX_PAGES_PER_WEBSITE = 50
REQUEST_TIMEOUT = 15
CONNECT_TIMEOUT = 5
CRAWL_DELAY = 1
MAX_ROBOTS_CRAWL_DELAY = 10

# Stop crawling a site after this many consecutive fetched pages
# that produced no new email address.
EARLY_STOP_PAGES_WITHOUT_NEW_EMAILS = 10

# Reliability
HTTP_RETRIES = 3
HTTP_BACKOFF_SECONDS = 0.5
DNS_RETRIES = 2

# Automation
DEFAULT_WORKERS = 8
DEFAULT_RESUME_DAYS = 7
DATA_DIR = "data"
LEADS_FILE = "data/leads.csv"
RUNS_DIR = "data/runs"
LOG_FILE = "data/logs/turbify.log"
INDICATOR_CANDIDATES_FILE = "data/indicator_candidates.csv"

# Website identification
USER_AGENT = "TurbifyLeadIntelligence/0.3"

# Email discovery settings
FIND_GENERIC_EMAILS = True
FIND_NAMED_PROFESSIONAL_EMAILS = True

# Project settings
PROJECT_NAME = "TURBIFY LEAD INTELLIGENCE AGENT"
PROJECT_VERSION = "0.3"

# Known email-provider indicators
# Observed on four user-confirmed Turbify Business Mail accounts.
KNOWN_YAHOO_BUSINESS_MAIL_MX_HOSTS = [
    "mx-biz.mail.am0.yahoodns.net"
]

# Official Turbify Store DNS indicators
KNOWN_TURBIFY_STORE_IPS = [
    "52.4.160.184",
    "52.204.244.237"
]

KNOWN_TURBIFY_STORE_CNAME_SUFFIX = ".store.turbify.net"

# Turbify website hosting indicators

KNOWN_TURBIFY_NAMESERVERS = [
    "ns1.turbify.com",
    "ns2.turbify.com"
]

KNOWN_TURBIFY_HOSTING_CNAME_SUFFIXES = [
    ".turbify.biz"
]
# Legacy and current Turbify hosting reference indicators
# Documented FTPS connection hostname pattern.
# This is NOT proof of public website hosting.
KNOWN_TURBIFY_FTPS_HOST_SUFFIXES = [
    ".turbify.biz"
]

# Lead scoring. Each distinct kind of Turbify evidence is counted once.
SCORE_WEIGHTS = {
    "hosting_evidence": 60,   # Store IP/CNAME or Turbify hosting CNAME
    "email_mx": 30,           # MX host confirmed as Turbify Business Mail
    "nameserver": 20,         # Turbify nameservers (DNS only, not hosting)
    "historical": 10          # Historical Yahoo references (supporting)
}

# Minimum score for each priority label (checked from the top down).
PRIORITY_THRESHOLDS = [
    ("High", 60),
    ("Medium", 30),
    ("Low", 10)
]

# Score at or above which a lead is a "Possible Turbify connection"
# even when website hosting itself is not confirmed.
POSSIBLE_CONNECTION_MIN_SCORE = 20

# Email addresses that are almost never real contact addresses.
NOISE_EMAIL_DOMAINS = [
    "sentry.io",
    "sentry-next.wixpress.com",
    "sentry.wixpress.com",
    "wixpress.com",
    "domain.com",
    "yourdomain.com",
    "yourcompany.com",
    "yoursite.com",
    "mysite.com",
    "example.com",
    "example.org",
    "example.net"
]

NOISE_EMAIL_LOCAL_PARTS = [
    "noreply",
    "no-reply",
    "donotreply",
    "do-not-reply"
]
