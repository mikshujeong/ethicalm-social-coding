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
