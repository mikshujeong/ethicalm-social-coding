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
    """TODO (Lee, feature/display-menu): Print (label, value) rows as a table."""
    print(title)
    for label, value in rows:
        print(f"  {label}: {value}")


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
    """
    Call an ipify endpoint and return the public IP as a string.
    Returns None if the request fails (e.g. no IPv6 connectivity).
    """
    try:
        response = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        response.raise_for_status()
        return response.json().get("ip")
    except (requests.exceptions.RequestException, ValueError):
        return None


def get_ip_details(ip):
    """
    Look up geolocation/ISP/ASN details for an IP using ipapi.co.
    Returns a dict on success, or None on failure (prints the reason).
    """
    try:
        response = requests.get(DETAILS_URL.format(ip=ip), headers=HEADERS,
                                timeout=TIMEOUT)
        if response.status_code == 429:
            print_error("API rate limit reached. Please wait and try again.")
            return None
        response.raise_for_status()
        data = response.json()
    except ValueError:
        print_error("The details API returned an unreadable response.")
        return None
    except requests.exceptions.RequestException as err:
        print_error(f"Could not reach the details API: {err}")
        return None

    # ipapi.co returns {"error": true, "reason": "..."} for private/invalid IPs
    if data.get("error"):
        print_error(f"API could not look up {ip}: {data.get('reason', 'Unknown')}")
        return None
    return data


# ---------------------------------------------------------------------------
# Offline analysis (no internet needed)
# ---------------------------------------------------------------------------
def ipv4_class(first_octet):
    """Return the classful network class of an IPv4 address."""
    if first_octet < 128:
        return "A"
    if first_octet < 192:
        return "B"
    if first_octet < 224:
        return "C"
    if first_octet < 240:
        return "D (Multicast)"
    return "E (Experimental)"


# 100.64.0.0/10 is "shared address space" used by ISPs for Carrier-Grade NAT
CGNAT_NETWORK = ipaddress.ip_network("100.64.0.0/10")


def ip_scope(ip):
    """Describe what kind of address this is (public, private, loopback...)."""
    if ip.is_unspecified:
        return "Unspecified (0.0.0.0 / ::)"
    if ip.is_loopback:
        return "Loopback"
    if ip.is_link_local:
        return "Link-local"
    if ip.is_multicast:
        return "Multicast"
    if ip.version == 4 and ip in CGNAT_NETWORK:
        return "Shared / CGNAT (ISP-level NAT)"
    if ip.is_private:
        return "Private (not routable on the internet)"
    if ip.is_reserved:
        return "Reserved"
    if ip.is_global:
        return "Public (globally routable)"
    return "Other / special-purpose"


def analyze_ip(ip_text):
    """
    Analyze an IP address locally using Python's ipaddress module.
    Returns a list of (label, value) rows. Raises ValueError if invalid.
    """
    ip = ipaddress.ip_address(ip_text.strip())
    rows = [("Address", str(ip)), ("Version", f"IPv{ip.version}")]

    if ip.version == 4:
        octets = str(ip).split(".")
        rows.append(("Class", ipv4_class(int(octets[0]))))
        rows.append(("Binary", ".".join(f"{int(o):08b}" for o in octets)))
    else:
        rows.append(("Expanded", ip.exploded))
        rows.append(("Compressed", ip.compressed))

    rows.append(("Scope", ip_scope(ip)))
    return rows


# ---------------------------------------------------------------------------
# Menu actions
# ---------------------------------------------------------------------------
def details_to_rows(data):
    """TODO (Lee, feature/display-menu): Convert an ipapi.co response into display rows."""
    return list(data.items())


def show_my_ip():
    """TODO (Lee, feature/display-menu): Feature 1: show this computer's public IPv4/IPv6 and details."""
    print("Not implemented yet.")


def lookup_other_ip():
    """TODO (Lee, feature/display-menu): Feature 2: look up details for any public IP."""
    print("Not implemented yet.")


def analyze_offline():
    """Feature 3: analyze an address without using the internet."""
    ip_text = input("Enter an IPv4 or IPv6 address: ")
    try:
        print_table("IP Address Analysis", analyze_ip(ip_text))
    except ValueError:
        print_error(f"'{ip_text.strip()}' is not a valid IP address.")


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