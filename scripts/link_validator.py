#!/usr/bin/env python3
"""Affiliate link validator for GeetAI Studio.

Reads all affiliate links from products.json, tests each link:
- HTTP status code
- Redirect chain
- Tracking tag presence ("geetai-21")
- Verifies final URL resolves to correct Amazon product page

Outputs /opt/repos/geetaistudio/data/link_report.json

Usage:
    python3 link_validator.py
    python3 link_validator.py --tag geetai-21    # custom affiliate tag
"""

import json
import re
import sys
import time
import argparse
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse

import requests

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent  # geetaistudio-website/
DATA_DIR = PROJECT_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
PRODUCTS_FILE = DATA_DIR / "products.json"
OUTPUT_FILE = DATA_DIR / "link_report.json"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-IN,en;q=0.9,hi;q=0.8",
}

AMAZON_DOMAINS = {"amazon.in", "www.amazon.in"}
ASIN_PATTERN = re.compile(r"/(?:dp|product|gp/product)/([A-Z0-9]{10})")
DELAY = 2


def extract_asin_from_url(url):
    match = ASIN_PATTERN.search(url)
    return match.group(1) if match else None


def check_tag_presence(url, expected_tag):
    parsed = urlparse(url)
    params = parse_qs(parsed.query)
    tag = params.get("tag", [None])[0]
    return tag == expected_tag


def drop_tag_from_url(url):
    parsed = urlparse(url)
    params = parse_qs(parsed.query)
    params.pop("tag", None)
    params.pop("linkCode", None)
    params.pop("creative", None)
    params.pop("creativeASIN", None)
    new_qs = urlencode(params, doseq=True)
    return urlunparse(parsed._replace(query=new_qs))


def test_link(asin, affiliate_url, expected_tag):
    result = {
        "asin": asin,
        "url": affiliate_url,
        "expected_tag": expected_tag,
        "status": "ok",
        "http_status": None,
        "final_url": None,
        "redirect_chain": [],
        "tag_present": False,
        "resolves_to_product": False,
        "resolved_asin": None,
        "error": None,
        "checked_at": datetime.now(timezone.utc).isoformat(),
    }

    try:
        resp = requests.get(
            affiliate_url,
            headers=HEADERS,
            timeout=20,
            allow_redirects=True,
        )
        result["http_status"] = resp.status_code

        if resp.history:
            for h in resp.history:
                result["redirect_chain"].append(
                    {"status": h.status_code, "url": h.url}
                )
        result["final_url"] = resp.url

        if resp.status_code in (503, 429):
            result["status"] = "rate_limited"
            result["error"] = f"HTTP {resp.status_code}"
            return result

        if resp.status_code == 404:
            result["status"] = "dead_link"
            result["error"] = "HTTP 404 — page not found"
            return result

        if resp.status_code >= 400:
            result["status"] = "http_error"
            result["error"] = f"HTTP {resp.status_code}"
            return result

        resolved_asin = extract_asin_from_url(resp.url)
        result["resolved_asin"] = resolved_asin
        result["resolves_to_product"] = resolved_asin is not None

        parsed_final = urlparse(resp.url)
        is_amazon = parsed_final.netloc in AMAZON_DOMAINS

        if not is_amazon:
            result["status"] = "not_amazon"
            result["error"] = f"final host is {parsed_final.netloc}, not amazon.in"
            return result

        tag_present_in_final = check_tag_presence(resp.url, expected_tag)
        tag_present_in_original = check_tag_presence(affiliate_url, expected_tag)
        result["tag_present"] = tag_present_in_original or tag_present_in_final

        if not result["tag_present"]:
            result["status"] = "missing_tag"
            result["error"] = f"tag '{expected_tag}' not found in URL params"
            return result

        if resolved_asin != asin and resolved_asin is not None:
            result["status"] = "asin_mismatch"
            result["error"] = f"expected ASIN {asin}, got {resolved_asin}"
            return result

        result["status"] = "ok"

    except requests.Timeout:
        result["status"] = "timeout"
        result["error"] = "request timed out"
    except requests.ConnectionError:
        result["status"] = "connection_error"
        result["error"] = "connection failed"
    except requests.RequestException as e:
        result["status"] = "error"
        result["error"] = str(e)

    return result


def validate_links(expected_tag="geetai-21"):
    if not PRODUCTS_FILE.exists():
        print(f"  [ERROR] {PRODUCTS_FILE} not found. Run scraper.py first.")
        sys.exit(1)

    products = json.loads(PRODUCTS_FILE.read_text())
    print(f"  Validating {len(products)} affiliate links (tag: {expected_tag})...\n")

    results = []
    for product in products:
        asin = product.get("asin")
        link = product.get("affiliate_link", "")
        name = product.get("name", asin)
        print(f"  [{asin}] {name[:70]}")

        if not link:
            results.append(
                {
                    "asin": asin,
                    "name": name,
                    "url": None,
                    "status": "no_link",
                    "error": "no affiliate_link in product record",
                    "checked_at": datetime.now(timezone.utc).isoformat(),
                }
            )
            print("    [SKIP] no link")
            continue

        result = test_link(asin, link, expected_tag)
        results.append(result)

        status_icon = {"ok": "[OK]", "dead_link": "[DEAD]", "missing_tag": "[TAG]",
                       "rate_limited": "[RATE]", "not_amazon": "[HOST]", "timeout": "[TIMEOUT]",
                       "error": "[ERR]", "connection_error": "[CONN]", "http_error": "[HTTP]",
                       "asin_mismatch": "[ASIN]"}.get(result["status"], "[?]")
        print(f"    {status_icon} {result['status']}")

        time.sleep(DELAY)

    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "expected_tag": expected_tag,
        "total": len(results),
        "ok": sum(1 for r in results if r["status"] == "ok"),
        "dead_links": sum(1 for r in results if r["status"] == "dead_link"),
        "missing_tags": sum(1 for r in results if r["status"] == "missing_tag"),
        "other_errors": sum(
            1 for r in results if r["status"] not in ("ok", "dead_link", "missing_tag", "no_link")
        ),
        "no_link": sum(1 for r in results if r["status"] == "no_link"),
        "results": results,
    }

    with open(OUTPUT_FILE, "w") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    print(f"\n  Report saved → {OUTPUT_FILE}")
    print(
        f"  Summary: {summary['ok']} ok / {summary['dead_links']} dead "
        f"/ {summary['missing_tags']} missing-tag / {summary['other_errors']} other"
    )


def main():
    global OUTPUT_FILE

    parser = argparse.ArgumentParser(
        description="Validate Amazon affiliate links for GeetAI Studio"
    )
    parser.add_argument("--tag", default="geetai-21", help="Expected affiliate tag (default: geetai-21)")
    parser.add_argument("--output", default=str(OUTPUT_FILE), help="Output JSON path")
    args = parser.parse_args()

    OUTPUT_FILE = Path(args.output)
    validate_links(args.tag)


if __name__ == "__main__":
    main()
