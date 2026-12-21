import pathlib, subprocess, re
nsh_path = pathlib.Path(r"D:\eureka_agent\cherry-studio-v1.9\build\nsis-installer.nsh")
src = nsh_path.read_text(encoding="utf-8")
out = pathlib.Path(r"D:\eureka_agent\test_reports\installer_pages_1_0_0_b")
mk = r"C:\Users\jopsa\AppData\Local\electron-builder\Cache\nsis\nsis-3.0.4.1-nsis-3.0.4.1\makensis.exe"

# Extract the 2026-12-19 section: comment + guarded Vars + customWelcomePage macro
sec_start = src.index("; 欢迎页 / 内测提醒")
sec_end = src.index("!macroend", src.index("Function EurekaNoticePageCreate", sec_start)) + len("!macroend")
section = src[sec_start:sec_end]
assert "!ifndef BUILD_UNINSTALLER" in section and section.count("Var EurekaUiFontHero") == 1
assert section.rstrip().endswith("!macroend")

def run_mk(nsi_path, log_name, extra):
    p = subprocess.run([mk, "-INPUTCHARSET", "UTF8", "-WX", "-V3"] + extra + [str(nsi_path)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    log = f"cmd: makensis.exe -INPUTCHARSET UTF8 -WX -V3 {' '.join(extra)} {nsi_path}\n[rc={p.returncode}]\n{p.stdout}\n{p.stderr}"
    (out / log_name).write_text(log, encoding="utf-8")
    return p

# 1) Installer context: guard inactive, macro expanded (same pattern as real installer)
installer_probe = out / "minimal_installer_probe_6001fix.nsi"
installer_probe.write_text(f"""Unicode true
!include "MUI2.nsh"
!include "LogicLib.nsh"
!include "nsDialogs.nsh"
Name "nsis-pages-installer-probe-6001fix"
OutFile "{out / 'minimal_installer_probe_6001fix.exe'}"
RequestExecutionLevel user
!insertmacro MUI_PAGE_WELCOME
{section}
!insertmacro customWelcomePage
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_LANGUAGE "SimpChinese"
Section
SectionEnd
""", encoding="utf-8")
p1 = run_mk(installer_probe, "minimal_installer_probe_6001fix.log", [])

# 2) Uninstaller context: -DBUILD_UNINSTALLER, customWelcomePage NOT expanded (real uninstaller compile shape)
uninstaller_probe = out / "minimal_uninstaller_probe_6001fix.nsi"
uninstaller_probe.write_text(f"""Unicode true
!include "MUI2.nsh"
!include "LogicLib.nsh"
!include "nsDialogs.nsh"
Name "nsis-pages-uninstaller-probe-6001fix"
OutFile "{out / 'minimal_uninstaller_probe_6001fix.exe'}"
RequestExecutionLevel user
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_LANGUAGE "SimpChinese"
{section}
Section
SectionEnd
""", encoding="utf-8")
p2 = run_mk(uninstaller_probe, "minimal_uninstaller_probe_6001fix.log", ["-DBUILD_UNINSTALLER"])

# 3) Counterfactual: same uninstaller context but WITHOUT the !ifndef guard around Vars -> expect warning 6001
unguarded = re.sub(
    r"!ifndef BUILD_UNINSTALLER\r?\n\s*Var EurekaUiFontHero\r?\n\s*Var EurekaUiFontAlertTitle\r?\n\s*Var EurekaUiFontNotice\r?\n\s*Var EurekaUiFontBody\r?\n!endif",
    "Var EurekaUiFontHero\nVar EurekaUiFontAlertTitle\nVar EurekaUiFontNotice\nVar EurekaUiFontBody",
    section,
)
assert unguarded != section
cf_probe = out / "minimal_uninstaller_probe_without_guard.nsi"
cf_probe.write_text(f"""Unicode true
!include "MUI2.nsh"
!include "LogicLib.nsh"
!include "nsDialogs.nsh"
Name "nsis-pages-uninstaller-probe-without-guard"
OutFile "{out / 'minimal_uninstaller_probe_without_guard.exe'}"
RequestExecutionLevel user
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_LANGUAGE "SimpChinese"
{unguarded}
Section
SectionEnd
""", encoding="utf-8")
p3 = run_mk(cf_probe, "minimal_uninstaller_probe_without_guard.log", ["-DBUILD_UNINSTALLER"])

print("installer rc=", p1.returncode)
print("uninstaller guarded rc=", p2.returncode)
print("uninstaller unguarded rc=", p3.returncode)
for name in [(out / "minimal_installer_probe_6001fix.log"), (out / "minimal_uninstaller_probe_6001fix.log"), (out / "minimal_uninstaller_probe_without_guard.log")]:
    txt = name.read_text(encoding="utf-8", errors="replace")
    hits = [l for l in txt.splitlines() if "warning" in l.lower() or "Error" in l or "Output:" in l or "Install:" in l or "[rc=" in l]
    print("---", name.name)
    for h in hits[:12]: print(h)
