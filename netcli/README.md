# iplook

A zero-dependency CLI tool that cross-references IP geolocation and ASN data from two sources — [ipinfo.io](https://ipinfo.io) and [ip-api.com](http://ip-api.com) — and displays them side-by-side in a colour-coded table.

## Features

- Look up your own public IP or any IPv4 address
- Cross-reference results from two independent data sources
- Highlights fields where the two sources disagree (shown in yellow)
- Detects and labels special IPs: **BOGON**, **PROXY/VPN**, **HOSTING/DC**, **MOBILE**
- Country flag emoji next to every result
- Raw JSON output mode for scripting
- No third-party dependencies — pure Python stdlib

## Requirements

- Python 3.6+

## Usage

```bash
# Look up your own public IP
python3 iplook.py

# Look up a specific IP
python3 iplook.py 8.8.8.8

# Look up multiple IPs
python3 iplook.py 8.8.8.8 1.1.1.1 9.9.9.9

# Raw JSON output from both sources
python3 iplook.py -j 8.8.8.8
python3 iplook.py --json 8.8.8.8
```

## Output

Each result shows a side-by-side comparison table:

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  IP  8.8.8.8  🇺🇸
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
              ipinfo.io       ip-api.com
──────────────────────────────────────────────────

  LOCATION
  Country     US 🇺🇸          US 🇺🇸
  City        Mountain View   Mountain View
  Region      California      California
  Postal      94043           94043
  Coords      37.4056, -122.0775  37.386, -122.0838
  Timezone    America/Los_Angeles  America/Los_Angeles

  NETWORK
  ASN         AS15169         AS15169
  AS Name     Google LLC      GOOGLE
  ISP         Google LLC      Google LLC
  Org         Google LLC      Google LLC
  Hostname    dns.google      —
  Tags        —               —
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

Fields that differ between the two sources are highlighted in **yellow**.

## Data Sources

| Source | Docs | Rate Limit |
|---|---|---|
| [ipinfo.io](https://ipinfo.io) | [API docs](https://ipinfo.io/developers) | 50k req/month (free) |
| [ip-api.com](http://ip-api.com) | [API docs](https://ip-api.com/docs) | 45 req/min (free, HTTP only) |

Both are used without an API key. For higher volume usage, sign up for their respective free tiers.

## License

MIT
