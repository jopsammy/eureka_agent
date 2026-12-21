# -*- coding: utf-8 -*-
"""Source A: count formal [V] decision nodes declared in spec.md.

Two measures:
  A1_table = rows of markdown tables whose header cell contains '[V]'
             (the canonical '### x.y [V] 价值判断节点' node tables).
  A2_inline = explicit [V]-designated decision gates declared in prose/task tables
             (enumerated manually below per spec, with rationale).
Outputs per-spec JSON + totals.
Read-only.
"""
import glob, os, json, re

BASES = {
    'trae_specs': r'D:\eureka_agent\.trae\specs',
    'eureka_specs': r'D:\eureka_agent\.eureka\specs',
}

def parse_tables(text):
    """Return list of (header_cells, data_rows, line_no, section_heading) for every md table."""
    lines = text.splitlines()
    tables = []
    i = 0
    heading = ''
    while i < len(lines):
        l = lines[i]
        if l.lstrip().startswith('#'):
            heading = l
        if l.strip().startswith('|') and i + 1 < len(lines) and re.match(r'^\s*\|?[\s:\-|]+\|?\s*$', lines[i + 1]):
            header = [c.strip() for c in l.strip().strip('|').split('|')]
            rows = []
            j = i + 2
            while j < len(lines) and lines[j].strip().startswith('|'):
                cells = [c.strip() for c in lines[j].strip().strip('|').split('|')]
                rows.append(cells)
                j += 1
            tables.append((header, rows, i + 1, heading))
            i = j
        else:
            i += 1
    return tables

# Inline / non-table [V] decision gates, enumerated by hand from the 28 specs
# that contain '[V]'. Each entry = (label, short rationale). Deduped per spec.
INLINE = {
    'converge-s45-unified': [],  # task table rows counted by A1
    'f9-blackbox': [
        ('P0 契约冻结四项裁决 #4/#5/#9/#17', 'P0 [V] four-item batch'),
        ('P7 三重闸门', 'task table [V]'),
        ('R22 措辞层定稿 V1/V2/V3', 'four AskUserQuestion rounds + 3 sample approvals'),
        ('2026-09-22 支线闭合批准', 'final human [V] closure'),
    ],
    'f27-agent-cluster-tree': [
        ('F1 标签预算', 'prose [V] value node (after V10.3 narrowing)'),
        ('F5 呼吸态阈值', 'prose [V] value node'),
    ],
    'f34-product-wiring': [
        ('2026-12-02 设计分叉裁决', 'section 3 人类裁决 [V]'),
    ],
    'f37-anchor-discovery': [
        ('16 项裁决 + 启动落地', 'human门 [V]: 16 rulings + landing start (batch)'),
    ],
    'f37-drift-repair': [
        ('[V]-1 签收/裁决', 'V-DRIFT decision gate'),
    ],
    'f35-ux-soundscape': [
        ('人类听感终验', 'final [V] acceptance'),
    ],
    'r17-dtotal-under-300': [
        ('C5 D_total<300ms 判定', 'closure criterion 人类 [V]'),
    ],
    'f24-beta-final-freeze': [
        ('分发前最终基准批准', 'final baseline approval'),
    ],
    's3a-power-control': [],  # task table rows counted by A1
    'popper-sword': [],  # task table rows counted by A1
    'f31-architecture-audit': [],
    'f32-guidance-reconciliation': [],  # table-covered (3)
}

def spec_dir_name(p):
    return os.path.basename(os.path.dirname(p))

def main():
    result = {'bases': {}, 'notes': {}}
    for bname, base in BASES.items():
        specs = sorted(glob.glob(base + r'\*\spec.md'))
        per = []
        tot_table = 0
        for sp in specs:
            name = spec_dir_name(sp)
            text = open(sp, encoding='utf-8', errors='replace').read()
            a1 = 0
            node_labels = []
            for header, rows, at, heading in parse_tables(text):
                header_has_v = any('[V]' in c for c in header)
                heading_is_node = ('[V]' in heading) and (('价值' in heading) or ('节点' in heading))
                if not (header_has_v or heading_is_node):
                    continue
                # task tables ('[P]/[V] 标记') only count rows actually marked [V]
                task_table = any('[P]' in c for c in header) or ('[P]/[V]' in ' '.join(header))
                for cells in rows:
                    if not cells or not cells[0].strip() or set(cells[0].strip()) <= set('-: '):
                        continue
                    if task_table:
                        if not any('[V]' in c for c in cells):
                            continue
                    a1 += 1
                    node_labels.append(cells[0][:60])
            inline = INLINE.get(name, [])
            a2 = len(inline)
            if a1 or a2 or '[V]' in text:
                per.append({
                    'spec': name, 'path': sp,
                    'has_V_text': '[V]' in text,
                    'V_occurrences': text.count('[V]'),
                    'A1_table': a1, 'A1_labels': node_labels,
                    'A2_inline': a2, 'A2_labels': [x[0] for x in inline],
                    'A_points': a1 + a2,
                })
                tot_table += a1
        result['bases'][bname] = {
            'spec_files': len(specs),
            'specs_with_V_text': sum(1 for x in per if x['has_V_text']),
            'A1_table_total': tot_table,
            'A2_inline_total': sum(x['A2_inline'] for x in per),
            'A_points_total': sum(x['A_points'] for x in per),
            'per_spec': per,
        }
    out = r'D:\eureka_agent\test_reports\promo_research\q3_gap\out\source_a_v.json'
    json.dump(result, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    for b, v in result['bases'].items():
        print(b, 'specs=%d withV=%d A1=%d A2=%d A=%d' % (
            v['spec_files'], v['specs_with_V_text'], v['A1_table_total'],
            v['A2_inline_total'], v['A_points_total']))
    print('detail ->', out)
    if 'trae_specs' in result['bases']:
        v = result['bases']['trae_specs']
        for x in v['per_spec']:
            print('  %-32s occ=%2d A1=%2d A2=%2d = %2d' % (
                x['spec'], x['V_occurrences'], x['A1_table'], x['A2_inline'], x['A_points']))

if __name__ == '__main__':
    main()
