"""Process Enumeration Module - Capture running process information."""

import os
import platform
from typing import Any, Dict, List

from src.collector import CollectionResult


class ProcessCollector:
    """Collects volatile process data from the system."""

    def __init__(self):
        self.system = platform.system()

    def collect(self) -> CollectionResult:
        result = CollectionResult("process")

        self._collect_process_list(result)
        self._collect_open_files(result)

        return result

    def _collect_process_list(self, result: CollectionResult):
        """Collect full process listing."""
        processes = []

        try:
            import psutil
            for proc in psutil.process_iter(["pid", "name", "ppid", "status", "username",
                                              "cpu_percent", "memory_info", "create_time",
                                              "cmdline", "cwd", "exe"]):
                try:
                    info = proc.info
                    process = {
                        "pid": info["pid"],
                        "name": info["name"],
                        "ppid": info["ppid"],
                        "status": info["status"],
                        "username": info["username"],
                        "cpu_percent": info["cpu_percent"],
                        "memory_rss": info["memory_info"].rss if info["memory_info"] else 0,
                        "memory_vms": info["memory_info"].vms if info["memory_info"] else 0,
                        "create_time": info["create_time"],
                        "cmdline": " ".join(info["cmdline"]) if info["cmdline"] else "",
                        "cwd": info["cwd"],
                        "exe": info["exe"],
                    }
                    processes.append(process)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
        except ImportError:
            processes = self._collect_processes_fallback()

        result.set_data("processes", processes)
        result.set_data("process_count", len(processes))

    def _collect_processes_fallback(self) -> List[Dict]:
        """Fallback process collection without psutil."""
        processes = []

        if self.system == "Linux":
            try:
                for pid_dir in os.listdir("/proc"):
                    if pid_dir.isdigit():
                        pid = int(pid_dir)
                        proc_info = {"pid": pid}

                        try:
                            with open(f"/proc/{pid}/comm") as f:
                                proc_info["name"] = f.read().strip()
                        except (FileNotFoundError, PermissionError):
                            proc_info["name"] = "unknown"

                        try:
                            with open(f"/proc/{pid}/cmdline") as f:
                                cmdline = f.read().replace("\x00", " ").strip()
                                proc_info["cmdline"] = cmdline
                        except (FileNotFoundError, PermissionError):
                            proc_info["cmdline"] = ""

                        try:
                            with open(f"/proc/{pid}/status") as f:
                                for line in f:
                                    if line.startswith("PPid:"):
                                        proc_info["ppid"] = int(line.split()[1])
                                    elif line.startswith("State:"):
                                        proc_info["state"] = line.split(":", 1)[1].strip()
                                    elif line.startswith("Uid:"):
                                        proc_info["uid"] = line.split()[1]
                        except (FileNotFoundError, PermissionError):
                            pass

                        try:
                            with open(f"/proc/{pid}/cwd") as f:
                                proc_info["cwd"] = os.readlink(f.name)
                        except (FileNotFoundError, PermissionError, OSError):
                            pass

                        processes.append(proc_info)
            except (FileNotFoundError, PermissionError):
                pass

        elif self.system == "Windows":
            try:
                import subprocess
                output = subprocess.check_output(
                    ["tasklist", "/FO", "CSV", "/V"],
                    text=True, stderr=subprocess.DEVNULL
                )
                for line in output.strip().split("\n")[1:]:
                    parts = line.strip().split('","')
                    if len(parts) >= 5:
                        processes.append({
                            "name": parts[0].strip('"'),
                            "pid": int(parts[1].strip('"')) if parts[1].strip('"').isdigit() else 0,
                            "session": parts[2].strip('"'),
                            "mem_usage": parts[4].strip('"'),
                        })
            except Exception:
                pass

        return processes

    def _collect_open_files(self, result: CollectionResult):
        """Collect open files per process (sampling key processes)."""
        open_files = []

        try:
            import psutil
            for proc in psutil.process_iter(["pid", "name"]):
                try:
                    files = proc.open_files()
                    if files:
                        for f in files[:10]:
                            open_files.append({
                                "pid": proc.info["pid"],
                                "process": proc.info["name"],
                                "path": f.path,
                                "fd": f.fd,
                                "position": f.position,
                                "mode": f.mode,
                            })
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
        except ImportError:
            if self.system == "Linux":
                open_files = self._collect_open_files_linux()

        result.set_data("open_files", open_files[:500])

    def _collect_open_files_linux(self) -> List[Dict]:
        """Collect open files on Linux via /proc."""
        open_files = []
        try:
            for pid_dir in os.listdir("/proc"):
                if pid_dir.isdigit():
                    fd_path = f"/proc/{pid_dir}/fd"
                    try:
                        proc_name = ""
                        try:
                            with open(f"/proc/{pid_dir}/comm") as f:
                                proc_name = f.read().strip()
                        except (FileNotFoundError, PermissionError):
                            proc_name = "unknown"

                        for fd in os.listdir(fd_path)[:20]:
                            try:
                                link = os.readlink(f"{fd_path}/{fd}")
                                open_files.append({
                                    "pid": int(pid_dir),
                                    "process": proc_name,
                                    "fd": fd,
                                    "path": link,
                                })
                            except (FileNotFoundError, PermissionError, OSError):
                                continue
                    except (FileNotFoundError, PermissionError):
                        continue
        except (FileNotFoundError, PermissionError):
            pass

        return open_files[:500]
