import pathlib, subprocess
probe_path = pathlib.Path(r"D:\eureka_agent\test_reports\installer_pages_1_0_0_b\minimal_pages_probe.nsi")
text = probe_path.read_text(encoding="utf-8")
if "MUI_PAGE_INSTFILES" not in text:
    text = text.replace("!insertmacro customWelcomePage\n", "!insertmacro customWelcomePage\n!insertmacro MUI_PAGE_INSTFILES\n")
    probe_path.write_text(text, encoding="utf-8")
out = probe_path.parent
mk = r"C:\Users\jopsa\AppData\Local\electron-builder\Cache\nsis\nsis-3.0.4.1-nsis-3.0.4.1\makensis.exe"
p = subprocess.run([mk, "-INPUTCHARSET", "UTF8", "-WX", "-V3", str(probe_path)],
                   capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
log = f"[rc={p.returncode}]\n{p.stdout}\n{p.stderr}"
(out / "minimal_pages_probe.log").write_text(log, encoding="utf-8")
print(log)
