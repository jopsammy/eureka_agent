import ctypes, time
user32 = ctypes.windll.user32
EnumWindows = user32.EnumWindows
EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
IsIconic = user32.IsIconic
GetWindowTextW = user32.GetWindowTextW
GetWindowTextLengthW = user32.GetWindowTextLengthW
ShowWindow = user32.ShowWindow
SW_RESTORE = 9
targets = []
def cb(hwnd, lparam):
    n = GetWindowTextLengthW(hwnd)
    if n:
        buf = ctypes.create_unicode_buffer(n+1)
        GetWindowTextW(hwnd, buf, n+1)
        if buf.value == "Eureka Agent" and IsIconic(hwnd):
            targets.append(hwnd)
    return True
user32.EnumWindows(EnumWindowsProc(cb), 0)
print("minimized Eureka Agent windows:", len(targets))
for hwnd in targets:
    r = ShowWindow(hwnd, SW_RESTORE)
    print("restore", hwnd, "->", r)
    time.sleep(0.3)
print("done")
