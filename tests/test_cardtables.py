"""Scores from model-card README tables, in the shapes real cards use (no network)."""

import unittest

from modelarena.cardtables import readme_scores
from modelarena.hf import discover

COLUMNS = """
## Performance
|  | Rival-V3 | Other-4o | Acme-235B Non-thinking | Acme-235B-Instruct-2507 |
|--- | --- | --- | --- | ---|
| **Knowledge** | | | | |
| MMLU-Pro | 81.2 | 79.8 | 75.2 | 83.0 |
| GPQA | 68.4 | 66.9 | 62.9 | **77.5** |
| Layers | 61 | - | 94 | 94 |
"""

ROWS = """
| Model                       | MMLU      | GPQA Main (5-shot CoT) | HumanEval |
|-----------------------------|-----------|------------------------|-----------|
| **Small 3.1 24B Base**      | 81.01%    | 37.50%                 | -         |
| **Small 3.1 24B Instruct**  | 80.62%    | **44.42%**             | 88.41%    |
"""

BASE_AND_CHAT = """
## Evaluation Results
### Base Model
|  | Benchmark (Metric) | # Shots | Rival-V2 | Acme-V3 |
|---|---|---|---|---|
| | Architecture | - | MoE | MoE |
| | MMLU (Acc.) | 5-shot | 78.4 | 87.1 |
| | BBH (EM) | 3-shot | 78.8 | 87.5 |
### Chat Model
| | Benchmark (Metric) | Rival-V2 | Acme-V3 |
|---|---|---|---|
| English | MMLU (EM) | 78.2 | 88.5 |
| | LiveCodeBench (Pass@1-COT) | 18.8 | 40.5 |
| | LiveCodeBench (Pass@1) | 20.3 | 37.6 |
"""

STACKED = """
| **Category** | **Benchmark** | **acme-4** (14B) | **acme-3** (14B) |
|---|---|---|---|
| Math | MGSM<br>MATH | 80.6<br>**80.4** | 53.5<br>44.6 |
| Code | HumanEval | 82.6 | 67.8 |
"""


class ReadmeTests(unittest.TestCase):
    def test_model_as_column(self):
        self.assertEqual(readme_scores(COLUMNS, "acme/Acme-235B-Instruct-2507"), {"MMLU-Pro": 83.0, "GPQA": 77.5})

    def test_model_as_row_with_percentages(self):
        got = readme_scores(ROWS, "mistral/Mistral-Small-3.1-24B-Instruct-2503")
        self.assertEqual(got, {"MMLU": 80.62, "GPQA Main (5-shot CoT)": 44.42, "HumanEval": 88.41})

    def test_base_tables_skipped_and_conflicts_dropped(self):
        got = readme_scores(BASE_AND_CHAT, "acme/Acme-V3")
        self.assertEqual(got, {"MMLU (EM)": 88.5})  # two LiveCodeBench numbers: neither is guessed
        self.assertEqual(readme_scores(BASE_AND_CHAT, "acme/Acme-V3-Base")["BBH (EM)"], 87.5)

    def test_bracketed_size_and_stacked_cells(self):
        self.assertEqual(readme_scores(STACKED, "acme/acme-4"), {"MGSM": 80.6, "MATH": 80.4, "HumanEval": 82.6})

    def test_no_match_no_scores(self):
        self.assertEqual(readme_scores(COLUMNS, "acme/Acme-235B"), {})  # two columns fit equally: skipped
        self.assertEqual(readme_scores(COLUMNS, "someone/Else-7B"), {})
        self.assertEqual(readme_scores("![scores](score.png)", "acme/Acme-235B-Instruct-2507"), {})


class DiscoverTests(unittest.TestCase):
    def test_readme_used_only_when_card_has_no_model_index(self):
        def get(url):
            if "?author=" in url:
                return [
                    {"id": "acme/Acme-235B-Instruct-2507", "createdAt": "2026-12-01", "pipeline_tag": "text-generation"}
                ]
            return {"cardData": {}}

        read = []

        def get_text(url):
            read.append(url)
            return COLUMNS

        found = discover(["acme"], "2026-11-01", set(), get=get, get_text=get_text)
        self.assertEqual(found[0]["scores"], {"MMLU-Pro": 83.0, "GPQA": 77.5})
        self.assertEqual(read, ["https://huggingface.co/acme/Acme-235B-Instruct-2507/raw/main/README.md"])


if __name__ == "__main__":
    unittest.main()
