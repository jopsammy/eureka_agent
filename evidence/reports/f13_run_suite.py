# -*- coding: utf-8 -*-
"""f13 B0 基线复跑 runner（纪律：经 Python subprocess 调 pnpm.cmd——bare node vitest.mjs
会破坏 rolldown-vite 下 vi.mock 拦截，2026-08-28 事故实锤 + 2026-09-23 f13 复发再实证。

用法：
  python test_reports/f13_run_suite.py vitest --project main --silent
      # 在 cherry-studio-v1.9 下经 pnpm 跑 vitest
  python test_reports/f13_run_suite.py vitest <dir> --project ...
      # 未用；模块目录测试用 kind=module
  python test_reports/f13_run_suite.py module --dir <dir> [args...]
      # 在指定模块目录下经 pnpm 跑 vitest run
  python test_reports/f13_run_suite.py ... --out <file>
      # 输出整段落盘指定文件（末尾仍打印尾部摘要）

【W1-B / A1-05 器械修复（2026-11-08）】
  1) native-exit：结束以子进程 returncode 作为本进程退出码。旧版从不 sys.exit(rc)，
     经它包装的运行被 F40 适配器一律读成 PASS（D-T2-1 假绿）。
  2) progress heartbeat：旧版用 subprocess.run(capture_output=True) 阻塞到结束才输出，
     适配器 stdout 文件在长跑期间不增长 -> 假 STALL（D-T2）。新版改成 Popen 行流式：
     子进程每行即时 tee 到本进程 stdout（适配器以此为 heartbeat）+ 写 --out 文件；
     另起心跳线程周期性写 TEST_WALL_PROGRESS_FILE（适配器专用 progress 文件），
     即使子进程静默也有 heartbeat。
  3) 写面前置校验：--out 解析后做 fail-closed 校验，拒绝写受保护路径
     （public/、.anchors/、modules/、cherry 源码、opencode 源码、rules、根锚点文件）。
     器械上游漂移时以“动态调整”处理：拒绝越界而非静默写脏（AGENTS §4.13 v46）。
"""
import io
import os
import subprocess
import sys
import threading
import time

PNPM = r'C:\Users\jopsa\AppData\Roaming\npm\node_global\pnpm.cmd'
CHERRY = r'd:\eureka_agent\cherry-studio-v1.9'

# 受保护写面：任何 --out 落点命中即拒绝（fail-closed）。
_PROTECTED_DIR_PARTS = (
    ('public',),
    ('.anchors',),
    ('modules',),
    ('cherry-studio-v1.9', 'src'),
    ('opencode', 'src'),
    ('.trae', 'rules'),
    ('.opencode', 'rules'),
    ('.eureka', 'rules'),
)
_PROTECTED_BASENAMES = ('AGENTS.md', 'current-note.md')


def _resolve_norm(path):
    return os.path.normcase(os.path.abspath(path)).replace('\\', '/')


def validate_write_surface(path):
    """返回 (ok, reason)。仅拦截受保护路径；普通 test_reports/evidence 写面放行。"""
    if not path:
        return True, 'no-out-path'
    norm = _resolve_norm(path)
    parts = norm.split('/')
    for prot in _PROTECTED_DIR_PARTS:
        # 命中连续的受保护目录段（如 public/... 或 .../cherry-studio-v1.9/src/...）
        for i in range(0, len(parts) - len(prot) + 1):
            if tuple(parts[i:i + len(prot)]) == prot:
                return False, 'protected_path:%s' % '/'.join(prot)
    if os.path.basename(norm) in _PROTECTED_BASENAMES:
        return False, 'protected_file:%s' % os.path.basename(norm)
    return True, 'ok'


class _Heartbeat(object):
    """周期性向 TEST_WALL_PROGRESS_FILE 写一行，供 F40 适配器识别进展（消假 STALL）。"""

    def __init__(self, interval=5.0):
        self.interval = interval
        self._stop = threading.Event()
        self._path = os.environ.get('TEST_WALL_PROGRESS_FILE')
        self._thread = None
        self._t0 = time.monotonic()
        self._n = 0

    def start(self):
        if not self._path:
            return
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def _loop(self):
        while not self._stop.wait(self.interval):
            self._beat('alive')

    def beat(self, tag):
        self._beat(tag)

    def _beat(self, tag):
        self._n += 1
        line = 'PROGRESS {"src":"f13_run_suite","n":%d,"t":%.3f,"tag":"%s"}\n' % (
            self._n, time.monotonic() - self._t0, tag)
        try:
            with io.open(self._path, 'a', encoding='utf-8') as f:
                f.write(line)
                f.flush()
        except Exception:
            pass

    def stop(self):
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)


def _stream_run(cmd, cwd, out_path, deadline_s=3600):
    """Popen 行流式执行：即时 tee 到 stdout + out 文件；返回 returncode。

    行流式输出本身即构成适配器 heartbeat；心跳线程兜底静默期。
    """
    hb = _Heartbeat()
    hb.start()
    hb.beat('spawn')
    out_f = io.open(out_path, 'w', encoding='utf-8') if out_path else None
    p = subprocess.Popen(
        cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding='utf-8', errors='replace', bufsize=1,
        creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
    )

    def _kill_on_deadline():
        # 代码级时间墙（适配器还有外层墙；此处仅防本 runner 自身无界）
        try:
            p.wait(timeout=deadline_s)
        except Exception:
            try:
                p.kill()
            except Exception:
                pass

    killer = threading.Thread(target=_kill_on_deadline, daemon=True)
    killer.start()
    try:
        assert p.stdout is not None
        for line in p.stdout:
            sys.stdout.write(line)
            sys.stdout.flush()
            if out_f is not None:
                out_f.write(line)
                out_f.flush()
        rc = p.wait()
    finally:
        if out_f is not None:
            try:
                out_f.close()
            except Exception:
                pass
        hb.beat('exit')
        hb.stop()
    return rc


def main():
    args = sys.argv[1:]
    out_idx = None
    for i, a in enumerate(args):
        if a == '--out':
            out_idx = i
            break
    if out_idx is not None:
        if out_idx + 1 >= len(args):
            print('[f13_run_suite] --out 缺少路径参数', file=sys.stderr)
            return 2
        out_path = args[out_idx + 1]
        args = args[:out_idx] + args[out_idx + 2:]
    else:
        out_path = None

    if out_path:
        ok, reason = validate_write_surface(out_path)
        if not ok:
            print('[f13_run_suite] 拒绝写入受保护路径（%s）：%s' % (reason, out_path), file=sys.stderr)
            return 3
        parent = os.path.dirname(os.path.abspath(out_path))
        if parent and not os.path.isdir(parent):
            try:
                os.makedirs(parent)
            except Exception as exc:
                print('[f13_run_suite] 无法创建 --out 目录: %s' % exc, file=sys.stderr)
                return 3

    if not args:
        print('[f13_run_suite] 缺少 kind（vitest|module）', file=sys.stderr)
        return 2
    kind = args[0]
    rest = args[1:]
    if kind == 'vitest':
        cwd = CHERRY
        cmd = [PNPM, 'vitest'] + rest
    elif kind == 'module':
        # rest: --dir <dir> [vitest args...]
        if '--dir' not in rest or rest.index('--dir') + 1 >= len(rest):
            print('[f13_run_suite] module 缺少 --dir <dir>', file=sys.stderr)
            return 2
        d = rest.index('--dir')
        cwd = rest[d + 1]
        rest = rest[:d] + rest[d + 2:]
        cmd = [PNPM, 'exec', 'vitest'] + rest
    else:
        print('unknown kind: ' + kind, file=sys.stderr)
        return 2

    print('[f13_run_suite] cwd=%s' % cwd)
    print('[f13_run_suite] cmd=%s' % ' '.join(cmd[1:]))
    print('[f13_run_suite] out=%s' % (out_path or '<stdout-only>'))
    sys.stdout.flush()

    try:
        rc = _stream_run(cmd, cwd, out_path)
    except Exception as exc:
        print('[f13_run_suite] runner error: %r' % (exc,), file=sys.stderr)
        return 4

    print('exit=%s' % rc)
    return rc


if __name__ == '__main__':
    # native-exit：把子进程 returncode 作为本进程退出码（A1-05 / D-T2-1 修复）
    sys.exit(main())
