"""Prepare CrossVul Python/JavaScript/TypeScript patch pairs for binary experiments.

The archive is read as data, never executed. We use changed lines and nearby context,
because a whole patched file may contain unrelated code. A changed hunk is still only
a *proxy* for a vulnerability, so these labels must not be treated as ground truth for
each individual line shown by the scanner.
"""

import argparse
import difflib
import hashlib
import json
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = {"py": "python", "js": "javascript", "ts": "typescript"}


def repo_from_url(url):
    parts = urlparse(url).path.strip("/").split("/")
    return "/".join(parts[:2]).lower() if len(parts) >= 2 else "unknown"


def changed_windows(before, after):
    """Choose one replacement hunk from each side with two lines of context."""
    left, right = before.splitlines(), after.splitlines()
    if len(left) > 3000 or len(right) > 3000:
        return None
    changes = [
        op
        for op in difflib.SequenceMatcher(None, left, right, autojunk=False).get_opcodes()
        if op[0] == "replace" and op[2] > op[1] and op[4] > op[3]
    ]
    if not changes:
        return None
    # Prefer a concise hunk with code on both sides, not a full-file rewrite.
    changes.sort(key=lambda op: (max(op[2] - op[1], op[4] - op[3]), op[1]))
    _, i, j, k, m = changes[0]
    if max(j - i, m - k) > 35:
        return None
    a = "\n".join(left[max(0, i - 2) : min(len(left), j + 2)]).strip()
    b = "\n".join(right[max(0, k - 2) : min(len(right), m + 2)]).strip()
    if not a or not b or a == b or max(len(a), len(b)) > 2000:
        return None
    return a, b


def prepare(archive, output):
    rows = []
    audit = Counter()
    with ZipFile(archive) as z:
        metadata = json.loads(z.read("dataset_final_sorted/metadata.json"))
        names = set(z.namelist())
        for entry in metadata:
            repo = repo_from_url(entry["url"])
            cwe = entry.get("cwe")
            bad_files = {
                f["database_name"]: f for f in entry["files"] if f["database_name"].startswith("bad_")
            }
            good_files = {
                f["database_name"]: f for f in entry["files"] if f["database_name"].startswith("good_")
            }
            for bad_name, bad_file in bad_files.items():
                good_name = "good_" + bad_name[4:]
                if good_name not in good_files:
                    audit["missing_pair"] += 1
                    continue
                suffix = Path(bad_file["original_name"]).suffix.removeprefix(".").lower()
                if suffix not in LANGUAGES:
                    continue
                stem = f"dataset_final_sorted/{cwe}/{suffix}/"
                paths = (stem + bad_name, stem + good_name)
                if not all(path in names for path in paths):
                    audit["missing_archive_member"] += 1
                    continue
                before, after = (z.read(path).decode("utf-8", "replace") for path in paths)
                if before.strip() == "404: Not Found" or after.strip() == "404: Not Found":
                    audit["download_error"] += 1
                    continue
                pair = changed_windows(before, after)
                if pair is None:
                    audit["no_short_replacement"] += 1
                    continue
                for label, code in zip(("VULNERABLE", "SAFE"), pair, strict=True):
                    rows.append(
                        {
                            "sample_id": f"crossvul:{bad_name}:{label}",
                            "group_id": repo,
                            "split_group": repo,
                            "language": LANGUAGES[suffix],
                            "code": code,
                            "label": label,
                            "source": "CrossVul changed hunk",
                            "license": "Not stated on Zenodo record",
                            "cwe": cwe,
                            "commit_url": entry["url"],
                        }
                    )
                audit["accepted_pairs"] += 1

    # Global deduplication prevents repeated templates and contradictory labels.
    hashes = Counter("".join(row["code"].split()) for row in rows)
    unique = [row for row in rows if hashes["".join(row["code"].split())] == 1]
    audit["duplicate_or_conflicting_rows_removed"] = len(rows) - len(unique)
    splits = {name: [] for name in ("train", "validation", "test")}
    for row in unique:
        bucket = int(hashlib.sha256(row["split_group"].encode()).hexdigest()[:8], 16) % 10
        name = "train" if bucket < 7 else "validation" if bucket < 8 else "test"
        splits[name].append(row)
    output.mkdir(parents=True, exist_ok=True)
    for name, group in splits.items():
        (output / f"{name}.jsonl").write_text("".join(json.dumps(row) + "\n" for row in group))
    audit.update({f"{name}_rows": len(group) for name, group in splits.items()})
    audit["archive_sha256"] = hashlib.file_digest(archive.open("rb"), "sha256").hexdigest()
    (output / "audit.json").write_text(json.dumps(dict(audit), indent=2))
    print(json.dumps(dict(audit), indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", type=Path, default=ROOT / "data/crossvul-dataset.zip")
    parser.add_argument("--output", type=Path, default=ROOT / "data/crossvul-prepared")
    args = parser.parse_args()
    prepare(args.archive, args.output)
