"""
TURBIFY LEAD INTELLIGENCE AGENT
Combines every Turbify signal into one score, priority and explanation.
"""

from config.settings import (
    PRIORITY_THRESHOLDS,
    SCORE_WEIGHTS
)

STRONG_HOSTING_CLASSIFICATIONS = (
    "Strong Turbify hosting indicator detected",
    "Turbify Store indicator detected"
)


def collect_signals(website_results, email_results):
    """Return the list of distinct Turbify signals found."""

    website = website_results or {}
    email = email_results or {}
    signals = []

    hosting_classification = website.get("hosting_classification", "")

    if (
        hosting_classification in STRONG_HOSTING_CLASSIFICATIONS
        or website.get("store_ip_matches")
        or website.get("store_cname_matches")
        or website.get("turbify_hosting_cname_matches")
    ):
        signals.append("hosting_evidence")

    if email.get("matching_hosts"):
        signals.append("email_mx")

    if website.get("turbify_nameserver_matches"):
        signals.append("nameserver")

    if website.get("historical_matches"):
        signals.append("historical")

    return signals


def score_lead(website_results, email_results):
    """Return (score, priority, signals).

    Each kind of evidence counts once. Priority is the highest label
    whose threshold the score reaches, or 'None' when no signal exists.
    """

    signals = collect_signals(website_results, email_results)
    score = sum(SCORE_WEIGHTS[signal] for signal in signals)

    priority = "None"

    for label, minimum in PRIORITY_THRESHOLDS:
        if score >= minimum:
            priority = label
            break

    return score, priority, signals
