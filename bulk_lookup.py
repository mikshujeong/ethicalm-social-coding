"""Feature 8: Bulk IP lookup from a text file, exported to CSV.

Owner: Lee (branch: feature/bulk-lookup)

Reads a text file with one IP address per line (blank lines and lines
starting with # are ignored), looks each one up, and writes the results to
a CSV file that opens in Excel or Google Sheets. Invalid and private
addresses are reported in the CSV without calling the API, which saves
the free API quota.
"""

import csv
import ipaddress
from datetime import datetime

CSV_FIELDS = ["ip", "status", "city", "region", "country_name",
              "country_code", "org", "asn", "source"]


def read_ip_list(path):
    """Return the IP strings in a text file, skipping blanks and # comments."""
    ips = []
    with open(path, encoding="utf-8") as file:
        for line in file:
            entry = line.split("#", 1)[0].strip()
            if entry:
                ips.append(entry)
    return ips


def classify(ip):
    """Return 'ok', 'invalid' or 'private' for an IP string."""
    try:
        address = ipaddress.ip_address(ip)
    except ValueError:
        return "invalid"
    if not address.is_global:
        return "private"
    return "ok"


def bulk_lookup(ips, lookup_func):
    """Look up every IP and return a list of row dicts (keys = CSV_FIELDS).

    `lookup_func(ip)` must return an ipapi.co-style dict or None. Duplicate
    IPs are looked up only once.
    """
    rows, seen = [], set()
    for ip in ips:
        if ip in seen:
            continue
        seen.add(ip)
        row = dict.fromkeys(CSV_FIELDS, "")
        row["ip"] = ip
        status = classify(ip)
        if status == "invalid":
            row["status"] = "Invalid IP address"
        elif status == "private":
            row["status"] = "Private/reserved (not looked up)"
        else:
            data = lookup_func(ip)
            if data:
                row["status"] = "OK"
                for key in CSV_FIELDS[2:]:
                    value = data.get(key)
                    row[key] = "" if value is None else value
            else:
                row["status"] = "Lookup failed"
        rows.append(row)
    return rows


def export_csv(rows, path=None):
    """Write rows to a CSV file and return its file name."""
    if path is None:
        path = f"bulk_lookup_{datetime.now():%Y%m%d_%H%M%S}.csv"
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    return path


def summarize(rows):
    """Count results by status, for the on-screen summary table."""
    counts = {}
    for row in rows:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    return counts
