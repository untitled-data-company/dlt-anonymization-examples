"""Command line entry point: `dlt-anon list`, `dlt-anon run <name|all>`, `dlt-anon report`."""

from __future__ import annotations

import argparse
import importlib

EXAMPLES = {
    "hooks": "The three dlt hooks, plus the transformer leak",
    "allowlist": "1. Allowlist (data minimization)",
    "k_anonymity": "2. Dataset-wide anonymization (k-anonymity)",
    "generalization": "3. Generalization",
    "hmac_pseudonymization": "4. Keyed pseudonymization (HMAC)",
    "plain_hash": "5. Plain hashing and a dictionary attack",
    "regex_masking": "6. Free-text regex masking and what it misses",
    "post_load_masking": "7. Post-load masking and where raw PII remains",
}


def main() -> None:
    parser = argparse.ArgumentParser(prog="dlt-anon")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    run_parser = sub.add_parser("run")
    run_parser.add_argument("name", choices=[*EXAMPLES, "all"])
    sub.add_parser("report")
    args = parser.parse_args()

    if args.command == "list":
        for name, description in EXAMPLES.items():
            print(f"{name:24} {description}")
    elif args.command == "run":
        for name in EXAMPLES if args.name == "all" else [args.name]:
            importlib.import_module(f"dlt_anonymization.{name}").main()
    else:
        importlib.import_module("dlt_anonymization.report").main()


if __name__ == "__main__":
    main()
