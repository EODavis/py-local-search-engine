"""
search_engine.py
================
Project 10.1: Local Search Engine
-----------------------------------
Indexes .txt, .py, .md, .csv, .sh, .json files in any directory,
then enables fast keyword and fuzzy search with ranked results.

Features:
  - Index builder  : scans directory, tokenises every file, saves index to JSON
  - Keyword search : exact + case-insensitive match, returns ranked hits
  - Fuzzy search   : character-overlap similarity scoring (no external libs)
  - Rich output    : file, line number, snippet, relevance score
  - CSV export     : save search results to output/

Usage:
    python src/search_engine.py index  --source test_data
    python src/search_engine.py search --query "pipeline" --source test_data
    python src/search_engine.py search --query "piplne"   --source test_data --fuzzy
    python src/search_engine.py search --query "model"    --source test_data --top 5
"""

import os
import re
import csv
import json
import argparse
from pathlib import Path
from datetime import datetime
from collections import defaultdict


# ─── CONFIG ─────────────────────────────────────────────────────────────────

INDEXED_EXTENSIONS = {".txt", ".py", ".md", ".csv", ".sh", ".json", ".yaml", ".yml"}
INDEX_FILE         = ".search_index.json"
SNIPPET_RADIUS     = 60   # chars either side of match to show in snippet
MAX_SNIPPET_LEN    = 120


# ─── TOKENISER ───────────────────────────────────────────────────────────────

def tokenise(text: str) -> list[str]:
    """Split text into lowercase word tokens, stripping punctuation."""
    return re.findall(r"[a-zA-Z0-9_]+", text.lower())


def ngrams(text: str, n: int = 2) -> set[str]:
    """Character n-grams for fuzzy matching."""
    text = text.lower()
    return {text[i:i+n] for i in range(len(text) - n + 1)}


# ─── SIMILARITY ──────────────────────────────────────────────────────────────

def fuzzy_similarity(a: str, b: str, n: int = 2) -> float:
    """
    Dice coefficient using character bigrams.
    Returns 0.0 (no match) to 1.0 (identical).
    """
    if a == b:
        return 1.0
    if len(a) < n or len(b) < n:
        return 1.0 if a in b or b in a else 0.0
    a_grams = ngrams(a, n)
    b_grams = ngrams(b, n)
    intersection = len(a_grams & b_grams)
    return (2 * intersection) / (len(a_grams) + len(b_grams))


def best_token_similarity(query: str, tokens: list[str]) -> float:
    """Return highest fuzzy similarity between query and any token in list."""
    if not tokens:
        return 0.0
    return max(fuzzy_similarity(query, t) for t in tokens)


# ─── INDEXER ─────────────────────────────────────────────────────────────────

def build_index(source_dir: Path) -> dict:
    """
    Walk source_dir, read every supported file, build an inverted index.

    Index structure:
    {
      "meta": { "source": str, "built_at": str, "file_count": int },
      "files": {
          "relative/path/file.py": {
              "lines": [ "line text", ... ],
              "tokens": [ "word", ... ]   # deduplicated vocab
          }
      },
      "inverted": {
          "token": [ "relative/path.py", ... ]
      }
    }
    """
    source_dir = source_dir.resolve()
    index = {
        "meta": {
            "source":     str(source_dir),
            "built_at":   datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "file_count": 0,
        },
        "files":    {},
        "inverted": defaultdict(list),
    }

    print(f"\n  🔍 Building index for: {source_dir}")
    file_count = 0

    for filepath in sorted(source_dir.rglob("*")):
        if not filepath.is_file():
            continue
        if filepath.suffix.lower() not in INDEXED_EXTENSIONS:
            continue

        try:
            text  = filepath.read_text(encoding="utf-8", errors="replace")
            lines = text.splitlines()
            tokens = list(set(tokenise(text)))   # unique vocab per file

            rel = str(filepath.relative_to(source_dir))
            index["files"][rel] = {
                "lines":  lines,
                "tokens": tokens,
            }

            for token in tokens:
                if rel not in index["inverted"][token]:
                    index["inverted"][token].append(rel)

            file_count += 1
            print(f"  ✓  {rel}  ({len(lines)} lines, {len(tokens)} tokens)")

        except Exception as e:
            print(f"  ✗  Could not index {filepath}: {e}")

    index["meta"]["file_count"] = file_count
    index["inverted"] = dict(index["inverted"])   # back to plain dict for JSON

    print(f"\n  📦 Indexed {file_count} files.\n")
    return index


def save_index(index: dict, source_dir: Path) -> Path:
    """Save index JSON alongside the source directory."""
    index_path = source_dir.resolve() / INDEX_FILE
    with open(index_path, "w", encoding="utf-8") as f:
        json.dump(index, f, indent=2, ensure_ascii=False)
    print(f"  💾 Index saved → {index_path}\n")
    return index_path


def load_index(source_dir: Path) -> dict:
    """Load previously saved index. Raises FileNotFoundError if missing."""
    index_path = source_dir.resolve() / INDEX_FILE
    if not index_path.exists():
        raise FileNotFoundError(
            f"No index found at {index_path}. Run:\n"
            f"  python src/search_engine.py index --source {source_dir}"
        )
    with open(index_path, encoding="utf-8") as f:
        return json.load(f)


# ─── SEARCH ──────────────────────────────────────────────────────────────────

def make_snippet(line: str, query: str) -> str:
    """Extract a short snippet centred on the query match."""
    line  = line.strip()
    query = query.lower()
    idx   = line.lower().find(query)

    if idx == -1:
        return line[:MAX_SNIPPET_LEN] + ("…" if len(line) > MAX_SNIPPET_LEN else "")

    start = max(0, idx - SNIPPET_RADIUS)
    end   = min(len(line), idx + len(query) + SNIPPET_RADIUS)
    snippet = line[start:end]
    if start > 0:
        snippet = "…" + snippet
    if end < len(line):
        snippet = snippet + "…"
    return snippet


def keyword_search(query: str, index: dict, top_n: int = 20) -> list[dict]:
    """
    Exact keyword search across indexed files.

    Scoring:
      - Each line match = 1 point
      - Token-level match (word boundary) = 2 points per occurrence
      - Title/filename match = bonus 5 points
    """
    query_lower  = query.lower()
    query_tokens = tokenise(query)
    results      = []

    for rel_path, file_data in index["files"].items():
        score    = 0
        hits     = []

        # Filename bonus
        if query_lower in rel_path.lower():
            score += 5

        for line_no, line in enumerate(file_data["lines"], start=1):
            line_lower = line.lower()

            if query_lower not in line_lower:
                continue

            # Count occurrences for scoring
            count  = line_lower.count(query_lower)
            score += count * 2

            hits.append({
                "line_no": line_no,
                "line":    line.strip(),
                "snippet": make_snippet(line, query),
                "count":   count,
            })

        if hits:
            results.append({
                "file":    rel_path,
                "score":   score,
                "hits":    hits,
                "match_type": "keyword",
            })

    results.sort(key=lambda x: -x["score"])
    return results[:top_n]


def fuzzy_search(query: str, index: dict, threshold: float = 0.4, top_n: int = 20) -> list[dict]:
    """
    Fuzzy search using Dice bigram similarity.
    Finds files where any token is sufficiently similar to the query.
    Then line-scans those files for the best-matching lines.
    """
    query_lower = query.lower()
    results     = []

    for rel_path, file_data in index["files"].items():
        tokens = file_data.get("tokens", [])

        # Find best token similarity for this file
        file_sim = best_token_similarity(query_lower, tokens)
        if file_sim < threshold:
            continue

        hits = []
        for line_no, line in enumerate(file_data["lines"], start=1):
            line_tokens = tokenise(line)
            if not line_tokens:
                continue
            line_sim = best_token_similarity(query_lower, line_tokens)
            if line_sim >= threshold:
                hits.append({
                    "line_no":    line_no,
                    "line":       line.strip(),
                    "snippet":    line.strip()[:MAX_SNIPPET_LEN],
                    "similarity": round(line_sim, 3),
                })

        if hits:
            hits.sort(key=lambda x: -x["similarity"])
            results.append({
                "file":       rel_path,
                "score":      round(file_sim, 3),
                "hits":       hits[:5],   # top 5 lines per file
                "match_type": "fuzzy",
            })

    results.sort(key=lambda x: -x["score"])
    return results[:top_n]


# ─── DISPLAY ─────────────────────────────────────────────────────────────────

def print_results(results: list[dict], query: str, fuzzy: bool = False):
    """Pretty-print search results to console."""
    mode = "🌀 FUZZY" if fuzzy else "🔎 KEYWORD"

    print(f"\n{'='*65}")
    print(f"  {mode} Search  |  query: \"{query}\"")
    print(f"  Results : {len(results)}")
    print(f"{'='*65}\n")

    if not results:
        print("  No matches found.\n")
        return

    for rank, result in enumerate(results, start=1):
        score_label = f"similarity={result['score']}" if fuzzy else f"score={result['score']}"
        print(f"  [{rank}] 📄 {result['file']}  ({score_label})")

        for hit in result["hits"][:3]:   # show top 3 lines per file
            if fuzzy:
                marker = f"  sim={hit.get('similarity', '')}"
            else:
                marker = f"  ×{hit.get('count', 1)}"
            print(f"      Line {hit['line_no']:>4}{marker}")
            print(f"      ┆ {hit['snippet']}")
        print()

    print(f"{'='*65}\n")


def write_results_csv(results: list[dict], query: str, output_dir: Path) -> Path:
    """Export results to a timestamped CSV."""
    output_dir.mkdir(parents=True, exist_ok=True)
    ts   = datetime.now().strftime("%Y%m%d_%H%M%S")
    slug = re.sub(r"[^a-z0-9]", "_", query.lower())[:20]
    path = output_dir / f"search_{slug}_{ts}.csv"

    rows = []
    for rank, result in enumerate(results, start=1):
        for hit in result["hits"]:
            rows.append({
                "rank":       rank,
                "file":       result["file"],
                "score":      result["score"],
                "match_type": result["match_type"],
                "line_no":    hit["line_no"],
                "snippet":    hit["snippet"],
            })

    if rows:
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        print(f"  📄 Results saved → {path}\n")

    return path


# ─── CLI ─────────────────────────────────────────────────────────────────────

def parse_args():
    parser = argparse.ArgumentParser(
        description="Local Search Engine — index and search local files."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # index subcommand
    idx = sub.add_parser("index", help="Build search index for a directory.")
    idx.add_argument("--source", required=True, help="Directory to index.")

    # search subcommand
    srch = sub.add_parser("search", help="Search the indexed directory.")
    srch.add_argument("--query",  required=True, help="Search term.")
    srch.add_argument("--source", required=True, help="Directory (must be indexed).")
    srch.add_argument("--fuzzy",  action="store_true", default=False,
                      help="Use fuzzy matching instead of exact keyword.")
    srch.add_argument("--top",    type=int, default=20,
                      help="Max results to show (default: 20).")
    srch.add_argument("--threshold", type=float, default=0.4,
                      help="Fuzzy similarity threshold 0.0–1.0 (default: 0.4).")
    srch.add_argument("--output", default="output",
                      help="Directory to save CSV results (default: output/).")
    srch.add_argument("--no-export", action="store_true", default=False,
                      help="Skip saving CSV output.")

    return parser.parse_args()


def main():
    args = parse_args()

    if args.command == "index":
        source = Path(args.source)
        if not source.exists():
            print(f"  ✗  Source not found: {source}")
            return
        index = build_index(source)
        save_index(index, source)

    elif args.command == "search":
        source = Path(args.source)
        try:
            index = load_index(source)
        except FileNotFoundError as e:
            print(f"\n  ✗  {e}")
            return

        if args.fuzzy:
            results = fuzzy_search(
                args.query, index,
                threshold=args.threshold,
                top_n=args.top,
            )
        else:
            results = keyword_search(args.query, index, top_n=args.top)

        print_results(results, args.query, fuzzy=args.fuzzy)

        if not args.no_export and results:
            write_results_csv(results, args.query, Path(args.output))


if __name__ == "__main__":
    main()
