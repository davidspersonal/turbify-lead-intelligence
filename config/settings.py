"""
TURBIFY LEAD INTELLIGENCE AGENT
Central project settings.
"""

# Website crawling settings
MAX_PAGES_PER_WEBSITE = 50
REQUEST_TIMEOUT = 15
CRAWL_DELAY = 1

# Website identification
USER_AGENT = "TurbifyLeadIntelligence/0.2"

# Email discovery settings
FIND_GENERIC_EMAILS = True
FIND_NAMED_PROFESSIONAL_EMAILS = True

# Project settings
PROJECT_NAME = "TURBIFY LEAD INTELLIGENCE AGENT"
PROJECT_VERSION = "0.2"

# Known email-provider indicators
# Observed on four user-confirmed Turbify Business Mail accounts.
KNOWN_YAHOO_BUSINESS_MAIL_MX_HOSTS = [
    "mx-biz.mail.am0.yahoodns.net"
]# Official Turbify Store DNS indicators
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