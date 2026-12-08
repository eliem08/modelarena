"""Read benchmark scores from the markdown tables in a model card, for cards without a model-index block.

Labs publish their numbers as comparison tables in the card's README: models as columns and benchmarks as rows
(Qwen, DeepSeek), or models as rows and benchmarks as columns (Mistral). This finds the column or row for the
model being read, by name, and takes the scores of rows that name a known benchmark.

Matching is strict on purpose, because a wrong score is worse than a missing one:
- every word of the table's model name must appear in the model id ("Small 3.1 24B Instruct" matches
  Mistral-Small-3.1-24B-Instruct-2503; "Small 3.1 24B Base" does not), and when two columns fit equally well,
  the table is skipped;
- only rows naming a known benchmark are read, so a spec table ("Layers | 32") is never taken for scores;
- a benchmark that gets different numbers in different tables of the card (a base-model table and a chat-model
  table, say) is dropped rather than guessed; each score keeps the table's own label, e.g. "GSM8K (EM)".
"""

from __future__ import annotations

import re

KNOWN = re.compile(
    r"\b(mmlu|gpqa|humaneval|mbpp|gsm8k|math|aime|hmmt|livecodebench|lcb|swe[- ]?bench|arena|ifeval|bbh|"
    r"hellaswag|arc|winogrande|truthfulqa|mmmu|mathvista|drop|bfcl|tau|simpleqa|hle|codeforces|aider|mt[- ]?bench|"
    r"alpacaeval|triviaqa|naturalquestions|piqa|siqa|boolq|race|agieval|c-?eval|cmmlu|mgsm|cruxeval|multipl|"
    r"longbench|ruler|docvqa|chartqa|ai2d|textvqa|ocrbench|mmstar|mmbench|realworldqa|videomme|egoschema|"
    r"bigcodebench|zebralogic|livebench|polymath|include|mmlu-prox|supergpqa|csimpleqa|writingbench|creative|"
    r"terminal[- ]?bench|browsecomp|osworld|wildbench|arena[- ]?hard|frames|musr|gaokao|chinese)",
    re.I,
)
NUM = re.compile(r"-?\d+(?:\.\d+)?")


def _cells(line: str) -> list[str]:
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    return [re.sub(r"[*`]|(?<!\w)_|_(?!\w)", "", c).strip() for c in line.split("|")]


def _tables(text: str) -> list[tuple[str, list[list[str]]]]:
    """(the headings the table sits under, its rows) for every table in the card."""
    tables, cur, stack = [], [], {}
    for line in text.splitlines():
        if line.lstrip().startswith("|"):
            cells = _cells(line)
            if all(re.fullmatch(r":?-{2,}:?", c) or not c for c in cells) and any(cells):
                continue  # the |---|---| separator
            cur.append(cells)
            continue
        if cur:  # the table ends here, under the headings seen so far
            tables.append((" / ".join(stack[k] for k in sorted(stack)), cur))
            cur = []
        h = re.match(r"^(#{1,6})\s+(.*)", line)
        if h:
            level = len(h.group(1))
            stack = {k: v for k, v in stack.items() if k < level}
            stack[level] = h.group(2).lower()
    if cur:
        tables.append((" / ".join(stack[k] for k in sorted(stack)), cur))
    return [(h, t) for h, t in tables if len(t) >= 2]


def _other_variant(headings: str, model_tokens: set) -> bool:
    """A table under a "Base Model" heading describes the base model, not an instruct or chat release (and the
    other way round)."""
    words = set(_tokens(headings))
    if "base" in words and "base" not in model_tokens:
        return True
    return bool(words & {"chat", "instruct", "instruction"}) and "base" in model_tokens


def _tokens(s: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", s.lower())


def _fit(name: str, model_tokens: set) -> int:
    """How many words of `name` appear in the model id, or 0 unless all of them do (and at least two).

    Bracketed notes such as "(14B)" or "(instruct)" are ignored."""
    toks = _tokens(re.sub(r"\([^)]*\)", " ", name))
    if len(toks) < 2 or not all(t in model_tokens for t in toks):
        return 0
    return len(toks)


def _best(names: list[str], model_tokens: set) -> int | None:
    fits = [_fit(n, model_tokens) for n in names]
    top = max(fits, default=0)
    if not top or fits.count(top) > 1:
        return None
    return fits.index(top)


def _value(cell: str) -> float | None:
    if not cell or cell in ("-", "–", "—", "N/A", "n/a"):
        return None
    m = NUM.search(cell)
    if not m:
        return None
    v = float(m.group(0))
    return round(v, 2) if 0 <= v <= 5000 else None


def _base(label: str) -> str:
    return re.sub(r"\s*\(.*", "", label).strip().lower()


def readme_scores(text: str, model_id: str) -> dict:
    model_tokens = set(_tokens(model_id))
    out: dict = {}
    seen: dict = {}  # benchmark without its (metric) -> every value the card gives it
    dropped: set = set()

    def add(label: str, v: float):
        label = label.strip()[:60]
        if not label:
            return
        key = _base(label)
        if key in seen and v not in seen[key]:
            dropped.add(key)
        seen.setdefault(key, set()).add(v)
        out.setdefault(label, v)

    for headings, table in _tables(text or ""):
        if _other_variant(headings, model_tokens):
            continue
        header, rows = table[0], table[1:]
        col = _best(header, model_tokens)
        if col is not None:  # models are columns
            for r in rows:
                if col >= len(r):
                    continue
                labels = [c for c in r[:col] if KNOWN.search(c) and not re.fullmatch(r"\d+-shot", c, re.I)]
                if not labels:
                    continue
                names = re.split(r"<br\s*/?>", labels[-1], flags=re.I)
                cells = re.split(r"<br\s*/?>", r[col], flags=re.I)
                if len(names) != len(cells):
                    continue
                for name, cell in zip(names, cells):
                    v = _value(cell)
                    if v is not None and KNOWN.search(name):
                        add(name, v)
            continue
        row = _best([r[0] if r else "" for r in rows], model_tokens)
        if row is not None:  # models are rows
            r = rows[row]
            for i, bench in enumerate(header[1:], 1):
                v = _value(r[i]) if i < len(r) else None
                if KNOWN.search(bench) and v is not None:
                    add(bench, v)
    return {k: v for k, v in out.items() if _base(k) not in dropped}
