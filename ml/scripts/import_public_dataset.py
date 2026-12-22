"""Optional adapter for the specified public source. Never executes dataset snippets.

The upstream file has had malformed JSONL. Validate every line and record rejected
rows rather than interpreting prose or inferring unknown vulnerability labels.
"""

import argparse
import hashlib
import json
import re
from pathlib import Path

from common import ROOT

CATEGORIES = {
    "SQL Injection": "SQL_INJECTION",
    "Cross-Site Scripting (XSS)": "XSS",
    "Command Injection": "COMMAND_INJECTION",
    "Path Traversal": "PATH_TRAVERSAL",
    "Hardcoded Credentials": "HARDCODED_SECRET",
    "Insecure API Key Exposure": "HARDCODED_SECRET",
    "Insecure Deserialization": "UNSAFE_DESERIALIZATION",
    "Unsafe Eval": "UNSAFE_EVAL",
    "Weak Cryptography": "WEAK_CRYPTOGRAPHY",
    "Insecure Password Storage": "WEAK_CRYPTOGRAPHY",
    "Insecure Randomness": "INSECURE_RANDOMNESS",
    "Server-Side Request Forgery (SSRF)": "SSRF",
    "Insecure CORS Configuration": "INSECURE_CONFIGURATION",
}
LANGUAGES = {
    "Python": "python",
    "JavaScript": "javascript",
    "Node.js": "javascript",
    "TypeScript": "typescript",
}


def source_objects(contents):
    """Read upstream's concatenated pretty-printed objects as well as ordinary JSONL.

    The published file is named .jsonl but currently contains multi-line objects and a
    few malformed records. Keep their starting line numbers for an auditable rejection log.
    """
    start, chunk = None, []
    for number, line in enumerate(contents.splitlines(), 1):
        if line.startswith("{") and start is not None:
            yield start, "\n".join(chunk)
            chunk = []
            start = None
        if start is None:
            if not line.startswith("{"):
                continue
            start = number
        chunk.append(line)
    if chunk:
        yield start, "\n".join(chunk)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, help="Local upstream JSONL; omit to download explicitly")
    parser.add_argument("--revision", help="Pinned Hugging Face dataset commit; required for download")
    parser.add_argument("--output", type=Path, default=ROOT / "data/public-normalized.jsonl")
    args = parser.parse_args()
    if args.input is None:
        if not args.revision:
            parser.error("Supply --revision with a dataset commit for reproducible downloads")
        from huggingface_hub import hf_hub_download

        args.input = Path(
            hf_hub_download(
                repo_id="darkknight25/software_vulnerabilities_dataset",
                repo_type="dataset",
                filename="vulnerabilities.jsonl",
                revision=args.revision,
            )
        )
    accepted, rejected = [], []
    seen_ids, seen_code = set(), set()
    for line_number, block in source_objects(args.input.read_text()):
        try:
            row = json.loads(block)
            if isinstance(row, str):
                row = json.loads(row)
            label, language = CATEGORIES[row["vulnerability_type"]], LANGUAGES[row["language"]]
            code = row["code_snippet"]
            if not isinstance(code, str) or not code.strip():
                raise ValueError("Empty code")
            ident = str(row["id"])
            key = (language, re.sub(r"\s+", "", code))
            if ident in seen_ids or key in seen_code:
                raise ValueError("Repeated ID or code")
            seen_ids.add(ident)
            seen_code.add(key)
            accepted.append(
                {
                    "sample_id": f"public-{ident}",
                    "language": language,
                    "code": code,
                    "label": label,
                    "source": "darkknight25/software_vulnerabilities_dataset",
                    "license": "MIT",
                    # Unknown repository identity: keep this entire source together to avoid optimistic leakage.
                    "group_id": "public-darkknight25",
                }
            )
        except (ValueError, KeyError, TypeError):
            rejected.append(line_number)
    if not accepted:
        raise ValueError("No supported records parsed. Inspect upstream schema; nothing was written.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("".join(json.dumps(r) + "\n" for r in accepted))
    args.output.with_suffix(".provenance.json").write_text(
        json.dumps(
            {
                "source": "https://huggingface.co/datasets/darkknight25/software_vulnerabilities_dataset",
                "revision": args.revision,
                "sha256": hashlib.sha256(args.input.read_bytes()).hexdigest(),
                "license": "MIT",
                "accepted": len(accepted),
                "rejected_line_numbers": rejected,
            },
            indent=2,
        )
    )
    print(
        f"Accepted {len(accepted)}; rejected {len(rejected)}. Combine with curated safe pairs before training."
    )
