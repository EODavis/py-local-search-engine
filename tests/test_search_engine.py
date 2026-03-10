"""
test_search_engine.py — Project 10.1 unit tests (unittest, no external deps)
"""
import csv
import json
import tempfile
import unittest
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.search_engine import (
    tokenise, ngrams, fuzzy_similarity, best_token_similarity,
    build_index, save_index, load_index,
    keyword_search, fuzzy_search, make_snippet, write_results_csv,
    INDEX_FILE,
)


def make_sample_dir(base):
    (base / "notes.txt").write_text(
        "The data pipeline processes raw CSV files.\n"
        "Monitor the pipeline for errors daily.\n"
        "ETL stands for Extract Transform Load.\n"
    )
    (base / "script.py").write_text(
        "# cleaning script\ndef clean_pipeline(data):\n    return data.dropna()\n"
    )
    (base / "readme.md").write_text(
        "# Project Readme\nThis project builds a machine learning pipeline.\n"
    )
    sub = base / "subdir"
    sub.mkdir()
    (sub / "api.txt").write_text(
        "API endpoint: https://api.example.com\nAuth via Bearer token.\n"
    )
    (base / "image.jpg").write_bytes(b"\xff\xd8\xff")  # should be ignored
    return base


class TestTokenise(unittest.TestCase):
    def test_lowercase(self):          self.assertEqual(tokenise("Hello World"), ["hello", "world"])
    def test_strips_punct(self):       self.assertIn("pipeline", tokenise("data,pipeline.etl"))
    def test_numbers(self):            self.assertIn("2025", tokenise("Year 2025 data"))
    def test_empty(self):              self.assertEqual(tokenise(""), [])
    def test_underscores(self):        self.assertIn("clean_pipeline", tokenise("def clean_pipeline():"))


class TestNgrams(unittest.TestCase):
    def test_bigrams(self):            self.assertIn("he", ngrams("hello", 2))
    def test_trigrams(self):           self.assertIn("pip", ngrams("pipeline", 3))
    def test_short_string(self):       self.assertEqual(ngrams("a", 2), set())


class TestFuzzySimilarity(unittest.TestCase):
    def test_identical(self):          self.assertEqual(fuzzy_similarity("pipeline", "pipeline"), 1.0)
    def test_different(self):          self.assertLess(fuzzy_similarity("xyz", "abc"), 0.3)
    def test_typo(self):               self.assertGreater(fuzzy_similarity("pipeline", "pipleine"), 0.5)
    def test_partial(self):            self.assertGreater(fuzzy_similarity("pipe", "pipeline"), 0.4)


class TestBuildIndex(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.src = Path(self.tmp) / "src"
        self.src.mkdir()
        make_sample_dir(self.src)
        self.idx = build_index(self.src)

    def test_has_meta(self):           self.assertIn("meta", self.idx)
    def test_has_files(self):          self.assertIn("files", self.idx)
    def test_has_inverted(self):       self.assertIn("inverted", self.idx)
    def test_indexes_txt(self):        exts = {Path(f).suffix for f in self.idx["files"]}; self.assertIn(".txt", exts)
    def test_indexes_py(self):         exts = {Path(f).suffix for f in self.idx["files"]}; self.assertIn(".py", exts)
    def test_ignores_jpg(self):        self.assertFalse(any(".jpg" in f for f in self.idx["files"]))
    def test_recursive(self):          self.assertTrue(any("subdir" in p for p in self.idx["files"]))
    def test_inverted_populated(self): self.assertGreater(len(self.idx["inverted"]), 0)
    def test_pipeline_in_inverted(self):
        self.assertIn("pipeline", self.idx["inverted"])
        self.assertGreaterEqual(len(self.idx["inverted"]["pipeline"]), 2)
    def test_file_count(self):         self.assertEqual(self.idx["meta"]["file_count"], 4)


class TestSaveLoadIndex(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.src = Path(self.tmp) / "src"
        self.src.mkdir()
        make_sample_dir(self.src)
        self.idx = build_index(self.src)
        save_index(self.idx, self.src)

    def test_file_created(self):
        self.assertTrue((self.src / INDEX_FILE).exists())

    def test_loaded_matches_saved(self):
        loaded = load_index(self.src)
        self.assertEqual(loaded["meta"]["file_count"], self.idx["meta"]["file_count"])
        self.assertEqual(set(loaded["files"].keys()), set(self.idx["files"].keys()))

    def test_load_raises_if_missing(self):
        with self.assertRaises(FileNotFoundError):
            load_index(Path(self.tmp) / "nonexistent")


class TestKeywordSearch(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.src = Path(self.tmp) / "src"
        self.src.mkdir()
        make_sample_dir(self.src)
        self.idx = build_index(self.src)

    def test_finds_term(self):         self.assertGreater(len(keyword_search("pipeline", self.idx)), 0)
    def test_result_keys(self):
        r = keyword_search("pipeline", self.idx)[0]
        self.assertIn("file", r); self.assertIn("hits", r); self.assertIn("score", r)
    def test_no_match(self):           self.assertEqual(keyword_search("xyzzy_nope", self.idx), [])
    def test_sorted_by_score(self):
        scores = [r["score"] for r in keyword_search("pipeline", self.idx)]
        self.assertEqual(scores, sorted(scores, reverse=True))
    def test_top_n(self):              self.assertLessEqual(len(keyword_search("pipeline", self.idx, top_n=1)), 1)
    def test_has_line_no(self):        self.assertGreaterEqual(keyword_search("pipeline", self.idx)[0]["hits"][0]["line_no"], 1)
    def test_case_insensitive(self):
        self.assertEqual(len(keyword_search("pipeline", self.idx)), len(keyword_search("PIPELINE", self.idx)))


class TestFuzzySearch(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.src = Path(self.tmp) / "src"
        self.src.mkdir()
        make_sample_dir(self.src)
        self.idx = build_index(self.src)

    def test_finds_typo(self):         self.assertGreater(len(fuzzy_search("pipleine", self.idx, threshold=0.3)), 0)
    def test_match_type_fuzzy(self):   self.assertEqual(fuzzy_search("pipeline", self.idx, threshold=0.3)[0]["match_type"], "fuzzy")
    def test_threshold_effect(self):
        low  = fuzzy_search("pipeline", self.idx, threshold=0.1)
        high = fuzzy_search("pipeline", self.idx, threshold=0.99)
        self.assertGreaterEqual(len(low), len(high))


class TestMakeSnippet(unittest.TestCase):
    def test_returns_str(self):        self.assertIsInstance(make_snippet("pipeline runs daily", "pipeline"), str)
    def test_contains_match(self):     self.assertIn("pipeline", make_snippet("The pipeline works", "pipeline").lower())
    def test_long_line_truncated(self):
        s = make_snippet("x " * 200, "missing")
        self.assertLessEqual(len(s), 250)


class TestWriteResultsCsv(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.src = Path(self.tmp) / "src"
        self.src.mkdir()
        make_sample_dir(self.src)
        self.idx = build_index(self.src)

    def test_csv_created(self):
        results = keyword_search("pipeline", self.idx)
        path = write_results_csv(results, "pipeline", Path(self.tmp) / "output")
        self.assertTrue(path.exists())

    def test_csv_has_rows(self):
        results = keyword_search("pipeline", self.idx)
        path = write_results_csv(results, "pipeline", Path(self.tmp) / "output")
        with open(path) as f:
            rows = list(csv.DictReader(f))
        self.assertGreater(len(rows), 0)
        self.assertIn("file", rows[0])
        self.assertIn("snippet", rows[0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
