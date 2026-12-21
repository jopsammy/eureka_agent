import pathlib
import subprocess
import sys

ROOT = pathlib.Path(r"D:\eureka_agent")
NSH = ROOT / "cherry-studio-v1.9" / "build" / "nsis-installer.nsh"
OUT = ROOT / "test_reports" / "installer_pages_1_0_0_c"
MAKENSIS = pathlib.Path(
    r"C:\Users\jopsa\AppData\Local\electron-builder\Cache\nsis"
    r"\nsis-3.0.4.1-nsis-3.0.4.1\makensis.exe"
)


def extract_pages_section() -> str:
    src = NSH.read_text(encoding="utf-8")
    start = src.index("; 欢迎页 / 内测提醒")
    notice = src.index("Function EurekaNoticePageCreate", start)
    end = src.index("!macroend", notice) + len("!macroend")
    section = src[start:end]
    assert "!ifndef BUILD_UNINSTALLER" in section
    assert "!macro customWelcomePage" in section
    return section


def compile_nsi(nsi_path: pathlib.Path, log_name: str, extra_args=()):
    cmd = [str(MAKENSIS), "-INPUTCHARSET", "UTF8", "-WX", "-V3", *extra_args, str(nsi_path)]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    log = "cmd: " + " ".join(cmd) + f"\n[rc={proc.returncode}]\n" + proc.stdout + proc.stderr
    (OUT / log_name).write_text(log, encoding="utf-8")
    warnings = [line for line in (proc.stdout + proc.stderr).splitlines() if "warning" in line.lower()]
    return proc.returncode, warnings, proc.stdout + proc.stderr


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    section = extract_pages_section()
    tag = sys.argv[1] if len(sys.argv) > 1 else "baseline"
    probe_nsi = OUT / f"{tag}_pages_probe.nsi"
    probe_exe = OUT / f"{tag}_pages_probe.exe"
    probe_nsi.write_text(
        f"""Unicode true
!include "MUI2.nsh"
!include "LogicLib.nsh"
!include "nsDialogs.nsh"
Name "Eureka Agent Setup Probe ({tag})"
OutFile "{probe_exe}"
RequestExecutionLevel user
{section}
!insertmacro customWelcomePage
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_LANGUAGE "SimpChinese"
Section
SectionEnd
""",
        encoding="utf-8",
    )
    rc, warnings, raw = compile_nsi(probe_nsi, f"{tag}_pages_probe.log")
    print(f"installer probe: rc={rc} warnings={len(warnings)} exe={probe_exe}")
    if rc != 0:
        print(raw)
        return 1
    # Uninstaller compile shape: BUILD_UNINSTALLER defined; customWelcomePage not expanded.
    # This verifies the !ifndef guard around the four font Vars (avoid warning 6001 under -WX).
    un_probe_nsi = OUT / f"{tag}_uninstaller_probe.nsi"
    un_probe_exe = OUT / f"{tag}_uninstaller_probe.exe"
    un_probe_nsi.write_text(
        f"""Unicode true
!include "MUI2.nsh"
!include "LogicLib.nsh"
!include "nsDialogs.nsh"
Name "Eureka Agent Uninstaller Probe ({tag})"
OutFile "{un_probe_exe}"
RequestExecutionLevel user
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_LANGUAGE "SimpChinese"
{section}
Section
SectionEnd
""",
        encoding="utf-8",
    )
    urc, uwarnings, uraw = compile_nsi(un_probe_nsi, f"{tag}_uninstaller_probe.log", ["-DBUILD_UNINSTALLER"])
    print(f"uninstaller probe: rc={urc} warnings={len(uwarnings)} exe={un_probe_exe}")
    if urc != 0:
        print(uraw)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
