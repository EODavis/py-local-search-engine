"""
generate_test_data.py
=====================
Creates a synthetic collection of .txt, .py, .md, .csv, .sh files
that simulate a realistic messy project folder — good for testing
keyword hits, fuzzy misses, cross-file ranking, and CSV results.

Run: python test_data/generate_test_data.py
"""

from pathlib import Path

BASE = Path(__file__).parent

files = {
    "notes_pipeline.txt": """\
Data Pipeline Notes
===================
The ETL pipeline ingests raw CSV files from the data lake.
Each pipeline stage logs to a centralised logging system.
We use a retry mechanism when the pipeline encounters errors.
TODO: Add monitoring to the pipeline dashboard.
See also: model_training.md
""",

    "model_training.md": """\
# Model Training Guide

## Overview
This document covers the machine learning model training workflow.

## Steps
1. Load and clean the dataset using the data pipeline.
2. Split into training and validation sets.
3. Train the model using scikit-learn or TensorFlow.
4. Evaluate model performance on the validation set.
5. Log metrics to MLflow.

## Notes
- Always version your model artifacts.
- Monitor for data drift after deployment.
- The pipeline should feed cleaned data directly to the trainer.
""",

    "data_cleaner.py": """\
# data_cleaner.py
# Cleans raw Nigerian transaction data for the ML pipeline.

import csv
from pathlib import Path

MISSING_THRESHOLD = 0.3

def load_data(filepath):
    \"\"\"Load CSV and return list of dicts.\"\"\"
    with open(filepath, encoding='utf-8') as f:
        return list(csv.DictReader(f))

def drop_missing(rows, threshold=MISSING_THRESHOLD):
    \"\"\"Drop rows where more than threshold% of fields are missing.\"\"\"
    return [r for r in rows if _missing_ratio(r) <= threshold]

def _missing_ratio(row):
    total = len(row)
    missing = sum(1 for v in row.values() if not v.strip())
    return missing / total if total else 1.0

def clean_pipeline(filepath):
    \"\"\"Full cleaning pipeline: load → drop missing → return.\"\"\"
    rows = load_data(filepath)
    return drop_missing(rows)

if __name__ == '__main__':
    result = clean_pipeline('test_data/transactions.csv')
    print(f'Cleaned rows: {len(result)}')
""",

    "transactions.csv": """\
date,description,amount_ngn,category,status
2025-01-05,Airtime top-up,500,Utilities,completed
2025-01-07,Grocery run,12000,Food,completed
2025-01-10,Uber ride,3200,Transport,completed
2025-01-12,Data subscription,3500,Utilities,pending
2025-01-15,Restaurant Lagos,8500,Food,completed
2025-01-18,Freelance payment,-45000,Income,completed
2025-01-20,Pipeline maintenance fee,15000,Operations,failed
""",

    "backup.sh": """\
#!/bin/bash
# backup.sh — Daily project backup script

DATE=$(date +%Y%m%d)
SOURCE_DIR="./data"
DEST_DIR="./backups"
LOG_FILE="./logs/backup_${DATE}.log"

mkdir -p "$DEST_DIR" "./logs"

echo "[$(date)] Starting backup pipeline..." >> "$LOG_FILE"

tar -czf "${DEST_DIR}/backup_${DATE}.tar.gz" "$SOURCE_DIR" 2>> "$LOG_FILE"

if [ $? -eq 0 ]; then
    echo "[$(date)] Backup completed successfully." >> "$LOG_FILE"
else
    echo "[$(date)] ERROR: Backup pipeline failed!" >> "$LOG_FILE"
    exit 1
fi
""",

    "project_readme.md": """\
# DSN Language Digitisation Project

## Mission
Preserve and digitise low-resource Nigerian languages using
modern NLP pipelines and community-driven data collection.

## Languages Targeted
- Hausa, Igbo, Yoruba (Tier 1 — high resource)
- Efik, Ibibio, Tiv (Tier 2 — medium resource)
- Nupe, Kanuri, Ijaw (Tier 3 — low resource)

## Pipeline Overview
1. Data collection via WhatsApp contributor community
2. Audio and text validation pipeline
3. EAF file processing and alignment
4. Upload to Hugging Face datasets

## Contact
Davis Immanuel — Data Analyst, DSN Lagos
""",

    "ideas_dump.txt": """\
Random project ideas - Davis
==============================
- Build a fuzzy search engine for local files (no external libs!)
- Nigerian Pidgin NLP tokeniser
- Forex momentum trading bot — OANDA API
- Pipeline health monitor with email alerts
- Automated soccer match prediction digest
- WhatsApp data collector bot for language datasets
- Portfolio OS that manages all 120 projects
- Local search that ranks by recency + relevance
- African language vitality scoring model
- MLflow experiment tracker integration
""",

    "subdir/api_notes.txt": """\
API Integration Notes
=====================
OANDA REST API — used for Forex trading bot.
Endpoint: https://api-fxtrade.oanda.com/v3/

Key concepts:
- instruments: currency pairs like EUR_USD, USD_NGN
- granularity: M1, M5, H1, D
- pipeline: fetch → transform → signal → order

Authentication uses Bearer tokens. Store in .env — never commit!
Pipeline runs on a cron schedule every 5 minutes.
""",

    "subdir/model_notes.py": """\
# model_notes.py — scratch notes on Poisson regression for soccer

# Poisson model for expected goals (xG)
# lambda_home = exp(attack_home + defence_away + home_advantage)
# lambda_away = exp(attack_away + defence_home)

# To get match result probabilities:
# P(home wins) = sum over i>j of P(X=i)*P(Y=j)
# where X ~ Poisson(lambda_home), Y ~ Poisson(lambda_away)

# Fuzzy logic extension: apply handicap lines
# Asian handicap -1.5 means home team must win by 2+ goals

import math

def poisson_prob(lam, k):
    \"\"\"P(X=k) for Poisson distribution with mean lam.\"\"\"
    return (lam**k * math.exp(-lam)) / math.factorial(k)
""",
}


def main():
    count = 0
    for rel_path, content in files.items():
        full_path = BASE / rel_path
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.write_text(content, encoding="utf-8")
        count += 1
        print(f"  ✓  {rel_path}")
    print(f"\n  🎉 {count} test files generated.\n")


if __name__ == "__main__":
    main()
