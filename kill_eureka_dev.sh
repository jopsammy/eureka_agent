#!/bin/bash
# macOS 版：Eureka dev 进程清理（对应 kill_eureka_dev.bat）
# 用法：
#   ./kill_eureka_dev.sh                  # 清理 eureka dev 进程
#   ./kill_eureka_dev.sh --dry-run        # 只列出将杀对象
#   ./kill_eureka_dev.sh --auto-install   # 缺失 Python 时显式允许自动安装（Homebrew）
set -u

ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT" || exit 1

export PYTHONUTF8=1
export PYTHONIOENCODING=utf-8

# ---------- 参数解析：自动安装必须显式 opt-in ----------
AUTO_INSTALL=0
NOPAUSE=0
PASS_ARGS=()
for a in "$@"; do
  case "$a" in
    --auto-install) AUTO_INSTALL=1 ;;
    --no-pause)     NOPAUSE=1 ;;
    *)              PASS_ARGS+=("$a") ;;
  esac
done

# ---------- Homebrew 查找 / 自动安装（仅 --auto-install 时安装） ----------
BREW=""

load_brew() {
  if [ -n "$BREW" ] && [ -x "$BREW" ]; then return 0; fi
  local c
  for c in /opt/homebrew/bin/brew /usr/local/bin/brew; do
    if [ -x "$c" ]; then BREW="$c"; return 0; fi
  done
  if command -v brew >/dev/null 2>&1; then
    BREW="$(command -v brew)"; return 0
  fi
  return 1
}

ensure_brew() {
  if load_brew; then
    eval "$("$BREW" shellenv 2>/dev/null)" 2>/dev/null || true
    return 0
  fi
  if [ "$AUTO_INSTALL" != "1" ]; then
    echo "[失败] 未找到 Homebrew（自动安装未启用；如确需安装可加 --auto-install）。" >&2
    return 1
  fi
  echo "[安装] 未找到 Homebrew，正在自动下载安装（可能需要输入管理员密码）..." >&2
  if ! command -v curl >/dev/null 2>&1; then
    echo "[失败] 系统缺少 curl，无法下载 Homebrew。" >&2
    return 1
  fi
  NONINTERACTIVE=1 /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)" >&2 || return 1
  load_brew || return 1
  eval "$("$BREW" shellenv 2>/dev/null)" 2>/dev/null || true
}

# ---------- Python 查找 / 自动安装（任意 Python 3；优先 3.13） ----------
python_usable() {
  [ -n "${1:-}" ] && [ -x "$1" ] && "$1" -c 'import sys; sys.exit(0 if sys.version_info[0] >= 3 else 1)' >/dev/null 2>&1
}

PY=""
find_python_quiet() {
  local c
  for c in "${EUREKA_PYTHON:-}" /opt/homebrew/bin/python3.13 /usr/local/bin/python3.13 /opt/homebrew/bin/python3 /usr/local/bin/python3 "$HOME/miniconda3/bin/python3" /opt/miniconda3/bin/python3; do
    if python_usable "$c"; then PY="$c"; return 0; fi
  done
  if c="$(command -v python3 2>/dev/null || true)" && [ -n "$c" ]; then
    if python_usable "$c"; then PY="$c"; return 0; fi
  fi
  return 1
}

ensure_python() {
  if find_python_quiet; then return 0; fi
  if [ "$AUTO_INSTALL" != "1" ]; then
    echo "[失败] 未找到可用的 Python 3。" >&2
    echo "       请先安装 Python 3（例如：brew install python@3.13），或加 --auto-install 由脚本自动安装。" >&2
    return 1
  fi
  echo "[安装] 未找到可用的 Python 3，正在自动下载安装 python@3.13（Homebrew）..." >&2
  ensure_brew || return 1
  "$BREW" install python@3.13 >&2 || return 1
  eval "$("$BREW" shellenv 2>/dev/null)" 2>/dev/null || true
  if find_python_quiet; then return 0; fi
  return 1
}

if ! ensure_python; then
  echo "[ERROR] python3 not found (auto-install disabled or failed). Install Python 3 and add it to PATH." >&2
  exit 1
fi

echo "============================================================"
echo "   Kill-clean Eureka dev processes (kernel / bridge / electron / HSG / residue)"
echo "============================================================"
echo

if [ "$#" -eq 0 ]; then
  echo "   hint: --dry-run | --json | --graceful (opt-in) | --max-rounds N | --timeout-s S | --auto-install"
  echo
fi

"$PY" "$ROOT/kill_eureka_dev.py" ${PASS_ARGS[@]+"${PASS_ARGS[@]}"}
RC=$?
echo

if [ "$NOPAUSE" = "1" ] || [ ! -t 0 ]; then
  exit "$RC"
fi

read -r -n 1 -s -p "按任意键继续..." _
echo
exit "$RC"
