"""Command-line entry point for the quote-verified filing check."""
from __future__ import annotations

import argparse
from pathlib import Path

import ai_filing_check as check


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a guarded 10-K AI filing check.")
    parser.add_argument("ticker")
    parser.add_argument("--as-of")
    parser.add_argument("--model", default=check.DEFAULT_MODEL,
                        help="Default gpt-oss:120b; documented alternative llama3.3:70b.")
    parser.add_argument("--print-prompt", action="store_true")
    parser.add_argument("--manual-output", metavar="FILE")
    args = parser.parse_args()
    cutoff = check._as_date(args.as_of)
    symbol = check.normalize_ticker(args.ticker)
    if args.print_prompt:
        filing, section = check.filing_excerpt(symbol, cutoff)
        claims = check.claims_from_valuation(symbol, check.valuation_for(symbol, cutoff))
        print(check.prompt_for(claims, section))
        if args.manual_output is None:
            return 0
    output = Path(args.manual_output).read_text(encoding="utf-8") if args.manual_output else None
    record = check.run_check(symbol, cutoff, args.model, output)
    print(f"status: {record['status']}")
    if record.get("reason"):
        print(f"reason: {record['reason']}")
    for finding in record.get("findings") or []:
        guard = next((row for row in record["guard_results"] if row.get("claim_id") == finding["claim_id"]), {})
        print(f"{finding['claim_id']}: {finding['verdict']} (quote verified: {guard.get('quote_verified', False)})")
    print(f"saved record: {record['record_path']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
