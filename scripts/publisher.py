#!/usr/bin/env python3
"""Content publisher for GeetAI Studio — distributes to WordPress, Medium, Dev.to.

Reads content from content_pool/ directory and publishes to configured platforms.
Supports: WordPress.com REST API, Medium API, Dev.to API.

Platform credentials are read from environment variables or ~/.geetai/config.json.

Usage:
    python3 publisher.py                          # publish all pending
    python3 publisher.py --platform wordpress     # single platform
    python3 publisher.py --dry-run                # preview only
    python3 publisher.py --batch-size 3           # limit posts this run
"""

import json
import os
import sys
import time
import hashlib
import argparse
from datetime import datetime, timezone
from pathlib import Path
from glob import glob
from typing import Optional

import requests

DATA_DIR = Path("/opt/repos/geetaistudio/data")
CONTENT_DIR = Path("/opt/repos/geetaistudio/data/content_pool")
LOG_FILE = DATA_DIR / "publish_log.json"
STATE_FILE = DATA_DIR / "publish_state.json"

CREDENTIALS_PATHS = [
    Path.home() / ".geetai" / "config.json",
    Path("config.json"),
]

PLATFORM_CONFIGS = {
    "wordpress": {
        "api_url": "https://public-api.wordpress.com/rest/v1.1",
        "rate_limit_delay": 3,
        "post_limit_per_hour": 10,
    },
    "medium": {
        "api_url": "https://api.medium.com/v1",
        "rate_limit_delay": 5,
        "post_limit_per_hour": 5,
    },
    "devto": {
        "api_url": "https://dev.to/api",
        "rate_limit_delay": 3,
        "post_limit_per_hour": 10,
    },
}


def load_credentials():
    for path in CREDENTIALS_PATHS:
        if path.exists():
            try:
                return json.loads(path.read_text())
            except (json.JSONDecodeError, OSError):
                continue

    creds = {}
    env_map = {
        "wordpress": {
            "site_url": os.environ.get("WP_SITE_URL"),
            "username": os.environ.get("WP_USERNAME"),
            "password": os.environ.get("WP_APP_PASSWORD"),
        },
        "medium": {
            "token": os.environ.get("MEDIUM_TOKEN"),
            "user_id": os.environ.get("MEDIUM_USER_ID"),
        },
        "devto": {
            "api_key": os.environ.get("DEVTO_API_KEY"),
        },
    }

    for platform, env_vars in env_map.items():
        if any(env_vars.values()):
            creds[platform] = {k: v for k, v in env_vars.items() if v}

    return creds


def load_state():
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text())
        except (json.JSONDecodeError, OSError):
            pass
    return {"published": {}, "last_run": None}


def save_state(state):
    state["last_run"] = datetime.now(timezone.utc).isoformat()
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)


def load_log():
    if LOG_FILE.exists():
        try:
            return json.loads(LOG_FILE.read_text())
        except (json.JSONDecodeError, OSError):
            pass
    return []


def save_log(log):
    with open(LOG_FILE, "w") as f:
        json.dump(log, f, indent=2, ensure_ascii=False)


def find_content():
    patterns = [
        str(CONTENT_DIR / "*.json"),
        str(CONTENT_DIR / "*.md"),
        str(CONTENT_DIR / "*" / "*.json"),
        str(CONTENT_DIR / "*" / "*.md"),
    ]
    files = []
    for pattern in patterns:
        files.extend(glob(pattern))
    return sorted(files)


def parse_content(filepath):
    path = Path(filepath)
    if path.suffix == ".json":
        try:
            data = json.loads(path.read_text())
            return data.get("title", path.stem), data
        except (json.JSONDecodeError, OSError):
            return path.stem, None

    if path.suffix == ".md":
        text = path.read_text()
        parts = text.split("---", 2)
        if len(parts) >= 3:
            return parts[1].strip().split("\n")[0] if parts[1].strip() else path.stem, {
                "title": path.stem,
                "content": parts[2].strip(),
                "format": "markdown",
            }
        first_line = text.strip().split("\n")[0].lstrip("#").strip()
        return first_line or path.stem, {"title": path.stem, "content": text.strip(), "format": "markdown"}

    return path.stem, None


def content_hash(content):
    return hashlib.md5(json.dumps(content, sort_keys=True, default=str).encode()).hexdigest()[:12]


def publish_wordpress(creds, content):
    if not creds.get("site_url"):
        return {"error": "WP_SITE_URL not configured"}
    site_url = creds["site_url"]
    username = creds.get("username")
    password = creds.get("password")

    if not username or not password:
        return {"error": "WP_USERNAME or WP_APP_PASSWORD not configured"}

    post_data = {
        "title": content.get("title", "Untitled"),
        "content": content.get("content", ""),
        "status": content.get("status", "draft"),
        "categories": content.get("categories", []),
        "tags": content.get("tags", []),
    }

    try:
        resp = requests.post(
            f"https://public-api.wordpress.com/rest/v1.1/sites/{site_url}/posts/new",
            auth=(username, password),
            json=post_data,
            timeout=30,
        )
        if resp.status_code in (200, 201):
            data = resp.json()
            return {"ok": True, "id": data.get("ID"), "url": data.get("URL")}
        return {"error": f"HTTP {resp.status_code}", "detail": resp.text[:300]}
    except requests.RequestException as e:
        return {"error": str(e)}


def publish_medium(creds, content):
    token = creds.get("token")
    if not token:
        return {"error": "MEDIUM_TOKEN not configured"}

    user_id = creds.get("user_id")
    if not user_id:
        try:
            resp = requests.get(
                "https://api.medium.com/v1/me",
                headers={"Authorization": f"Bearer {token}"},
                timeout=15,
            )
            if resp.status_code == 200:
                user_id = resp.json().get("data", {}).get("id")
            else:
                return {"error": f"failed to get user: HTTP {resp.status_code}"}
        except requests.RequestException as e:
            return {"error": str(e)}

    post_data = {
        "title": content.get("title", "Untitled"),
        "contentFormat": content.get("format", "markdown"),
        "content": content.get("content", ""),
        "tags": content.get("tags", []),
        "publishStatus": content.get("status", "draft"),
    }

    try:
        resp = requests.post(
            f"https://api.medium.com/v1/users/{user_id}/posts",
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            },
            json=post_data,
            timeout=30,
        )
        if resp.status_code in (200, 201):
            data = resp.json()
            return {"ok": True, "id": data.get("data", {}).get("id"), "url": data.get("data", {}).get("url")}
        return {"error": f"HTTP {resp.status_code}", "detail": resp.text[:300]}
    except requests.RequestException as e:
        return {"error": str(e)}


def publish_devto(creds, content):
    api_key = creds.get("api_key")
    if not api_key:
        return {"error": "DEVTO_API_KEY not configured"}

    article = {
        "article": {
            "title": content.get("title", "Untitled"),
            "body_markdown": content.get("content", ""),
            "published": content.get("status") == "publish",
            "tags": content.get("tags", []),
            "canonical_url": content.get("canonical_url", ""),
        }
    }

    try:
        resp = requests.post(
            "https://dev.to/api/articles",
            headers={
                "api-key": api_key,
                "Content-Type": "application/json",
            },
            json=article,
            timeout=30,
        )
        if resp.status_code in (200, 201):
            data = resp.json()
            return {"ok": True, "id": data.get("id"), "url": data.get("url")}
        return {"error": f"HTTP {resp.status_code}", "detail": resp.text[:300]}
    except requests.RequestException as e:
        return {"error": str(e)}


PUBLISHERS = {
    "wordpress": publish_wordpress,
    "medium": publish_medium,
    "devto": publish_devto,
}


def run(platforms=None, batch_size=None, dry_run=False):
    credentials = load_credentials()
    state = load_state()
    log = load_log()

    active_platforms = platforms or list(credentials.keys())
    active_platforms = [p for p in active_platforms if p in credentials and p in PUBLISHERS]

    if not active_platforms:
        print("  [ERROR] no platforms configured. Set env vars or create config.json.")
        print("  Required env vars:")
        print("    WordPress: WP_SITE_URL, WP_USERNAME, WP_APP_PASSWORD")
        print("    Medium:    MEDIUM_TOKEN, MEDIUM_USER_ID")
        print("    Dev.to:    DEVTO_API_KEY")
        sys.exit(1)

    print(f"  Platforms: {', '.join(active_platforms)}")
    content_files = find_content()

    if not content_files:
        print("  [WARN] no content found in content_pool/")
        return

    print(f"  Content files found: {len(content_files)}")
    published_count = 0

    for filepath in content_files:
        if batch_size and published_count >= batch_size:
            print(f"  [LIMIT] batch size {batch_size} reached.")
            break

        chash = content_hash(Path(filepath).read_text())
        if state["published"].get(chash):
            continue

        title, content = parse_content(filepath)
        if content is None:
            print(f"  [SKIP] {filepath} — could not parse")
            continue

        print(f"\n  [{Path(filepath).name}] {title[:80]}")

        for platform in active_platforms:
            if dry_run:
                print(f"    [{platform}] [DRY-RUN] would publish")
                continue

            publisher_fn = PUBLISHERS[platform]
            result = publisher_fn(credentials.get(platform, {}), content)

            entry = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "content_file": str(filepath),
                "content_hash": chash,
                "title": title,
                "platform": platform,
                "result": result,
            }
            log.append(entry)

            if result.get("ok"):
                print(f"    [{platform}] published → {result.get('url', '?')}")
                state["published"][chash] = True
            else:
                print(f"    [{platform}] FAILED: {result.get('error', '?')[:100]}")

            time.sleep(PLATFORM_CONFIGS.get(platform, {}).get("rate_limit_delay", 3))

        published_count += 1

    save_state(state)
    save_log(log)
    print(f"\n  Done. {published_count} content items processed.")
    print(f"  Log → {LOG_FILE}")


def main():
    parser = argparse.ArgumentParser(
        description="Publish GeetAI Studio content to WordPress, Medium, and Dev.to"
    )
    parser.add_argument(
        "--platform",
        choices=["wordpress", "medium", "devto"],
        nargs="+",
        help="Platform(s) to publish to (default: all configured)",
    )
    parser.add_argument("--batch-size", type=int, help="Max posts to publish this run")
    parser.add_argument("--dry-run", action="store_true", help="Preview without publishing")
    args = parser.parse_args()

    run(platforms=args.platform, batch_size=args.batch_size, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
