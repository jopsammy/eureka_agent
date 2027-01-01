#!/bin/bash
# macOS 版：Eureka Agent 座签活测一键启动（对应 启动Eureka座签活测.bat）
# 薄封装 start_dev.py：新核 23336 / 桥 8770 / Cherry 5173 / HSG 8779
# 用法：
#   ./启动Eureka座签活测.sh                  = 启动整套（缺失依赖时只提示，不自动安装）
#   ./启动Eureka座签活测.sh --auto-install   = 缺失工具/依赖时显式允许自动安装（Homebrew / pnpm install）
#   ./启动Eureka座签活测.sh --check          = 仅前置检查（只读，不安装）
#   ./启动Eureka座签活测.sh --status         = 只读查看本实例状态
#   ./启动Eureka座签活测.sh --stop           = 精确停止本实例（不杀共享核）
#   ./启动Eureka座签活测.sh --no-pause       = 启动后不等待按键（自动化验证用）
#   ./启动Eureka座签活测.sh --allow-no-provider = 仅 UI 诊断：跳过 provider 检查（透传 start_dev.py）
set -u

ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT" || exit 1
export PYTHONPATH="$ROOT/modules"

# 固定到默认实例：清掉可能把实例指到别处/自迭代的历史环境变量
unset EUREKA_SPECTRUM_OFFSET EUREKA_INSTANCE_TAG EUREKA_SELF_ITERATION

# f43 Track S：人类脚本默认 chatbox + 预构建(preview) 壳；dev/agent 保留 dev+HMR。
# 需要完整一步全栈(HMR)：运行前设 EUREKA_TARGET=full 且 EUREKA_RENDERER=dev。
EUREKA_TARGET="${EUREKA_TARGET:-chatbox}"
EUREKA_RENDERER="${EUREKA_RENDERER:-prebuilt}"
export EUREKA_TARGET EUREKA_RENDERER
# f43 收口（2026-12-03）：chatbox 路径默认开启 lazy runtime + 预热（env 可覆盖）。
TARGET_LC="$(printf '%s' "$EUREKA_TARGET" | tr '[:upper:]' '[:lower:]')"
if [ "$TARGET_LC" = "chatbox" ]; then
  EUREKA_LAZY_RUNTIME="${EUREKA_LAZY_RUNTIME:-1}"
  EUREKA_PREWARM="${EUREKA_PREWARM:-1}"
fi
export EUREKA_LAZY_RUNTIME="${EUREKA_LAZY_RUNTIME:-}"
export EUREKA_PREWARM="${EUREKA_PREWARM:-}"

MODE=start
NOPAUSE=0
AUTO_INSTALL=0
ALLOW_NO_PROVIDER=0
for a in "$@"; do
  case "$a" in
    --check)             MODE=check ;;
    --status)            MODE=status ;;
    --stop)              MODE=stop ;;
    --no-pause)          NOPAUSE=1 ;;
    --auto-install)      AUTO_INSTALL=1 ;;
    --allow-no-provider) ALLOW_NO_PROVIDER=1 ;;
    *)                   echo "[失败] 未知参数: $a" >&2; exit 2 ;;
  esac
done
# 只读模式永不安装任何东西
if [ "$MODE" != "start" ]; then
  AUTO_INSTALL=0
fi

echo "============================================================"
echo "   Eureka Agent  -  座签活测 一键启动"
echo "============================================================"
echo "   工程目录: $ROOT"
echo

pause_any() {
  if [ "$NOPAUSE" = "1" ] || [ ! -t 0 ]; then
    return 0
  fi
  read -r -n 1 -s -p "按任意键继续..." _
  echo
}

fail_pause() {
  local code="${1:-1}"
  echo
  pause_any
  exit "$code"
}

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

PYTHON=""
find_python_quiet() {
  local c
  for c in "${EUREKA_PYTHON:-}" /opt/homebrew/bin/python3.13 /usr/local/bin/python3.13 /opt/homebrew/bin/python3 /usr/local/bin/python3 "$HOME/miniconda3/bin/python3" /opt/miniconda3/bin/python3; do
    if python_usable "$c"; then PYTHON="$c"; return 0; fi
  done
  if c="$(command -v python3 2>/dev/null || true)" && [ -n "$c" ]; then
    if python_usable "$c"; then PYTHON="$c"; return 0; fi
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

# ---------- Node.js 查找 / 自动安装（要求 >=24.11.1） ----------
node_usable() {
  [ -n "${1:-}" ] && [ -x "$1" ] && "$1" -e 'process.exit(0)' >/dev/null 2>&1
}

node_version_ok() {
  [ -n "${1:-}" ] && "$1" -e 'const v=process.versions.node.split(".").map(Number); process.exit((v[0]>24 || (v[0]===24 && (v[1]>11 || (v[1]===11 && v[2]>=1)))) ? 0 : 1)' >/dev/null 2>&1
}

NODE=""
find_node_quiet() {
  local c
  for c in "${EUREKA_NODE:-}" /opt/homebrew/bin/node /usr/local/bin/node; do
    if node_usable "$c" && node_version_ok "$c"; then NODE="$c"; return 0; fi
  done
  if c="$(command -v node 2>/dev/null || true)" && [ -n "$c" ]; then
    if node_usable "$c" && node_version_ok "$c"; then NODE="$c"; return 0; fi
  fi
  return 1
}

ensure_node() {
  if find_node_quiet; then return 0; fi
  local c
  if [ "$AUTO_INSTALL" != "1" ]; then
    echo "[失败] 未找到可用的 Node.js（需要 >=24.11.1）。" >&2
    echo "       请先安装/升级 Node.js（例如：brew install node），或加 --auto-install 由脚本自动安装。" >&2
    return 1
  fi
  if c="$(command -v node 2>/dev/null || true)" && [ -n "$c" ] && node_usable "$c"; then
    echo "[安装] Node.js 版本过低（当前 $("$c" --version)，需要 >=24.11.1），正在通过 Homebrew 升级..." >&2
    ensure_brew || return 1
    "$BREW" upgrade node >&2 || "$BREW" install node >&2 || return 1
  else
    echo "[安装] 未找到 Node.js，正在自动下载安装（Homebrew）..." >&2
    ensure_brew || return 1
    "$BREW" install node >&2 || return 1
  fi
  eval "$("$BREW" shellenv 2>/dev/null)" 2>/dev/null || true
  if find_node_quiet; then return 0; fi
  return 1
}

# ---------- pnpm 查找 / 自动安装（要求 >=10.27.0） ----------
pnpm_version_ok() {
  local v
  v="$("$1" --version 2>/dev/null | head -n 1)" || return 1
  [ -n "$v" ] || return 1
  awk -F. -v v="$v" 'BEGIN { n=split(v,a,"."); if (n<2) exit 1; maj=a[1]+0; min=a[2]+0; pat=a[3]+0; exit !(maj>10 || (maj==10 && min>27) || (maj==10 && min==27 && pat>=0)) }'
}

PNPM=""
find_pnpm_quiet() {
  local c
  for c in "${EUREKA_PNPM:-}" "$(command -v pnpm 2>/dev/null || true)"; do
    if [ -n "$c" ] && [ -x "$c" ] && pnpm_version_ok "$c"; then PNPM="$c"; return 0; fi
  done
  return 1
}

ensure_pnpm() {
  if find_pnpm_quiet; then return 0; fi
  if [ "$AUTO_INSTALL" != "1" ]; then
    echo "[失败] 未找到可用的 pnpm（需要 >=10.27.0）。" >&2
    echo "       请手动安装（例如：npm install -g pnpm@10.27.0），或加 --auto-install 由脚本自动安装。" >&2
    return 1
  fi
  echo "[安装] 未找到可用的 pnpm（需要 >=10.27.0），正在自动下载安装 pnpm@10.27.0..." >&2
  if command -v corepack >/dev/null 2>&1; then
    corepack enable >/dev/null 2>&1 || true
    corepack prepare pnpm@10.27.0 --activate >/dev/null 2>&1 || true
    if command -v pnpm >/dev/null 2>&1 && pnpm_version_ok "$(command -v pnpm)"; then PNPM="$(command -v pnpm)"; return 0; fi
  fi
  if command -v npm >/dev/null 2>&1; then
    if npm install -g pnpm@10.27.0 >&2 && command -v pnpm >/dev/null 2>&1 && pnpm_version_ok "$(command -v pnpm)"; then PNPM="$(command -v pnpm)"; return 0; fi
  fi
  if ensure_brew && "$BREW" install pnpm >&2; then
    eval "$("$BREW" shellenv 2>/dev/null)" 2>/dev/null || true
    if command -v pnpm >/dev/null 2>&1 && pnpm_version_ok "$(command -v pnpm)"; then PNPM="$(command -v pnpm)"; return 0; fi
  fi
  return 1
}

# ---------- 只读模式（status / stop）：先分派，不做前置检查、不安装任何东西 ----------
if [ "$MODE" = "status" ] || [ "$MODE" = "stop" ]; then
  if ! find_python_quiet; then
    echo "[失败] 未找到可用的 Python 3（--status / --stop 也需要 Python 3）。"
    fail_pause 1
  fi
  if [ "$MODE" = "status" ]; then
    "$PYTHON" "$ROOT/start_dev.py" --status
    exit $?
  fi
  "$PYTHON" "$ROOT/start_dev.py" --stop
  exit $?
fi

# ---------- 前置检查（缺失时：默认只提示；--auto-install 才自动安装） ----------
if ! ensure_python; then
  echo "[失败] 未找到可用的 Python 3。请先安装 Python 3 并确认 python3 已加入 PATH。"
  fail_pause 1
fi
echo "[检查] Python: $PYTHON ($("$PYTHON" --version 2>&1))"

if ! ensure_node; then
  echo "[失败] 未找到可用的 Node.js（需要 >=24.11.1）。请先安装并确认 node 已加入 PATH。"
  fail_pause 1
fi
export EUREKA_NODE="$NODE"
echo "[检查] Node.js: $NODE ($("$NODE" --version))"

if [ ! -f "$ROOT/start_dev.py" ]; then
  echo "[失败] 未找到 start_dev.py，请确认本脚本位于工程根目录。"
  fail_pause 1
fi

CHERRY_DIR="$ROOT/cherry-studio-v1.9"
if [ ! -f "$CHERRY_DIR/node_modules/electron-vite/bin/electron-vite.js" ]; then
  if [ "$AUTO_INSTALL" != "1" ]; then
    echo "[失败] Cherry 依赖未安装（缺少 $CHERRY_DIR/node_modules/electron-vite）。"
    echo "       请手动执行：cd \"$CHERRY_DIR\" && pnpm install"
    echo "       或加 --auto-install 让脚本自动安装（需要 pnpm >=10.27.0，首次耗时较长）。"
    fail_pause 1
  fi
  echo "[安装] Cherry 依赖未安装，正在自动执行 pnpm install（首次耗时较长）..."
  if ! ensure_pnpm; then
    echo "[失败] pnpm 不可用（需要 >=10.27.0）且自动安装失败，无法安装 Cherry 依赖。"
    fail_pause 1
  fi
  if ! (cd "$CHERRY_DIR" && "$PNPM" install); then
    echo "[失败] Cherry 依赖安装失败，请检查网络后重试。"
    fail_pause 1
  fi
fi
if [ ! -f "$CHERRY_DIR/node_modules/electron-vite/bin/electron-vite.js" ]; then
  echo "[失败] Cherry 依赖仍缺少 electron-vite：$CHERRY_DIR/node_modules 未完整安装。"
  fail_pause 1
fi
echo "[检查] Cherry 依赖: 已就绪"

if [ "$ALLOW_NO_PROVIDER" != "1" ] && [ ! -f "$HOME/.config/opencode/opencode.json" ]; then
  echo "[失败] 未找到模型 provider 配置："
  echo "       $HOME/.config/opencode/opencode.json"
  echo "       座签活测需要可用的模型密钥，请先补全该配置。"
  fail_pause 1
fi

# echo "[前置检查] 检查模型 provider 密钥（只判断是否为空，不读取、不打印密钥）..."
#if ! "$PYTHON" -c "import json,os,sys;p=os.path.expanduser('~/.config/opencode/opencode.json');d=json.load(open(p,encoding='utf-8'));pr=d.get('provider',{});vals=pr.values() if isinstance(pr,dict) else (pr if isinstance(pr,list) else []);ok=any(isinstance(v,dict) and bool((v.get('options') or {}).get('apiKey')) for v in vals);print('provider_key_present=' + ('true' if ok else 'false'));sys.exit(0 if ok else 3)"; then
#  echo "[失败] provider 密钥缺失、为空或配置无法解析（默认 fail-closed，不会启动）。"
#  echo "       请在 $HOME/.config/opencode/opencode.json 中补全 apiKey。"
#  fail_pause
#fi
#echo "[前置检查] 通过。"
#echo

if [ "$MODE" = "check" ]; then
  echo "[检查] 前置检查通过（只读模式，未修改系统）。"
  exit 0
fi

# ---------- 正式启动（默认 detached） ----------
# f43 启动演出窗口（先起 UI，再起 start_dev；UI 只读 runtime 事件）
# 固定默认实例：EUREKA_SPECTRUM_OFFSET / EUREKA_INSTANCE_TAG 已在上方清掉，tag 恒为 dev-default。
ETAG="dev-default"
EUREKA_RUNTIME_DIR="$ROOT/runtime/instances/$ETAG/runtime"
mkdir -p "$EUREKA_RUNTIME_DIR" 2>/dev/null
export EUREKA_RUNTIME_DIR
export EUREKA_RUNTIME_EVENT_DIR="$EUREKA_RUNTIME_DIR"

# --allow-no-provider：start_dev.py 在该参数下完全跳过 provider 配置检查
# （不读 ~/.config/opencode/opencode.json，不生成/不改写任何配置）。

STARTUP_UI="$ROOT/modules/模块0_核适配层/startup_ui/run.py"
if [ -f "$STARTUP_UI" ]; then
  nohup "$PYTHON" "$STARTUP_UI" --tag "$ETAG" --runtime-dir "$EUREKA_RUNTIME_DIR" --always-on-top >/dev/null 2>&1 &
  disown 2>/dev/null || true
else
  echo "[演出] 跳过：未找到 $STARTUP_UI"
fi
echo "[演出] 已拉起启动窗口（tag=${ETAG}，runtime 事件目录=${EUREKA_RUNTIME_DIR}）"
echo

echo "[1/2] 正在启动 Eureka Agent（target=${EUREKA_TARGET} renderer=${EUREKA_RENDERER}）..."
echo "       prebuilt：从已构建 out/ 加载预构建壳，不现场转译 renderer（缺/旧会拒绝启动）。"
echo "       dev/agent 保留 HMR：设 EUREKA_TARGET=full 且 EUREKA_RENDERER=dev。"
echo "       启动过程中本窗口可能看起来没有反应，属正常现象。"
echo
if [ "$ALLOW_NO_PROVIDER" = "1" ]; then
  echo "       诊断模式：--allow-no-provider（仅 UI，模型不可用）。"
  "$PYTHON" "$ROOT/start_dev.py" --target "$EUREKA_TARGET" --renderer "$EUREKA_RENDERER" --allow-no-provider
else
  "$PYTHON" "$ROOT/start_dev.py" --target "$EUREKA_TARGET" --renderer "$EUREKA_RENDERER"
fi
RC=$?

if [ "$RC" -ne 0 ]; then
  echo
  echo "============================================================"
  echo "   启动失败（退出码 ${RC}）"
  echo "============================================================"
  echo "   请把下面日志的最后一段发给我以便定位："
  echo "     $ROOT/test_reports/start_dev_latest.log"
  echo
  echo "   常见原因："
  echo "     1. 端口被占用或上一轮进程未完全退出"
  echo "     2. 模型 provider 密钥缺失或失效"
  echo "     3. Cherry 依赖未安装或损坏"
  echo
  if [ "$NOPAUSE" = "1" ] || [ ! -t 0 ]; then
    exit 1
  fi
  while true; do
    read -r -n 1 -p "按 R 精确清理本实例后重启；按 C 关闭本窗口: " ans
    echo
    case "$ans" in
      r|R)
        echo "正在精确清理本实例后重启（不会杀共享核）..."
        if [ "$ALLOW_NO_PROVIDER" = "1" ]; then
          "$PYTHON" "$ROOT/start_dev.py" --replace --allow-no-provider
        else
          "$PYTHON" "$ROOT/start_dev.py" --replace
        fi
        if [ $? -eq 0 ]; then
          echo
          echo "重启成功。"
          pause_any
        else
          echo
          echo "仍然启动失败，请把日志最后一段发给我。"
          pause_any
          exit 1
        fi
        exit 0
        ;;
      c|C)
        exit 1
        ;;
    esac
  done
fi

echo
echo "============================================================"
echo "   启动成功，可以开始座签活测了"
echo "============================================================"
echo "   - Cherry 桌面窗口应已打开（若看不见，请检查 Dock 或最小化的窗口）"
echo "   - 进入 Cherry 后点「Eureka Agent」即可开始活测"
echo "   - 启动日志: test_reports/start_dev_latest.log"
echo
echo "   本窗口可以关闭，关闭不影响后台运行。"
echo
if [ "$NOPAUSE" = "1" ] || [ ! -t 0 ]; then
  exit 0
fi

while true; do
  read -r -n 1 -p "按 S 停止全部后台服务；按 N 关闭本窗口并保持运行: " ans
  echo
  case "$ans" in
    s|S)
      echo
      echo "正在停止本实例（dev / 自有桥 / HSG；不会杀共享核）..."
      "$PYTHON" "$ROOT/start_dev.py" --stop
      echo "已请求停止。"
      exit 0
      ;;
    n|N)
      exit 0
      ;;
  esac
done
