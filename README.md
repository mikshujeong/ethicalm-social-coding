# IPv4/IPv6 Address Information Tool

**DEVASC Project Activity 3: Social Coding (Option 2)**
Team **Ethicalm Hackers**: Ablaza, Mikaelah Chelzie F. · Chong, Luis Kyle M. · Lee, Christamyr M. · Madrid, Michael Josh M.

A command-line Python application for network technicians. It shows the computer's current public IPv4 and IPv6 addresses, plus the geolocation, ISP, ASN and country of any public IP, using free REST APIs.

## Features

| # | Menu option | What it does |
|---|-------------|--------------|
| 1 | Show my public IP information | Gets your public IPv4 (and IPv6, if your network has it) from **ipify**, then looks up city, region, country, ISP, ASN, timezone and a Google Maps link from **ipapi.co** |
| 2 | Look up another IP address | Validates any IPv4/IPv6 you type and shows its details. Private addresses are rejected before calling the API |
| 3 | Analyze an IP address (offline) | No internet needed: version, class, binary form (IPv4), expanded/compressed form (IPv6) and scope (public, private, loopback, CGNAT, link-local, multicast) |
| 4 | Save last result to a JSON file | Writes the last result to `ip_report_YYYYMMDD_HHMMSS.json` |

Output is shown as colored, bordered tables.

## Requirements

- Python 3.8 or newer
- `pip install -r requirements.txt`

## Running

```bash
python ip_info_app.py
```

## Testing

```bash
python -m unittest -v
```

The tests use mocked API responses, so they run offline.

## APIs used (no API key needed)

| API | Endpoint | Purpose |
|-----|----------|---------|
| ipify | `https://api.ipify.org?format=json` | Public IPv4 |
| ipify | `https://api6.ipify.org?format=json` | Public IPv6 (fails on IPv4-only networks; the app shows "Not available") |
| ipapi.co | `https://ipapi.co/<ip>/json/` | IP details. Free tier is rate-limited (HTTP 429) |

## Project structure

```
ip_info_app.py        main application
test_ip_info_app.py   unit tests
requirements.txt      dependencies
README.md             this file
```

## How to continue this project

- **Show more fields:** add a `(label, json_key)` pair to `DETAIL_FIELDS`.
- **Use a different details API:** change `DETAILS_URL` and `get_ip_details()` only. The display code stays the same.
- **Add a menu option:** write a function, then add it to the `MENU` dictionary.
- See the backlog in the project documentation for planned enhancements.

## Git workflow

1. `git checkout -b feature/<name>` from `main`
2. Commit your changes and push the branch
3. Open a pull request, and have at least one teammate review it
4. Merge into `main` after review and passing tests

## New in Project Activity 4

| # | Menu option / feature | What it does | Owner |
|---|---|---|---|
| 5 | Subnet calculator (offline) | Enter a CIDR such as 192.168.10.37/26; shows network, mask, wildcard, broadcast, usable host range and host counts. Handles /31, /32 and IPv6 | Madrid |
| - | Backup API providers (automatic) | If ipapi.co fails or is rate limited (HTTP 429), the app automatically tries ipwho.is, then ip-api.com | Chong |
| 6 | Reverse DNS lookup | Shows the hostname (PTR record) of an IP, e.g. 8.8.8.8 -> dns.google | Ablaza |
| 7 | Bulk lookup from a file | Reads one IP per line from a text file (try sample_ips.txt) and saves the results to a CSV. Private and invalid IPs are skipped to save API quota | Lee |

### Automated testing (CI/CD)

Every push and every pull request into main triggers the GitHub Actions
workflow in .github/workflows/. It installs the dependencies, checks for
syntax errors with flake8, and runs all unit tests on Python 3.10 and 3.12.
Branch protection only allows a pull request to be merged into main when
every check is green and at least one teammate has approved it.

Run the same tests yourself before pushing:

    python3 -m unittest discover -v

All tests use mocked/fake network calls, so they run offline.

### New files

    subnet_calc.py      test_subnet_calc.py    subnet calculator
    fallback_api.py     test_fallback_api.py   backup API providers
    reverse_dns.py      test_reverse_dns.py    reverse DNS lookup
    bulk_lookup.py      test_bulk_lookup.py    bulk lookup + CSV export
    sample_ips.txt                             example input for option 7
    .github/workflows/                         CI pipeline
