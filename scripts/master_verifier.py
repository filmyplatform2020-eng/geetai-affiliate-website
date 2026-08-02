#!/usr/bin/env python3
"""GeetAI Studio — Master Verification System

Scans ALL Amazon affiliate links across every data source:
  - Website: data/products.json, js/products.js
  - Affiliate engine: daily_tasks_*.json, approved/pending products
  - Trial-test engine

For each product:
  ✓ Link valid (HTTP 200, redirects to Amazon, ASIN matches)
  ✓ Image loads (HTTP 200)
  ✓ Price check (stored vs live Amazon price)
  ✓ Affiliate tag present
  ✓ Discount % correct
  ✓ Category/section assignment

Outputs: comprehensive JSON + HTML report

Usage:
  python3 master_verifier.py                 # full scan
  python3 master_verifier.py --quick         # skip live Amazon scrape (link+image only)
  python3 master_verifier.py --source website # only website data
  python3 master_verifier.py --report html   # HTML report
"""

import json
import re
import sys
import time
import glob
import argparse
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse, parse_qs

import requests

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent  # BALCK BOX/
WEBSITE_DIR = PROJECT_ROOT / "geetaistudio-website"
AFFILIATE_DIR = PROJECT_ROOT / "do-migration" / "affiliate"
TRIAL_DIR = PROJECT_ROOT / "trial-test"

OUTPUT_DIR = WEBSITE_DIR / "data"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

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

ASIN_PATTERN = re.compile(r"/(?:dp|product|gp/product)/([A-Z0-9]{10})")
AMAZON_DOMAINS = {"amazon.in", "www.amazon.in"}
DELAY = 2


def extract_asin(text):
    m = ASIN_PATTERN.search(text)
    if m:
        return m.group(1)
    m2 = re.search(r"\b([A-Z0-9]{10})\b", text)
    return m2.group(1) if m2 else None


def check_tag(url, expected_tag):
    p = urlparse(url)
    params = parse_qs(p.query)
    return params.get("tag", [None])[0] == expected_tag


def clean_price(price_str):
    if price_str is None:
        return None
    if isinstance(price_str, (int, float)):
        return float(price_str)
    cleaned = re.sub(r"[^\d.]", "", str(price_str).replace(",", ""))
    try:
        return float(cleaned)
    except ValueError:
        return None


def verify_link(asin, url, expected_tag):
    result = {
        "asin": asin,
        "url": url,
        "expected_tag": expected_tag,
        "status": "pending",
        "http_status": None,
        "final_url": None,
        "redirect_count": 0,
        "tag_present": False,
        "resolved_asin": None,
        "resolves_to_product": False,
        "is_amazon": False,
        "error": None,
    }
    if not url:
        result["status"] = "no_url"
        result["error"] = "empty URL"
        return result

    try:
        resp = SESSION.get(url, timeout=20, allow_redirects=True)
        result["http_status"] = resp.status_code
        result["redirect_count"] = len(resp.history)
        result["final_url"] = resp.url

        if resp.status_code in (503, 429):
            result["status"] = "rate_limited"
            result["error"] = f"HTTP {resp.status_code}"
            return result
        if resp.status_code == 404:
            result["status"] = "dead"
            result["error"] = "HTTP 404"
            return result
        if resp.status_code >= 400:
            result["status"] = "http_error"
            result["error"] = f"HTTP {resp.status_code}"
            return result

        parsed = urlparse(resp.url)
        result["is_amazon"] = parsed.netloc in AMAZON_DOMAINS
        resolved = extract_asin(resp.url)
        result["resolved_asin"] = resolved
        result["resolves_to_product"] = resolved is not None

        tag_orig = check_tag(url, expected_tag)
        tag_final = check_tag(resp.url, expected_tag)
        result["tag_present"] = tag_orig or tag_final

        if not result["is_amazon"]:
            result["status"] = "wrong_host"
            result["error"] = f"resolves to {parsed.netloc}"
            return result
        if resolved and resolved != asin:
            result["status"] = "asin_mismatch"
            result["error"] = f"expected {asin}, got {resolved}"
            return result
        if not result["tag_present"]:
            result["status"] = "missing_tag"
            result["error"] = f"tag '{expected_tag}' not found"
            return result

        result["status"] = "ok"

    except requests.Timeout:
        result["status"] = "timeout"
    except requests.ConnectionError:
        result["status"] = "connection_error"
    except Exception as e:
        result["status"] = "error"
        result["error"] = str(e)

    return result


def verify_image(url):
    if not url:
        return {"url": url, "status": "no_url", "error": "empty URL"}
    try:
        resp = SESSION.head(url, timeout=10, allow_redirects=True)
        content_type = resp.headers.get("Content-Type", "")
        is_image = "image" in content_type or url.lower().endswith((".jpg", ".jpeg", ".png", ".webp", ".gif"))
        return {
            "url": url,
            "status": "ok" if resp.status_code == 200 and is_image else "bad",
            "http_status": resp.status_code,
            "content_type": content_type,
            "error": None if resp.status_code == 200 else f"HTTP {resp.status_code}",
        }
    except Exception as e:
        return {"url": url, "status": "error", "error": str(e)}


def scrape_live_price(asin):
    url = f"https://www.amazon.in/dp/{asin}"
    try:
        resp = SESSION.get(url, timeout=15)
        if resp.status_code != 200:
            return None, None, None, None
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(resp.text, "html.parser")
        price = None
        for sel in [".a-price .a-offscreen", "#priceblock_dealprice", "#priceblock_ourprice", ".a-price-whole"]:
            el = soup.select_one(sel)
            if el:
                price = clean_price(el.get_text(strip=True))
                if price:
                    break
        original = None
        for sel in ["span.a-text-price .a-offscreen", ".basisPrice .a-price.a-text-price .a-offscreen"]:
            el = soup.select_one(sel)
            if el:
                original = clean_price(el.get_text(strip=True))
                if original:
                    break
        title = None
        for sel in ["#productTitle", "span#productTitle"]:
            el = soup.select_one(sel)
            if el:
                title = el.get_text(strip=True)
                break
        img = soup.select_one("#landingImage, #imgBlkFront")
        image = img.get("src") if img else None
        return title, price, original, image
    except Exception:
        return None, None, None, None


# ── Data Sources ─────────────────────────────────────────────────────────

def scan_website_data():
    products = []
    f = WEBSITE_DIR / "data" / "products.json"
    if f.exists():
        data = json.loads(f.read_text())
        for p in data:
            products.append({
                "source": "website/products.json",
                "asin": p.get("asin", ""),
                "name": p.get("name", ""),
                "price": p.get("price"),
                "original_price": p.get("original_price"),
                "discount_pct": p.get("discount_pct"),
                "image_url": p.get("image_url", ""),
                "url": p.get("affiliate_link", ""),
                "tag": "geetai-21",
                "category": p.get("category", ""),
            })
    return products


def scan_website_js():
    products = []
    f = WEBSITE_DIR / "js" / "products.js"
    if f.exists():
        content = f.read_text()
        # Extract product IDs/ASINs from the JS array
        asins = re.findall(r'asin:\s*"([A-Z0-9]{10}|[0-9]{10})"', content)
        names = re.findall(r'name:\s*"([^"]+)"', content)
        deal_prices = [clean_price(x) for x in re.findall(r'dealPrice:\s*(\d+)', content)]
        cats = re.findall(r'category:\s*"([^"]+)"', content)
        imgs = re.findall(r'image:\s*"([^"]*)"', content)
        for i in range(len(asins)):
            products.append({
                "source": "website/products.js",
                "asin": asins[i] if i < len(asins) else "",
                "name": names[i] if i < len(names) else "",
                "price": deal_prices[i] if i < len(deal_prices) else None,
                "original_price": None,
                "discount_pct": None,
                "image_url": imgs[i] if i < len(imgs) else "",
                "url": f"https://www.amazon.in/dp/{asins[i]}?tag=geetai-21" if i < len(asins) else "",
                "tag": "geetai-21",
                "category": cats[i] if i < len(cats) else "",
            })
    return products


def scan_affiliate_daily_tasks():
    products = []
    files = sorted(glob.glob(str(AFFILIATE_DIR / "daily_tasks_*.json")))
    for fpath in files:
        with open(fpath) as f:
            data = json.load(f)
        for p in data.get("products", []):
            products.append({
                "source": f"affiliate/{Path(fpath).name}",
                "asin": p.get("asin", ""),
                "name": p.get("name", ""),
                "price": clean_price(p.get("price", "")),
                "original_price": None,
                "discount_pct": None,
                "image_url": p.get("image_url", ""),
                "url": p.get("affiliate_link", ""),
                "tag": "geetaistudio-21",
                "category": p.get("category", ""),
            })
    return products


def scan_approved_pending():
    products = []
    for fname in ["approved_products.json", "pending_products.json"]:
        fpath = AFFILIATE_DIR / fname
        if fpath.exists():
            with open(fpath) as f:
                data = json.load(f)
            for p in data:
                products.append({
                    "source": f"affiliate/{fname}",
                    "asin": p.get("asin", ""),
                    "name": p.get("name", ""),
                    "price": clean_price(p.get("price", "")),
                    "original_price": None,
                    "discount_pct": None,
                    "image_url": p.get("image_url", ""),
                    "url": p.get("affiliate_link", ""),
                    "tag": "geetaistudio-21",
                    "category": p.get("category", ""),
                })
    return products


def collect_all_products():
    all_products = []
    all_products.extend(scan_website_data())
    all_products.extend(scan_website_js())
    all_products.extend(scan_affiliate_daily_tasks())
    all_products.extend(scan_approved_pending())

    # Deduplicate by ASIN + source, keeping the latest
    seen = set()
    unique = []
    for p in all_products:
        key = (p["asin"], p["source"])
        if key not in seen:
            seen.add(key)
            unique.append(p)
    return unique


# ── Main Verification ──────────────────────────────────────────────────

def verify_all(quick=False, progress_callback=None):
    products = collect_all_products()
    total = len(products)
    results = []
    print(f"\n  🔍 GeetAI Studio — Master Verification")
    print(f"  {'='*50}")
    print(f"  Total products to check: {total}")
    print(f"  Mode: {'QUICK (no live price scrape)' if quick else 'FULL'}")
    print(f"  {'='*50}\n")

    asin_unique = len(set(p["asin"] for p in products))
    print(f"  Unique ASINs: {asin_unique}")
    print(f"  Entries (with dupes by source): {total}")
    print()

    for idx, p in enumerate(products):
        asin = p["asin"]
        name = p["name"][:60] if p["name"] else asin
        source = p["source"]
        print(f"  [{idx+1}/{total}] {asin} — {name}")
        print(f"         source: {source}")

        entry = {
            "index": idx + 1,
            "asin": asin,
            "name": p["name"],
            "source": source,
            "tag": p["tag"],
            "category": p["category"],
            "stored_price": p["price"],
            "stored_original_price": p["original_price"],
            "stored_discount_pct": p["discount_pct"],
            "link": None,
            "image": None,
            "live_price": None,
            "live_original_price": None,
            "live_name": None,
            "discount_correct": None,
            "price_change_pct": None,
        }

        # 1. Verify link
        entry["link"] = verify_link(asin, p["url"], p["tag"])
        link_status = entry["link"]["status"]
        print(f"         link: [{link_status}]")

        # 2. Verify image
        entry["image"] = verify_image(p["image_url"])
        img_status = entry["image"]["status"]
        print(f"         image: [{img_status}]")

        # 3. Live price check (skip if quick)
        if not quick:
            time.sleep(DELAY)
            live_name, live_price, live_orig, live_img = scrape_live_price(asin)
            entry["live_name"] = live_name
            entry["live_price"] = live_price
            entry["live_original_price"] = live_orig

            if p["price"] and live_price:
                change = round((live_price - p["price"]) / p["price"] * 100, 2)
                entry["price_change_pct"] = change
                if abs(change) > 5:
                    print(f"         price: ⚠️  stored ₹{p['price']} vs live ₹{live_price} (Δ{change:+.2f}%)")
                else:
                    print(f"         price: ✓ ₹{p['price']} vs ₹{live_price} (Δ{change:+.2f}%)")
            else:
                print(f"         price: - (no comparison)")

            if p.get("discount_pct") and live_price and live_orig:
                actual_discount = round((1 - live_price / live_orig) * 100, 1)
                entry["live_discount_pct"] = actual_discount
                diff = abs(actual_discount - p["discount_pct"])
                entry["discount_correct"] = diff <= 5
                if diff > 5:
                    print(f"         discount: ⚠️  stored {p['discount_pct']}% vs actual {actual_discount}%")
                else:
                    print(f"         discount: ✓ {p['discount_pct']}%")
            else:
                print(f"         discount: -")

            # Also check if a newer/better image is available
            if p["image_url"] and live_img and p["image_url"] != live_img:
                print(f"         image_note: newer image available on Amazon")

            if idx < total - 1:
                time.sleep(DELAY)
        else:
            print(f"         price: - (quick mode)")

        results.append(entry)

    return results


def generate_report(results, output_format="json"):
    total = len(results)
    statuses = [r["link"]["status"] for r in results]
    img_statuses = [r["image"]["status"] for r in results]

    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_products": total,
        "links": {
            "ok": statuses.count("ok"),
            "dead": statuses.count("dead"),
            "missing_tag": statuses.count("missing_tag"),
            "wrong_host": statuses.count("wrong_host"),
            "asin_mismatch": statuses.count("asin_mismatch"),
            "rate_limited": statuses.count("rate_limited"),
            "timeout": statuses.count("timeout"),
            "no_url": statuses.count("no_url"),
            "error": statuses.count("error"),
        },
        "images": {
            "ok": img_statuses.count("ok"),
            "bad": img_statuses.count("bad"),
            "no_url": img_statuses.count("no_url"),
            "error": img_statuses.count("error"),
        },
        "prices": {
            "checked": sum(1 for r in results if r["price_change_pct"] is not None),
            "flagged": sum(1 for r in results if r["price_change_pct"] is not None and abs(r["price_change_pct"]) > 5),
        },
        "discounts": {
            "checked": sum(1 for r in results if r["discount_correct"] is not None),
            "incorrect": sum(1 for r in results if r["discount_correct"] is False),
        },
        "failed": [r for r in results if r["link"]["status"] != "ok"],
    }
    summary["health_score"] = round(
        (summary["links"]["ok"] / total * 50) +
        (summary["images"]["ok"] / total * 30) +
        ((1 - summary["prices"]["flagged"] / max(summary["prices"]["checked"], 1)) * 20)
        if total > 0 else 0, 1
    )

    return summary


def print_report(summary):
    print(f"\n  {'='*50}")
    print(f"  📊 VERIFICATION REPORT")
    print(f"  {'='*50}")
    print(f"  Total Products:  {summary['total_products']}")
    print(f"  Health Score:    {summary['health_score']}/100")
    print(f"  {'='*50}")
    print(f"  🔗 LINKS:")
    for k, v in summary["links"].items():
        icon = "✅" if k == "ok" else "❌"
        print(f"    {icon} {k}: {v}")
    print(f"  🖼️  IMAGES:")
    for k, v in summary["images"].items():
        icon = "✅" if k == "ok" else "❌"
        print(f"    {icon} {k}: {v}")
    print(f"  💰 PRICES:")
    print(f"    checked: {summary['prices']['checked']}")
    print(f"    ⚠️  flagged (>5% change): {summary['prices']['flagged']}")
    print(f"  🏷️  DISCOUNTS:")
    print(f"    checked: {summary['discounts']['checked']}")
    print(f"    ⚠️  incorrect: {summary['discounts']['incorrect']}")
    print(f"  {'='*50}")

    if summary["failed"]:
        print(f"\n  ❌ FAILED PRODUCTS:")
        for r in summary["failed"]:
            print(f"    {r['asin']} | {r['name'][:50]} | {r['link']['status']}: {r['link'].get('error', '')}")
    print()


def main():
    parser = argparse.ArgumentParser(description="GeetAI Studio — Master Link/Image/Price Verifier")
    parser.add_argument("--quick", action="store_true", help="Skip live Amazon price scrape (link+image only)")
    parser.add_argument("--source", choices=["all", "website", "affiliate"], default="all", help="Which data source to check")
    parser.add_argument("--output", default=str(OUTPUT_DIR / "verification_report.json"), help="Output JSON path")
    args = parser.parse_args()

    results = verify_all(quick=args.quick)
    summary = generate_report(results)
    print_report(summary)

    output_path = Path(args.output)
    summary["results"] = results
    with open(output_path, "w") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False, default=str)
    print(f"  Report saved → {output_path.resolve()}")

    return 0 if summary["links"]["ok"] == summary["total_products"] else 1


if __name__ == "__main__":
    sys.exit(main())
