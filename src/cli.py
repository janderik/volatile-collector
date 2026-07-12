"""Volatile Collector CLI - Command-line interface for volatile data acquisition."""

import argparse
import json
import sys
from pathlib import Path

from src.collector import VolatileCollector
from src.modules.memory import MemoryCollector
from src.modules.network import NetworkCollector
from src.modules.process import ProcessCollector
from src.formats import JSONFormatter, TextFormatter


def cmd_collect(args):
    """Collect volatile data."""
    collector = VolatileCollector(output_dir=args.output)

    collector.register_module("memory", MemoryCollector())
    collector.register_module("network", NetworkCollector())
    collector.register_module("process", ProcessCollector())

    if args.module:
        result = collector.collect_module(args.module)
        print(f"[+] Collected {result.module_name}: {len(result.data)} data points")
    else:
        results = collector.collect_all()
        print(f"[+] Collected from {len(results)} modules")

    report_path = collector.generate_report(args.report)
    print(f"[+] Report saved to: {report_path}")

    if args.text_summary:
        formatter = TextFormatter()
        summary = formatter.format_summary([r.to_dict() for r in collector.results])
        print("\n" + summary)


def cmd_report(args):
    """Generate report from existing collection data."""
    results_file = Path(args.output) / "collection_report.json"
    if not results_file.exists():
        print("[!] No collection report found. Run 'collect' first.")
        sys.exit(1)

    with open(results_file) as f:
        data = json.load(f)

    print(f"[*] Report contains {len(data.get('results', []))} modules")
    for result in data.get("results", []):
        module = result.get("module", "unknown")
        errors = result.get("errors", [])
        status = "OK" if not errors else f"ERRORS: {len(errors)}"
        print(f"  - {module}: {status}")


def main():
    parser = argparse.ArgumentParser(
        description="Volatile Data Collector - Acquire volatile data during incident response",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    subparsers = parser.add_subparsers(dest="command")

    collect = subparsers.add_parser("collect", help="Collect volatile data")
    collect.add_argument("--module", choices=["memory", "network", "process"], help="Specific module")
    collect.add_argument("--output", default="./evidence", help="Output directory")
    collect.add_argument("--report", default="collection_report.json", help="Report filename")
    collect.add_argument("--text-summary", action="store_true", help="Print text summary")
    collect.set_defaults(func=cmd_collect)

    report = subparsers.add_parser("report", help="View collection report")
    report.add_argument("--output", default="./evidence", help="Evidence directory")
    report.set_defaults(func=cmd_report)

    args = parser.parse_args()
    if hasattr(args, "func"):
        args.func(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
