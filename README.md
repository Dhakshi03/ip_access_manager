![Python](https://img.shields.io/badge/Python-3.8%2B-blue)
![License](https://img.shields.io/badge/License-MIT-green)

# IP Access Manager

A Python-based cybersecurity automation tool for managing enterprise IP **allowlists** and **blocked IP addresses**. Both lists live in a single structured **JSON** configuration file. The tool validates IPv4 addresses, removes blocked and invalid IPs from the allowlist, generates audit logs, creates timestamped backups, and supports verbose and dry-run execution.

## Overview

In security-sensitive environments such as healthcare or enterprise networks, access to restricted resources must be carefully controlled. This project automates the maintenance of an IP allowlist: it removes any address that appears on the blocked list or that fails IPv4 validation, while keeping a full audit trail and recoverable backups.

The tool is organised into small, single-responsibility functions with dedicated exception types, following secure scripting practices common in security operations and system administration.

## Features

* Manage an allowlist **and** a blocklist together in one JSON file
* Validate IPv4 addresses (invalid entries are logged and removed)
* Remove blocked IPs from the allowlist automatically
* Generate timestamped audit logs
* Create timestamped backups before any modification
* Verbose mode for detailed, per-IP execution output
* Dry-run mode to preview changes without writing to disk
* Execution summary after every run
* Command-line interface using `argparse`
* Modular design with dedicated exception handling (`IPManagerError`, `ConfigError`)

## Project Structure

```text
ip_access_manager/
│
├── ip_access_manager.py     # Main script (modular functions + custom exceptions)
├── ip_config.json           # Structured config: { "allowed": [...], "blocked": [...] }
├── README.md
├── LICENSE
├── .gitignore
├── log.txt                  # Generated during execution (audit log)
└── backups/                 # Generated during execution (timestamped backups)
```

## Requirements

* Python 3.8 or higher

No external dependencies are required. The project uses only Python's standard library (`ipaddress`, `argparse`, `shutil`, `os`, `json`, `datetime`).

## Configuration File

All data lives in one JSON file with two arrays:

```json
{
    "allowed": [
        "192.168.1.10",
        "10.0.0.1",
        "172.16.0.5"
    ],
    "blocked": [
        "8.8.8.8",
        "192.168.1.20"
    ]
}
```

* **allowed** — IP addresses currently permitted to access restricted resources.
* **blocked** — IP addresses that must never remain on the allowlist.

## Usage

### Normal Execution

```bash
python ip_access_manager.py ip_config.json
```

### Verbose Mode

Displays detailed, per-IP execution information.

```bash
python ip_access_manager.py ip_config.json -v
```

### Dry Run Mode

Previews all changes without modifying any files.

```bash
python ip_access_manager.py ip_config.json --dry-run
```

### Verbose + Dry Run

```bash
python ip_access_manager.py ip_config.json -v --dry-run
```

## How It Works

1. **Load** the JSON config (raises a clear `ConfigError` if the file is missing or malformed).
2. **Back up** the config to `backups/` with a timestamped filename (skipped on dry-run).
3. **Validate** every entry on both lists; invalid IPv4 addresses are logged and dropped.
4. **Clean** the allowlist by removing any IP that appears on the blocked list.
5. **Save** the updated JSON back to disk (skipped on dry-run).
6. **Log** every change to `log.txt` and print a summary report.

## Sample Output

```text
================= Summary =================
Dry Run               : No
Initial allowed IPs   : 14
Initial blocked IPs   : 6
Invalid IPs           : 4
Removed (blocked) IPs : 4
Remaining allowed IPs : 8
Files Modified        : Yes
Backup created        : Yes
Log file updated      : log.txt
```

A full end-to-end transcript (dry-run followed by a real run) is available in
[`Sample_Run_Windows_PowerShell.txt`](Sample_Run_Windows_PowerShell.txt).

## Audit Logging

All modifications and validation failures are recorded in `log.txt` with timestamps:

```text
2026-08-15 12:22:07 Removed blocked IP from allow list: 8.8.8.8
2026-08-15 12:22:07 Invalid IP in allow list: abc.def.ghi.jkl
```

## Backup System

Before modifying anything, the tool automatically creates a timestamped backup of the config:

```text
backups/
└── backup_config_20260815_122207.json
```

This ensures recoverability and preserves historical records.

## Design Notes

* **Modular functions** — validation, logging, loading/saving, backup, core processing, and the CLI are separated into individual functions.
* **Custom exceptions** — `IPManagerError` (base) and `ConfigError` give clear, domain-specific error messages instead of a generic crash. Low-level failures (`FileNotFoundError`, `JSONDecodeError`, `PermissionError`) are caught and re-raised as a `ConfigError`.
* **Safe file handling** — all file access uses context managers; the allowlist is rebuilt into a fresh list rather than mutated mid-iteration.

## Future Enhancements

* Support CIDR ranges instead of only exact IPs
* Store metadata per entry (added-by, reason, timestamp)
* Export logs in CSV format
* Firewall / API integration

## Author

Dhakshitha Deivanai

B.Tech CSE (Cyber Security)

## License

This project is licensed under the MIT License.
