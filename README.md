# Volatile Collector

[![Python 3.9+](https://img.shields.io/badge/Python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Build Status](https://img.shields.io/badge/build-passing-brightgreen)]()
[![OS](https://img.shields.io/badge/OS-Linux%20%7C%20Windows-lightgrey)]()

A volatile data acquisition toolkit for capturing memory, network, and process information from live systems during incident response.

## Architecture

```
volatile-collector/
├── src/
│   ├── collector/       # Core collection engine
│   ├── modules/
│   │   ├── memory.py    # Memory acquisition
│   │   ├── network.py   # Network state capture
│   │   └── process.py   # Process listing and analysis
│   ├── formats/         # Output formatters (JSON, CSV, binary)
│   └── cli.py           # Command-line interface
├── tests/
├── README.md
├── requirements.txt
├── Dockerfile
└── setup.py
```

## Features

- **Memory Acquisition**: Capture full system memory dumps and process memory
- **Network State**: Capture connections, routing tables, ARP cache, DNS cache
- **Process Enumeration**: Full process listing with command lines, environment variables
- **File System State**: Open files, locked files, recently modified files
- **Registry Collection**: Windows registry hive collection (Windows only)
- **Integrity Hashing**: SHA-256 hashing for all collected artifacts
- **Multiple Output Formats**: JSON, CSV, and raw binary output
- **Stealth Mode**: Minimize forensic footprint during collection

## Volatile Data Concepts

### What is Volatile Data?

Volatile data is information stored in temporary storage media that is lost when a system is powered off or rebooted. This includes:

- **Memory contents**: Running processes, loaded modules, encryption keys
- **Network state**: Active connections, open ports, routing tables
- **Process state**: Running processes, threads, handles, loaded DLLs
- **User sessions**: Logged-in users, authentication tokens

### Why Collect Volatile Data First?

In incident response, volatile data must be collected before non-volatile data because:

1. It's lost on reboot/power loss
2. It contains evidence of active compromises
3. Memory may contain encryption keys, passwords, malware
4. Network connections reveal C2 communication
5. Process lists show active malware

### Collection Order (SANS Institute)

```
1. System date/time
2. Network connections, ARP cache, routing tables
3. Running processes
4. Open files / handles
5. Memory dump
6. Registry hives
7. Disk image
```

### Volatility Levels

| Level | Data Type | Duration | Example |
|-------|-----------|----------|---------|
| **Most Volatile** | CPU registers, cache | Nanoseconds | Cache contents |
| **High** | Memory (RAM) | Until power off | Running processes |
| **Medium** | Network state | Until reboot | TCP connections |
| **Low** | Temporary files | Days/weeks | Temp files, logs |
| **Non-Volatile** | Disk storage | Permanent | Files, registry |

## Installation

```bash
git clone https://github.com/janderik/volatile-collector.git
cd volatile-collector
pip install -r requirements.txt
pip install -e .
```

## Usage

### Full Collection

```bash
volatile-collector collect --all --output ./evidence
```

### Targeted Collection

```bash
# Memory only
volatile-collector collect --module memory --output ./evidence

# Network state
volatile-collector collect --module network --output ./evidence

# Process listing
volatile-collector collect --module process --output ./evidence
```

### Python API

```python
from src.collector.engine import VolatileCollector

collector = VolatileCollector(output_dir="./evidence")
collector.collect_memory()
collector.collect_network()
collector.collect_processes()
collector.generate_report("collection_report.json")
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Open a Pull Request

## License

MIT License - see [LICENSE](LICENSE) for details.

## Disclaimer

This tool is for authorized incident responders and forensic investigators only. Always ensure proper authorization before performing volatile data collection.
