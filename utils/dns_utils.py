"""
TURBIFY LEAD INTELLIGENCE AGENT
DNS lookups with retry for temporary failures.
"""

import time

import dns.exception
import dns.resolver

from config.settings import DNS_RETRIES, REQUEST_TIMEOUT


def resolve_records(name, record_type, tries=DNS_RETRIES):
    """Look up one record type.

    Returns (values, error). Values are lowercase strings without a
    trailing dot. A definitive answer (NXDOMAIN, no such record) is
    returned immediately; timeouts and server failures are retried.
    """

    last_error = None

    for attempt in range(max(1, tries)):

        try:
            answers = dns.resolver.resolve(
                name, record_type, lifetime=REQUEST_TIMEOUT
            )

            values = []

            for answer in answers:
                if record_type in ("NS", "CNAME"):
                    value = str(answer.target)
                elif record_type == "MX":
                    value = str(answer.exchange)
                else:
                    value = str(answer)

                value = value.lower().rstrip(".")

                if value not in values:
                    values.append(value)

            return values, None

        except (
            dns.resolver.NXDOMAIN,
            dns.resolver.NoAnswer
        ) as error:
            return [], str(error) or type(error).__name__

        except dns.exception.DNSException as error:
            last_error = str(error) or type(error).__name__

            if attempt + 1 < tries:
                time.sleep(0.5 * (attempt + 1))

    return [], last_error
