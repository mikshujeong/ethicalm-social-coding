import ipaddress
import json
import os
from datetime import datetime

import requests
import bulk_lookup
import fallback_api
import reverse_dns
import subnet_calc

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
            data = get_details_safe(ip)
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

    data = get_details_safe(ip_text)
    if data:
        print_table(f"Details for {ip_text}", details_to_rows(data))
        last_result = {"timestamp": datetime.now().isoformat(),
                       "lookup": data}


def analyze_offline():
    """Feature 3: analyze an address without using the internet."""
    ip_text = input("Enter an IPv4 or IPv6 address: ")
    try:
        print_table("IP Address Analysis", analyze_ip(ip_text))
    except ValueError:
        print_error(f"'{ip_text.strip()}' is not a valid IP address.")


def save_report():
    """Feature 4: save the last result to a timestamped JSON file."""
    if not last_result:
        print_error("Nothing to save yet. Run option 1 or 2 first.")
        return
    filename = f"ip_report_{datetime.now():%Y%m%d_%H%M%S}.json"
    try:
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(last_result, f, indent=4)
    except OSError as err:
        print_error(f"Could not save the report: {err}")
        return
    print_success(f"Report saved to {filename}")


# ---------------------------------------------------------------------------
# Main program
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Project Activity 4 features
# ---------------------------------------------------------------------------

def get_details_safe(ip):
    """ipapi.co first; if it fails (e.g. rate limited), use the backup APIs."""
    return fallback_api.get_details_with_fallback(ip, get_ip_details)


def subnet_calculator_menu():
    """Feature 5: subnet calculator (offline)."""
    global last_result
    cidr = input("Enter an address with prefix (e.g. 192.168.1.0/24): ").strip()
    try:
        info = subnet_calc.calculate_subnet(cidr)
    except ValueError as err:
        print(YELLOW + f"Invalid input: {err}" + RESET)
        return
    print_table("Subnet Calculator", subnet_calc.subnet_rows(info))
    last_result = {"timestamp": datetime.now().isoformat(), "subnet": info}


def reverse_dns_menu():
    """Feature 7: reverse DNS lookup."""
    global last_result
    ip = input("Enter an IPv4 or IPv6 address: ").strip()
    try:
        info = reverse_dns.reverse_lookup(ip)
    except ValueError:
        print(YELLOW + f"'{ip}' is not a valid IP address." + RESET)
        return
    print_table("Reverse DNS Lookup", reverse_dns.reverse_dns_rows(info))
    last_result = {"timestamp": datetime.now().isoformat(), "reverse_dns": info}


def bulk_lookup_menu():
    """Feature 8: look up every IP in a text file and save a CSV."""
    path = input("Path of the text file (one IP per line) [sample_ips.txt]: ").strip()
    path = path or "sample_ips.txt"
    try:
        ips = bulk_lookup.read_ip_list(path)
    except OSError:
        print(YELLOW + f"Could not open '{path}'." + RESET)
        return
    if not ips:
        print(YELLOW + "The file has no IP addresses." + RESET)
        return
    print(f"\nLooking up {len(ips)} address(es)...")
    rows = bulk_lookup.bulk_lookup(ips, get_details_safe)
    print_table("Bulk Lookup Summary", list(bulk_lookup.summarize(rows).items()))
    print(f"Results saved to {bulk_lookup.export_csv(rows)}")


MENU = {
    "1": ("Show my public IP information", show_my_ip),
    "2": ("Look up another IP address", lookup_other_ip),
    "3": ("Analyze an IP address (offline)", analyze_offline),
    "4": ("Save last result to a JSON file", save_report),
    "5": ("Subnet calculator (offline)", subnet_calculator_menu),
    "6": ("Reverse DNS lookup", reverse_dns_menu),
    "7": ("Bulk lookup from a file (CSV export)", bulk_lookup_menu),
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
            print_error("Invalid choice. Please enter 0-7.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        # Exit cleanly on Ctrl+C / Ctrl+D instead of showing a traceback
        print("\nGoodbye!")