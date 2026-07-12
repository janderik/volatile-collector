"""Output Formatters - Format collected data in various output formats."""

import csv
import io
import json
from typing import Any, Dict, List


class JSONFormatter:
    """Format collection results as JSON."""

    def format(self, results: List[Dict], output_path: str):
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, default=str)


class CSVFormatter:
    """Format collection results as CSV."""

    def format_processes(self, processes: List[Dict], output_path: str):
        if not processes:
            return

        fieldnames = list(processes[0].keys())
        with open(output_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for proc in processes:
                writer.writerow({k: str(v) for k, v in proc.items()})

    def format_connections(self, connections: List[Dict], output_path: str):
        if not connections:
            return

        flat_connections = []
        for conn in connections:
            flat = {}
            for k, v in conn.items():
                if isinstance(v, (str, int, float, bool)):
                    flat[k] = v
                else:
                    flat[k] = str(v)
            flat_connections.append(flat)

        if flat_connections:
            fieldnames = list(flat_connections[0].keys())
            with open(output_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                for conn in flat_connections:
                    writer.writerow(conn)


class TextFormatter:
    """Format collection results as human-readable text."""

    def format_summary(self, results: List[Dict]) -> str:
        lines = [
            "=" * 60,
            "VOLATILE DATA COLLECTION SUMMARY",
            "=" * 60,
            "",
        ]

        for result in results:
            module = result.get("module", "unknown")
            collected_at = result.get("collected_at", "N/A")
            errors = result.get("errors", [])
            data = result.get("data", {})

            lines.append(f"Module: {module}")
            lines.append(f"Collected at: {collected_at}")

            if module == "process":
                proc_count = data.get("process_count", len(data.get("processes", [])))
                lines.append(f"Processes found: {proc_count}")
            elif module == "network":
                conn_count = data.get("connection_count", len(data.get("connections", [])))
                lines.append(f"Connections found: {conn_count}")
            elif module == "memory":
                total = data.get("total_memory", 0)
                if total:
                    lines.append(f"Total memory: {total / (1024**3):.2f} GB")

            if errors:
                lines.append(f"Errors: {len(errors)}")
                for err in errors:
                    lines.append(f"  - {err}")

            lines.append("")

        lines.append("=" * 60)
        return "\n".join(lines)
