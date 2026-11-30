"""Feature 6: Backup (fallback) IP details providers.

Owner: Chong (branch: feature/fallback-api)

ipapi.co's free tier often answers HTTP 429 (rate limited). When that
happens the app now tries backup providers, ipwho.is and then ip-api.com,
and converts their answers into the same field names ipapi.co uses, so
the existing display code (DETAIL_FIELDS / details_to_rows) works unchanged.
"""

import requests

TIMEOUT = 5  # seconds


def _from_ipwhois(data):
    """Convert an ipwho.is response to ipapi.co field names."""
    if not data.get("success"):
        return None
    connection = data.get("connection") or {}
    timezone = data.get("timezone") or {}
    asn = connection.get("asn")
    return {
        "ip": data.get("ip"),
        "city": data.get("city"),
        "region": data.get("region"),
        "country_name": data.get("country"),
        "country_code": data.get("country_code"),
        "postal": data.get("postal"),
        "latitude": data.get("latitude"),
        "longitude": data.get("longitude"),
        "timezone": timezone.get("id"),
        "org": connection.get("org") or connection.get("isp"),
        "asn": f"AS{asn}" if asn else None,
    }


def _from_ipapi_com(data):
    """Convert an ip-api.com response to ipapi.co field names."""
    if data.get("status") != "success":
        return None
    as_field = data.get("as") or ""          # e.g. "AS15169 Google LLC"
    asn = as_field.split(" ")[0] if as_field.startswith("AS") else None
    return {
        "ip": data.get("query"),
        "city": data.get("city"),
        "region": data.get("regionName"),
        "country_name": data.get("country"),
        "country_code": data.get("countryCode"),
        "postal": data.get("zip"),
        "latitude": data.get("lat"),
        "longitude": data.get("lon"),
        "timezone": data.get("timezone"),
        "org": data.get("org") or data.get("isp"),
        "asn": asn,
    }


# (name, URL template, converter) in the order they are tried.
# ip-api.com's free tier only supports plain HTTP.
BACKUP_PROVIDERS = [
    ("ipwho.is", "https://ipwho.is/{ip}", _from_ipwhois),
    ("ip-api.com", "http://ip-api.com/json/{ip}", _from_ipapi_com),
]


def lookup_backup(ip, providers=None):
    """Try each backup provider in turn and return the first good result.

    The returned dict uses ipapi.co field names plus a "source" key naming
    the provider that answered. Returns None if every provider fails.
    """
    for name, url, convert in (providers or BACKUP_PROVIDERS):
        try:
            response = requests.get(url.format(ip=ip), timeout=TIMEOUT)
            if response.status_code != 200:
                continue
            data = convert(response.json())
        except (requests.RequestException, ValueError):
            # Network error, timeout or invalid JSON: try the next provider
            continue
        if data:
            data["source"] = name
            return data
    return None


def get_details_with_fallback(ip, primary):
    """Call the primary lookup (ipapi.co); use the backups only if it fails.

    `primary` is the existing get_ip_details function, passed in so this
    module does not need to import ip_info_app.
    """
    data = primary(ip)
    if data:
        data.setdefault("source", "ipapi.co")
        return data
    print("Primary API unavailable, trying backup providers...")
    return lookup_backup(ip)