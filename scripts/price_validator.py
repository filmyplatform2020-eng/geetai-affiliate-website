#!/usr/bin/env python3
"""Price validator for GeetAI Studio — compares stored vs live Amazon prices.

Reads /opt/repos/geetaistudio/data/products.json, re-scrapes each product,
compares prices, flags any change >5%, and writes price_update.json.

Usage:
    python3 price_validator.py
    python3 price_validator.py --threshold 3.0    # custom % threshold
    python3 price_validator.py --output /path/to/price_update.json
"""

import json
import sys
import time
import argparse
from datetime import datetime, timezone
from pathlib import Path

import requests
from bs4 import BeautifulSoup

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent  # geetaistudio-website/
DATA_DIR = PROJECT_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
PRODUCTS_FILE = DATA_DIR / "products.json"
OUTPUT_FILE = DATA_DIR / "price_update.json"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-IN,en;q=0.9,hi;q=0.8",
}

SESSION = requests.Session()
SESSION.headers.update(HEADERS)
AMAZON_BASE = "https://www.amazon.in"
DELAY = 3


def fetch_page(url, retries=2):
    for attempt in range(1, retries + 1):
        try:
            resp = SESSION.get(url, timeout=15)
            if resp.status_code != 200:
                print(f"    HTTP {resp.status_code} (attempt {attempt})")
                time.sleep(DELAY)
                continue
            return resp
        except requests.RequestException as e:
            print(f"    request error (attempt {attempt}): {e}")
            time.sleep(DELAY)
    return None


def parse_price(text):
    if not text:
        return None
    import re

    cleaned = re.sub(r"[^\d.]", "", text.replace(",", ""))
    try:
        return float(cleaned)
    except ValueError:
        return None


def scrape_live_price(asin):
    url = f"{AMAZON_BASE}/dp/{asin}"
    resp = fetch_page(url)
    if resp is None:
        return None

    soup = BeautifulSoup(resp.text, "html.parser")

    title = None
    for sel in ["#productTitle", "span#productTitle"]:
        el = soup.select_one(sel)
        if el:
            title = el.get_text(strip=True)
            break

    price = None
    for sel in [
        ".a-price .a-offscreen",
        "#priceblock_dealprice",
        "#priceblock_ourprice",
        ".a-price-whole",
    ]:
        el = soup.select_one(sel)
        if el:
            price = parse_price(el.get_text(strip=True))
            if price:
                break

    original_price = None
    for sel in [
        "span.a-text-price .a-offscreen",
        ".basisPrice .a-price.a-text-price .a-offscreen",
    ]:
        el = soup.select_one(sel)
        if el:
            original_price = parse_price(el.get_text(strip=True))
            if original_price:
                break

    image_url = None
    img = soup.select_one("#landingImage, #imgBlkFront")
    if img:
        image_url = img.get("src") or img.get("data-old-hires")

    page_text = resp.text.lower()
    available = True
    unavailable_indicators = [
        "currently unavailable",
        "currently unavailable.",
        "this item cannot be shipped",
    ]
    if any(ind in page_text for ind in unavailable_indicators):
        available = False

    return {
        "name": title,
        "price": price,
        "original_price": original_price,
        "image_url": image_url,
        "available": available,
    }


def check_image_valid(url):
    if not url:
        return False
    try:
        resp = SESSION.head(url, timeout=10, allow_redirects=True)
        return resp.status_code == 200
    except requests.RequestException:
        return False


def pct_change(old, new):
    if old is None or new is None:
        return None
    if old == 0:
        return 100.0 if new > 0 else 0.0
    return round(((new - old) / old) * 100, 2)


def validate_products(threshold=5.0):
    if not PRODUCTS_FILE.exists():
        print(f"  [ERROR] {PRODUCTS_FILE} not found. Run scraper.py first.")
        sys.exit(1)

    products = json.loads(PRODUCTS_FILE.read_text())
    print(f"  Validating {len(products)} products (threshold: {threshold}%)...\n")

    changes = []
    for product in products:
        asin = product.get("asin")
        name = product.get("name", asin)
        print(f"  [{asin}] {name[:70]}")

        live = scrape_live_price(asin)
        if live is None:
            changes.append(
                {
                    "asin": asin,
                    "name": name,
                    "status": "scrape_failed",
                    "stored_price": product.get("price"),
                    "live_price": None,
                    "pct_change": None,
                    "image_valid": check_image_valid(product.get("image_url")),
                    "available": None,
                    "checked_at": datetime.now(timezone.utc).isoformat(),
                }
            )
            print("    [FAIL] could not scrape live data")
            continue

        price_diff = pct_change(product.get("price"), live.get("price"))
        image_ok = check_image_valid(live.get("image_url") or product.get("image_url"))
        flagged = (
            (price_diff is not None and abs(price_diff) > threshold)
            or not live.get("available")
            or not image_ok
        )

        entry = {
            "asin": asin,
            "name": live.get("name") or name,
            "status": "flagged" if flagged else "ok",
            "stored_price": product.get("price"),
            "live_price": live.get("price"),
            "stored_original_price": product.get("original_price"),
            "live_original_price": live.get("original_price"),
            "pct_change": price_diff,
            "image_valid": image_ok,
            "available": live.get("available"),
            "checked_at": datetime.now(timezone.utc).isoformat(),
        }
        changes.append(entry)

        if flagged:
            reasons = []
            if price_diff is not None and abs(price_diff) > threshold:
                reasons.append(f"price Δ {price_diff:+.2f}%")
            if not live.get("available"):
                reasons.append("unavailable")
            if not image_ok:
                reasons.append("broken image")
            print(f"    [FLAGGED] {', '.join(reasons)}")
        else:
            print(f"    [OK] price Δ {price_diff:+.2f}%")

        time.sleep(DELAY)

    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total": len(changes),
        "flagged": sum(1 for c in changes if c["status"] == "flagged"),
        "ok": sum(1 for c in changes if c["status"] == "ok"),
        "scrape_failed": sum(1 for c in changes if c["status"] == "scrape_failed"),
        "changes": changes,
    }

    with open(OUTPUT_FILE, "w") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    print(f"\n  Report saved → {OUTPUT_FILE}")
    print(
        f"  Summary: {summary['ok']} ok / {summary['flagged']} flagged "
        f"/ {summary['scrape_failed']} failed"
    )


def main():
    global OUTPUT_FILE

    parser = argparse.ArgumentParser(
        description="Validate Amazon.in product prices for GeetAI Studio"
    )
    parser.add_argument(
        "--threshold", type=float, default=5.0, help="Price change threshold in %% (default: 5.0)"
    )
    parser.add_argument("--output", default=str(OUTPUT_FILE), help="Output JSON path")
    args = parser.parse_args()

    OUTPUT_FILE = Path(args.output)
    validate_products(args.threshold)


if __name__ == "__main__":
    main()
