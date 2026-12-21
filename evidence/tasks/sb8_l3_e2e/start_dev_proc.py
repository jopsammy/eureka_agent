# -*- coding: utf-8 -*-
"""SB8 批次5b（E61/L1 双实例端到端）——start_dev.py 进程包装器。

为什么需要包装（不改产品码，popper-sword-coding 步骤③勘察结论）：
  1. start_dev.py:34-35 硬编码用户级 node 路径（C:/Users/jopsa/AppData/Local/Programs/
     nodejs/node.exe），本机用户级 node 已损坏（Access denied，2026-10-02 实测）。
     本包装器 monkey-patch 模块常量指向系统级 node（C:/Program Files/nodejs，v24 已验证），
     start_dev.py 自身零改动。
  2. 新 userData 首启 seed：apiServer 启动判定 = config.enabled || agents>0
     （src/main/index.ts:270-286），全新 userData 两者皆无 => apiServer 永不起。
     本包装器从现行 dev 实例的 userData（%APPDATA%/CherryStudioDev）复制最小种子集：
       - api-server-config-cache.json（enabled=true + 谱口改写 + 源 apiKey 真值）
       - Local Storage/leveldb（providers persist；跳过 LOCK/LOG*）
       - Data/agents.db（现成 agents + model id）
     复制属于「探针级环境准备」，落 test_reports/sb8_l3_e2e/ 范畴，非产品码改动。

用法：
  python test_reports/sb8_l3_e2e/start_dev_proc.py --offset 10     # dev-A（偏移谱）
  python test_reports/sb8_l3_e2e/start_dev_proc.py --self-iteration # dev-B（+20000）
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TEST_REPORTS = os.path.dirname(HERE)          # sb8_l3_e2e 的上级 = test_reports
ROOT = os.path.dirname(TEST_REPORTS)          # 项目根

sys.path.insert(0, ROOT)
sys.path.insert(0, TEST_REPORTS)
from lib import runtime_ports as _rp  # noqa: E402

SYS_NODE = r'C:\Program Files\nodejs\node.exe'
SYS_NPMCLI = r'C:\Program Files\nodejs\node_modules\npm\bin\npm-cli.js'
SRC_UD = os.path.join(os.environ.get('APPDATA', ''), 'CherryStudioDev')


def log(msg):
    print(f'[start_dev_proc] {msg}', flush=True)


def seed_user_data(tag: str, self_iteration: bool) -> dict:
    """从现行 dev userData 复制最小种子集到本实例 userData。返回 seed 清单。"""
    base = os.path.join(
        ROOT, '.eureka-self-iteration', tag) if self_iteration else os.path.join(
        ROOT, 'test_reports', 'instances', tag)
    ud = os.path.join(base, 'userData')
    os.makedirs(ud, exist_ok=True)
    seeded = {'userData': ud, 'items': []}

    # 1) api-server-config-cache.json —— enabled=true + 本实例谱口 + 源 apiKey 真值
    src_cache = os.path.join(SRC_UD, 'api-server-config-cache.json')
    api_port = _rp.base('api')
    if os.path.isfile(src_cache):
        with open(src_cache, 'r', encoding='utf-8') as f:
            cfg = json.load(f)
        cfg['enabled'] = True
        cfg['port'] = api_port
        cfg['host'] = '127.0.0.1'
        dst = os.path.join(ud, 'api-server-config-cache.json')
        with open(dst, 'w', encoding='utf-8') as f:
            json.dump(cfg, f)
        seeded['items'].append(
            {'what': 'api-server-config-cache.json', 'port': api_port,
             'apiKey_prefix': str(cfg.get('apiKey', ''))[:10] + '…(masked)'})
    else:
        seeded['items'].append({'what': 'api-server-config-cache.json', 'missing_src': True})

    # 2) Local Storage/leveldb —— providers persist（跳过 LOCK / LOG*）
    src_ls = os.path.join(SRC_UD, 'Local Storage', 'leveldb')
    if os.path.isdir(src_ls):
        dst_ls = os.path.join(ud, 'Local Storage', 'leveldb')
        os.makedirs(dst_ls, exist_ok=True)
        n = 0
        for fn in os.listdir(src_ls):
            if fn == 'LOCK' or fn.upper().startswith('LOG'):
                continue
            try:
                shutil.copy2(os.path.join(src_ls, fn), os.path.join(dst_ls, fn))
                n += 1
            except OSError as e:
                seeded['items'].append({'what': f'leveldb:{fn}', 'copy_error': str(e)})
        seeded['items'].append({'what': 'Local Storage/leveldb', 'files': n})
    else:
        seeded['items'].append({'what': 'Local Storage/leveldb', 'missing_src': True})

    # 3) Data/agents.db（+ wal/shm）—— 现成 agents + model id
    src_data = os.path.join(SRC_UD, 'Data')
    if os.path.isdir(src_data):
        dst_data = os.path.join(ud, 'Data')
        os.makedirs(dst_data, exist_ok=True)
        n = 0
        for fn in os.listdir(src_data):
            if fn == 'agents.db' or fn.startswith('agents.db-'):
                try:
                    shutil.copy2(os.path.join(src_data, fn), os.path.join(dst_data, fn))
                    n += 1
                except OSError as e:
                    seeded['items'].append({'what': f'data:{fn}', 'copy_error': str(e)})
        seeded['items'].append({'what': 'Data/agents.db*', 'files': n})
    else:
        seeded['items'].append({'what': 'Data/agents.db', 'missing_src': True})

    return seeded


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--self-iteration', action='store_true')
    parser.add_argument('--offset', type=int, default=None,
                        help='dev-A 偏移（写入 EUREKA_SPECTRUM_OFFSET）')
    args = parser.parse_args()

    if args.self_iteration:
        os.environ['EUREKA_SELF_ITERATION'] = '1'
    elif args.offset is not None:
        os.environ['EUREKA_SPECTRUM_OFFSET'] = str(args.offset)

    # [批5 消融 2026-10-03] 移除批次5b 的 EUREKA_BRIDGE_BASE_URL 注入 workaround——
    # F-1 已修复（start_dev.py:258 E1 注入 + 批4b U-4 钉 base：shared 桥=谱 base 8770，
    # self-iteration=base+offset），本注入值 _rp.base('bridge') 含 offset 且先于产品注入，
    # 会污染「产品路径」判别（shared 模式下其值 8770+offset 与钉 base 语义冲突）。
    # 摘除后若会话仍通 ⇒ 产品路径修复承重证明（popper-sword-coding 手法7 变因对照）。

    tag = _rp.instance_tag()
    log(f'tag={tag} offset={_rp.offset()} self_iteration={args.self_iteration}')

    seeded = seed_user_data(tag, args.self_iteration)
    seed_out = os.path.join(HERE, f'seed_{tag}.json')
    with open(seed_out, 'w', encoding='utf-8') as f:
        json.dump({'tag': tag, 'seed': seeded}, f, ensure_ascii=False, indent=2)
    log(f'seed 落盘 {seed_out}: {json.dumps(seeded["items"], ensure_ascii=False)}')

    import start_dev  # ROOT 已在 sys.path
    start_dev.NODE = SYS_NODE
    start_dev.NPMCLI = SYS_NPMCLI

    # [探针级修复 2026-10-03] Trae 环境将 PYTHONUTF8=1（子进程 text 模式默认 UTF-8），
    # 但中文 Windows 的 netstat.exe 输出为 GBK 字节 → start_dev.port_owner 的
    # subprocess.run(text=True) reader 线程 UnicodeDecodeError → stdout=None →
    # 'NoneType'.splitlines() 崩溃。仅补一个字节解码版 port_owner，start_dev.py 零改动。
    import subprocess as _sp

    def _bytes_port_owner(port):
        p = _sp.run(['netstat', '-ano'], capture_output=True,
                    creationflags=getattr(_sp, 'CREATE_NO_WINDOW', 0))
        raw = p.stdout or b''
        out = None
        for enc in ('utf-8', 'gbk', 'cp936'):
            try:
                out = raw.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        if out is None:
            out = raw.decode('latin-1', 'replace')
        for line in out.splitlines():
            parts = line.split()
            if (len(parts) >= 5 and parts[0].startswith('TCP')
                    and parts[1].endswith(f':{port}') and parts[3] == 'LISTENING'):
                return int(parts[4])
        return None

    start_dev.port_owner = _bytes_port_owner
    log('patched start_dev.port_owner -> bytes-decode（GBK netstat 兼容）')
    log(f'patched start_dev.NODE -> {SYS_NODE} / NPMCLI -> {SYS_NPMCLI}')
    # start_dev.main() 的 argparse 读 sys.argv——剥掉 wrapper 专属参数，只透传 --self-iteration
    passthrough = ['--self-iteration'] if args.self_iteration else []
    sys.argv = [sys.argv[0]] + passthrough
    sys.exit(start_dev.main())


if __name__ == '__main__':
    main()
