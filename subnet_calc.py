"""Feature 5: Subnet calculator (offline).

Owner: Madrid (branch: feature/subnet-calculator)

Takes an address in CIDR notation, for example 192.168.10.37/26 or
2001:db8::/64, and works out the network details a technician needs:
network and broadcast address, subnet mask, wildcard mask, usable host
range and host counts. Works for IPv4 and IPv6 with no internet access.
"""

import ipaddress


def calculate_subnet(cidr):
    """Return a dict describing the subnet that `cidr` belongs to.

    Accepts a host address with a prefix (192.168.1.77/24), in which case
    the host bits are ignored and the containing network is used.
    Raises ValueError for invalid input.
    """
    if not isinstance(cidr, str) or "/" not in cidr:
        raise ValueError("Enter an address with a prefix, e.g. 192.168.1.0/24")

    interface = ipaddress.ip_interface(cidr.strip())
    network = interface.network
    prefix = network.prefixlen
    total = network.num_addresses

    result = {
        "input": cidr.strip(),
        "version": network.version,
        "network": str(network.network_address),
        "prefix": prefix,
        "cidr": str(network),
        "netmask": str(network.netmask),
        "total_addresses": total,
    }

    if network.version == 4:
        result["wildcard"] = str(network.hostmask)
        if prefix == 32:
            # A single host route
            first = last = network.network_address
            usable = 1
            result["broadcast"] = "N/A (single host)"
        elif prefix == 31:
            # RFC 3021 point-to-point link: both addresses are usable
            first, last = network.network_address, network.broadcast_address
            usable = 2
            result["broadcast"] = "N/A (point-to-point /31)"
        else:
            first = network.network_address + 1
            last = network.broadcast_address - 1
            usable = total - 2
            result["broadcast"] = str(network.broadcast_address)
    else:
        # IPv6 has no broadcast address; every address is assignable.
        first, last = network.network_address, network.broadcast_address
        usable = total
        result["broadcast"] = "N/A (IPv6 has no broadcast)"

    result["first_host"] = str(first)
    result["last_host"] = str(last)
    result["usable_hosts"] = usable
    return result


def subnet_rows(info):
    """Turn calculate_subnet() output into (label, value) rows for print_table()."""
    rows = [
        ("Input", info["input"]),
        ("Network (CIDR)", info["cidr"]),
        ("Network address", info["network"]),
        ("Subnet mask", info["netmask"]),
    ]
    if "wildcard" in info:
        rows.append(("Wildcard mask", info["wildcard"]))
    rows += [
        ("Broadcast", info["broadcast"]),
        ("First usable host", info["first_host"]),
        ("Last usable host", info["last_host"]),
        ("Usable hosts", f"{info['usable_hosts']:,}"),
        ("Total addresses", f"{info['total_addresses']:,}"),
    ]
    return rows
