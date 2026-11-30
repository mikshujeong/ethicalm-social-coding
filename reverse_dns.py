"""Feature 7: Reverse DNS lookup."""
import ipaddress
import socket


def reverse_lookup(ip, resolver=socket.gethostbyaddr):
    address = ipaddress.ip_address(ip.strip())   
    result = {
        "ip": str(address),
        "version": address.version,
        "ptr_query": address.reverse_pointer,
        "hostname": None,
        "aliases": [],
        "error": None,
    }

    if address.is_private or address.is_loopback or address.is_link_local:
        result["note"] = "Private/local address: public DNS usually has no PTR record"

    try:
        hostname, aliases, _ = resolver(str(address))
        result["hostname"] = hostname
        result["aliases"] = list(aliases)
    except socket.herror:
        result["error"] = "No PTR record found for this address"
    except (socket.gaierror, socket.timeout, OSError):
        result["error"] = "DNS lookup failed (check your internet connection)"
    return result


def reverse_dns_rows(info):
    rows = [
        ("IP address", info["ip"]),
        ("IP version", f"IPv{info['version']}"),
        ("PTR query", info["ptr_query"]),
        ("Hostname", info["hostname"] or info["error"]),
    ]
    if info["aliases"]:
        rows.append(("Aliases", ", ".join(info["aliases"])))
    if info.get("note"):
        rows.append(("Note", info["note"]))
    return rows