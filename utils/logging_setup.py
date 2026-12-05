"""
TURBIFY LEAD INTELLIGENCE AGENT
Console and rotating-file logging for attended and unattended runs.
"""

import logging
import os
from logging.handlers import RotatingFileHandler

from config.settings import LOG_FILE


def setup_logging(log_file=LOG_FILE, verbose=False):
    """Configure the root logger. Safe to call more than once."""

    root = logging.getLogger()
    root.setLevel(logging.DEBUG)

    for handler in list(root.handlers):
        if getattr(handler, "_turbify", False):
            root.removeHandler(handler)

    console = logging.StreamHandler()
    console.setLevel(logging.DEBUG if verbose else logging.INFO)
    console.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)-7s %(message)s",
                          "%H:%M:%S")
    )
    console._turbify = True
    root.addHandler(console)

    if log_file:
        directory = os.path.dirname(log_file)

        if directory:
            os.makedirs(directory, exist_ok=True)

        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=5_000_000,
            backupCount=3,
            encoding="utf-8"
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(
            logging.Formatter(
                "%(asctime)s %(levelname)-7s [%(threadName)s] "
                "%(name)s: %(message)s"
            )
        )
        file_handler._turbify = True
        root.addHandler(file_handler)

    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("charset_normalizer").setLevel(logging.WARNING)
