"""
IP Access Manager
------------------
A command-line utility to manage enterprise IP allowlists and blocked IP
addresses stored in a single structured JSON configuration file.

For every run it:
  * validates each entry as a proper IPv4 address,
  * removes any allowed IP that also appears on the blocked list,
  * takes a timestamped backup before modifying anything,
  * records every change in an append-only audit log,
  * supports a --dry-run preview that changes nothing on disk.

Storage format (JSON):
    {
        "allowed": ["192.168.1.10", "10.0.0.1", ...],
        "blocked": ["8.8.8.8", ...]
    }
"""

import ipaddress
import argparse
import shutil
import os
import json
from datetime import datetime

LOG_FILE = "log.txt"
BACKUP_DIR = "backups"


# --------------------------------------------------------------------------- #
# Modular exception handling: domain-specific errors instead of a catch-all.
# --------------------------------------------------------------------------- #
class IPManagerError(Exception):
    """Base class for all IP Access Manager errors."""


class ConfigError(IPManagerError):
    """Raised when the JSON config is missing, unreadable, or malformed."""


# --------------------------------------------------------------------------- #
# IPv4 validation
# --------------------------------------------------------------------------- #
def is_valid_ipv4(ip):
    """Return True only if `ip` is a syntactically valid IPv4 address."""
    try:
        return isinstance(ipaddress.ip_address(ip), ipaddress.IPv4Address)
    except ValueError:
        return False


# --------------------------------------------------------------------------- #
# Audit logging
# --------------------------------------------------------------------------- #
def write_log(message, ip):
    """Append a timestamped audit entry for a single IP event."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_FILE, "a") as log:
        log.write(f"{timestamp} {message}: {ip}\n")


# --------------------------------------------------------------------------- #
# Structured file handling (JSON load / save)
# --------------------------------------------------------------------------- #
def load_config(path):
    """Load and validate the JSON config, returning a dict with both lists."""
    try:
        with open(path, "r") as f:
            data = json.load(f)
    except FileNotFoundError:
        raise ConfigError(f"Config file not found: {path}")
    except json.JSONDecodeError as e:
        raise ConfigError(f"Invalid JSON in {path}: {e}")

    if not isinstance(data, dict):
        raise ConfigError("Config root must be a JSON object with 'allowed'/'blocked' lists.")

    # Tolerate missing keys so a fresh config still works.
    data.setdefault("allowed", [])
    data.setdefault("blocked", [])
    return data


def save_config(path, data):
    """Write the config back to disk as pretty-printed JSON."""
    try:
        with open(path, "w") as f:
            json.dump(data, f, indent=4)
    except PermissionError:
        raise ConfigError(f"No permission to write config: {path}")


# --------------------------------------------------------------------------- #
# Automated backup
# --------------------------------------------------------------------------- #
def backup_config(path, verbose=False):
    """Copy the config into backups/ with a timestamped name before editing."""
    os.makedirs(BACKUP_DIR, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    destination = os.path.join(BACKUP_DIR, f"backup_config_{timestamp}.json")
    shutil.copy(path, destination)
    if verbose:
        print(f"[+] Backup created: {destination}")
    return destination


# --------------------------------------------------------------------------- #
# Core processing
# --------------------------------------------------------------------------- #
def clean_lists(data, dry_run=False, verbose=False):
    """
    Validate both lists and remove blocked/invalid IPs from the allow list.
    Returns (updated_data, stats).
    """
    stats = {"invalid": 0, "removed": 0, "remaining": 0}

    # 1) Keep only valid IPv4 addresses on the blocked list.
    valid_blocked = set()
    for ip in data["blocked"]:
        if is_valid_ipv4(ip):
            valid_blocked.add(ip)
        else:
            stats["invalid"] += 1
            if not dry_run:
                write_log("Invalid IP in blocked list", ip)
            if verbose:
                action = "Would remove" if dry_run else "Removed"
                print(f"[-] {action} invalid blocked IP: {ip}")

    # 2) Build a fresh, cleaned allow list (safer than editing while looping).
    cleaned_allowed = []
    for ip in data["allowed"]:
        if not is_valid_ipv4(ip):
            stats["invalid"] += 1
            if not dry_run:
                write_log("Invalid IP in allow list", ip)
            if verbose:
                action = "Would remove" if dry_run else "Removed"
                print(f"[-] {action} invalid allowed IP: {ip}")
        elif ip in valid_blocked:
            stats["removed"] += 1
            if not dry_run:
                write_log("Removed blocked IP from allow list", ip)
            if verbose:
                action = "Would remove" if dry_run else "Removed"
                print(f"[-] {action} blocked IP: {ip}")
        else:
            cleaned_allowed.append(ip)

    data["allowed"] = cleaned_allowed
    data["blocked"] = sorted(valid_blocked)
    stats["remaining"] = len(cleaned_allowed)
    return data, stats


def print_summary(dry_run, initial_allowed, initial_blocked, stats, backup_made):
    """Print the end-of-run summary table."""
    print("\n================= Summary =================")
    print(f"Dry Run               : {'Yes' if dry_run else 'No'}")
    print(f"Initial allowed IPs   : {initial_allowed}")
    print(f"Initial blocked IPs   : {initial_blocked}")
    print(f"Invalid IPs           : {stats['invalid']}")
    print(f"Removed (blocked) IPs : {stats['removed']}")
    print(f"Remaining allowed IPs : {stats['remaining']}")
    print(f"Files Modified        : {'No' if dry_run else 'Yes'}")
    print(f"Backup created        : {'Yes' if backup_made else 'No'}")
    print(f"Log file updated      : {'No' if dry_run else LOG_FILE}")
    print()


# --------------------------------------------------------------------------- #
# CLI entry point
# --------------------------------------------------------------------------- #
def main():
    parser = argparse.ArgumentParser(
        description="Manage enterprise IP allowlists and blocked IPs (JSON config)."
    )
    parser.add_argument("config_file", help="Path to the JSON config with 'allowed' and 'blocked' lists")
    parser.add_argument("-v", "--verbose", action="store_true", help="Print detailed per-IP actions")
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without writing to disk")
    args = parser.parse_args()

    try:
        data = load_config(args.config_file)
        initial_allowed = len(data["allowed"])
        initial_blocked = len(data["blocked"])

        backup_made = False
        if not args.dry_run:
            backup_config(args.config_file, args.verbose)
            backup_made = True

        data, stats = clean_lists(data, args.dry_run, args.verbose)

        if not args.dry_run:
            save_config(args.config_file, data)
            if args.verbose:
                print("[+] Updated config written to file.")
        else:
            print("\n[DRY RUN] No files were modified.")
            print("[DRY RUN] Preview of updated config:")
            print(json.dumps(data, indent=4))

        print_summary(args.dry_run, initial_allowed, initial_blocked, stats, backup_made)

    except ConfigError as e:
        print(f"[!] Configuration error: {e}")
        return 1
    except IPManagerError as e:
        print(f"[!] IP Access Manager error: {e}")
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
