#!/usr/bin/env bash
# ==============================================================================
# Automated Student Environment Setup Script for macOS (Intel & Apple Silicon)
# Course: Business Intelligence and Big Data Analysis (01 31 0367 00) - IFE, TUL
# ==============================================================================
# Features:
#   - Works on both Apple Silicon (M1/M2/M3/M4) and Intel Macs
#   - Works WITH or WITHOUT Xcode Command Line Tools (avoids the 20-minute
#     Xcode CLT download trap by using official universal2 binaries & curl/unzip
#     when Xcode CLT is absent!)
#   - Installs Python 3.12, VS Code, shared ~/Courses/.venv, course libraries, and Jupyter kernel
#   - Skips pip downloads and VS Code extension reinstalls when already satisfied
# ==============================================================================

set -euo pipefail

REPO_URL="${1:-https://github.com/tmkk1/ife_bi_bigdata_student.git}"
TODAY_STR="$(date +%Y-%m-%d)"
TARGET_DIR_NAME="${2:-ife_bi_bigdata_student_${TODAY_STR}}"

CYAN='\033[0;36m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

step() {
    echo ""
    echo -e "${CYAN}====================================================================${NC}"
    echo -e "${CYAN}  $1${NC}"
    echo -e "${CYAN}====================================================================${NC}"
}

ok()   { echo -e "  ${GREEN}[OK]${NC}   $1"; }
info() { echo -e "  ${YELLOW}[INFO]${NC} $1"; }
err()  { echo -e "  ${RED}[FAIL]${NC} $1"; }

# ------------------------------------------------------------------------------
# STEP 1: Evaluate Local macOS Environment
# ------------------------------------------------------------------------------
step "STEP 1: Evaluating Local macOS Environment"

OS_VER="$(sw_vers -productVersion 2>/dev/null || echo 'Unknown')"
ARCH="$(uname -m)"
echo "  macOS Version : ${OS_VER}"
echo "  Architecture  : ${ARCH}"

HAS_XCODE_CLT=0
if xcode-select -p >/dev/null 2>&1; then
    HAS_XCODE_CLT=1
    ok "Xcode Command Line Tools are installed ($(xcode-select -p))."
else
    info "Xcode Command Line Tools are NOT installed."
    info "Bypassing /usr/bin/python3 and /usr/bin/git shims so we don't get stuck waiting for Xcode download!"
fi

HAS_BREW=0
BREW_BIN=""
if [ -x "/opt/homebrew/bin/brew" ]; then
    HAS_BREW=1
    BREW_BIN="/opt/homebrew/bin/brew"
    eval "$(/opt/homebrew/bin/brew shellenv)"
elif [ -x "/usr/local/bin/brew" ]; then
    HAS_BREW=1
    BREW_BIN="/usr/local/bin/brew"
    eval "$(/usr/local/bin/brew shellenv)"
elif command -v brew >/dev/null 2>&1; then
    HAS_BREW=1
    BREW_BIN="$(command -v brew)"
fi

if [ "$HAS_BREW" -eq 1 ]; then
    ok "Homebrew is available (${BREW_BIN})."
else
    info "Homebrew not detected (not required; official standalone installers will be used)."
fi

# ------------------------------------------------------------------------------
# STEP 2: Check / Install Python (Requires Python 3.11+)
# ------------------------------------------------------------------------------
step "STEP 2: Checking Python Installation (Requires Python 3.11+)"

PYTHON_EXE=""

find_valid_python() {
    local mode="${1:-preferred}"
    local py_check
    if [ "$mode" = "any" ]; then
        py_check="import sys, venv, ensurepip; sys.exit(0 if sys.version_info >= (3, 11) else 1)"
    else
        py_check="import sys, venv, ensurepip; sys.exit(0 if (3, 11) <= sys.version_info < (3, 14) else 1)"
    fi

    local candidates=(
        "/Library/Frameworks/Python.framework/Versions/3.12/bin/python3"
        "/Library/Frameworks/Python.framework/Versions/3.11/bin/python3"
        "/Library/Frameworks/Python.framework/Versions/3.13/bin/python3"
        "/opt/homebrew/bin/python3.12"
        "/opt/homebrew/bin/python3.11"
        "/opt/homebrew/bin/python3.13"
        "/opt/homebrew/bin/python3"
        "/usr/local/bin/python3.12"
        "/usr/local/bin/python3.11"
        "/usr/local/bin/python3.13"
        "/usr/local/bin/python3"
    )
    # Only check /usr/bin/python3 if Xcode CLT is actually installed (otherwise it pops up a blocking GUI dialog!)
    if [ "$HAS_XCODE_CLT" -eq 1 ]; then
        candidates+=("/usr/bin/python3")
    fi

    for cand in "${candidates[@]}"; do
        if [ -x "$cand" ]; then
            if "$cand" -c "$py_check" >/dev/null 2>&1; then
                PYTHON_EXE="$cand"
                return 0
            fi
        fi
    done
    return 1
}

if ! find_valid_python "preferred"; then
    info "Python 3.11-3.13 not found. Installing official Python 3.12 (universal2 macOS package, no Xcode required)..."
    PKG_URL="https://www.python.org/ftp/python/3.12.7/python-3.12.7-macos11.pkg"
    PKG_PATH="/tmp/python-3.12.7-macos11.pkg"
    curl -fSL "$PKG_URL" -o "$PKG_PATH"

    info "Installing Python 3.12 into /Library/Frameworks (you may be prompted for your Mac login password)..."
    if sudo installer -pkg "$PKG_PATH" -target /; then
        ok "Python 3.12 package installed successfully."
    else
        info "Opening Python installer window. Please complete the installer steps and wait..."
        open -W "$PKG_PATH"
    fi

    # Install SSL certificates bundled with python.org macOS installer
    CERT_CMD="/Applications/Python 3.12/Install Certificates.command"
    if [ -f "$CERT_CMD" ]; then
        sh "$CERT_CMD" >/dev/null 2>&1 || true
    fi

    find_valid_python "preferred" || find_valid_python "any" || true
fi

if [ -z "$PYTHON_EXE" ]; then
    err "Could not locate Python 3.11+ after installation. Please install Python 3.12 from https://www.python.org/downloads/macos/ and re-run this script."
    exit 1
fi

PY_VER="$("$PYTHON_EXE" --version)"
ok "Using ${PY_VER} at: ${PYTHON_EXE}"

# Ensure SSL certificates are configured if using python.org framework build
PY_SHORT_VER="$("$PYTHON_EXE" -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")"
if [ -f "/Applications/Python ${PY_SHORT_VER}/Install Certificates.command" ]; then
    sh "/Applications/Python ${PY_SHORT_VER}/Install Certificates.command" >/dev/null 2>&1 || true
fi

# ------------------------------------------------------------------------------
# STEP 3: Check / Install Visual Studio Code
# ------------------------------------------------------------------------------
step "STEP 3: Checking Visual Studio Code"

CODE_APP=""
if [ -d "/Applications/Visual Studio Code.app" ]; then
    CODE_APP="/Applications/Visual Studio Code.app"
elif [ -d "$HOME/Applications/Visual Studio Code.app" ]; then
    CODE_APP="$HOME/Applications/Visual Studio Code.app"
fi

if [ -z "$CODE_APP" ]; then
    info "Visual Studio Code not found. Downloading VS Code Universal for macOS..."
    VSCODE_ZIP="/tmp/VSCode-darwin-universal.zip"
    curl -fSL "https://update.code.visualstudio.com/latest/darwin-universal/stable" -o "$VSCODE_ZIP"
    info "Extracting Visual Studio Code to /Applications..."
    if unzip -q -o "$VSCODE_ZIP" -d "/Applications" 2>/dev/null; then
        CODE_APP="/Applications/Visual Studio Code.app"
    else
        mkdir -p "$HOME/Applications"
        unzip -q -o "$VSCODE_ZIP" -d "$HOME/Applications"
        CODE_APP="$HOME/Applications/Visual Studio Code.app"
    fi
    xattr -dr com.apple.quarantine "$CODE_APP" 2>/dev/null || true
    rm -f "$VSCODE_ZIP"
fi

CODE_CLI="${CODE_APP}/Contents/Resources/app/bin/code"
if [ -x "$CODE_CLI" ]; then
    ok "VS Code found at: ${CODE_APP}"
    info "Checking required VS Code extensions (Python, Jupyter & Data Wrangler)..."
    INSTALLED_EXTS="$("$CODE_CLI" --list-extensions 2>/dev/null | tr '[:upper:]' '[:lower:]' || true)"
    for ext in "ms-python.python" "ms-toolsai.jupyter" "ms-toolsai.datawrangler"; do
        ext_lower="$(printf '%s' "$ext" | tr '[:upper:]' '[:lower:]')"
        if printf '%s\n' "$INSTALLED_EXTS" | grep -qx "$ext_lower"; then
            ok "VS Code extension already installed: ${ext}"
        else
            info "Installing VS Code extension: ${ext}..."
            "$CODE_CLI" --install-extension "$ext" --force >/dev/null 2>&1 || true
        fi
    done
    ok "VS Code Python, Jupyter & Data Wrangler extensions ready."
else
    info "VS Code CLI binary not found; you can install extensions manually inside VS Code."
fi

# ------------------------------------------------------------------------------
# STEP 4: Sync Course Repository Structure
# ------------------------------------------------------------------------------
step "STEP 4: Setting Up Course Directory Structure & Files"

SCRIPT_SOURCE="${BASH_SOURCE[0]:-}"
if [ -n "${SCRIPT_SOURCE}" ] && [ -f "${SCRIPT_SOURCE}" ]; then
    SCRIPT_DIR="$(cd "$(dirname "${SCRIPT_SOURCE}")" && pwd)"
else
    SCRIPT_DIR="$(pwd)"
fi

# Check if we are already inside the course repository
if [ -f "${SCRIPT_DIR}/requirements.txt" ] && [ -d "${SCRIPT_DIR}/03_labs_student_starters" ]; then
    REPO_ROOT="$SCRIPT_DIR"
    ok "Already running inside course repository: ${REPO_ROOT}"
    if [ -d "${REPO_ROOT}/.git" ] && [ "$HAS_XCODE_CLT" -eq 1 ]; then
        info "Pulling latest updates from Git remote..."
        (cd "$REPO_ROOT" && git pull --ff-only) || info "Keeping existing local files."
    fi
else
    mkdir -p "${HOME}/Courses"
    BASE_REPO_ROOT="${HOME}/Courses/${TARGET_DIR_NAME}"
    REPO_ROOT="${BASE_REPO_ROOT}"
    if [ -e "${REPO_ROOT}" ]; then
        _ver=2
        while [ -e "${BASE_REPO_ROOT}_v${_ver}" ]; do
            _ver=$((_ver + 1))
        done
        REPO_ROOT="${BASE_REPO_ROOT}_v${_ver}"
        info "Existing folder found at ${BASE_REPO_ROOT}; creating fresh session folder: ${REPO_ROOT}"
    fi

    # Determine if real Git is available without triggering Xcode CLT popup
    REAL_GIT=""
    if [ -x "/opt/homebrew/bin/git" ]; then
        REAL_GIT="/opt/homebrew/bin/git"
    elif [ -x "/usr/local/bin/git" ]; then
        REAL_GIT="/usr/local/bin/git"
    elif [ "$HAS_XCODE_CLT" -eq 1 ] && [ -x "/usr/bin/git" ]; then
        REAL_GIT="/usr/bin/git"
    fi

    if [ -n "$REAL_GIT" ]; then
        info "Cloning student repository from ${REPO_URL} into ${REPO_ROOT}..."
        "$REAL_GIT" clone "$REPO_URL" "$REPO_ROOT"
    else
        info "Git/Xcode CLT not installed; downloading repository ZIP directly via curl..."
        ZIP_URL="${REPO_URL%.git}/archive/refs/heads/main.zip"
        TMP_ZIP="/tmp/ife_bi_course.zip"
        TMP_EXTRACT="/tmp/ife_bi_course_extract"
        curl -fSL "$ZIP_URL" -o "$TMP_ZIP"
        rm -rf "$TMP_EXTRACT"
        mkdir -p "$TMP_EXTRACT"
        unzip -q "$TMP_ZIP" -d "$TMP_EXTRACT"
        INNER_DIR="$(find "$TMP_EXTRACT" -mindepth 1 -maxdepth 1 -type d | head -n 1)"
        mkdir -p "$REPO_ROOT"
        cp -R "${INNER_DIR}/." "$REPO_ROOT/"
        rm -rf "$TMP_ZIP" "$TMP_EXTRACT"
    fi

    # Carry forward upstream Parquet outputs from the most recent previous lab folder (if any)
    _new_sandbox="${REPO_ROOT}/03_labs_student_starters/sandbox_outputs"
    _prev_sandbox=""
    while IFS= read -r _cand_dir; do
        [ -z "$_cand_dir" ] && continue
        [ "$_cand_dir" = "$REPO_ROOT" ] && continue
        _cand_sb="${_cand_dir}/03_labs_student_starters/sandbox_outputs"
        if [ -d "$_cand_sb" ] && [ -n "$(find "$_cand_sb" -name '*.parquet' -print -quit 2>/dev/null)" ]; then
            _prev_sandbox="$_cand_sb"
            break
        fi
    done < <(ls -dt "${HOME}/Courses/ife_bi_bigdata_student"* "${HOME}/Documents/ife_bi_bigdata_student"* 2>/dev/null || true)

    if [ -n "$_prev_sandbox" ]; then
        info "Copying previous Parquet sandbox_outputs from ${_prev_sandbox}..."
        (cd "$_prev_sandbox" && find . -name '*.parquet' -print0 | while IFS= read -r -d '' _pq; do
            mkdir -p "${_new_sandbox}/$(dirname "$_pq")"
            cp "$_pq" "${_new_sandbox}/${_pq}"
        done)
        ok "Carried forward previous sandbox_outputs/*.parquet into new session folder."
    fi

    ok "Course files ready at: ${REPO_ROOT}"
fi

# ------------------------------------------------------------------------------
# STEP 5: Create / Reuse Shared Virtual Environment (.venv) & Install Dependencies
# ------------------------------------------------------------------------------
step "STEP 5: Checking Shared Virtual Environment (~/Courses/.venv) & Packages"

case "$REPO_ROOT" in
    "${HOME}/Documents"|"${HOME}/Documents/"*)
        info "Note: Your course folder is inside ~/Documents."
        info "If iCloud 'Desktop & Documents Folders' is enabled, macOS may offload files."
        info "Recommended location: ${HOME}/Courses/${TARGET_DIR_NAME}"
        ;;
esac

cd "$REPO_ROOT"
if [ -n "${IFE_VENV_DIR:-}" ]; then
    VENV_DIR="$IFE_VENV_DIR"
    mkdir -p "$(dirname "$VENV_DIR")"
else
    COURSES_DIR="${HOME}/Courses"
    mkdir -p "$COURSES_DIR"
    VENV_DIR="${COURSES_DIR}/.venv"
fi
VENV_PYTHON="${VENV_DIR}/bin/python"

# Validate existing shared .venv (guards against half-created venvs or uninstalled base Python)
VENV_HEALTHY=0
if [ -x "$VENV_PYTHON" ]; then
    if "$VENV_PYTHON" -c "import sys; v=sys.version_info; ok = sys.prefix != getattr(sys, 'base_prefix', sys.prefix) and (((3, 11) <= v < (3, 14)) or f'{v.major}.{v.minor}' == sys.argv[1]); sys.exit(0 if ok else 1)" "$PY_SHORT_VER" >/dev/null 2>&1; then
        VENV_HEALTHY=1
    fi
fi

VENV_CREATED=0
if [ "$VENV_HEALTHY" -eq 0 ]; then
    if [ -e "$VENV_DIR" ]; then
        info "Existing shared .venv at ${VENV_DIR} is incomplete or incompatible; recreating a clean .venv..."
        rm -rf "$VENV_DIR"
    fi
    info "Creating shared virtual environment in ${VENV_DIR}..."
    "$PYTHON_EXE" -m venv "$VENV_DIR"
    VENV_CREATED=1
else
    ok "Reusing existing shared virtual environment: ${VENV_DIR}"
fi

if [ ! -x "$VENV_PYTHON" ]; then
    err "Failed to create .venv at ${VENV_DIR}"
    exit 1
fi

# Verify pip is present inside shared .venv
if ! "$VENV_PYTHON" -m pip --version >/dev/null 2>&1; then
    info "pip not found inside .venv; bootstrapping with ensurepip..."
    "$VENV_PYTHON" -m ensurepip --upgrade
fi

ok "Virtual environment ready: ${VENV_PYTHON}"

# Fast offline dependency check: skip pip completely when shared .venv already satisfies requirements.txt
DEPS_STATUS=2
REPAIR_PKGS=""
if [ "$VENV_CREATED" -eq 0 ] && [ -f "${REPO_ROOT}/verify_environment.py" ]; then
    info "Checking whether required Python packages are already installed in shared .venv..."
    CHECK_OUT=""
    DEPS_STATUS=0
    CHECK_OUT="$("$VENV_PYTHON" "${REPO_ROOT}/verify_environment.py" --check-deps 2>&1)" || DEPS_STATUS=$?
    while IFS= read -r _line; do
        case "$_line" in
            REPAIR_PACKAGES:*)
                REPAIR_PKGS="${_line#REPAIR_PACKAGES:}"
                ;;
            *)
                [ -n "$_line" ] && printf '%s\n' "$_line"
                ;;
        esac
    done <<< "$CHECK_OUT"
fi

if [ "$DEPS_STATUS" -eq 0 ]; then
    ok "Skipping pip download — shared .venv already has all required Python packages."
else
    if [ "$VENV_CREATED" -eq 1 ]; then
        info "Upgrading pip inside new shared .venv..."
        PIP_USER=0 PIP_REQUIRE_VIRTUALENV=0 "$VENV_PYTHON" -m pip install --upgrade pip --retries 5 --timeout 60 || \
            info "pip self-upgrade failed; continuing with existing pip in .venv."
    fi

    if [ "$DEPS_STATUS" -eq 3 ] && [ -n "$REPAIR_PKGS" ]; then
        info "Repairing broken package(s) in shared .venv: ${REPAIR_PKGS}..."
        read -r -a _repair_arr <<< "$REPAIR_PKGS"
        if ! PIP_USER=0 PIP_REQUIRE_VIRTUALENV=0 "$VENV_PYTHON" -m pip install --prefer-binary --force-reinstall --retries 10 --timeout 60 "${_repair_arr[@]}"; then
            info "Package repair failed. Retrying once..."
            sleep 3
            PIP_USER=0 PIP_REQUIRE_VIRTUALENV=0 "$VENV_PYTHON" -m pip install --prefer-binary --force-reinstall --retries 10 --timeout 60 "${_repair_arr[@]}"
        fi
    else
        info "Installing missing or updated course packages into shared .venv (using pre-built binary wheels)..."
        if ! PIP_USER=0 PIP_REQUIRE_VIRTUALENV=0 "$VENV_PYTHON" -m pip install --prefer-binary --retries 10 --timeout 60 -r requirements.txt ipykernel; then
            info "Package installation failed. Retrying once..."
            sleep 3
            PIP_USER=0 PIP_REQUIRE_VIRTUALENV=0 "$VENV_PYTHON" -m pip install --prefer-binary --retries 10 --timeout 60 -r requirements.txt ipykernel
        fi
    fi
    ok "All required Python packages are installed in shared .venv."
fi

info "Registering shared .venv as a Jupyter Notebook Kernel..."
"$VENV_PYTHON" -m ipykernel install --user --name "ife-bi-venv" --display-name "Python (.venv - BI & Big Data)"
ok "Jupyter Kernel registered."

"$VENV_PYTHON" -c "import json, pathlib, sys; p = pathlib.Path(sys.argv[1]); p.parent.mkdir(parents=True, exist_ok=True); data = {'python.defaultInterpreterPath': sys.argv[2], 'python.terminal.activateEnvironment': True, 'python.terminal.activateEnvInCurrentTerminal': True, 'jupyter.jupyterServerType': 'local'}; p.write_text(json.dumps(data, indent=4) + '\n', encoding='utf-8')" "${REPO_ROOT}/.vscode/settings.json" "$VENV_PYTHON"
ok "Configured .vscode/settings.json to auto-select shared .venv interpreter."

# ------------------------------------------------------------------------------
# STEP 6: Verify Environment & Raw Bronze Datasets
# ------------------------------------------------------------------------------
step "STEP 6: Running Environment & Data Verification"

if [ -f "${REPO_ROOT}/verify_environment.py" ]; then
    "$VENV_PYTHON" "${REPO_ROOT}/verify_environment.py"
fi

if [ -x "$CODE_CLI" ]; then
    info "Launching Visual Studio Code in ${REPO_ROOT}..."
    "$CODE_CLI" "$REPO_ROOT" || open -a "$CODE_APP" "$REPO_ROOT" || true
elif [ -n "$CODE_APP" ]; then
    open -a "$CODE_APP" "$REPO_ROOT" || true
fi

echo ""
echo -e "${GREEN}All done! Visual Studio Code is opening your project folder.${NC}"
