"""
TURBIFY LEAD INTELLIGENCE AGENT
Measure detection accuracy against domains you have labelled.

Usage:
    python evaluate.py evaluation/labeled_domains.csv

The CSV needs two columns:  domain,label
label is "turbify" for confirmed Turbify customers and "not_turbify"
for confirmed non-customers. Lines starting with # are ignored.

A domain is predicted positive when its lead score reaches --threshold
(default 30, i.e. at least Turbify mail or a hosting indicator).
Nothing is written to your leads or email files.
"""

import argparse
import csv
import logging
import sys
from concurrent.futures import ThreadPoolExecutor

from detection.combined_investigator import investigate_business
from utils.domains import normalize_domain
from utils.logging_setup import setup_logging


def load_labels(path):

    with open(path, newline="", encoding="utf-8") as file:
        lines = [
            line for line in file
            if line.strip() and not line.lstrip().startswith("#")
        ]

    labels = {}

    for row in csv.DictReader(lines):
        domain = normalize_domain(row.get("domain", ""))
        label = (row.get("label") or "").strip().lower()

        if domain and label in ("turbify", "not_turbify"):
            labels[domain] = label == "turbify"

    return labels


def metrics(outcomes):
    """outcomes: list of (domain, actual_bool, predicted_bool)."""

    tp = sum(1 for _, a, p in outcomes if a and p)
    fp = sum(1 for _, a, p in outcomes if not a and p)
    fn = sum(1 for _, a, p in outcomes if a and not p)
    tn = sum(1 for _, a, p in outcomes if not a and not p)

    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0.0
    )

    return {
        "true_positive": tp, "false_positive": fp,
        "false_negative": fn, "true_negative": tn,
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "f1": round(f1, 3)
    }


def evaluate(labels, threshold=30, workers=8):

    def run(domain):
        # Fast check: DNS + homepage only, nothing saved.
        result = investigate_business(
            domain, crawl_emails=False, save=False
        )
        return domain, result["lead_record"]["lead_score"]

    with ThreadPoolExecutor(max_workers=workers) as pool:
        scored = list(pool.map(run, labels))

    outcomes = [
        (domain, labels[domain], score >= threshold)
        for domain, score in scored
    ]

    return outcomes, metrics(outcomes)


def main(argv=None):

    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("labels_file")
    parser.add_argument("--threshold", type=int, default=30)
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args(argv)

    setup_logging(log_file=None)
    logging.getLogger().setLevel(logging.WARNING)

    labels = load_labels(args.labels_file)

    if not labels:
        print("No labelled domains found.")
        return 2

    outcomes, result = evaluate(labels, args.threshold, args.workers)

    print(f"\nEvaluated {len(outcomes)} labelled domains "
          f"(threshold {args.threshold})")

    for key, value in result.items():
        print(f"  {key}: {value}")

    wrong = [(d, a) for d, a, p in outcomes if a != p]

    if wrong:
        print("\nMisclassified:")
        for domain, actual in wrong:
            print(f"  {domain}: actually "
                  f"{'turbify' if actual else 'not_turbify'}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
