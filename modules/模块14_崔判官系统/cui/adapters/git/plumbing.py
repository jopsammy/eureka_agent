"""Isolated plumbing runner for the optional Git export adapter.

Only the allowlisted plumbing verbs are ever executed.  Every invocation gets a
fresh, minimal environment with ``GIT_DIR`` / ``GIT_WORK_TREE`` /
``GIT_INDEX_FILE`` pinned to the export's private directory, so a user
repository (and its locks) is never touched.  Each call has a hard timeout and
times out by killing the process tree; child windows are suppressed.
"""

from __future__ import annotations

import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import time
from dataclasses import dataclass
from typing import Iterable, Mapping, Sequence

from ...errors import CuiError
from .errors import deadline_exceeded, hardening_abort, unsupported

PLUMBING_VERBS = (
    "hash-object",
    "mktree",
    "update-index",
    "write-tree",
    "cat-file",
    "ls-tree",
    "fsck",
)
_ALLOWED = frozenset(PLUMBING_VERBS)
_HEX40 = re.compile(r"^[0-9a-f]{40}$")
_HEX64 = re.compile(r"^[0-9a-f]{64}$")
_VERSION_RE = re.compile(r"(\d+)\.(\d+)\.(\d+)")

_ENV_WHITELIST = (
    "PATH",
    "PATHEXT",
    "SystemRoot",
    "SYSTEMROOT",
    "WINDIR",
    "COMSPEC",
    "TEMP",
    "TMP",
    "USERPROFILE",
    "HOME",
    "APPDATA",
    "LOCALAPPDATA",
    "PROGRAMDATA",
    "PROCESSOR_ARCHITECTURE",
    "NUMBER_OF_PROCESSORS",
    "OS",
    "LANG",
    "LC_ALL",
)

_CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
_CREATE_NEW_PROCESS_GROUP = 0x00000200


@dataclass(frozen=True)
class GitResult:
    returncode: int
    stdout: bytes
    stderr: bytes

    @property
    def ok(self) -> bool:
        return self.returncode == 0

    @property
    def stdout_text(self) -> str:
        return self.stdout.decode("utf-8", errors="replace").strip()

    @property
    def stderr_text(self) -> str:
        return self.stderr.decode("utf-8", errors="replace").strip()


@dataclass(frozen=True)
class FsckResult:
    ok: bool
    exit_code: int | None
    stdout: str
    stderr: str
    missing_objects: tuple[str, ...] = ()
    dangling_ignored: int = 0


class Deadline:
    def __init__(self, deadline_ms: int) -> None:
        self._deadline_ms = int(deadline_ms)
        self._end = time.monotonic() + self._deadline_ms / 1000.0

    def remaining_s(self) -> float:
        return max(0.0, self._end - time.monotonic())

    def expired(self) -> bool:
        return self.remaining_s() <= 0.0


def _base_env() -> dict[str, str]:
    env: dict[str, str] = {}
    for key in _ENV_WHITELIST:
        value = os.environ.get(key)
        if value is not None:
            env[key] = value
    return env


def _creation_flags() -> int:
    if os.name == "nt":
        return _CREATE_NO_WINDOW | _CREATE_NEW_PROCESS_GROUP
    return 0


def _startup_info() -> subprocess.STARTUPINFO | None:
    if os.name != "nt":
        return None
    info = subprocess.STARTUPINFO()
    info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    info.wShowWindow = 0
    return info


def _kill_tree(proc: subprocess.Popen) -> None:
    """Kill the process and any descendants without a visible console."""

    try:
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=_CREATE_NO_WINDOW,
                timeout=10,
            )
        else:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            proc.kill()
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass


def probe_git_version(git_binary: str) -> str | None:
    """Return the raw ``git --version`` string, or None when unusable."""

    if not git_binary:
        return None
    env = _base_env()
    env.update(
        {
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_TERMINAL_PROMPT": "0",
            "GIT_ASKPASS": "",
            "GIT_OPTIONAL_LOCKS": "0",
        }
    )
    try:
        completed = subprocess.run(
            [git_binary, "--version"],
            cwd=os.path.dirname(os.path.abspath(git_binary)) or None,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=10,
            creationflags=_creation_flags(),
            startupinfo=_startup_info(),
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if completed.returncode != 0:
        return None
    text = completed.stdout.decode("utf-8", errors="replace").strip()
    return text or None


def parse_git_version(raw: str | None) -> tuple[int, int, int] | None:
    if not raw:
        return None
    match = _VERSION_RE.search(raw)
    if match is None:
        return None
    return (int(match.group(1)), int(match.group(2)), int(match.group(3)))


def force_rmtree(path: str) -> None:
    """Remove a private tree even when git left loose objects read-only."""

    if not os.path.exists(path) and not os.path.islink(path):
        return
    if os.path.islink(path) or os.path.isfile(path):
        try:
            os.chmod(path, stat.S_IWRITE)
        except OSError:
            pass
        os.unlink(path)
        return

    def _onexc(func, target, _exc):
        try:
            os.chmod(target, stat.S_IWRITE)
            func(target)
        except OSError:
            pass

    def _onerror(func, target, _exc_info):
        try:
            os.chmod(target, stat.S_IWRITE)
            func(target)
        except OSError:
            pass

    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=_onexc)
    else:
        shutil.rmtree(path, onerror=_onerror)


def init_isolated_repo(repo_dir: str, object_format: str) -> None:
    """Create a private bare repository without invoking a non-plumbing verb.

    The layout is written directly under ``repo_dir``; callers must have
    validated that ``repo_dir`` is inside ``<data_dir>/exports/<export_id>/``.
    """

    if object_format not in ("sha1", "sha256"):
        raise unsupported("object_format", {"object_format": object_format})
    if os.path.exists(repo_dir) or os.path.islink(repo_dir):
        force_rmtree(repo_dir)
    objects = os.path.join(repo_dir, "objects")
    refs = os.path.join(repo_dir, "refs")
    os.makedirs(objects, exist_ok=True)
    os.makedirs(refs, exist_ok=True)
    with open(os.path.join(repo_dir, "HEAD"), "w", encoding="ascii", newline="\n") as handle:
        handle.write("ref: refs/heads/main\n")
    version = 1 if object_format == "sha256" else 0
    lines = [
        "[core]",
        f"\trepositoryformatversion = {version}",
        "\tfilemode = false",
        "\tbare = true",
        "\tlogallrefupdates = false",
    ]
    if object_format == "sha256":
        lines.extend(["[extensions]", "\tobjectFormat = sha256"])
    with open(os.path.join(repo_dir, "config"), "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines) + "\n")


class GitPlumbing:
    """Thin, hardened wrapper around the allowlisted plumbing verbs."""

    def __init__(
        self,
        *,
        git_binary: str,
        repo_dir: str,
        work_tree: str,
        index_file: str,
        hooks_dir: str,
        global_config: str,
        deadline: Deadline,
        object_format: str = "sha1",
        extra_env: Mapping[str, str] | None = None,
    ) -> None:
        self._git = git_binary
        self._repo_dir = os.path.realpath(repo_dir)
        self._work_tree = os.path.realpath(work_tree)
        self._index_file = os.path.realpath(index_file)
        self._hooks_dir = os.path.realpath(hooks_dir)
        self._global_config = os.path.realpath(global_config)
        self._deadline = deadline
        self.object_format = object_format
        self._last_argv: tuple[str, ...] = ()
        os.makedirs(self._work_tree, exist_ok=True)
        os.makedirs(self._hooks_dir, exist_ok=True)
        os.makedirs(os.path.dirname(self._index_file) or self._work_tree, exist_ok=True)
        os.makedirs(os.path.dirname(self._global_config) or self._work_tree, exist_ok=True)
        if not os.path.exists(self._global_config):
            with open(self._global_config, "wb") as handle:
                handle.write(b"")
        self._extra_env = self._validate_extra_env(extra_env)
        self._env = self._build_env()

    @staticmethod
    def _validate_extra_env(extra_env: Mapping[str, str] | None) -> dict[str, str]:
        if not extra_env:
            return {}
        rejected = sorted(key for key in extra_env if str(key).upper().startswith("GIT_"))
        if rejected:
            raise hardening_abort(
                "environment injection is not allowed",
                details={"rejected_keys": rejected},
            )
        return {str(key): str(value) for key, value in extra_env.items()}

    def _build_env(self) -> dict[str, str]:
        env = _base_env()
        env.update(
            {
                "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_CONFIG_GLOBAL": self._global_config,
                "GIT_TERMINAL_PROMPT": "0",
                "GIT_ASKPASS": "",
                "GIT_OPTIONAL_LOCKS": "0",
                "GIT_DIR": self._repo_dir,
                "GIT_WORK_TREE": self._work_tree,
                "GIT_INDEX_FILE": self._index_file,
                "GIT_CEILING_DIRECTORIES": os.path.dirname(self._repo_dir),
                "GIT_PAGER": "cat",
            }
        )
        env.update(self._extra_env)
        return env

    @property
    def last_argv(self) -> tuple[str, ...]:
        return self._last_argv

    def _config_args(self) -> list[str]:
        hooks = self._hooks_dir.replace("\\", "/")
        pairs = (
            ("core.hooksPath", hooks),
            ("core.fsmonitor", "false"),
            ("core.autocrlf", "false"),
            ("core.eol", "lf"),
            ("core.quotePath", "false"),
            ("core.ignorecase", "false"),
            ("core.longpaths", "true"),
            ("core.symlinks", "true"),
            ("core.filemode", "false"),
            ("protocol.allow", "never"),
            ("protocol.file.allow", "never"),
            ("protocol.git.allow", "never"),
            ("protocol.ssh.allow", "never"),
            ("protocol.http.allow", "never"),
            ("protocol.https.allow", "never"),
            ("credential.helper", ""),
        )
        out: list[str] = []
        for key, value in pairs:
            out.extend(["-c", f"{key}={value}"])
        return out

    def _spawn(self, verb: str, args: Sequence[str], *, stdin: bytes | None, timeout_s: float) -> GitResult:
        if verb not in _ALLOWED:
            raise hardening_abort("verb is outside the plumbing allowlist", details={"verb": verb})
        if self._deadline.expired():
            raise deadline_exceeded("git export deadline exceeded")
        remaining = self._deadline.remaining_s()
        limit = max(0.001, min(120.0, remaining, max(0.001, float(timeout_s))))
        argv = [self._git, "--no-pager", *self._config_args(), verb, *args]
        self._last_argv = tuple(argv)
        try:
            proc = subprocess.Popen(
                argv,
                cwd=self._work_tree,
                env=self._env,
                stdin=subprocess.PIPE if stdin is not None else subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                creationflags=_creation_flags(),
                startupinfo=_startup_info(),
            )
        except FileNotFoundError as exc:
            raise hardening_abort("git binary disappeared before invocation") from exc
        except OSError as exc:
            raise hardening_abort("git could not be started", details={"error": type(exc).__name__}) from exc
        try:
            out, err = proc.communicate(stdin, timeout=limit)
        except subprocess.TimeoutExpired:
            _kill_tree(proc)
            try:
                proc.communicate(timeout=5)
            except Exception:
                pass
            raise deadline_exceeded(
                "single git invocation exceeded its deadline",
                details={"verb": verb, "limit_s": round(limit, 3)},
            )
        return GitResult(returncode=int(proc.returncode), stdout=out or b"", stderr=err or b"")

    def _require_ok(self, result: GitResult, verb: str) -> GitResult:
        if not result.ok:
            raise unsupported(
                f"{verb} failed",
                details={"verb": verb, "exit_code": result.returncode},
            )
        return result

    def hash_object(self, data: bytes, *, write: bool = True) -> str:
        args = ["--no-filters"]
        if write:
            args.append("-w")
        args.append("--stdin")
        result = self._require_ok(self._spawn("hash-object", args, stdin=bytes(data), timeout_s=120.0), "hash-object")
        oid = result.stdout_text.splitlines()[0].strip() if result.stdout_text else ""
        pattern = _HEX40 if self.object_format == "sha1" else _HEX64
        if not pattern.match(oid):
            raise unsupported("hash-object returned an invalid oid", details={"length": len(oid)})
        return oid

    def mktree(self, entries: Iterable[tuple[str, str, str, str]]) -> str:
        """Build a tree from ``(mode, type, oid, name)`` records using ``-z``."""

        chunks: list[bytes] = []
        for mode, kind, oid, name in entries:
            record = f"{mode} {kind} {oid}\t{name}".encode("utf-8") + b"\0"
            chunks.append(record)
        result = self._require_ok(
            self._spawn("mktree", ["-z"], stdin=b"".join(chunks), timeout_s=120.0),
            "mktree",
        )
        oid = result.stdout_text.splitlines()[0].strip() if result.stdout_text else ""
        pattern = _HEX40 if self.object_format == "sha1" else _HEX64
        if not pattern.match(oid):
            raise unsupported("mktree returned an invalid oid", details={"length": len(oid)})
        return oid

    def update_index_cacheinfo(self, mode: str, oid: str, path: str) -> None:
        if mode not in ("100644", "100755", "120000"):
            raise unsupported("mode", {"mode": mode})
        pattern = _HEX40 if self.object_format == "sha1" else _HEX64
        if not pattern.match(str(oid)):
            raise unsupported("object id", {"length": len(str(oid))})
        if not path:
            raise CuiError("CUI-E-100", "empty path", field="path")
        self._require_ok(
            self._spawn("update-index", ["--add", "--cacheinfo", mode, str(oid), path], stdin=None, timeout_s=120.0),
            "update-index",
        )

    def write_tree(self) -> str:
        result = self._require_ok(self._spawn("write-tree", [], stdin=None, timeout_s=120.0), "write-tree")
        oid = result.stdout_text.splitlines()[0].strip() if result.stdout_text else ""
        pattern = _HEX40 if self.object_format == "sha1" else _HEX64
        if not pattern.match(oid):
            raise unsupported("write-tree returned an invalid oid", details={"length": len(oid)})
        return oid

    def cat_file_type(self, oid: str) -> str:
        result = self._require_ok(self._spawn("cat-file", ["-t", str(oid)], stdin=None, timeout_s=120.0), "cat-file")
        return result.stdout_text

    def cat_file_pretty(self, oid: str) -> bytes:
        result = self._require_ok(self._spawn("cat-file", ["-p", str(oid)], stdin=None, timeout_s=120.0), "cat-file")
        return result.stdout

    def cat_file_blob(self, oid: str) -> bytes:
        result = self._require_ok(
            self._spawn("cat-file", ["blob", str(oid)], stdin=None, timeout_s=120.0), "cat-file"
        )
        return result.stdout

    def ls_tree(self, tree_oid: str, *, recursive: bool = True) -> list[dict[str, str]]:
        args = ["-r", "-z", str(tree_oid)] if recursive else ["-z", str(tree_oid)]
        result = self._require_ok(self._spawn("ls-tree", args, stdin=None, timeout_s=120.0), "ls-tree")
        out: list[dict[str, str]] = []
        for record in result.stdout.split(b"\0"):
            if not record:
                continue
            header, sep, raw_path = record.partition(b"\t")
            if not sep:
                raise unsupported("ls-tree returned a malformed record")
            parts = header.decode("ascii", errors="replace").split(" ")
            if len(parts) != 3:
                raise unsupported("ls-tree returned a malformed header")
            try:
                path = raw_path.decode("utf-8")
            except UnicodeDecodeError as exc:
                raise unsupported("ls-tree returned a non-UTF-8 path", {"reason": "non_utf8"}) from exc
            out.append({"mode": parts[0], "type": parts[1], "oid": parts[2], "path": path})
        return out

    def fsck(self, tree_oid: str | None = None) -> FsckResult:
        args = ["--no-progress", "--no-dangling", "--no-reflogs"]
        if tree_oid:
            args.append(str(tree_oid))
        try:
            result = self._spawn("fsck", args, stdin=None, timeout_s=120.0)
        except CuiError:
            raise
        combined = result.stdout_text + "\n" + result.stderr_text
        lowered = combined.lower()
        missing = tuple(
            line.strip()
            for line in combined.splitlines()
            if "missing" in line.lower()
        )[:20]
        dangling = sum(1 for line in combined.splitlines() if "dangling" in line.lower())
        ok = result.returncode == 0 and "error:" not in lowered and "fatal:" not in lowered
        return FsckResult(
            ok=ok,
            exit_code=result.returncode,
            stdout=result.stdout_text,
            stderr=result.stderr_text,
            missing_objects=missing,
            dangling_ignored=dangling,
        )


__all__ = [
    "Deadline",
    "FsckResult",
    "GitPlumbing",
    "GitResult",
    "PLUMBING_VERBS",
    "force_rmtree",
    "init_isolated_repo",
    "parse_git_version",
    "probe_git_version",
]
