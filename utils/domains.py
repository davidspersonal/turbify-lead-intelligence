"""
TURBIFY LEAD INTELLIGENCE AGENT
Domain normalization shared by every module.
"""

import re

_DOMAIN_PATTERN = re.compile(
    r"^(?=.{1,253}$)([a-z0-9_]([a-z0-9_-]{0,61}[a-z0-9_])?\.)+"
    r"[a-z0-9-]{2,63}$"
)


def normalize_domain(value):
    """Return a clean lowercase hostname without scheme, path, port,
    credentials or a leading 'www.'. Returns '' for empty input."""

    if not value:
        return ""

    domain = str(value).strip().lower()

    if "://" in domain:
        domain = domain.split("://", 1)[1]

    domain = domain.split("/", 1)[0]
    domain = domain.split("?", 1)[0].split("#", 1)[0]

    if "@" in domain:
        domain = domain.rsplit("@", 1)[1]

    domain = domain.split(":", 1)[0].strip(".")

    if domain.startswith("www."):
        domain = domain[4:]

    return domain


def is_valid_domain(domain):
    """True when the text looks like a real hostname."""

    return bool(_DOMAIN_PATTERN.match(domain or ""))
