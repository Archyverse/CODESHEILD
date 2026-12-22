"""Validate records, merge near-duplicate groups, then split groups, never snippets."""

import argparse
import json
import random
import re
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

from common import LABELS, ROOT, read_jsonl


def prepare(records, seed=42):
    required = {"sample_id", "language", "code", "label", "source", "group_id", "license"}
    clean, seen, ids = [], set(), set()
    for row in records:
        if not required <= row.keys() or any(
            not isinstance(row[k], str) or not row[k].strip() for k in required
        ):
            raise ValueError("Record lacks required string fields")
        row = {**row, "label": row["label"].strip().upper()}
        if row["label"] not in LABELS or row["sample_id"] in ids:
            raise ValueError("Unknown label or duplicate sample ID")
        ids.add(row["sample_id"])
        normalized = re.sub(r"\s+", "", row["code"])
        key = (row["language"], normalized)
        # Conflicting duplicate labels cannot be silently resolved.
        existing = next(
            (
                r
                for r in clean
                if r["language"] == row["language"] and re.sub(r"\s+", "", r["code"]) == normalized
            ),
            None,
        )
        if existing and existing["label"] != row["label"]:
            raise ValueError("Identical snippets have conflicting labels")
        if key not in seen:
            seen.add(key)
            clean.append(row)
    parent = {r["group_id"]: r["group_id"] for r in records}

    def root(group):
        while parent[group] != group:
            parent[group] = parent[parent[group]]
            group = parent[group]
        return group

    # Duplicate and near-duplicate families share a split, even across supplied groups.
    # Preserve safe/vulnerable pairs (similar syntax can have different labels).
    for i, a in enumerate(records):
        a_text = re.sub(r"\s+", "", a["code"])
        for b in records[:i]:
            if a["language"] != b["language"]:
                continue
            b_text = re.sub(r"\s+", "", b["code"])
            if SequenceMatcher(None, a_text, b_text).ratio() >= 0.92:
                parent[root(a["group_id"])] = root(b["group_id"])
    unique = []
    for row in clean:
        normalized = re.sub(r"\s+", "", row["code"])
        if not any(
            r["language"] == row["language"]
            and r["label"] == row["label"]
            and SequenceMatcher(None, normalized, re.sub(r"\s+", "", r["code"])).ratio() >= 0.92
            for r in unique
        ):
            unique.append({**row, "split_group": root(row["group_id"])})
    buckets = defaultdict(list)
    for row in unique:
        buckets[row["split_group"]].append(row)
    # Stratify by a group's vulnerable category when possible.
    strata = defaultdict(list)
    for group, rows in buckets.items():
        signature = tuple(sorted({r["label"] for r in rows if r["label"] != "SAFE"}))
        strata[signature].append(group)
    rng = random.Random(seed)
    splits = {"train": [], "validation": [], "test": []}
    for groups in strata.values():
        groups = sorted(groups)
        rng.shuffle(groups)
        for i, group in enumerate(groups):
            target = (
                "test"
                if i == 0 and len(groups) >= 3
                else "validation"
                if i == 1 and len(groups) >= 3
                else "train"
            )
            splits[target].extend(buckets[group])
    if not all(splits.values()):
        raise ValueError("Need more independent groups for non-empty train/validation/test splits")
    return splits


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", nargs="+", default=[str(ROOT / "data/fixtures/curated.jsonl")])
    parser.add_argument("--output", default=str(ROOT / "data/prepared"))
    args = parser.parse_args()
    records = [row for file in args.input for row in read_jsonl(file)]
    splits = prepare(records)
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    for name, rows in splits.items():
        (output / f"{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    summary = {
        "seed": 42,
        "input_records": len(records),
        "retained_records": sum(map(len, splits.values())),
        "class_distributions": {
            name: dict(Counter(r["label"] for r in rows)) for name, rows in splits.items()
        },
        "sources": sorted({r["source"] for r in records}),
        "licenses": sorted({r["license"] for r in records}),
        "method": "group-stratified; exact duplicates removed; near-duplicate families unioned before split",
    }
    (output / "provenance.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))
