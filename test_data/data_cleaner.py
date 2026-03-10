# data_cleaner.py
# Cleans raw Nigerian transaction data for the ML pipeline.

import csv
from pathlib import Path

MISSING_THRESHOLD = 0.3

def load_data(filepath):
    """Load CSV and return list of dicts."""
    with open(filepath, encoding='utf-8') as f:
        return list(csv.DictReader(f))

def drop_missing(rows, threshold=MISSING_THRESHOLD):
    """Drop rows where more than threshold% of fields are missing."""
    return [r for r in rows if _missing_ratio(r) <= threshold]

def _missing_ratio(row):
    total = len(row)
    missing = sum(1 for v in row.values() if not v.strip())
    return missing / total if total else 1.0

def clean_pipeline(filepath):
    """Full cleaning pipeline: load → drop missing → return."""
    rows = load_data(filepath)
    return drop_missing(rows)

if __name__ == '__main__':
    result = clean_pipeline('test_data/transactions.csv')
    print(f'Cleaned rows: {len(result)}')
