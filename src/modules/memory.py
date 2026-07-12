"""Memory Acquisition Module - Capture system and process memory."""

import os
import platform
import struct
from typing import Any, Dict

from src.collector import CollectionResult


class MemoryCollector:
    """Collects volatile memory data from the system."""

    def __init__(self):
        self.system = platform.system()

    def collect(self) -> CollectionResult:
        result = CollectionResult("memory")

        if self.system == "Linux":
            self._collect_linux(result)
        elif self.system == "Windows":
            self._collect_windows(result)
        elif self.system == "Darwin":
            self._collect_macos(result)
        else:
            result.add_error(f"Unsupported platform: {self.system}")

        self._collect_generic_memory_info(result)
        return result

    def _collect_generic_memory_info(self, result: CollectionResult):
        """Collect general memory statistics."""
        try:
            if platform.system() == "Linux":
                meminfo = {}
                with open("/proc/meminfo") as f:
                    for line in f:
                        parts = line.split(":")
                        if len(parts) == 2:
                            key = parts[0].strip()
                            val = parts[1].strip().split()[0]
                            meminfo[key] = int(val) * 1024  # Convert to bytes

                result.set_data("meminfo", meminfo)
                result.set_data("total_memory", meminfo.get("MemTotal", 0))
                result.set_data("available_memory", meminfo.get("MemAvailable", 0))
                result.set_data("used_memory", meminfo.get("MemTotal", 0) - meminfo.get("MemAvailable", 0))

            elif platform.system() == "Windows":
                try:
                    import psutil
                    mem = psutil.virtual_memory()
                    result.set_data("total_memory", mem.total)
                    result.set_data("available_memory", mem.available)
                    result.set_data("used_memory", mem.used)
                    result.set_data("percent_used", mem.percent)
                except ImportError:
                    result.set_data("note", "psutil not installed for detailed memory info")

        except Exception as e:
            result.add_error(f"Memory info collection error: {e}")

    def _collect_linux(self, result: CollectionResult):
        """Collect Linux-specific memory data."""
        try:
            with open("/proc/meminfo") as f:
                result.set_data("raw_meminfo", f.read())

            try:
                with open("/proc/slabinfo") as f:
                    result.set_data("slabinfo", f.read()[:2000])
            except (FileNotFoundError, PermissionError):
                pass

            try:
                with open("/proc/vmstat") as f:
                    result.set_data("vmstat", f.read()[:2000])
            except (FileNotFoundError, PermissionError):
                pass

        except Exception as e:
            result.add_error(f"Linux memory collection error: {e}")

    def _collect_windows(self, result: CollectionResult):
        """Collect Windows-specific memory data."""
        result.set_data("platform", "Windows")
        try:
            import psutil
            mem = psutil.virtual_memory()
            swap = psutil.swap_memory()
            result.set_data("virtual_memory", {
                "total": mem.total,
                "available": mem.available,
                "used": mem.used,
                "free": mem.free,
                "percent": mem.percent,
            })
            result.set_data("swap_memory", {
                "total": swap.total,
                "used": swap.used,
                "free": swap.free,
                "percent": swap.percent,
            })
        except ImportError:
            result.add_error("psutil not installed - limited memory info available")

    def _collect_macos(self, result: CollectionResult):
        """Collect macOS-specific memory data."""
        try:
            import subprocess
            output = subprocess.check_output(["vm_stat"], text=True)
            result.set_data("vm_stat", output)

            output = subprocess.check_output(["sysctl", "hw.memsize"], text=True)
            result.set_data("total_physical_memory", output.strip())
        except Exception as e:
            result.add_error(f"macOS memory collection error: {e}")
