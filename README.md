# 🔍 Project 10.1 — Local Search Engine

> **Tier:** 🟢 Foundations | **Theme:** Local File Manipulation  
> **Stack:** Python 3 · pathlib · json · csv · re (stdlib only)

---

## What It Does

Indexes any local directory of text files, then lets you search across all of them instantly — with ranked results, line numbers, match snippets, and fuzzy typo tolerance.

```
# Step 1: Build the index
python src/search_engine.py index --source my_project/

# Step 2: Search
python src/search_engine.py search --query "pipeline" --source my_project/
python src/search_engine.py search --query "piplne"   --source my_project/ --fuzzy
python src/search_engine.py search --query "model"    --source my_project/ --top 5
```

---

## Sample Output

```
=================================================================
  🔎 KEYWORD Search  |  query: "pipeline"
  Results : 9
=================================================================

  [1] 📄 notes_pipeline.txt  (score=15)
      Line    1  ×1
      ┆ Data Pipeline Notes
      Line    3  ×1
      ┆ The ETL pipeline ingests raw CSV files from the data lake.

  [2] 📄 data_cleaner.py  (score=8)
      Line    2  ×1
      ┆ # Cleans raw Nigerian transaction data for the ML pipeline.
```

---

## Supported File Types

`.txt` · `.py` · `.md` · `.csv` · `.sh` · `.json` · `.yaml` · `.yml`

---

## Project Structure

```
project_10_1_local_search/
├── src/
│   └── search_engine.py      # Core engine: indexer + keyword + fuzzy search
├── tests/
│   └── test_search_engine.py # 40 unit tests (stdlib unittest)
├── test_data/                # 9 synthetic files across topics
│   └── generate_test_data.py
├── output/                   # Search result CSVs (gitignored)
├── README.md
├── .gitignore
└── requirements.txt          # stdlib only — no external deps
```

---

## Skills Learned

- Inverted index construction from raw text
- Tokenisation with regex (`re.findall`)
- Dice coefficient similarity (bigram n-gram fuzzy matching)
- JSON index serialisation/deserialisation
- Ranked result scoring (frequency + filename bonus)
- Subcommand CLI with `argparse` subparsers
- Snippet extraction with context window
- CSV export of search results
