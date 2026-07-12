"""Volatile Data Collector - Core engine for volatile data acquisition."""

import hashlib
import json
import os
import platform
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


class CollectionResult:
    """Stores results from a volatile data collection module."""

    def __init__(self, module_name: str):
        self.module_name = module_name
        self.collected_at = datetime.now(timezone.utc).isoformat()
        self.data: Dict[str, Any] = {}
        self.errors: List[str] = []
        self.integrity_hash = None

    def set_data(self, key: str, value: Any):
        self.data[key] = value

    def add_error(self, error: str):
        self.errors.append(error)

    def compute_hash(self):
        content = json.dumps(self.data, sort_keys=True, default=str).encode()
        self.integrity_hash = hashlib.sha256(content).hexdigest()

    def to_dict(self) -> Dict:
        self.compute_hash()
        return {
            "module": self.module_name,
            "collected_at": self.collected_at,
            "data": self.data,
            "errors": self.errors,
            "integrity_hash": self.integrity_hash,
        }


class VolatileCollector:
    """Core volatile data collection engine."""

    def __init__(self, output_dir: str = "./evidence"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.modules = {}
        self.results: List[CollectionResult] = []
        self.system_info = self._get_system_info()

    def register_module(self, name: str, module: Any):
        self.modules[name] = module
        print(f"[+] Registered module: {name}")

    def collect_all(self) -> List[CollectionResult]:
        """Run all registered collection modules."""
        for name, module in self.modules.items():
            print(f"[*] Running module: {name}")
            try:
                result = module.collect()
                self.results.append(result)
                self._persist_result(result)
            except Exception as e:
                print(f"[!] Error in module {name}: {e}")
                result = CollectionResult(name)
                result.add_error(str(e))
                self.results.append(result)

        return self.results

    def collect_module(self, module_name: str) -> CollectionResult:
        """Run a specific collection module."""
        if module_name not in self.modules:
            raise ValueError(f"Module {module_name} not registered")

        print(f"[*] Running module: {module_name}")
        result = self.modules[module_name].collect()
        self.results.append(result)
        self._persist_result(result)
        return result

    def collect_memory(self) -> CollectionResult:
        return self.collect_module("memory") if "memory" in self.modules else CollectionResult("memory")

    def collect_network(self) -> CollectionResult:
        return self.collect_module("network") if "network" in self.modules else CollectionResult("network")

    def collect_processes(self) -> CollectionResult:
        return self.collect_module("process") if "process" in self.modules else CollectionResult("process")

    def generate_report(self, output_path: str = "collection_report.json") -> str:
        report = {
            "metadata": {
                "system": self.system_info,
                "collected_at": datetime.now(timezone.utc).isoformat(),
                "tool": "volatile-collector v1.0.0",
                "total_modules": len(self.results),
            },
            "results": [r.to_dict() for r in self.results],
            "summary": {
                "successful": sum(1 for r in self.results if not r.errors),
                "failed": sum(1 for r in self.results if r.errors),
            },
        }

        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, default=str)

        return output_path

    def _persist_result(self, result: CollectionResult):
        filename = f"{result.module_name}_{int(time.time())}.json"
        filepath = self.output_dir / filename
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(result.to_dict(), f, indent=2, default=str)

    def _get_system_info(self) -> Dict:
        return {
            "platform": platform.platform(),
            "system": platform.system(),
            "release": platform.release(),
            "version": platform.version(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "python_version": platform.python_version(),
            "hostname": platform.node(),
        }


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Volatile Data Collector")
    parser.add_argument("command", choices=["collect", "report"])
    parser.add_argument("--module", help="Specific module to run")
    parser.add_argument("--all", action="store_true", help="Run all modules")
    parser.add_argument("--output", default="./evidence", help="Output directory")
    parser.add_argument("--report", default="collection_report.json", help="Report output path")
    args = parser.parse_args()

    collector = VolatileCollector(output_dir=args.output)

    from src.modules.memory import MemoryCollector
    from src.modules.network import NetworkCollector
    from src.modules.process import ProcessCollector

    collector.register_module("memory", MemoryCollector())
    collector.register_module("network", NetworkCollector())
    collector.register_module("process", ProcessCollector())

    if args.command == "collect":
        if args.all or args.module is None:
            collector.collect_all()
        else:
            collector.collect_module(args.module)

    report_path = collector.generate_report(args.report)
    print(f"[+] Report generated: {report_path}")


if __name__ == "__main__":
    main()
