#!/usr/bin/env python3
"""
iplook.py — IP geolocation & ASN lookup from two sources

Usage:
  python3 iplook.py              # look up your own public IP
  python3 iplook.py 8.8.8.8     # look up a specific IP
  python3 iplook.py 8.8.8.8 1.1.1.1   # look up multiple IPs
  python3 iplook.py -j 8.8.8.8  # raw JSON from both sources
"""

import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

RESET   = "\033[0m"
BOLD    = "\033[1m"
DIM     = "\033[2m"
CYAN    = "\033[36m"
BLUE    = "\033[34m"
GREEN   = "\033[32m"
YELLOW  = "\033[33m"
RED     = "\033[31m"
WHITE   = "\033[97m"
MAGENTA = "\033[35m"

ANSI_RE = re.compile(r"\033\[[0-9;]*m")

L_COL = 12   # label column width


def c(text, *codes):
    return "".join(codes) + str(text) + RESET


def plain(s):
    return ANSI_RE.sub("", s)


def flag(cc):
    if not cc or len(cc) != 2:
        return "  "
    return "".join(chr(ord(ch) + 127397) for ch in cc.upper())


def http_get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "iplook-cli/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            return json.loads(resp.read().decode()), None
    except urllib.error.URLError as e:
        return None, f"Network error: {e.reason}"
    except Exception as e:
        return None, str(e)


# ── ipinfo.io ─────────────────────────────────────────────────────────────────

def lookup_ipinfo(ip=""):
    url = f"https://ipinfo.io/{urllib.parse.quote(ip)}/json" if ip else "https://ipinfo.io/json"
    data, err = http_get(url)
    if err:
        return None, err
    if "error" in data:
        return None, data["error"].get("message", "Lookup failed")
    return data, None


def normalise_ipinfo(d):
    org_raw = d.get("org", "")
    parts   = org_raw.split(" ", 1)
    asn     = parts[0] if parts and parts[0].startswith("AS") else "—"
    as_name = parts[1] if len(parts) > 1 else (org_raw or "—")
    loc     = d.get("loc", "")
    lat, lon = loc.split(",") if "," in loc else ("—", "—")
    return {
        "ip":       d.get("ip", "—"),
        "country":  d.get("country", "—"),
        "region":   d.get("region", "—"),
        "city":     d.get("city", "—"),
        "postal":   d.get("postal", "—"),
        "coords":   f"{lat.strip()}, {lon.strip()}",
        "timezone": d.get("timezone", "—"),
        "asn":      asn,
        "as_name":  as_name,
        "isp":      as_name or "—",
        "org":      org_raw or "—",
        "hostname": d.get("hostname", "—"),
        "tags":     ["BOGON"] if d.get("bogon") else [],
    }


# ── ip-api.com ────────────────────────────────────────────────────────────────

IPAPI_FIELDS = (
    "status,message,country,countryCode,region,regionName,city,zip,"
    "lat,lon,timezone,isp,org,as,asname,mobile,proxy,hosting,query"
)


def lookup_ipapi(ip=""):
    base = "http://ip-api.com/json"
    url  = (
        f"{base}/{urllib.parse.quote(ip)}?fields={IPAPI_FIELDS}"
        if ip else
        f"{base}?fields={IPAPI_FIELDS}"
    )
    data, err = http_get(url)
    if err:
        return None, err
    if data.get("status") != "success":
        return None, data.get("message", "Lookup failed")
    return data, None


def normalise_ipapi(d):
    as_raw  = d.get("as", "")
    asn     = as_raw.split(" ")[0] if as_raw else "—"
    as_name = d.get("asname") or (as_raw.split(" ", 1)[1] if " " in as_raw else "—")
    tags    = []
    if d.get("proxy"):   tags.append("PROXY/VPN")
    if d.get("hosting"): tags.append("HOSTING/DC")
    if d.get("mobile"):  tags.append("MOBILE")
    return {
        "ip":       d.get("query", "—"),
        "country":  d.get("countryCode", "—"),
        "region":   d.get("regionName", "—"),
        "city":     d.get("city", "—"),
        "postal":   d.get("zip", "—"),
        "coords":   f"{d.get('lat','—')}, {d.get('lon','—')}",
        "timezone": d.get("timezone", "—"),
        "asn":      asn,
        "as_name":  as_name,
        "isp":      d.get("isp", "—"),
        "org":      d.get("org", "—") or "—",
        "hostname": "—",
        "tags":     tags,
    }


# ── Display ───────────────────────────────────────────────────────────────────

def diff_color(va, vb):
    return (YELLOW, YELLOW) if plain(str(va)) != plain(str(vb)) else ("", "")


def print_result(ip_str, raw_a, err_a, raw_b, err_b):
    a = normalise_ipinfo(raw_a) if raw_a else None
    b = normalise_ipapi(raw_b)  if raw_b else None

    cc     = (a or b or {}).get("country", "")
    f_icon = flag(cc)

    def v(n, key):
        if n is None:
            return c("error", RED)
        return n.get(key, "—") or "—"

    # Build all rows as (section_or_None, label, val_a, val_b, color_a, color_b)
    rows = []

    rows.append(("LOCATION", None, None, None, None))
    for key, label in [
        ("country",  "Country"),
        ("city",     "City"),
        ("region",   "Region"),
        ("postal",   "Postal"),
        ("coords",   "Coords"),
        ("timezone", "Timezone"),
    ]:
        va, vb = v(a, key), v(b, key)
        if key == "country":
            va = f"{va} {flag(v(a,'country'))}" if a else va
            vb = f"{vb} {flag(v(b,'country'))}" if b else vb
        ca, cb = diff_color(plain(va), plain(vb))
        rows.append((None, label, va, vb, ca, cb))

    rows.append(("NETWORK", None, None, None, None))
    for key, label in [
        ("asn",      "ASN"),
        ("as_name",  "AS Name"),
        ("isp",      "ISP"),
        ("org",      "Org"),
        ("hostname", "Hostname"),
    ]:
        va, vb = v(a, key), v(b, key)
        ca, cb = diff_color(va, vb)
        rows.append((None, label, va, vb, ca, cb))

    tags_a = ", ".join((a or {}).get("tags", [])) or "—"
    tags_b = ", ".join((b or {}).get("tags", [])) or "—"
    rows.append((None, "Tags",
                 c(tags_a, YELLOW) if tags_a != "—" else tags_a,
                 c(tags_b, BLUE)   if tags_b != "—" else tags_b,
                 "", ""))

    # Compute column widths from actual content
    data_rows = [(lbl, va, vb) for sec, lbl, va, vb, *_ in rows if lbl]
    w_a = max(len(plain(str(va))) for _, va, _  in data_rows)
    w_b = max(len(plain(str(vb))) for _, _,  vb in data_rows)
    # also account for source header labels
    w_a = max(w_a, len("ipinfo.io"))
    w_b = max(w_b, len("ip-api.com"))

    total = 2 + L_COL + 2 + w_a + 2 + w_b
    dbar  = c("━" * total, DIM)
    bar   = c("─" * total, DIM)

    def make_row(label, va, vb, ca="", cb=""):
        lbl    = c(f"{label:<{L_COL}}", DIM)
        a_text = plain(str(va))
        b_text = plain(str(vb))
        a_pad  = w_a - len(a_text)
        a_out  = (c(a_text, ca) if ca else a_text) + " " * a_pad
        b_out  = c(b_text, cb) if cb else b_text
        return f"  {lbl}  {a_out}  {b_out}"

    # Render
    print()
    print(dbar)
    print(f"  {c('IP', DIM)}  {c(ip_str, CYAN, BOLD)}  {f_icon}")
    print(dbar)

    hdr_a = c(f"{'ipinfo.io':<{w_a}}", CYAN, BOLD)
    hdr_b = c("ip-api.com", MAGENTA, BOLD)
    print(f"  {' ' * L_COL}  {hdr_a}  {hdr_b}")
    print(bar)

    for entry in rows:
        sec = entry[0]
        if sec is not None:
            print(f"\n  {c(sec, BOLD, WHITE)}")
            continue
        _, label, va, vb, ca, cb = entry
        print(make_row(label, va, vb, ca, cb))

    print()
    print(dbar)
    print()


def main():
    args = sys.argv[1:]
    raw_json = False

    if "-j" in args or "--json" in args:
        raw_json = True
        args = [a for a in args if a not in ("-j", "--json")]

    targets = args if args else [""]

    for i, ip in enumerate(targets):
        if i > 0:
            time.sleep(0.5)

        raw_a, err_a = lookup_ipinfo(ip)
        raw_b, err_b = lookup_ipapi(ip)

        ip_str = (
            (raw_a or {}).get("ip") or
            (raw_b or {}).get("query") or
            ip or "—"
        )

        if raw_json:
            print(json.dumps({"ip": ip_str, "ipinfo": raw_a, "ipapi": raw_b}, indent=2))
        else:
            print_result(ip_str, raw_a, err_a, raw_b, err_b)


if __name__ == "__main__":
    main()
