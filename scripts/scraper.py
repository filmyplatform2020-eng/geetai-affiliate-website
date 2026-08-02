#!/usr/bin/env python3
"""Amazon.in product scraper for GeetAI Studio affiliate system.

Input:  products.txt (one URL or ASIN per line) or --asin / --url flags
Output: /opt/repos/geetaistudio/data/products.json

Usage:
    python3 scraper.py                          # reads products.txt
    python3 scraper.py --asin B0XXXXXX          # single ASIN
    python3 scraper.py --url https://amazon.in/dp/B0XXXXXX
"""

import json
import os
import re
import sys
import time
import argparse
import hashlib
from datetime import datetime, timezone
from pathlib import Path

import requests
from bs4 import BeautifulSoup

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent  # geetaistudio-website/
DATA_DIR = PROJECT_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
PRODUCTS_FILE = DATA_DIR / "products.json"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-IN,en;q=0.9,hi;q=0.8",
    "Accept-Encoding": "gzip, deflate, br",
    "DNT": "1",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
    "Cache-Control": "max-age=0",
}

SESSION = requests.Session()
SESSION.headers.update(HEADERS)

AFFILIATE_TAG = "geetai-21"
AMAZON_BASE = "https://www.amazon.in"
DELAY = 3


def extract_asin(url_or_asin):
    """Extract ASIN from an Amazon URL or return the raw ASIN."""
    asin_pattern = re.compile(r"/(?:dp|product|gp/product)/([A-Z0-9]{10})")
    match = asin_pattern.search(url_or_asin)
    if match:
        return match.group(1)
    if re.match(r"^[A-Z0-9]{10}$", url_or_asin.strip()):
        return url_or_asin.strip()
    return None


def build_affiliate_url(asin):
    return f"{AMAZON_BASE}/dp/{asin}?tag={AFFILIATE_TAG}"


def fetch_page(url, retries=3):
    for attempt in range(1, retries + 1):
        try:
            resp = SESSION.get(url, timeout=15)
            if resp.status_code == 503:
                print(f"  [WARN] 503 on attempt {attempt}, retrying in {DELAY * 2}s...")
                time.sleep(DELAY * 2)
                continue
            if resp.status_code == 404:
                print(f"  [WARN] 404 — product page not found.")
                return None
            if resp.status_code != 200:
                print(f"  [WARN] HTTP {resp.status_code} on attempt {attempt}")
                time.sleep(DELAY)
                continue
            return resp
        except requests.RequestException as e:
            print(f"  [WARN] request error on attempt {attempt}: {e}")
            time.sleep(DELAY)
    print(f"  [ERROR] failed after {retries} retries.")
    return None


def parse_price(text):
    if not text:
        return None
    cleaned = re.sub(r"[^\d.]", "", text.replace(",", ""))
    try:
        return float(cleaned)
    except ValueError:
        return None


def scrape_product(url_or_asin):
    asin = extract_asin(url_or_asin)
    if not asin:
        print(f"  [ERROR] could not extract ASIN from '{url_or_asin}'")
        return None
    print(f"  Scraping ASIN {asin} ...")
    url = f"{AMAZON_BASE}/dp/{asin}"
    resp = fetch_page(url)
    if resp is None:
        return None

    soup = BeautifulSoup(resp.text, "html.parser")

    title = None
    title_selectors = ["#productTitle", "#title", "span#productTitle"]
    for sel in title_selectors:
        el = soup.select_one(sel)
        if el:
            title = el.get_text(strip=True)
            break

    price = None
    price_selectors = [
        ".a-price .a-offscreen",
        "#priceblock_dealprice",
        "#priceblock_ourprice",
        ".a-price-whole",
        "span.a-price[data-a-size='xl'] .a-offscreen",
    ]
    for sel in price_selectors:
        el = soup.select_one(sel)
        if el:
            text = el.get_text(strip=True)
            price = parse_price(text)
            if price:
                break

    original_price = None
    mrp_selectors = [
        "span.a-text-price .a-offscreen",
        ".basisPrice .a-price.a-text-price .a-offscreen",
        "#listPrice",
        "span.a-price.a-text-price .a-offscreen",
    ]
    for sel in mrp_selectors:
        el = soup.select_one(sel)
        if el:
            text = el.get_text(strip=True)
            original_price = parse_price(text)
            if original_price:
                break

    discount_pct = None
    if price and original_price and original_price > 0:
        discount_pct = round((1 - price / original_price) * 100, 1)
    else:
        savings_sel = soup.select_one(
            "#savingsPercentage, .savingsPercentage, span.savingPriceOverride"
        )
        if savings_sel:
            text = savings_sel.get_text(strip=True)
            match = re.search(r"(\d+)", text)
            if match:
                discount_pct = int(match.group(1))

    image_url = None
    img_sel = soup.select_one("#landingImage, #imgBlkFront, #main-image")
    if img_sel:
        image_url = img_sel.get("src") or img_sel.get("data-old-hires")

    rating = None
    rating_sel = soup.select_one(
        "span.a-icon-alt, #acrPopover i.a-icon-star span.a-icon-alt"
    )
    if rating_sel:
        text = rating_sel.get_text(strip=True)
        match = re.search(r"([\d.]+)", text)
        if match:
            rating = float(match.group(1))

    category_sel = soup.select_one("#wayfinding-breadcrumbs_container, #nav-subnav")
    category = category_sel.get_text(strip=True)[:120] if category_sel else None

    product = {
        "asin": asin,
        "name": title or "Unknown Product",
        "price": price,
        "original_price": original_price,
        "discount_pct": discount_pct,
        "image_url": image_url,
        "rating": rating,
        "category": category,
        "affiliate_link": build_affiliate_url(asin),
        "last_scraped": datetime.now(timezone.utc).isoformat(),
        "scraped_hash": hashlib.md5(
            f"{title}{price}{original_price}{image_url}{rating}".encode()
        ).hexdigest()[:12],
    }
    return product


def load_existing_products():
    if PRODUCTS_FILE.exists():
        try:
            return json.loads(PRODUCTS_FILE.read_text())
        except (json.JSONDecodeError, OSError):
            return []
    return []


def save_products(products):
    with open(PRODUCTS_FILE, "w") as f:
        json.dump(products, f, indent=2, ensure_ascii=False)
    print(f"  Saved {len(products)} products → {PRODUCTS_FILE}")


def merge_products(existing, new_product):
    for i, p in enumerate(existing):
        if p.get("asin") == new_product["asin"]:
            existing[i] = new_product
            return existing
    existing.append(new_product)
    return existing


def read_products_txt(path="products.txt"):
    if not os.path.exists(path):
        print(f"  [WARN] '{path}' not found; nothing to scrape.")
        return []
    entries = []
    with open(path) as f:
        for line in f:
            stripped = line.strip()
            if stripped and not stripped.startswith("#"):
                entries.append(stripped)
    return entries


def main():
    parser = argparse.ArgumentParser(
        description="Scrape Amazon.in product data for GeetAI Studio"
    )
    parser.add_argument("--asin", help="Single ASIN to scrape")
    parser.add_argument("--url", help="Single Amazon URL to scrape")
    parser.add_argument("--file", default="products.txt", help="File with URLs/ASINs")
    parser.add_argument("--delay", type=int, default=DELAY, help="Seconds between requests")
    args = parser.parse_args()

    delay = args.delay
    existing = load_existing_products()
    print(f"  Loaded {len(existing)} existing products.")

    targets = []
    if args.asin:
        targets.append(args.asin)
    elif args.url:
        targets.append(args.url)
    else:
        targets = read_products_txt(args.file)

    if not targets:
        print("  No targets provided. Use --asin, --url, or a products.txt file.")
        sys.exit(0)

    print(f"  Processing {len(targets)} target(s) ...\n")

    scraped = 0
    for target in targets:
        product = scrape_product(target)
        if product:
            existing = merge_products(existing, product)
            scraped += 1
        else:
            print(f"  [SKIP] failed to scrape '{target}'")
        if targets.index(target) < len(targets) - 1:
            time.sleep(delay)

    save_products(existing)
    print(f"\n  Done. {scraped}/{len(targets)} products scraped successfully.")


if __name__ == "__main__":
    main()
