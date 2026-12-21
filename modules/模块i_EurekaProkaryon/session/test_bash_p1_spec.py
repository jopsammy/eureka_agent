"""P1 bash 参数面 / spawn 分支 / 诊断层（INJ02 W2 后叶 P1）。

红先证（两跑制）：
- RED：``EUREKA_BASH_V2=off`` 回退旧行为（仅 command 串、无 argv/script/诊断）
  → 本文件 P1 专属用例失败；向后兼容控制项仍通过。
- GREEN：默认（V2 on）→ 全绿。
时间墙：session/conftest.py（单用例 ≤30s、整轮 ≤120s）。
"""

from __future__ import annotations

import os
import shutil
import sys
import threading
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import builtin_tools as bt  # noqa: E402


def _ctx() -> dict:
    return {"service": object(),
            "session": SimpleNamespace(halt=threading.Event())}


def _py() -> str:
    return sys.executable


# ------------------------------------------------------------ argv 分支
def test_argv_no_shell_quoting_chinese():
    """argv 直执：免引号，中文原样输出。"""
    result = bt.dispatch_tool(
        "bash",
        {"argv": [_py(), "-c", "print('中文')"]},
        context=_ctx())

    assert result["ok"] is True, result
    assert "中文" in result["content"]["stdout"], result["content"]["stdout"]
    assert result["content"]["exit_code"] == 0


def test_argv_cwd_and_env(tmp_path):
    """argv + cwd + env：cwd 生效、env 合并进子进程。"""
    work = tmp_path / "p1_cwd_marker"
    work.mkdir()
    result = bt.dispatch_tool(
        "bash",
        {"argv": [_py(), "-c",
                  "import os; print(os.getcwd()); print(os.environ.get('P1_ENV'))"],
         "cwd": str(work),
         "env": {"P1_ENV": "envval"}},
        context=_ctx())

    assert result["ok"] is True, result
    stdout = result["content"]["stdout"]
    assert "p1_cwd_marker" in stdout, stdout
    assert "envval" in stdout, stdout


# ------------------------------------------------------------ script 分支
def test_script_multiline_long_chinese_bypasses_length_wall(tmp_path):
    """script 多行 / 引号 / 中文 + 长脚本（>8000）经临时文件执行，绕命令行长度墙。"""
    target = tmp_path / "p1_script_out.txt"
    script = (
        "print('中文脚本行')\n"
        f"open({str(target)!r}, 'w', encoding='utf-8', newline='').write('内容A\\n内容B')\n"
    ) + "# pad\n" * 1500
    assert len(script) > 8000

    result = bt.dispatch_tool(
        "bash",
        {"script": script, "interpreter": "python"},
        context=_ctx())

    assert result["ok"] is True, result
    assert "中文脚本行" in result["content"]["stdout"], result["content"]["stdout"]
    assert target.exists(), "script 未写出目标文件"
    assert target.read_text(encoding="utf-8") == "内容A\n内容B"


@pytest.mark.skipif(shutil.which("node") is None, reason="node 不可用")
def test_script_node_chinese():
    result = bt.dispatch_tool(
        "bash",
        {"script": "console.log('中文节点');", "interpreter": "node"},
        context=_ctx())
    assert result["ok"] is True, result
    assert "中文节点" in result["content"]["stdout"], result["content"]["stdout"]


# ------------------------------------------------------- 显式 shell 分支
@pytest.mark.skipif(os.name != "nt", reason="powershell 分支仅在 Windows 验证")
def test_shell_powershell_preserves_double_quotes():
    """shell=powershell 走 -EncodedCommand：ASCII 双引号保真。"""
    result = bt.dispatch_tool(
        "bash",
        {"command": "Write-Output 'A \"B\" C'", "shell": "powershell"},
        context=_ctx())
    assert result["ok"] is True, result
    assert 'A "B" C' in result["content"]["stdout"], result["content"]["stdout"]


@pytest.mark.skipif(os.name != "nt", reason="cmd 分支仅在 Windows 验证")
def test_shell_cmd_explicit():
    result = bt.dispatch_tool(
        "bash", {"command": "echo cmd_explicit", "shell": "cmd"}, context=_ctx())
    assert result["ok"] is True, result
    assert "cmd_explicit" in result["content"]["stdout"], result["content"]["stdout"]


# ------------------------------------------------------------ 参数校验
def test_validation_conflicting_args():
    result = bt.dispatch_tool(
        "bash", {"command": "echo hi", "argv": ["echo", "hi"]}, context=_ctx())
    assert result["ok"] is False, result
    assert result["error_code"] == "bash_conflicting_args", result


@pytest.mark.parametrize("argv", [[], ["ok", 5], ["ok", ""]])
def test_validation_bad_argv(argv):
    result = bt.dispatch_tool("bash", {"argv": argv}, context=_ctx())
    assert result["ok"] is False, result
    assert result["error_code"] == "bash_bad_argv", result


def test_validation_script_requires_interpreter():
    result = bt.dispatch_tool(
        "bash", {"script": "print(1)"}, context=_ctx())
    assert result["ok"] is False, result
    assert result["error_code"] == "bash_bad_arguments", result


def test_validation_bad_shell_and_interpreter():
    bad_shell = bt.dispatch_tool(
        "bash", {"command": "echo hi", "shell": "bogus"}, context=_ctx())
    assert bad_shell["error_code"] == "bash_bad_arguments", bad_shell

    bad_interp = bt.dispatch_tool(
        "bash", {"script": "print(1)", "interpreter": "bogus"}, context=_ctx())
    assert bad_interp["error_code"] == "bash_bad_arguments", bad_interp


def test_validation_cwd_not_found(tmp_path):
    missing = tmp_path / "does_not_exist" / "child"
    result = bt.dispatch_tool(
        "bash", {"command": "echo hi", "cwd": str(missing)}, context=_ctx())
    assert result["ok"] is False, result
    assert result["error_code"] == "bash_cwd_not_found", result
    detail = result["content"]["detail"]
    assert "resolved" in detail and "nearest_existing" in detail, detail


def test_validation_bad_env():
    result = bt.dispatch_tool(
        "bash", {"command": "echo hi", "env": {"A": 1}}, context=_ctx())
    assert result["ok"] is False, result
    assert result["error_code"] == "bash_bad_arguments", result


def test_validation_stdin_too_large():
    big = "x" * (1024 * 1024 + 1)
    result = bt.dispatch_tool(
        "bash", {"command": "echo hi", "stdin": big}, context=_ctx())
    assert result["ok"] is False, result
    assert result["error_code"] == "bash_stdin_too_large", result


@pytest.mark.parametrize("timeout", [0, -1, "x", True])
def test_validation_bad_timeout(timeout):
    result = bt.dispatch_tool(
        "bash", {"command": "echo hi", "timeout_s": timeout}, context=_ctx())
    assert result["ok"] is False, result
    assert result["error_code"] == "bash_bad_timeout", result


def test_validation_unknown_key():
    result = bt.dispatch_tool(
        "bash", {"command": "echo hi", "bogus": 1}, context=_ctx())
    assert result["ok"] is False, result
    assert result["error_code"] == "bash_bad_arguments", result
    detail = result["content"]["detail"]
    assert "bogus" in detail and "command" in detail, detail


def test_validation_capture_stderr_true_accepted():
    """P3 新契约：capture_stderr=true 被接受，返回体给分离的 stderr 字段。"""
    result = bt.dispatch_tool(
        "bash", {"command": "echo hi", "capture_stderr": True}, context=_ctx())
    assert result["ok"] is True, result
    content = result["content"]
    assert "stderr" in content, content
    assert content.get("stderr_captured") is True, content
    assert isinstance(content.get("stderr"), str), content


# ------------------------------------------------------------ 诊断层
@pytest.mark.skipif(os.name != "nt", reason="ls 在 POSIX 存在，仅在 Windows 触发 command_not_found")
def test_diagnosis_command_not_found_suggests_list():
    result = bt.dispatch_tool("bash", {"command": "ls"}, context=_ctx())
    content = result["content"]
    assert content["failure_class"] == "command_not_found", content
    assert content["diagnosis"]["category"] == "command_not_found", content
    assert content["diagnosis"].get("suggested_tool") == {"tool": "list"}, content


def test_diagnosis_exit_semantics_single_amp():
    result = bt.dispatch_tool(
        "bash", {"command": "echo a & echo b"}, context=_ctx())
    content = result["content"]
    assert content["failure_class"] == "exit_semantics", content
    assert content["diagnosis"]["category"] == "exit_semantics", content


def test_diagnosis_output_truncated(monkeypatch):
    monkeypatch.setenv("EUREKA_BASH_MAX_OUTPUT_BYTES", "4096")
    result = bt.dispatch_tool(
        "bash",
        {"command": f'"{_py()}" -c "import sys; sys.stdout.write(\'x\'*10000)"'},
        context=_ctx())
    content = result["content"]
    assert content["truncated"] is True, content
    assert content["failure_class"] == "output_truncated", content
    assert content["diagnosis"]["category"] == "output_truncated", content


# ------------------------------------------------------------ 向后兼容（控制项）
def test_backward_compat_command_unchanged():
    result = bt.dispatch_tool("bash", {"command": "echo hi"}, context=_ctx())
    assert result["ok"] is True, result
    content = result["content"]
    assert "hi" in content["stdout"], content
    assert content["exit_code"] == 0
    assert content["failure_class"] is None, content
