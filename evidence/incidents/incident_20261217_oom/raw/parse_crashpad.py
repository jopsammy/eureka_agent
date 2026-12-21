import struct, json, hashlib, os, datetime, sys

REPORTS = os.path.join(os.environ['APPDATA'], 'EurekaAgent', 'Crashpad', 'reports')
TARGETS = [
    'f6386c38-cea8-4110-81f9-25676639122a.dmp',
    '51099118-04e4-4e37-a8ca-1ae379ef23d3.dmp',
]
(ST_UNUSED, ST_RESERVED0, ST_RESERVED1, ST_THREAD_LIST, ST_MODULE_LIST, ST_MEMORY_LIST,
 ST_EXCEPTION, ST_SYSTEM_INFO, ST_THREAD_EX_LIST, ST_MEMORY64_LIST, ST_COMMENT_A, ST_COMMENT_W,
 ST_HANDLE_DATA, ST_FUNCTION_TABLE, ST_UNLOADED_MODULE_LIST, ST_MISC_INFO, ST_MEMORY_INFO_LIST,
 ST_THREAD_INFO_LIST, ST_HANDLE_OPERATION_LIST, ST_TOKEN, ST_JAVA_SCRIPT_DATA, ST_SYSTEM_MEMORY_INFO,
 ST_PROCESS_VM_COUNTERS, ST_IPT_TRACE, ST_THREAD_NAMES) = range(25)

def u32(b, o): return struct.unpack_from('<I', b, o)[0]
def u64(b, o): return struct.unpack_from('<Q', b, o)[0]
def u16(b, o): return struct.unpack_from('<H', b, o)[0]

def read_md_string(b, rva):
    if rva + 4 > len(b): return None
    ln = u32(b, rva)
    if ln > 4096 or rva + 4 + ln > len(b): return None
    return b[rva + 4:rva + 4 + ln].decode('utf-16-le', 'replace')

def parse(path):
    data = open(path, 'rb').read()
    out = {'path': path, 'size': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
    out['signature'] = data[:4].decode('ascii', 'replace')
    nstreams = u32(data, 8)
    dir_rva = u32(data, 12)
    ts = u32(data, 20)
    out['header'] = {'version': hex(u32(data, 4)), 'num_streams': nstreams, 'stream_dir_rva': dir_rva,
                     'checksum': u32(data, 16), 'timestamp_utc': ts,
                     'timestamp_iso_utc': datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).isoformat(),
                     'flags': u64(data, 24)}
    streams = []
    for i in range(nstreams):
        o = dir_rva + i * 12
        st, sz, rva = u32(data, o), u32(data, o + 4), u32(data, o + 8)
        streams.append((st, sz, rva))
    out['streams'] = [{'type': st, 'size': sz, 'rva': rva} for st, sz, rva in streams]

    modules = []
    for st, sz, rva in streams:
        if st == ST_SYSTEM_INFO and rva + 32 <= len(data):
            out['system_info'] = {
                'processor_architecture': u16(data, rva), 'processor_level': u16(data, rva + 2),
                'processor_revision': u16(data, rva + 4), 'number_of_processors': data[rva + 6],
                'product_type': data[rva + 7], 'major_version': u32(data, rva + 8),
                'minor_version': u32(data, rva + 12), 'build_number': u32(data, rva + 16),
                'platform_id': u32(data, rva + 20),
            }
        if st == ST_MISC_INFO and rva + 24 <= len(data):
            ctime = u32(data, rva + 12)
            out['misc_info'] = {
                'size_of_info': u32(data, rva), 'flags1': hex(u32(data, rva + 4)),
                'process_id': u32(data, rva + 8),
                'process_create_time_unix': ctime,
                'process_create_time_local': datetime.datetime.fromtimestamp(ctime).isoformat() if ctime else None,
                'process_user_time': u32(data, rva + 16), 'process_kernel_time': u32(data, rva + 20),
            }
        if st == ST_EXCEPTION and rva + 168 <= len(data):
            tid = u32(data, rva)
            er = rva + 8
            code = u32(data, er)
            eflags = u32(data, er + 4)
            rec = u64(data, er + 8)
            addr = u64(data, er + 16)
            nparams = u32(data, er + 24)
            params = [u64(data, er + 32 + 8 * j) for j in range(min(nparams, 15))]
            ctx_size = u32(data, er + 152)
            ctx_rva = u32(data, er + 156)
            out['exception'] = {
                'thread_id': tid, 'thread_id_hex': hex(tid), 'code': code, 'code_hex': hex(code),
                'flags': hex(eflags), 'exception_record': rec, 'address': addr, 'address_hex': hex(addr),
                'num_params': nparams, 'params': params, 'params_hex': [hex(p) for p in params],
                'context_size': ctx_size, 'context_rva': ctx_rva,
            }
        if st == ST_THREAD_LIST and rva + 4 <= len(data):
            n = u32(data, rva)
            threads = []
            p = rva + 4
            for j in range(min(n, 2000)):
                if p + 48 > len(data): break
                threads.append({'tid': u32(data, p), 'suspend_count': u32(data, p + 4),
                                'priority_class': u32(data, p + 8), 'priority': u32(data, p + 12),
                                'teb': u64(data, p + 16), 'stack_start': u64(data, p + 24),
                                'stack_size': u32(data, p + 32), 'stack_rva': u32(data, p + 36),
                                'ctx_size': u32(data, p + 40), 'ctx_rva': u32(data, p + 44)})
                p += 48
            out['threads_count'] = n
            out['threads'] = threads
        if st == ST_THREAD_NAMES and rva + 4 <= len(data):
            n = u32(data, rva)
            names = []
            p = rva + 4
            for j in range(min(n, 2000)):
                if p + 12 > len(data): break
                tid = u32(data, p)
                rva_name = u32(data, p + 4)
                nm = read_md_string(data, rva_name)
                names.append({'tid': tid, 'tid_hex': hex(tid), 'name': nm})
                p += 12
            out['thread_names'] = names
        if st == ST_MODULE_LIST and rva + 4 <= len(data):
            n = u32(data, rva)
            p = rva + 4
            for j in range(min(n, 5000)):
                if p + 108 > len(data): break
                base = u64(data, p)
                size = u32(data, p + 8)
                name_rva = u32(data, p + 20)
                modules.append({'base': base, 'base_hex': hex(base), 'size': size,
                                'name': read_md_string(data, name_rva)})
                p += 108
            out['modules_count'] = n
        if st == ST_MEMORY_INFO_LIST and rva + 16 <= len(data):
            hdr_size = u32(data, rva)
            ent_size = u32(data, rva + 4)
            nent = u64(data, rva + 8)
            tot = {}
            count = 0
            p = rva + hdr_size
            types = {0x20000: 'MEM_PRIVATE', 0x40000: 'MEM_MAPPED', 0x1000000: 'MEM_IMAGE'}
            for j in range(min(nent, 2000000)):
                if p + ent_size > len(data): break
                region_size = u64(data, p + 24)
                state = u32(data, p + 32)
                typ = u32(data, p + 40)
                if state == 0x1000:
                    key = types.get(typ, str(typ))
                    tot[key] = tot.get(key, 0) + region_size
                    count += 1
                p += ent_size
            out['memory_info'] = {'header_size': hdr_size, 'entry_size': ent_size,
                                  'num_entries': nent, 'committed_regions': count,
                                  'committed_by_type': tot,
                                  'committed_total_bytes': sum(tot.values()),
                                  'committed_total_mib': round(sum(tot.values()) / 1048576, 2)}
    out['modules'] = modules
    exc = out.get('exception') or {}
    if exc and modules:
        addr = exc['address']
        hit = next((m for m in modules if m['base'] <= addr < m['base'] + m['size']), None)
        if hit:
            exc['module'] = hit['name']
            exc['module_base_hex'] = hit['base_hex']
            exc['module_offset_hex'] = hex(addr - hit['base'])

    # strings of interest (ascii and utf-16le)
    found = []
    for pat in [b'Renderer process crashed', b'process_type=renderer', b'process_type=browser',
                b'CHROME_CRASHPAD', b'CrRendererMain', b'CrBrowserMain', b'Compositor',
                b'FATAL', b'CHECK', b'OOM', b'Out of memory', b'--type=renderer', b'--type=browser']:
        idxs = []
        start = 0
        while True:
            idx = data.find(pat, start)
            if idx < 0 or len(idxs) >= 5: break
            s = data[max(0, idx - 60): min(len(data), idx + 260)]
            idxs.append({'offset': idx, 'context_ascii': ''.join(chr(c) if 32 <= c < 127 else '.' for c in s)})
            start = idx + 1
        if idxs:
            found.append({'pattern': pat.decode(), 'hits': idxs})
    for pat_s in ['process_type=renderer', 'process_type=browser', 'Renderer process crashed', 'CrRendererMain', 'CrBrowserMain']:
        pat = pat_s.encode('utf-16-le')
        idx = data.find(pat)
        if idx >= 0:
            s = data[max(0, idx - 60): min(len(data), idx + 300)]
            found.append({'pattern_utf16': pat_s, 'offset': idx,
                          'context_utf16': s.decode('utf-16-le', 'replace')})
    out['strings_of_interest'] = found
    return out

if __name__ == '__main__':
    result = {'reports_dir': REPORTS, 'dumps': []}
    for name in TARGETS:
        p = os.path.join(REPORTS, name)
        result['dumps'].append(parse(p) if os.path.exists(p) else {'path': p, 'missing': True})
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'crashpad_summary.json')
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    sys.stdout.reconfigure(encoding='utf-8')
    print('wrote', out)
    for x in result['dumps']:
        print('\n===', os.path.basename(x['path']), '===')
        for k in ('size', 'sha256', 'header', 'misc_info', 'exception', 'threads_count', 'modules_count', 'memory_info', 'system_info'):
            print(k, '=', x.get(k))
        tn = {t['tid']: t['name'] for t in x.get('thread_names', [])}
        for tid in sorted(set([ (x.get('exception') or {}).get('thread_id') ] + [t['tid'] for t in x.get('threads', [])[:5]])):
            if tid is not None:
                print('  thread', tid, tn.get(tid))
        print('  named threads:', [(t['tid'], t['name']) for t in x.get('thread_names', []) if t['name'] in ('CrRendererMain','CrBrowserMain','Compositor','Renderer','GPU Process')][:20])
        for s in x.get('strings_of_interest', []):
            if s.get('pattern') in ('Renderer process crashed', 'process_type=renderer', 'process_type=browser', 'FATAL', 'CHECK', 'OOM', 'Out of memory'):
                print('  string', s['pattern'], 'hits', len(s['hits']), 'first_off', s['hits'][0]['offset'] if s['hits'] else None)
            if s.get('pattern_utf16') in ('Renderer process crashed', 'process_type=renderer', 'process_type=browser', 'CrRendererMain', 'CrBrowserMain'):
                print('  string16', s['pattern_utf16'], 'off', s['offset'])
