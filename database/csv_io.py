"""
TURBIFY LEAD INTELLIGENCE AGENT
Thread-safe CSV helpers. Files are replaced atomically, so a crash or
power loss can never leave a half-written CSV behind.
"""

import csv
import os
import tempfile
import threading

# One lock for every CSV read-modify-write cycle in this process.
CSV_LOCK = threading.RLock()


def read_csv(filename):
    """Return (fieldnames, rows). Missing file -> ([], [])."""

    if not os.path.isfile(filename):
        return [], []

    with open(filename, "r", newline="", encoding="utf-8") as csvfile:
        reader = csv.DictReader(csvfile)
        return list(reader.fieldnames or []), list(reader)


def atomic_write_csv(filename, fieldnames, rows):
    """Write all rows to a temp file, then swap it into place."""

    directory = os.path.dirname(filename) or "."
    os.makedirs(directory, exist_ok=True)

    handle, temp_path = tempfile.mkstemp(
        dir=directory, suffix=".tmp", text=True
    )

    try:
        with os.fdopen(
            handle, "w", newline="", encoding="utf-8"
        ) as csvfile:
            writer = csv.DictWriter(
                csvfile,
                fieldnames=fieldnames,
                extrasaction="ignore"
            )
            writer.writeheader()
            writer.writerows(rows)

        os.replace(temp_path, filename)

    except Exception:
        try:
            os.unlink(temp_path)
        except OSError:
            pass
        raise
