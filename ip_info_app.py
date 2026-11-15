import ipaddress
import json
import os
from datetime import datetime

import requests

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
IPV4_URL = "https://api.ipify.org?format=json"
IPV6_URL = "https://api6.ipify.org?format=json"
DETAILS_URL = "https://ipapi.co/{ip}/json/"
TIMEOUT = 5  # seconds to wait for an API response
HEADERS = {"User-Agent": "DEVASC-IP-Info-App/1.0"}  # some APIs block blank agents

# Fields to display from the ipapi.co response: (label shown to user, JSON key)
DETAIL_FIELDS = [
    ("IP Address", "ip"),
    ("City", "city"),
    ("Region", "region"),
    ("Country", "country_name"),
    ("Country Code", "country_code"),
    ("Postal Code", "postal"),
    ("Latitude", "latitude"),
    ("Longitude", "longitude"),
    ("Timezone", "timezone"),
    ("UTC Offset", "utc_offset"),
    ("ISP / Organization", "org"),
    ("ASN", "asn"),
    ("Currency", "currency"),
]

# ANSI color codes for terminal output
RESET = "\033[0m"
BOLD = "\033[1m"
RED = "\033[91m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
CYAN = "\033[96m"

# Enables ANSI colors in the Windows 10+ command prompt
if os.name == "nt":
    os.system("")

# Holds the most recent result so the user can save it to a file
last_result = {}


# ---------------------------------------------------------------------------
# Display helpers
# ---------------------------------------------------------------------------
def print_table(title, rows):
    """Print a list of (label, value) pairs as a bordered two-column table."""
    label_w = max(len(str(label)) for label, _ in rows)
    value_w = max(len(str(value)) for _, value in rows)
    border = "+" + "-" * (label_w + 2) + "+" + "-" * (value_w + 2) + "+"

    print()
    print(CYAN + BOLD + title + RESET)
    print(border)
    for label, value in rows:
        print(f"| {YELLOW}{str(label):<{label_w}}{RESET} | {str(value):<{value_w}} |")
    print(border)

def print_error(message):
    """Print an error message in red."""
    print(f"{RED}[ERROR] {message}{RESET}")


def print_success(message):
    """Print a success message in green."""
    print(f"{GREEN}[OK] {message}{RESET}")


# ---------------------------------------------------------------------------
# API functions
# ---------------------------------------------------------------------------
def get_public_ip(url):
    """TODO (Chong, feature/api-integration): Call an ipify endpoint and return the public IP, or None."""
    return None


def get_ip_details(ip):
    """TODO (Chong, feature/api-integration): Return ipapi.co details for an IP as a dict, or None."""
    return None


# ---------------------------------------------------------------------------
# Offline analysis (no internet needed)
# ---------------------------------------------------------------------------
def ipv4_class(first_octet):
    """TODO (Madrid, feature/offline-analysis): Return the classful network class of an IPv4 address."""
    return "?"


def ip_scope(ip):
    """TODO (Madrid, feature/offline-analysis): Describe what kind of address this is."""
    return "Unknown"


def analyze_ip(ip_text):
    """TODO (Madrid, feature/offline-analysis): Analyze an IP locally; return (label, value) rows."""
    return [("Address", ip_text.strip())]


# ---------------------------------------------------------------------------
# Menu actions
# ---------------------------------------------------------------------------
def details_to_rows(data):
    """Convert an ipapi.co response into display rows, plus a map link."""
    rows = []
    for label, key in DETAIL_FIELDS:
        value = data.get(key)
        # Check for None/"" instead of using "or", so a value of 0 still shows
        rows.append((label, "N/A" if value in (None, "") else value))
    lat, lon = data.get("latitude"), data.get("longitude")
    if lat is not None and lon is not None:
        rows.append(("Map Link", f"https://www.google.com/maps?q={lat},{lon}"))
    return rows


def show_my_ip():
    """Feature 1: show this computer's public IPv4/IPv6 and their details."""
    global last_result
    print("\nFetching your public IP addresses...")
    ipv4 = get_public_ip(IPV4_URL)
    ipv6 = get_public_ip(IPV6_URL)

    print_table("Your Public IP Addresses", [
        ("IPv4", ipv4 or "Not available"),
        ("IPv6", ipv6 or "Not available (network may not support IPv6)"),
    ])

    last_result = {"timestamp": datetime.now().isoformat(),
                   "ipv4": ipv4, "ipv6": ipv6}

    # Look up details for whichever address(es) we found
    for label, ip in (("IPv4", ipv4), ("IPv6", ipv6)):
        if ip:
            data = get_ip_details(ip)
            if data:
                print_table(f"{label} Details", details_to_rows(data))
                last_result[f"{label.lower()}_details"] = data


def lookup_other_ip():
    """Feature 2: look up details for any public IP the user enters."""
    global last_result
    ip_text = input("Enter an IPv4 or IPv6 address: ").strip()
    try:
        ip = ipaddress.ip_address(ip_text)  # validate before calling the API
    except ValueError:
        print_error(f"'{ip_text}' is not a valid IP address.")
        return
    if not ip.is_global:
        # Private/loopback/etc. addresses have no public location data
        print_error(f"{ip_text} is not a public address ({ip_scope(ip)}). "
                    "Use option 3 to analyze it offline.")
        return

    data = get_ip_details(ip_text)
    if data:
        print_table(f"Details for {ip_text}", details_to_rows(data))
        last_result = {"timestamp": datetime.now().isoformat(),
                       "lookup": data}


def analyze_offline():
    """TODO (Madrid, feature/offline-analysis): Feature 3: analyze an address without internet."""
    print("Not implemented yet.")


def save_report():
    """TODO (Madrid, feature/report-tests-docs): Feature 4: save the last result to a JSON file."""
    print("Not implemented yet.")


# ---------------------------------------------------------------------------
# Main program
# ---------------------------------------------------------------------------
MENU = {
    "1": ("Show my public IP information", show_my_ip),
    "2": ("Look up another IP address", lookup_other_ip),
    "3": ("Analyze an IP address (offline)", analyze_offline),
    "4": ("Save last result to a JSON file", save_report),
}


def main():
    """Display the menu and run the selected option until the user quits."""
    print(CYAN + BOLD + "\n=== IPv4/IPv6 Address Information Tool ===" + RESET)
    while True:
        print()
        for key, (description, _) in MENU.items():
            print(f"  {key}. {description}")
        print("  0. Exit")
        choice = input("Select an option: ").strip()

        if choice == "0":
            print("Goodbye!")
            break
        if choice in MENU:
            MENU[choice][1]()
        else:
            print_error("Invalid choice. Please enter 0-4.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        # Exit cleanly on Ctrl+C / Ctrl+D instead of showing a traceback
        print("\nGoodbye!")