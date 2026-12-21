"""F44-A / A1：runtime staging（模型 + llama.cpp 三后端二进制 + manifest）。

有界执行：每个下载有独立 deadline，整体由调用方 watchdog 约束（本脚本单次 <5min）。
- 模型：copy → sha256 必须等于期望值（不符即失败）。
- CPU：整目录复制（不单拷 exe）。
- CUDA/Vulkan：尝试下载解压；失败 → 建目录 + DOWNLOAD_PENDING.md（CPU 仍可用）。
- manifest.json：model + backends(staged) + llamaCppRelease。
"""
import hashlib
import json
import os
import shutil
import sys
import time
import traceback
import urllib.request
import zipfile

REPO = r"D:\eureka_agent"
CHERRY = os.path.join(REPO, "cherry-studio-v1.9")
RUNTIME = os.path.join(CHERRY, "resources", "runtime")
LOGS = os.path.join(REPO, "test_reports", "f44", "a", "logs")
LOG_FILE = os.path.join(LOGS, "staging.log")

SRC = r"C:\Users\jopsa\AppData\Local\Temp\opencode\llama-bench"
MODEL_NAME = "qwen2.5-0.5b-instruct-q3_k_m.gguf"
MODEL_SRC = os.path.join(SRC, MODEL_NAME)
BIN_SRC = os.path.join(SRC, "bin")
MODEL_SHA = "590D2479D401DB206FE12A4562294D2DE6211E06338A6E34FBAD64B32F1469D0"
MODEL_BYTES = 432041824
RELEASE = "b12921"
BASE_URL = f"https://github.com/ggml-org/llama.cpp/releases/download/{RELEASE}"
DOWNLOAD_TARGETS = {
    "cuda": (f"{BASE_URL}/llama-{RELEASE}-bin-win-cuda-12.4-x64.zip", 180),
    "vulkan": (f"{BASE_URL}/llama-{RELEASE}-bin-win-vulkan-x64.zip", 90),
}


def log(msg):
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(line)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def sha256(path, chunk=1024 * 1024):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest().upper()


def stage_model():
    dst_dir = os.path.join(RUNTIME, "models")
    os.makedirs(dst_dir, exist_ok=True)
    dst = os.path.join(dst_dir, MODEL_NAME)
    if not os.path.exists(MODEL_SRC):
        raise FileNotFoundError(f"model source missing: {MODEL_SRC}")
    src_size = os.path.getsize(MODEL_SRC)
    if src_size != MODEL_BYTES:
        raise ValueError(f"model source size mismatch: {src_size} != {MODEL_BYTES}")
    if os.path.exists(dst) and os.path.getsize(dst) == MODEL_BYTES and sha256(dst) == MODEL_SHA:
        log(f"model already staged & verified: {dst}")
        return dst
    log(f"copying model {src_size} bytes -> {dst}")
    shutil.copyfile(MODEL_SRC, dst)
    got = sha256(dst)
    if got != MODEL_SHA:
        raise ValueError(f"model sha256 mismatch: {got} != {MODEL_SHA}")
    log(f"model staged & sha256 verified: {got}")
    return dst


def stage_cpu():
    dst = os.path.join(RUNTIME, "llama", "cpu")
    os.makedirs(dst, exist_ok=True)
    log(f"copying CPU bin tree {BIN_SRC} -> {dst}")
    shutil.copytree(BIN_SRC, dst, dirs_exist_ok=True)
    exe = os.path.join(dst, "llama-server.exe")
    if not os.path.exists(exe):
        raise FileNotFoundError(f"cpu llama-server.exe missing after copy: {exe}")
    dll_count = len([n for n in os.listdir(dst) if n.lower().endswith(".dll")])
    log(f"cpu staged: llama-server.exe present, {dll_count} dll(s)")
    return dst


def _flatten(exe_path, root):
    parent = os.path.dirname(exe_path)
    if os.path.normcase(parent) == os.path.normcase(root):
        return
    log(f"flattening extracted dir {parent} -> {root}")
    for name in os.listdir(parent):
        shutil.move(os.path.join(parent, name), os.path.join(root, name))


def download_backend(backend, url, max_seconds):
    dst = os.path.join(RUNTIME, "llama", backend)
    os.makedirs(dst, exist_ok=True)
    exe = os.path.join(dst, "llama-server.exe")
    if os.path.exists(exe):
        log(f"{backend}: already staged ({exe})")
        return True
    tmp_dir = os.path.join(RUNTIME, ".downloads")
    os.makedirs(tmp_dir, exist_ok=True)
    tmp = os.path.join(tmp_dir, f"{backend}.zip")
    start = time.monotonic()
    try:
        log(f"{backend}: downloading {url} (max {max_seconds}s)")
        req = urllib.request.Request(url, headers={"User-Agent": "eureka-f44"})
        with urllib.request.urlopen(req, timeout=60) as resp, open(tmp, "wb") as out:
            while True:
                if time.monotonic() - start > max_seconds:
                    raise TimeoutError(f"download exceeded {max_seconds}s")
                chunk = resp.read(1024 * 1024)
                if not chunk:
                    break
                out.write(chunk)
        if not zipfile.is_zipfile(tmp):
            raise ValueError("downloaded file is not a valid zip")
        log(f"{backend}: extracting -> {dst}")
        with zipfile.ZipFile(tmp) as zf:
            zf.extractall(dst)
        if not os.path.exists(exe):
            for root, _dirs, files in os.walk(dst):
                if "llama-server.exe" in files:
                    _flatten(os.path.join(root, "llama-server.exe"), dst)
                    break
        if not os.path.exists(exe):
            raise FileNotFoundError(f"{backend}: llama-server.exe not found after extract")
        log(f"{backend}: staged OK ({exe})")
        return True
    except Exception as exc:  # noqa: BLE001
        log(f"{backend}: download/stage FAILED: {exc}")
        log(traceback.format_exc().strip())
        return False
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass


def write_pending(failed):
    pending = os.path.join(RUNTIME, "DOWNLOAD_PENDING.md")
    if not failed:
        if os.path.exists(pending):
            os.remove(pending)
        return
    lines = [
        "# F44-A Runtime Download Pending",
        "",
        f"Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "CPU backend is staged and usable. The following GPU backends could not be downloaded;",
        "the service will degrade to CPU until these assets are provided manually.",
        "",
    ]
    for backend, (url, _limit, reason) in failed.items():
        lines += [
            f"## {backend}",
            f"- URL: {url}",
            f"- Reason: {reason}",
            f"- Target dir: `resources/runtime/llama/{backend}/` (place extracted `llama-server.exe` + dlls here)",
            "",
        ]
    with open(pending, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    log(f"wrote {pending}")


def main():
    os.makedirs(LOGS, exist_ok=True)
    os.makedirs(RUNTIME, exist_ok=True)
    result = {"model": None, "backends": {}, "errors": []}

    try:
        result["model"] = stage_model()
    except Exception as exc:  # noqa: BLE001
        log(f"FATAL model staging failed: {exc}")
        result["errors"].append(f"model: {exc}")

    try:
        stage_cpu()
        result["backends"]["cpu"] = True
    except Exception as exc:  # noqa: BLE001
        log(f"FATAL cpu staging failed: {exc}")
        result["errors"].append(f"cpu: {exc}")
        result["backends"]["cpu"] = False

    failed = {}
    for backend, (url, limit) in DOWNLOAD_TARGETS.items():
        ok = download_backend(backend, url, limit)
        result["backends"][backend] = ok
        if not ok:
            failed[backend] = (
                url,
                limit,
                "download failed or exceeded time budget (see staging.log)",
            )
    write_pending(failed)

    manifest = {
        "model": {
            "file": MODEL_NAME,
            "sha256": MODEL_SHA,
            "license": "Apache-2.0",
            "bytes": MODEL_BYTES,
        },
        "backends": {
            b: {
                "dir": f"llama/{b}",
                "staged": bool(result["backends"].get(b, False)),
            }
            for b in ("cpu", "cuda", "vulkan")
        },
        "llamaCppRelease": RELEASE,
    }
    manifest_path = os.path.join(RUNTIME, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    log(f"manifest written: {manifest_path}")
    log("RESULT " + json.dumps(result, ensure_ascii=False))
    if result["errors"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
