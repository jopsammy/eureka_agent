# -*- coding: utf-8 -*-
"""F1-R1 通道 A：detached 子进程运行期日志轮转（写前按大小轮转，不重启）。

缺陷：`_open_dev_log_append` 只在 **open 时** 判大小；detached 子进程长跑期间
直写继承句柄，单次运行内可无界增长（200MB 场景）。父进程 pump 不可行（父进程
spawn 后即退出，管道无人消费 → 子进程阻塞）。

修复：子进程侧 `_RotatingFdStream`（每次 write 前按活动 fd 大小判定 → `.1..N`
让位 → 重开），语义复用 `u0_log_rotation.RotationPolicy` / `rotate_if_needed`；
安装时 `dup2` 把 1/2 换成自有 fd（关闭父进程继承句柄——Windows 下未关闭句柄会
让 rename 失败）。关键路径由 Subprocess 用例覆盖（真实「继承句柄 + 子进程自管」）。

红先证（修复前，对**旧写入路径**运行同一属性断言——FAIL 实测）：
    EUREKA_DEV_LOG_MAX_BYTES=4096 EUREKA_DEV_LOG_BACKUP_COUNT=3 python -c
    "... start_dev._open_dev_log_append(path); h.write(b'X'*1024+b'\\n') * 64 ..."
    RED-probe: size=65600 backups=[] property(size<=threshold AND .1 exists)=False
即旧路径连续写 64KiB 后单文件 65600B、无 `.1` → 断言失败。

运行：python -m pytest tests/test_start_dev_log_runtime_rotation.py -q -p no:cacheprovider
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODULES_DIR = os.path.join(ROOT, "modules")
ADAPTER_DIR = os.path.join(MODULES_DIR, "模块0_核适配层")
for _p in (ROOT, MODULES_DIR, ADAPTER_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import start_dev  # noqa: E402
import u0_log_rotation  # noqa: E402

CHILD_CODE = r'''
import sys
sys.path.insert(0, sys.argv[1])
import start_dev
out_path, err_path = sys.argv[2], sys.argv[3]
if start_dev.install_child_rotating_streams(tag="r1-test", out_path=out_path, err_path=err_path) is None:
    raise SystemExit(3)
for _ in range(64):
    print("X" * 1023)
print("ERR-PROBE", file=sys.stderr)
'''


def _policy(max_bytes, backup_count):
    return u0_log_rotation.RotationPolicy(max_bytes=max_bytes, backup_count=backup_count)


def _read_src():
    with open(os.path.join(ROOT, "start_dev.py"), "r", encoding="utf-8") as f:
        return f.read()


def _read_text(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def test_rotating_stream_bounds_active_file_without_restart(tmp_path):
    """连续写 > 阈值且**不重启**：活动文件不越阈值，且出现 `.1..N` 备份。"""
    path = str(tmp_path / "detached_child.out.log")
    stream = start_dev.make_rotating_log_stream(path, _policy(1024, 3))
    try:
        for i in range(40):
            stream.write("L%03d %s\n" % (i, "x" * 128))
    finally:
        stream.close()

    assert os.path.getsize(path) <= 1024, "活动文件必须在阈值内（写前轮转生效）"
    assert os.path.exists(path + ".1"), "超阈值必须出现 .1 备份"
    assert os.path.exists(path + ".2"), "持续写入必须出现 .2（`.1..N` 让位链）"


def test_rotation_relocates_oldest_into_archive_not_delete(tmp_path):
    """备份链满后最旧一代移入 archive/（不删除，与 u0_log_rotation 语义一致）。"""
    path = str(tmp_path / "detached_child.err.log")
    stream = start_dev.make_rotating_log_stream(path, _policy(512, 1))
    try:
        for i in range(20):
            stream.write("line-%02d-%s\n" % (i, "y" * 100))
    finally:
        stream.close()
    archive = os.path.join(str(tmp_path), u0_log_rotation.ARCHIVE_DIRNAME)
    assert os.path.isdir(archive), "最旧代必须归档而非删除"
    assert os.listdir(archive), "archive/ 必须实际收到文件"


def test_bounded_volume_content_preserved_across_backups(tmp_path):
    """有界写入量下全部行保留在 活动 + `.1..N`（轮转是移名，不丢内容）。"""
    path = str(tmp_path / "detached_child.out.log")
    expected = ["row-%03d %s" % (i, "z" * 200) for i in range(30)]
    stream = start_dev.make_rotating_log_stream(path, _policy(1024, 12))
    try:
        for line in expected:
            stream.write(line + "\n")
    finally:
        stream.close()

    seen = []
    # 按时间顺序读：`.N`（最旧）… `.1` → 活动文件（最新）。
    names = [os.path.basename(path) + ".%d" % i for i in range(12, 0, -1)]
    names.append(os.path.basename(path))
    for name in names:
        full = os.path.join(str(tmp_path), name)
        if os.path.isfile(full):
            seen.extend(l.rstrip("\n") for l in _read_text(full).splitlines() if l.strip())
    assert seen == expected, "轮转后行序/内容必须完整保留（活动 + 备份）"


def test_line_format_utf8_lf_unchanged(tmp_path):
    """正常路径行格式不变：UTF-8、LF（无 os.linesep 翻译 / 无 CRLF）。"""
    path = str(tmp_path / "detached_child.out.log")
    line = "12:00:00 [INFO] (+  0.1s) 启动中文 ✓\n"
    stream = start_dev.make_rotating_log_stream(path, _policy(1024 * 1024, 5))
    try:
        stream.write(line)
    finally:
        stream.close()
    with open(path, "rb") as f:
        raw = f.read()
    assert raw == line.encode("utf-8"), "行内容/编码/换行必须与 sys.stdout 直写一致"


def test_detached_child_rotates_inherited_stdout_stderr(tmp_path):
    """真实形态：子进程继承父进程打开的日志句柄 + detached 标志，连续写 > 阈值不重启。"""
    out_path = str(tmp_path / "detached_child.out.log")
    err_path = str(tmp_path / "detached_child.err.log")
    env = dict(os.environ)
    env.update({
        start_dev.DETACHED_CHILD_ENV: "1",
        start_dev.DEV_LOG_MAX_BYTES_ENV: "4096",
        start_dev.DEV_LOG_BACKUP_COUNT_ENV: "3",
        "PYTHONIOENCODING": "utf-8",
    })
    # 模拟 _spawn_detached_child：父进程打开日志文件交给子进程做 stdout/stderr，
    # spawn 后父进程**立即关闭自有句柄**（与生产同序；否则父侧句柄会让 rename 失败）。
    out_f = open(out_path, "wb")
    err_f = open(err_path, "wb")
    try:
        proc = subprocess.Popen(
            [sys.executable, "-c", CHILD_CODE, ROOT, out_path, err_path],
            cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
            stdout=out_f, stderr=err_f)
    finally:
        out_f.close()
        err_f.close()
    rc = proc.wait(timeout=60)
    assert rc == 0, "子进程安装轮转流失败（rc=%d）" % rc
    assert os.path.getsize(out_path) <= 4096, "子进程 stdout 活动文件必须 ≤ 阈值（不重启）"
    assert os.path.exists(out_path + ".1"), "子进程 stdout 必须出现 .1 备份"
    assert os.path.getsize(err_path) <= 4096, "子进程 stderr 活动文件必须 ≤ 阈值"
    assert "ERR-PROBE" in _read_text(any_existing([err_path] + [err_path + ".%d" % i for i in range(1, 4)]))


def any_existing(paths):
    for p in paths:
        if os.path.isfile(p):
            return p
    raise AssertionError("期望的日志文件均不存在：%r" % (paths,))


def test_installer_noop_outside_detached_child_mode(monkeypatch):
    """直接 --foreground 到终端：不替换 stdout/stderr（不吞终端输出）。"""
    monkeypatch.delenv(start_dev.DETACHED_CHILD_ENV, raising=False)
    prev_out, prev_err = sys.stdout, sys.stderr
    assert start_dev.install_child_rotating_streams(tag="r1-test") is None
    assert sys.stdout is prev_out and sys.stderr is prev_err


def test_run_foreground_installs_child_streams():
    """run_foreground 必须在任何启动日志之前安装子进程侧轮转流。"""
    src = _read_src()
    body = src.split("def run_foreground(args, extra_args):", 1)[1].split("\ndef ", 1)[0]
    assert "install_child_rotating_streams()" in body
    assert body.index("install_child_rotating_streams()") < body.index("_rp.instance_tag()")


def test_spawn_and_child_rotation_share_log_paths():
    """父 spawn 落点与子侧自管轮转落点必须同一点（不得各写一份路径）。"""
    src = _read_src()
    body = src.split("def _spawn_detached_child(tag, extra_args):", 1)[1].split("\ndef ", 1)[0]
    assert "detached_child_log_paths(tag)" in body
