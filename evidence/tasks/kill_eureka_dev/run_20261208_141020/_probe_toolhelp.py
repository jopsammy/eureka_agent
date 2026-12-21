import ctypes, ctypes.wintypes as w, time
TH32CS_SNAPPROCESS = 0x00000002
INVALID_HANDLE = ctypes.c_void_p(-1).value

class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", w.DWORD),
        ("cntUsage", w.DWORD),
        ("th32ProcessID", w.DWORD),
        ("th32DefaultHeapID", ctypes.c_size_t),
        ("th32ModuleID", w.DWORD),
        ("cntThreads", w.DWORD),
        ("th32ParentProcessID", w.DWORD),
        ("pcPriClassBase", ctypes.c_long),
        ("dwFlags", w.DWORD),
        ("szExeFile", w.WCHAR * 260),
    ]

k = ctypes.windll.kernel32
k.CreateToolhelp32Snapshot.argtypes = [w.DWORD, w.DWORD]
k.CreateToolhelp32Snapshot.restype = w.HANDLE
k.Process32FirstW.argtypes = [w.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
k.Process32FirstW.restype = w.BOOL
k.Process32NextW.argtypes = [w.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
k.Process32NextW.restype = w.BOOL
k.CloseHandle.argtypes = [w.HANDLE]

t = time.time()
snap = k.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
procs = {}
pe = PROCESSENTRY32W(); pe.dwSize = ctypes.sizeof(pe)
ok = k.Process32FirstW(snap, ctypes.byref(pe))
while ok:
    procs[pe.th32ProcessID] = (pe.th32ParentProcessID, pe.szExeFile)
    ok = k.Process32NextW(snap, ctypes.byref(pe))
k.CloseHandle(snap)
dt = time.time() - t
print("toolhelp_ms", round(dt*1000,1), "count", len(procs))
for pid in (10552, 23324, 21556, 22848, 27476, 19856, 19084):
    print(pid, procs.get(pid))

# targeted exe+cmdline for interpreter subset
import psutil
sub = [pid for pid,(pp,nm) in procs.items() if nm.lower().startswith(("python","node","electron","bun","deno","esbuild")) or "cherry" in nm.lower() or nm.lower() in ("py.exe","pyw.exe")]
t2 = time.time(); okc = 0
for pid in sub:
    try:
        pr = psutil.Process(pid); pr.exe(); pr.cmdline(); okc += 1
    except Exception:
        pass
print("subset", len(sub), "targeted_exe_cmdline_ms", round((time.time()-t2)*1000,1), "ok", okc)
