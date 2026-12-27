"""Command-line interface for local, reproducible evaluation."""

import argparse
import sys

from .core import InputError, compare, evaluate, load_jsonl
from .report import comparison_markdown, evaluation_markdown, write_json, write_markdown


def _report_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--cases", required=True, help="Reference cases as JSONL")
    parser.add_argument("--json-out", help="Write full machine-readable report")
    parser.add_argument("--markdown-out", help="Write a readable Markdown report")
    parser.add_argument("--label", help="Optional run label, e.g. synthetic fixtures")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Evaluate structured LLM predictions.")
    sub = parser.add_subparsers(dest="command", required=True)
    score = sub.add_parser("evaluate", help="Score one set of predictions")
    _report_args(score)
    score.add_argument("--predictions", required=True)
    regression = sub.add_parser("compare", help="Compare a baseline and a candidate")
    _report_args(regression)
    regression.add_argument("--baseline", required=True)
    regression.add_argument("--candidate", required=True)
    regression.add_argument("--max-drop", type=float, default=0.0,
                            help="Allowed drop in gated rates as a fraction (0.02 = 2 percentage points)")
    regression.add_argument("--max-critical-failures", type=int, default=0)
    args = parser.parse_args(argv)
    try:
        cases = load_jsonl(args.cases)
        if args.command == "evaluate":
            result = evaluate(cases, load_jsonl(args.predictions))
            code = 0
        else:
            result = compare(
                cases, load_jsonl(args.baseline), load_jsonl(args.candidate),
                max_drop=args.max_drop, max_critical_failures=args.max_critical_failures,
            )
            code = 0 if result["gate"]["passed"] else 2
        if args.label:
            result["label"] = args.label
        markdown = (evaluation_markdown(result) if args.command == "evaluate"
                    else comparison_markdown(result))
        if args.json_out:
            write_json(args.json_out, result)
        if args.markdown_out:
            write_markdown(args.markdown_out, markdown)
        print(markdown, end="")
        return code
    except (OSError, InputError) as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 1
