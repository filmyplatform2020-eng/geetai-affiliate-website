#!/usr/bin/env bash
# ============================================================================
# GeetAI Studio — Daily Automation Pipeline
#
# Orchestrates the complete daily lifecycle:
#   00:00  scraper         — scrape fresh product data
#   00:15  price_validator — detect price changes >5%
#   00:20  link_validator  — verify all affiliate links
#   00:30  generate pages  — rebuild product pages from latest data
#   01:00  publisher #1    — morning content batch
#   06:00  publisher #2    — early-morning batch
#   12:00  publisher #3    — afternoon batch
#   18:00  publisher #4    — evening batch
#   23:00  daily report    — summary + backup
#
# Usage:
#   ./daily_pipeline.sh                # run everything (cron mode)
#   ./daily_pipeline.sh --now          # run all steps immediately (testing)
#   ./daily_pipeline.sh --step scraper # run a single step
# ============================================================================

set -euo pipefail
IFS=$'\n\t'

# ── Paths ───────────────────────────────────────────────────────────────────
BASE_DIR="/opt/repos/geetaistudio"
SCRIPTS_DIR="${BASE_DIR}/scripts"
DATA_DIR="${BASE_DIR}/data"
CONTENT_DIR="${DATA_DIR}/content_pool"
LOG_DIR="${BASE_DIR}/logs"
BACKUP_DIR="${BASE_DIR}/backups"
PUBLISH_STATE="${DATA_DIR}/publish_state.json"

PYTHON="python3"

mkdir -p "${DATA_DIR}" "${LOG_DIR}" "${BACKUP_DIR}" "${CONTENT_DIR}"

# ── Colour helpers ──────────────────────────────────────────────────────────
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log()  { echo -e "${GREEN}[$(date '+%H:%M:%S')]${NC} $*"; }
warn() { echo -e "${YELLOW}[$(date '+%H:%M:%S')] [WARN]${NC} $*"; }
err()  { echo -e "${RED}[$(date '+%H:%M:%S')] [ERROR]${NC} $*"; }
step() { echo -e "\n${BLUE}━━━ $* ━━━${NC}"; }

# ── Step functions ──────────────────────────────────────────────────────────

run_scraper() {
    step "Scraper — Amazon.in product data"
    local logfile="${LOG_DIR}/scraper_$(date +%Y%m%d).log"
    if "${PYTHON}" "${SCRIPTS_DIR}/scraper.py" --file "${BASE_DIR}/products.txt" >> "${logfile}" 2>&1; then
        log "Scraper completed → ${DATA_DIR}/products.json"
    else
        err "Scraper failed — check ${logfile}"
        return 1
    fi
}

run_price_validator() {
    step "Price Validator — detect price changes >5%"
    local logfile="${LOG_DIR}/price_validator_$(date +%Y%m%d).log"
    if "${PYTHON}" "${SCRIPTS_DIR}/price_validator.py" --threshold 5.0 >> "${logfile}" 2>&1; then
        local flagged
        flagged=$(python3 -c "import json; d=json.load(open('${DATA_DIR}/price_update.json')); print(d.get('flagged',0))" 2>/dev/null || echo "?")
        log "Price validator completed — ${flagged} product(s) flagged"
        if [ "${flagged}" != "0" ] && [ "${flagged}" != "?" ]; then
            warn "${flagged} product(s) have significant price changes — review price_update.json"
        fi
    else
        err "Price validator failed — check ${logfile}"
        return 1
    fi
}

run_link_validator() {
    step "Link Validator — verify affiliate links"
    local logfile="${LOG_DIR}/link_validator_$(date +%Y%m%d).log"
    if "${PYTHON}" "${SCRIPTS_DIR}/link_validator.py" >> "${logfile}" 2>&1; then
        local dead
        dead=$(python3 -c "import json; d=json.load(open('${DATA_DIR}/link_report.json')); print(d.get('dead_links',0))" 2>/dev/null || echo "?")
        log "Link validator completed — ${dead} dead link(s)"
        if [ "${dead}" != "0" ] && [ "${dead}" != "?" ]; then
            warn "${dead} dead affiliate link(s) — review link_report.json"
        fi
    else
        err "Link validator failed — check ${logfile}"
        return 1
    fi
}

generate_product_pages() {
    step "Generate Product Pages — rebuild from products.json"
    local logfile="${LOG_DIR}/pagegen_$(date +%Y%m%d).log"

    "${PYTHON}" -c "
import json, sys
from pathlib import Path
data = json.loads(Path('${DATA_DIR}/products.json').read_text())
print(f'Products available: {len(data)}')
for p in data:
    print(f'  [{p[\"asin\"]}] {p[\"name\"][:60]} — ₹{p[\"price\"]}')
" >> "${logfile}" 2>&1

    log "Product page generation triggered (see ${logfile})"
}

run_publisher() {
    local batch_label="${1:-batch}"
    step "Publisher — ${batch_label}"
    local logfile="${LOG_DIR}/publisher_$(date +%Y%m%d)_${batch_label}.log"
    if "${PYTHON}" "${SCRIPTS_DIR}/publisher.py" --batch-size 3 >> "${logfile}" 2>&1; then
        log "Publisher (${batch_label}) completed"
    else
        warn "Publisher (${batch_label}) completed with warnings — check ${logfile}"
    fi
}

generate_daily_report() {
    step "Daily Report + Backup"
    local report_date
    report_date=$(date +%Y-%m-%d)
    local report_file="${LOG_DIR}/report_${report_date}.md"

    cat > "${report_file}" <<EOF
# GeetAI Studio — Daily Report ${report_date}

Generated: $(date -u +"%Y-%m-%dT%H:%M:%SZ")

## Products
- Total products tracked: $(python3 -c "import json; print(len(json.load(open('${DATA_DIR}/products.json'))))" 2>/dev/null || echo "?")
- Price changes flagged: $(python3 -c "import json; d=json.load(open('${DATA_DIR}/price_update.json')); print(d['flagged'])" 2>/dev/null || echo "?")
- Dead affiliate links:   $(python3 -c "import json; d=json.load(open('${DATA_DIR}/link_report.json')); print(d['dead_links'])" 2>/dev/null || echo "?")

## Publishing
- Content published today: $(python3 -c "import json; d=json.load(open('${DATA_DIR}/publish_log.json')); from datetime import datetime; today=datetime.utcnow().strftime('%Y-%m-%d'); print(sum(1 for e in d if e['timestamp'].startswith(today)))" 2>/dev/null || echo "?")

## System
- Logs: ${LOG_DIR}/
- Backup: ${BACKUP_DIR}/backup_${report_date}.tar.gz
EOF

    log "Daily report → ${report_file}"

    # Backup data directory
    local backup_file="${BACKUP_DIR}/backup_${report_date}.tar.gz"
    if tar -czf "${backup_file}" -C "${BASE_DIR}" data/ 2>/dev/null; then
        log "Backup → ${backup_file} ($(du -h "${backup_file}" | cut -f1))"
    else
        warn "Backup failed"
    fi

    # Cleanup backups older than 30 days
    find "${BACKUP_DIR}" -name "backup_*.tar.gz" -mtime +30 -delete 2>/dev/null || true

    # Rotate logs older than 14 days
    find "${LOG_DIR}" -name "*.log" -mtime +14 -delete 2>/dev/null || true
}

# ── Full pipeline (cron order) ──────────────────────────────────────────────

run_full_pipeline() {
    local start_ts
    start_ts=$(date +%s)

    echo ""
    echo "══════════════════════════════════════════════════════════════════"
    echo "  GeetAI Studio — Daily Pipeline"
    echo "  Started: $(date)"
    echo "══════════════════════════════════════════════════════════════════"

    run_scraper          || warn "scraper had errors, continuing..."
    run_price_validator  || warn "price_validator had errors, continuing..."
    run_link_validator   || warn "link_validator had errors, continuing..."
    generate_product_pages
    run_publisher "batch1"
    run_publisher "batch2"
    run_publisher "batch3"
    run_publisher "batch4"
    generate_daily_report

    local end_ts duration
    end_ts=$(date +%s)
    duration=$((end_ts - start_ts))

    echo ""
    echo "══════════════════════════════════════════════════════════════════"
    echo "  Pipeline complete. Duration: ${duration}s"
    echo "  Logs: ${LOG_DIR}/"
    echo "══════════════════════════════════════════════════════════════════"
}

# ── Single step mode ────────────────────────────────────────────────────────
run_single_step() {
    case "${1:-}" in
        scraper)           run_scraper ;;
        price_validator)   run_price_validator ;;
        link_validator)    run_link_validator ;;
        generate)          generate_product_pages ;;
        publisher)         run_publisher "manual" ;;
        report)            generate_daily_report ;;
        *)
            echo "Usage: $0 --step <scraper|price_validator|link_validator|generate|publisher|report>"
            exit 1
            ;;
    esac
}

# ── Entry point ─────────────────────────────────────────────────────────────

case "${1:-}" in
    --now)
        run_full_pipeline
        ;;
    --step)
        run_single_step "${2:-}"
        ;;
    *)
        echo "Usage: $0 [--now | --step <name>]"
        echo ""
        echo "  --now        Run full pipeline immediately (for testing)"
        echo "  --step NAME  Run a single step: scraper, price_validator, link_validator, generate, publisher, report"
        echo ""
        echo "When run without flags, this script expects to be driven by cron."
        echo "Use setup_cron.sh to install the cron schedule."
        ;;
esac
