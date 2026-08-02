#!/usr/bin/env bash
# ============================================================================
# GeetAI Studio — Cron Job Installer
#
# Installs the daily automation pipeline as cron entries on a Linux VPS.
#   - Copies scripts to /opt/repos/geetaistudio/scripts/
#   - Creates log directories
#   - Sets up log rotation via logrotate
#   - Creates cron entries for the full daily schedule
#   - Performs a dry-run test on each script
#
# Usage (run as root or with sudo):
#   sudo bash setup_cron.sh
#   sudo bash setup_cron.sh --test-only       # test scripts without installing cron
#   sudo bash setup_cron.sh --user aniket     # install for a specific user
# ============================================================================

set -euo pipefail

# ── Configuration ───────────────────────────────────────────────────────────
TARGET_USER="${SUDO_USER:-${USER}}"
BASE_DIR="/opt/repos/geetaistudio"
SCRIPTS_DIR="${BASE_DIR}/scripts"
DATA_DIR="${BASE_DIR}/data"
CONTENT_DIR="${DATA_DIR}/content_pool"
LOG_DIR="${BASE_DIR}/logs"
BACKUP_DIR="${BASE_DIR}/backups"
PRODUCTS_TXT="${BASE_DIR}/products.txt"

PYTHON="python3"
PIP="${PYTHON} -m pip"

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; BLUE='\033[0;34m'; NC='\033[0m'
ok()  { echo -e "  ${GREEN}[OK]${NC} $*"; }
fail() { echo -e "  ${RED}[FAIL]${NC} $*"; }
info() { echo -e "  ${BLUE}[*]${NC} $*"; }

# ── Parse arguments ─────────────────────────────────────────────────────────
TEST_ONLY=false
while [[ $# -gt 0 ]]; do
    case "$1" in
        --test-only) TEST_ONLY=true; shift ;;
        --user)      TARGET_USER="$2"; shift 2 ;;
        *)           echo "Unknown flag: $1"; exit 1 ;;
    esac
done

echo ""
echo "═══════════════════════════════════════════════════════════"
echo "  GeetAI Studio — Cron Setup"
echo "  User:  ${TARGET_USER}"
echo "  Base:  ${BASE_DIR}"
echo "═══════════════════════════════════════════════════════════"
echo ""

# ── 1. Create directory structure ───────────────────────────────────────────
info "Creating directory structure ..."
mkdir -p "${SCRIPTS_DIR}" "${DATA_DIR}" "${CONTENT_DIR}" "${LOG_DIR}" "${BACKUP_DIR}"
ok "Directories created"

# ── 2. Copy scripts ─────────────────────────────────────────────────────────
info "Copying scripts to ${SCRIPTS_DIR} ..."
SCRIPT_FILES=(
    "scraper.py"
    "price_validator.py"
    "link_validator.py"
    "publisher.py"
    "daily_pipeline.sh"
)
for f in "${SCRIPT_FILES[@]}"; do
    if [ -f "${f}" ]; then
        cp "${f}" "${SCRIPTS_DIR}/${f}"
        chmod +x "${SCRIPTS_DIR}/${f}"
        ok "  ${f}"
    elif [ -f "${SCRIPTS_DIR}/${f}" ]; then
        chmod +x "${SCRIPTS_DIR}/${f}"
        ok "  ${f} (already in place)"
    else
        fail "  ${f} — NOT FOUND (expected in current dir or ${SCRIPTS_DIR})"
    fi
done

# ── 3. Set permissions ──────────────────────────────────────────────────────
info "Setting ownership to ${TARGET_USER} ..."
chown -R "${TARGET_USER}:${TARGET_USER}" "${BASE_DIR}" 2>/dev/null || warn "could not chown (may need root)"
ok "Ownership set"

# ── 4. Install dependencies ─────────────────────────────────────────────────
info "Checking Python dependencies ..."
if ! command -v "${PYTHON}" &>/dev/null; then
    fail "python3 not found — install Python 3.9+ first"
    exit 1
fi
ok "  python3: $(${PYTHON} --version)"

REQUIRED_PACKAGES=("requests" "beautifulsoup4")
MISSING_PACKAGES=()
for pkg in "${REQUIRED_PACKAGES[@]}"; do
    if ! ${PYTHON} -c "import ${pkg//-/_}" &>/dev/null 2>&1; then
        MISSING_PACKAGES+=("${pkg}")
    fi
done

if [ ${#MISSING_PACKAGES[@]} -gt 0 ]; then
    info "Installing missing packages: ${MISSING_PACKAGES[*]} ..."
    ${PIP} install --quiet "${MISSING_PACKAGES[@]}" 2>&1 || {
        fail "pip install failed — run: pip install requests beautifulsoup4"
        exit 1
    }
fi
ok "Python dependencies satisfied"

# ── 5. Bootstrap products.txt if missing ────────────────────────────────────
if [ ! -f "${PRODUCTS_TXT}" ]; then
    info "Creating default products.txt ..."
    cat > "${PRODUCTS_TXT}" <<'EOF'
# GeetAI Studio — Product URL/ASIN list (one per line)
# Lines starting with # are ignored
B0C7R4LX9D
B0D9LCH4PW
B09G9B33JG
B0CJ5HP7K4
B0CWRP6MLN
B0DJL3D32X
EOF
    chown "${TARGET_USER}:${TARGET_USER}" "${PRODUCTS_TXT}" 2>/dev/null || true
    ok "products.txt created with 6 default ASINs"
else
    ok "products.txt exists"
fi

# ── 6. Test each script ─────────────────────────────────────────────────────
echo ""
info "Testing scripts (dry-run / syntax check) ..."

test_script() {
    local name="$1"
    local path="${SCRIPTS_DIR}/${name}"
    if [ ! -f "${path}" ]; then
        fail "  ${name} — file not found"
        return 1
    fi
    if [[ "${name}" == *.py ]]; then
        if ${PYTHON} -c "import py_compile; py_compile.compile('${path}', doraise=True)" 2>/dev/null; then
            ok "  ${name} — syntax OK"
        else
            fail "  ${name} — syntax error"
            return 1
        fi
    elif [[ "${name}" == *.sh ]]; then
        if bash -n "${path}" 2>/dev/null; then
            ok "  ${name} — syntax OK"
        else
            fail "  ${name} — syntax error"
            return 1
        fi
    fi
}

test_script "scraper.py"
test_script "price_validator.py"
test_script "link_validator.py"
test_script "publisher.py"
test_script "daily_pipeline.sh"

# ── 7. Set up cron ──────────────────────────────────────────────────────────
CRON_MARKER="# geetai-studio-pipeline"
CRON_ENTRIES="
${CRON_MARKER} — DO NOT EDIT BETWEEN MARKERS
0  0  * * * ${TARGET_USER} ${SCRIPTS_DIR}/daily_pipeline.sh --step scraper         >> ${LOG_DIR}/cron.log 2>&1
15 0  * * * ${TARGET_USER} ${SCRIPTS_DIR}/daily_pipeline.sh --step price_validator >> ${LOG_DIR}/cron.log 2>&1
20 0  * * * ${TARGET_USER} ${SCRIPTS_DIR}/daily_pipeline.sh --step link_validator  >> ${LOG_DIR}/cron.log 2>&1
30 0  * * * ${TARGET_USER} ${SCRIPTS_DIR}/daily_pipeline.sh --step generate        >> ${LOG_DIR}/cron.log 2>&1
0  1  * * * ${TARGET_USER} ${SCRIPTS_DIR}/daily_pipeline.sh --step publisher      >> ${LOG_DIR}/cron.log 2>&1
0  6  * * * ${TARGET_USER} ${SCRIPTS_DIR}/daily_pipeline.sh --step publisher      >> ${LOG_DIR}/cron.log 2>&1
0 12  * * * ${TARGET_USER} ${SCRIPTS_DIR}/daily_pipeline.sh --step publisher      >> ${LOG_DIR}/cron.log 2>&1
0 18  * * * ${TARGET_USER} ${SCRIPTS_DIR}/daily_pipeline.sh --step publisher      >> ${LOG_DIR}/cron.log 2>&1
0 23  * * * ${TARGET_USER} ${SCRIPTS_DIR}/daily_pipeline.sh --step report          >> ${LOG_DIR}/cron.log 2>&1
${CRON_MARKER} — END
"

if [ "${TEST_ONLY}" = false ]; then
    info "Installing cron entries ..."
    TEMP_CRON=$(mktemp)
    crontab -u "${TARGET_USER}" -l 2>/dev/null | sed "/${CRON_MARKER}/,/${CRON_MARKER}/d" > "${TEMP_CRON}" || true
    echo "${CRON_ENTRIES}" >> "${TEMP_CRON}"
    crontab -u "${TARGET_USER}" "${TEMP_CRON}"
    rm -f "${TEMP_CRON}"
    ok "Cron installed for user ${TARGET_USER}"

    echo ""
    echo "Installed cron schedule:"
    echo "──────────────────────────────────────────────────────────────"
    crontab -u "${TARGET_USER}" -l 2>/dev/null | grep -A9 "${CRON_MARKER}" || echo "  (not found)"
    echo "──────────────────────────────────────────────────────────────"
else
    info "Test-only mode — cron NOT installed."
fi

# ── 8. Set up logrotate ─────────────────────────────────────────────────────
LOGROTATE_CONF="/etc/logrotate.d/geetaistudio"

if [ "${TEST_ONLY}" = false ] && [ "$(id -u)" -eq 0 ]; then
    info "Setting up logrotate ..."
    cat > "${LOGROTATE_CONF}" <<EOF
${LOG_DIR}/*.log {
    daily
    rotate 14
    compress
    delaycompress
    missingok
    notifempty
    copytruncate
    create 644 ${TARGET_USER} ${TARGET_USER}
}
EOF
    ok "logrotate config → ${LOGROTATE_CONF}"
elif [ "${TEST_ONLY}" = false ]; then
    warn "Not running as root — logrotate not configured."
    info "To set up logrotate manually, create ${LOGROTATE_CONF} as root."
fi

# ── Done ────────────────────────────────────────────────────────────────────
echo ""
echo "═══════════════════════════════════════════════════════════"
echo "  Setup complete."
echo ""
echo "  Data:   ${DATA_DIR}/"
echo "  Logs:   ${LOG_DIR}/"
echo "  Scripts: ${SCRIPTS_DIR}/"
echo ""
echo "  Run the pipeline manually:"
echo "    ${SCRIPTS_DIR}/daily_pipeline.sh --now"
echo "═══════════════════════════════════════════════════════════"
