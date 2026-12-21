#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Static/black-box tests for EurekaBetaCleanup.exe (dry-run + guards only; NO real cleanup)."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

EXE = r"D:\eureka_agent\cherry-studio-v1.9\build\beta-cleanup\EurekaBetaCleanup.exe"
EVID = r"D:\eureka_agent\test_reports\beta-cleanup"
os.makedirs(EVID, exist_ok=True)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(65536), b""):
            h.update(b)
    return h.hexdigest()


def snapshot(root):
    out = {}
    for dp, dns, fns in os.walk(root):
        dns.sort()
        fns.sort()
        for fn in fns:
            p = os.path.join(dp, fn)
            rel = os.path.relpath(p, root)
            try:
                out[rel] = (os.path.getsize(p), sha(p))
            except Exception as e:
                out[rel] = ("unreadable", type(e).__name__)
    return out


def run(name, args, exe=EXE, timeout=60):
    t0 = time.time()
    p = subprocess.run([exe] + args, stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
    dt = round(time.time() - t0, 2)
    out = p.stdout.decode("utf-8", errors="replace")
    err = p.stderr.decode("utf-8", errors="replace")
    with open(os.path.join(EVID, name + ".txt"), "w", encoding="utf-8") as f:
        f.write("CMD: " + subprocess.list2cmdline([exe] + args) + "\nRC: %d\nSECONDS: %.2f\n--- STDOUT ---\n%s\n--- STDERR ---\n%s\n"
                % (p.returncode, dt, out, err))
    return {"name": name, "rc": p.returncode, "seconds": dt, "stdout": out, "stderr": err}


def main():
    base = tempfile.mkdtemp(prefix="EurekaCleanupFixture_")
    evidence = {
        "exe": EXE,
        "exe_bytes": os.path.getsize(EXE),
        "exe_sha256": sha(EXE),
        "fixture_base": base,
        "checks": [],
    }
    real_appdata = os.path.join(os.environ.get("APPDATA", ""), "EurekaAgent")

    def real_state():
        if not os.path.isdir(real_appdata):
            return None
        names = sorted(os.listdir(real_appdata))
        keys = ["config.json", "Data", "logs", "eureka-project-init-decisions.json"]
        return (True, names, {k: os.path.exists(os.path.join(real_appdata, k)) for k in keys})

    pre_real = real_state()

    try:
        r = run("01_help", ["--help"])
        assert r["rc"] == 0 and "--dry-run" in r["stdout"] and "--keep-projects" in r["stdout"] and "--install-dir" in r["stdout"]
        evidence["checks"].append("help rc=0, params listed")

        def make_fixture(tag, cache_content, cache_encoding="utf-8", dotgit=False):
            root = os.path.join(base, "fixture " + tag)
            inst = os.path.join(root, "install dir")
            os.makedirs(os.path.join(inst, "resources", "runtime"))
            with open(os.path.join(inst, "Eureka Agent.exe"), "wb") as f:
                f.write(b"stub")
            with open(os.path.join(inst, "resources", "app.asar"), "wb") as f:
                f.write(b"asar-stub")
            cache = os.path.join(root, "custom cache " + tag)
            os.makedirs(os.path.join(cache, "eureka"))
            with open(os.path.join(cache, "eureka", "data.txt"), "w", encoding="utf-8") as f:
                f.write("x")
            if cache_content is not None:
                val = cache_content.replace("{{CACHE}}", cache)
                if cache_encoding == "utf-8":
                    raw = val.encode("utf-8")
                elif cache_encoding == "utf-8-bom":
                    raw = b"\xef\xbb\xbf" + val.encode("utf-8")
                elif cache_encoding == "utf-16-le":
                    raw = b"\xff\xfe" + val.encode("utf-16-le")
                elif cache_encoding == "ansi":
                    raw = val.encode("gbk")
                else:
                    raise ValueError(cache_encoding)
                with open(os.path.join(inst, "eureka-cache-dir.txt"), "wb") as f:
                    f.write(raw)
            if dotgit:
                os.makedirs(os.path.join(inst, ".git"))
            return root, inst, cache

        root, inst, cache = make_fixture("A", "{{CACHE}}", "utf-8")
        before = snapshot(root)
        r = run("02_dryrun_utf8", ["--dry-run", "--install-dir", inst])
        out = r["stdout"]
        assert r["rc"] == 0, r["rc"]
        assert "预览" in out and "未做任何更改" in out
        assert inst in out and cache in out
        assert "[自定义缓存目录（eureka-cache-dir.txt）] " + cache in out
        assert "默认用户数据候选" in out and "EurekaAgent" in out
        assert "eureka-cache-dir.txt = " not in out
        assert "开始执行清理" not in out
        assert before == snapshot(root), "fixture modified during dry-run!"
        evidence["checks"].append("dry-run utf8 custom cache listed, fixture intact (%d files)" % len(before))

        root_b, inst_b, cache_b = make_fixture("B", "{{CACHE}}", "utf-16-le")
        r = run("03_dryrun_utf16le", ["--dry-run", "--install-dir", inst_b])
        assert r["rc"] == 0 and "[自定义缓存目录（eureka-cache-dir.txt）] " + cache_b in r["stdout"]
        evidence["checks"].append("dry-run utf16le cache decoded and listed")

        root_c, inst_c, cache_c = make_fixture("C", "{{CACHE}}", "utf-8-bom")
        r = run("04_dryrun_utf8bom", ["--dry-run", "--install-dir", inst_c])
        assert r["rc"] == 0 and "[自定义缓存目录（eureka-cache-dir.txt）] " + cache_c in r["stdout"]
        evidence["checks"].append("dry-run utf8-bom cache decoded and listed")

        root_d, inst_d, cache_d = make_fixture("D_中文", "{{CACHE}}", "ansi")
        r = run("05_dryrun_ansi_gbk", ["--dry-run", "--install-dir", inst_d])
        assert r["rc"] == 0 and "[自定义缓存目录（eureka-cache-dir.txt）] " + cache_d in r["stdout"]
        evidence["checks"].append("dry-run ANSI/GBK cache (Chinese path) decoded and listed")

        root_e, inst_e, cache_e = make_fixture("E", r"relative\cache", "utf-8")
        r = run("06_dryrun_relative_cache", ["--dry-run", "--install-dir", inst_e])
        assert r["rc"] == 0 and "相对路径，已忽略并报告" in r["stdout"]
        assert "[自定义缓存目录（eureka-cache-dir.txt）]" not in r["stdout"]
        evidence["checks"].append("relative cache path ignored and reported")

        root_f, inst_f, cache_f = make_fixture("F", "__DEFAULT__", "utf-8")
        r = run("07_dryrun_default_sentinel", ["--dry-run", "--install-dir", inst_f])
        assert r["rc"] == 0 and "eureka-cache-dir.txt = __DEFAULT__（使用默认 userData）" in r["stdout"]
        evidence["checks"].append("__DEFAULT__ sentinel treated as default userData")

        r = run("08_dryrun_keep_projects", ["--dry-run", "--keep-projects", "--install-dir", inst])
        assert r["rc"] == 0 and "已按 --keep-projects 保留工程数据" in r["stdout"]
        assert "[工程数据]" not in r["stdout"]
        evidence["checks"].append("--keep-projects keep note shown")

        r = run("08b_dryrun_projects_warn", ["--dry-run", "--install-dir", inst])
        assert r["rc"] == 0 and "工程数据" in r["stdout"]  # 默认目录不存在时为检查信息；存在时显示整目录删除警示
        evidence["checks"].append("project data section/warning present")

        nomark = os.path.join(base, "nomark")
        os.makedirs(nomark)
        r = run("09_guard_no_markers", ["--dry-run", "--install-dir", nomark])
        assert r["rc"] == 2 and "缺少安装标记" in r["stdout"]
        r = run("10_guard_dev_repo", ["--dry-run", "--install-dir", r"D:\eureka_agent"])
        assert r["rc"] == 2 and "拒绝 --install-dir" in r["stdout"]
        root_g, inst_g, _ = make_fixture("G_git", "__DEFAULT__", "utf-8", dotgit=True)
        r = run("11_guard_dotgit", ["--dry-run", "--install-dir", inst_g])
        assert r["rc"] == 2 and ".git" in r["stdout"]
        r = run("12_guard_programfiles", ["--dry-run", "--install-dir", r"C:\Program Files"])
        assert r["rc"] == 2 and "拒绝 --install-dir" in r["stdout"]
        r = run("13_guard_drive_root", ["--dry-run", "--install-dir", "C:\\"])
        assert r["rc"] == 2 and "拒绝 --install-dir" in r["stdout"]
        evidence["checks"].append("safety guards reject no-marker / dev repo / .git / ProgramFiles root / drive root")

        iso = os.path.join(base, "isolated_exe_dir")
        os.makedirs(iso)
        exe_copy = os.path.join(iso, "EurekaBetaCleanup.exe")
        shutil.copy2(EXE, exe_copy)
        before_iso = snapshot(iso)
        r = run("14_no_install_root", [], exe=exe_copy)
        assert r["rc"] == 2, (r["rc"], r["stdout"])
        assert "未发现可验证的 Eureka Agent 安装根" in r["stdout"]
        assert snapshot(iso) == before_iso
        evidence["checks"].append("no-install-root exits 2 safely, nothing deleted")

        # 无安装根 + --dry-run 也应安全退出
        r = run("15_no_install_root_dryrun", ["--dry-run"], exe=exe_copy)
        assert r["rc"] == 2 and "未发现可验证的 Eureka Agent 安装根" in r["stdout"]
        evidence["checks"].append("no-install-root --dry-run exits 2 safely")

        # 未知参数
        r = run("16_bad_arg", ["--nope"])
        assert r["rc"] == 2 and "未知参数" in r["stdout"]
        evidence["checks"].append("unknown arg rejected rc=2")

        post_real = real_state()
        assert pre_real == post_real, "real %APPDATA%\\EurekaAgent changed during tests!"
        evidence["checks"].append("real dev %%APPDATA%%\\EurekaAgent top-level state unchanged (exists=%s)" % (pre_real[0] if pre_real else False))
        evidence["result"] = "PASS"
    finally:
        shutil.rmtree(base, ignore_errors=True)

    with open(os.path.join(EVID, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(evidence, f, ensure_ascii=False, indent=2)
    print(json.dumps(evidence, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
