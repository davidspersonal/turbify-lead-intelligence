"""
TURBIFY LEAD INTELLIGENCE AGENT
HTTP session with retries, backoff and fast failure on dead hosts.
"""

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from config.settings import (
    CONNECT_TIMEOUT,
    HTTP_BACKOFF_SECONDS,
    HTTP_RETRIES,
    REQUEST_TIMEOUT,
    USER_AGENT
)

# (connect timeout, read timeout): unreachable hosts fail in seconds.
HTTP_TIMEOUT = (CONNECT_TIMEOUT, REQUEST_TIMEOUT)


def make_session(user_agent=USER_AGENT):
    """Create a requests session that retries temporary failures
    (429/5xx and dropped connections) and honours Retry-After."""

    retry = Retry(
        total=HTTP_RETRIES,
        connect=1,
        read=1,
        status=HTTP_RETRIES,
        backoff_factor=HTTP_BACKOFF_SECONDS,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset(["GET", "HEAD"]),
        respect_retry_after_header=True,
        raise_on_status=False
    )

    adapter = HTTPAdapter(
        max_retries=retry,
        pool_connections=4,
        pool_maxsize=4
    )

    session = requests.Session()
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    session.headers.update({"User-Agent": user_agent})

    return session
