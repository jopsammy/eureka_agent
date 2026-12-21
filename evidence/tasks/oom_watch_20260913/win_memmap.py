# -*- coding: utf-8 -*-
"""OOM 排查：进程内存区域类型统计（2026-09-13）

用途：用 VirtualQueryEx 遍历目标进程虚拟地址空间，按 MEM_PRIVATE / MEM_MAPPED /
MEM_IMAGE 聚合已提交内存——用于判定「6.6GB 非 JS 内存」的归属（堆式私有分配 vs 映射文件
vs 映像），进而缩小 Chromium 侧泄漏面（Blink PartitionAlloc / Skia / IPC / 共享内存）。

变更文档：.trae/documents/20260913_模块0_渲染进程OOM排查与插桩.md
用法：python win_memmap.py <pid>
"""
import ctypes
import sys
from ctypes import wintypes

k32 = ctypes.WinDLL("kernel32", use_last_error=True)

PROCESS_QUERY_INFORMATION = 0x0400
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
MEM_COMMIT = 0x1000
MEM_IMAGE = 0x1000000
MEM_MAPPED = 0x40000
MEM_PRIVATE = 0x20000


class MEMORY_BASIC_INFORMATION64(ctypes.Structure):
    _fields_ = [
        ("BaseAddress", ctypes.c_ulonglong),
        ("AllocationBase", ctypes.c_ulonglong),
        ("AllocationProtect", wintypes.DWORD),
        ("__alignment1", wintypes.DWORD),
        ("RegionSize", ctypes.c_ulonglong),
        ("State", wintypes.DWORD),
        ("Protect", wintypes.DWORD),
        ("Type", wintypes.DWORD),
        ("__alignment2", wintypes.DWORD),
    ]


def main():
    pid = int(sys.argv[1])
    h = k32.OpenProcess(PROCESS_QUERY_INFORMATION, False, pid)
    if not h:
        h = k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h:
        print(f"OpenProcess failed for pid={pid}, err={ctypes.get_last_error()}")
        return

    mbi = MEMORY_BASIC_INFORMATION64()
    addr = 0
    max_addr = 0x7FFFFFFFFFFF
    sizes = {MEM_PRIVATE: 0, MEM_MAPPED: 0, MEM_IMAGE: 0}
    counts = {MEM_PRIVATE: 0, MEM_MAPPED: 0, MEM_IMAGE: 0}
    regions = []
    mbi_size = ctypes.sizeof(mbi)

    while addr < max_addr:
        got = k32.VirtualQueryEx(ctypes.c_void_p(h), ctypes.c_void_p(addr),
                                 ctypes.byref(mbi), mbi_size)
        if got == 0:
            break
        if mbi.State == MEM_COMMIT and mbi.Type in sizes:
            sizes[mbi.Type] += mbi.RegionSize
            counts[mbi.Type] += 1
            if mbi.RegionSize >= 32 * 1024 * 1024:
                regions.append((mbi.RegionSize, mbi.Type, addr))
        addr += mbi.RegionSize if mbi.RegionSize else 0x1000

    total = sum(sizes.values())
    label = {MEM_PRIVATE: "MEM_PRIVATE", MEM_MAPPED: "MEM_MAPPED", MEM_IMAGE: "MEM_IMAGE"}
    print(f"=== pid {pid} committed memory by region type ===")
    for k in (MEM_PRIVATE, MEM_MAPPED, MEM_IMAGE):
        print(f"  {label[k]:<13} {sizes[k]/1048576:>10.1f} MB  regions={counts[k]}")
    print(f"  {'TOTAL':<13} {total/1048576:>10.1f} MB")

    print("=== 大区域 (>=32MB) TOP 20 ===")
    for size, typ, base in sorted(regions, reverse=True)[:20]:
        print(f"  {size/1048576:>9.1f} MB  {label[typ]:<12} base=0x{base:X}")

    k32.CloseHandle(ctypes.c_void_p(h))


if __name__ == "__main__":
    main()
