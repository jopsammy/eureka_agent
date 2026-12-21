/**
 * H-13a 测试用内存快照（仅测试文件内构造；不是运行时 fixture，不写入 snapshots/）。
 * 形态严格对齐 `hsg-ui-snapshot/v1`，用于验证五视图布局 / 指针下钻 / 门控等。
 */
import type {
  HsgGraphEdge,
  HsgGraphNode,
  HsgUiSnapshot,
  HsgViewGraph,
  HsgViewKind
} from '../types'

const ROOT = 'sha256:test-root'

function node(
  id: string,
  kind: string,
  label: string,
  extra: Partial<HsgGraphNode> = {}
): HsgGraphNode {
  return {
    id,
    kind,
    label,
    labels: [kind],
    color: 'ok',
    impact: 1,
    brightness: 0.8,
    pulse: false,
    owner: null,
    timestamp: null,
    state: null,
    proof: { claim: null, evidence: [], root: ROOT },
    attributes: {},
    ...extra
  }
}

function edge(source: string, target: string, kind: string, dashed = false): HsgGraphEdge {
  return { source, target, kind, dashed, attributes: {} }
}

function graph(view: HsgViewKind, nodes: HsgGraphNode[], edges: HsgGraphEdge[]): HsgViewGraph {
  return {
    view,
    scope: null,
    scope_known: null,
    depth: 2,
    nodes,
    edges,
    root: ROOT,
    omitted: 1,
    note: '还有 1 个对象未展开',
    legend: {},
    budget: 6,
    node_count: nodes.length,
    edge_count: edges.length,
    counts_by_kind: {}
  }
}

export function makeSnapshot(overrides: Partial<HsgUiSnapshot> = {}): HsgUiSnapshot {
  const c1 = node('cluster:alpha::closure', 'cluster', 'alpha::closure', {
    labels: ['closure', 'active', 'human', 'cold', 'critical'],
    color: 'critical',
    impact: 2,
    brightness: 0.2,
    attributes: { critical: true, critical_reasons: ['claim_type:closure-unsettled'] },
    state: { I: 'intact', V: 'suspect(1)', C: 'complete', S: 'conflict(1)' }
  })
  const c2 = node('cluster:beta::evidence', 'cluster', 'beta::evidence', {
    labels: ['evidence', 'active', 'gn004', 'hot'],
    color: 'warn',
    impact: 1,
    brightness: 1,
    pulse: true,
    attributes: {}
  })
  const a1 = node('anchor:a1@1', 'anchor', 'a1', {
    labels: ['closure', 'active', 'human'],
    owner: 'human:jopsa',
    pulse: true,
    timestamp: '2026-10-30T09:00:00+08:00',
    proof: { claim: 'a1', evidence: ['evidence/one.md'], root: ROOT }
  })
  const a2 = node('anchor:a2@1', 'anchor', 'a2', {
    labels: ['evidence', 'active', 'gn004'],
    owner: 'gn004:reviewer',
    timestamp: '2026-10-30T10:00:00+08:00',
    proof: { claim: 'a2', evidence: ['evidence/two.md'], root: ROOT }
  })
  const e1 = node('evidence:evidence/one.md', 'evidence', 'evidence/one.md', {
    labels: ['evidence'],
    color: 'ok',
    timestamp: '2026-10-30T09:30:00+08:00'
  })
  const em = node('evidence-missing:a2@1', 'evidence_missing', 'missing a2', {
    labels: ['evidence', 'missing'],
    color: 'critical',
    timestamp: '2026-10-30T10:30:00+08:00'
  })
  const epoch = node('rollback:1', 'rollback_epoch', 'epoch 1', {
    labels: ['rollback'],
    color: 'warn',
    timestamp: '2026-10-30T08:00:00+08:00'
  })
  const scope = node('scope:alpha', 'scope', 'alpha', {
    labels: ['scope', 'human'],
    owner: 'human:jopsa'
  })
  const owner1 = node('owner:human:jopsa', 'owner', 'human:jopsa', {
    labels: ['human'],
    owner: 'human:jopsa'
  })
  const owner2 = node('owner:gn004:reviewer', 'owner', 'gn004:reviewer', {
    labels: ['gn004'],
    owner: 'gn004:reviewer'
  })

  const views: Record<HsgViewKind, HsgViewGraph> = {
    constellation: graph(
      'constellation',
      [c1, c2, a1, a2],
      [edge('anchor:a1@1', 'cluster:alpha::closure', 'part_of'), edge('anchor:a2@1', 'cluster:beta::evidence', 'part_of')]
    ),
    task: graph(
      'task',
      [scope, c1, c2, a1, a2],
      [
        edge('scope:alpha', 'cluster:alpha::closure', 'refines'),
        edge('cluster:alpha::closure', 'anchor:a1@1', 'part_of'),
        edge('cluster:beta::evidence', 'anchor:a2@1', 'part_of')
      ]
    ),
    evidence: graph(
      'evidence',
      [c1, c2, a1, a2, e1, em],
      [
        edge('anchor:a1@1', 'cluster:alpha::closure', 'part_of'),
        edge('anchor:a2@1', 'cluster:beta::evidence', 'part_of'),
        edge('anchor:a1@1', 'evidence:evidence/one.md', 'evidences'),
        edge('anchor:a2@1', 'evidence-missing:a2@1', 'evidences', true)
      ]
    ),
    time: graph(
      'time',
      [epoch, c1, c2, a1, a2, e1],
      [
        edge('anchor:a1@1', 'cluster:alpha::closure', 'part_of'),
        edge('anchor:a2@1', 'cluster:beta::evidence', 'part_of'),
        edge('rollback:1', 'anchor:a2@1', 'rollback')
      ]
    ),
    responsibility: graph(
      'responsibility',
      [owner1, owner2, c1, a1, a2],
      [
        edge('anchor:a1@1', 'owner:human:jopsa', 'owned_by'),
        edge('anchor:a2@1', 'owner:gn004:reviewer', 'owned_by')
      ]
    )
  }

  return {
    schema: 'hsg-ui-snapshot/v1',
    source: 'live',
    generated_at: '2026-10-30T11:00:00+08:00',
    seq: 42,
    counts: { active: 2, archived: 84, total: 86 },
    views,
    push: {
      ok: false,
      status: 'attention',
      meaning: '存在 1 个需要关注的热/关键簇（逐项见 items）。',
      action: '逐项按各 item 的 action 处理。',
      root: ROOT,
      remaining: 1,
      note: '还有 1 个簇未展开',
      line_count: 2,
      items: [
        {
          key: 'alpha::closure',
          condition: 'state_conflict',
          critical: true,
          hot: false,
          meaning: '簇 alpha::closure 存在冲突。',
          action: '按责任视图定位 owner 并收敛世代。'
        }
      ]
    },
    ...overrides
  }
}

function emptyViews(base: HsgUiSnapshot): Record<HsgViewKind, HsgViewGraph> {
  return Object.fromEntries(
    (Object.keys(base.views) as HsgViewKind[]).map((kind) => [
      kind,
      {
        ...base.views[kind],
        nodes: [],
        edges: [],
        node_count: 0,
        edge_count: 0,
        counts_by_kind: {},
        omitted: 0,
        note: '当前无簇',
        lines: []
      }
    ])
  ) as unknown as Record<HsgViewKind, HsgViewGraph>
}

/** 归档为空（archive.total=0）——只有这种形态允许「当前无簇」。 */
export function makeEmptySnapshot(): HsgUiSnapshot {
  const base = makeSnapshot()
  const empty = emptyViews(base)
  return {
    ...base,
    source: 'archive',
    seq: 10160,
    generated_at: '2026-10-31T01:50:39+08:00',
    counts: { active: 0, archived: 0, total: 0 },
    views: empty,
    archive: {
      mode: 'archive',
      total: 0,
      root: 'sha256:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855',
      buckets: {},
      status_counts: {},
      clusters: [],
      claims: [],
      views: empty
    },
    push: {
      ok: true,
      status: 'nominal',
      meaning: '当前无热簇且无关键簇：锚点状态没有需要处理的信号。',
      action: '无需动作；继续当前任务。',
      root: 'sha256:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855',
      remaining: 0,
      note: '当前无簇',
      line_count: 1,
      items: []
    }
  }
}

const ARCHIVE_ROOT = 'sha256:archive-root'

/**
 * 归档 86（只读投影）：active views 为空，`archive.views` 非空。
 * 形态对齐 H-13c：constellation 87/86、task 88/87、evidence 173/172、
 * time 87/171、responsibility 88/173。
 */
export function makeArchiveSnapshot(total = 86): HsgUiSnapshot {
  const base = makeSnapshot()
  const anchorNodes: HsgGraphNode[] = []
  const evidenceNodes: HsgGraphNode[] = []
  const claims = [] as NonNullable<HsgUiSnapshot['archive']>['claims']
  for (let index = 0; index < total; index += 1) {
    const name = `legacy-${String(index).padStart(3, '0')}`
    anchorNodes.push(
      node(`anchor:${name}@1`, 'anchor', name, {
        labels: ['closure', 'legacy', 'none'],
        color: 'warn',
        owner: 'none:none',
        timestamp: '2026-10-30T09:40:27+08:00',
        proof: { claim: name, evidence: [`.anchors/${name}.json`], root: ARCHIVE_ROOT },
        attributes: {
          scope: 'f37/b7',
          claim_type: 'closure',
          status: 'archived',
          asserted_status: '当前不可判定',
          bucket: 'legacy_placeholder',
          source_file: `${name}.json`
        }
      })
    )
    evidenceNodes.push(
      node(`evidence:.anchors/${name}.json`, 'evidence', `.anchors/${name}.json`, {
        labels: ['evidence'],
        color: 'ok',
        proof: { claim: null, evidence: [`.anchors/${name}.json`], root: ARCHIVE_ROOT }
      })
    )
    claims.push({
      id: `legacy.${name}`,
      anchor_id: name,
      generation: 1,
      scope: 'f37/b7',
      claim_type: 'closure',
      status: 'archived',
      asserted_status: '当前不可判定',
      bucket: 'legacy_placeholder',
      source_file: `${name}.json`,
      evidence_ref: `.anchors/${name}.json`,
      evidence_hash: 'sha256:d333eb90acd9dab077a394f6a5387c7af6bb55f1feaaacb53e64d760de6cb2b8'
    })
  }
  const clusterNode = node('cluster:f37/b7::closure', 'cluster', 'f37/b7::closure', {
    labels: ['closure', 'legacy', 'none', 'cold'],
    color: 'warn',
    impact: total,
    brightness: 0.05,
    state: { I: 'unknown', V: 'unknown', C: 'unknown', S: 'unknown' },
    proof: { claim: null, evidence: [], root: ARCHIVE_ROOT },
    attributes: { critical: false, quarantined: 0, unknown_scope: false }
  })
  const scopeNode = node('scope:f37/b7', 'scope', 'f37/b7', {
    labels: ['legacy'],
    color: 'warn',
    impact: total,
    owner: null,
    state: { I: 'unknown', V: 'unknown', C: 'unknown', S: 'unknown' },
    proof: { claim: null, evidence: [], root: ARCHIVE_ROOT },
    attributes: { scope: 'f37/b7', registered: true, anchor_count: total }
  })
  const ownerNode = node('owner:none:none', 'owner', 'none:none', {
    labels: ['owner'],
    color: 'warn',
    owner: 'none:none',
    impact: total,
    state: { I: 'unknown', V: 'unknown', C: 'unknown', S: 'unknown' },
    proof: { claim: null, evidence: [], root: ARCHIVE_ROOT },
    attributes: { anchor_count: total, authority: 'none' }
  })
  const partOf = anchorNodes.map((anchor) => edge(anchor.id, clusterNode.id, 'part_of'))
  const archiveViews: Record<HsgViewKind, HsgViewGraph> = {
    constellation: graph('constellation', [clusterNode, ...anchorNodes], partOf),
    task: graph(
      'task',
      [scopeNode, clusterNode, ...anchorNodes],
      [edge(scopeNode.id, clusterNode.id, 'refines'), ...partOf]
    ),
    evidence: graph(
      'evidence',
      [clusterNode, ...anchorNodes, ...evidenceNodes],
      [
        ...partOf,
        ...anchorNodes.map((anchor, index) => edge(anchor.id, evidenceNodes[index].id, 'evidences'))
      ]
    ),
    time: graph(
      'time',
      [clusterNode, ...anchorNodes],
      [
        ...partOf,
        ...anchorNodes.slice(0, Math.max(0, total - 1)).map((anchor, index) =>
          edge(anchor.id, anchorNodes[index + 1].id, 'at_time')
        )
      ]
    ),
    responsibility: graph(
      'responsibility',
      [ownerNode, clusterNode, ...anchorNodes],
      [
        edge(clusterNode.id, ownerNode.id, 'owned_by'),
        ...partOf,
        ...anchorNodes.map((anchor) => edge(anchor.id, ownerNode.id, 'owned_by'))
      ]
    )
  }
  for (const graphValue of Object.values(archiveViews)) {
    graphValue.node_count = graphValue.nodes.length
    graphValue.edge_count = graphValue.edges.length
    graphValue.root = ARCHIVE_ROOT
  }
  return {
    ...base,
    source: 'archive',
    seq: 10161,
    generated_at: '2026-10-31T03:52:48+08:00',
    counts: { active: 0, archived: total, total },
    views: emptyViews(base),
    archive: {
      mode: 'archive',
      total,
      root: ARCHIVE_ROOT,
      buckets: { legacy_placeholder: total, legacy_unbacked: 0, legacy_open: 0 },
      status_counts: { 当前不可判定: total, 未闭合: 0, 已闭合: 0 },
      clusters: [
        {
          key: 'f37/b7::closure',
          scope: 'f37/b7',
          claim_type: 'closure',
          members: total,
          status_counts: { 当前不可判定: total },
          bucket_counts: { legacy_placeholder: total }
        }
      ],
      claims,
      views: archiveViews
    },
    push: {
      ok: true,
      status: 'nominal',
      meaning: '归档只读投影：无活跃 claim。',
      action: '只读查看；不会改变 H-08/H-09 active 语义。',
      root: ARCHIVE_ROOT,
      remaining: 0,
      note: '归档（非活跃）',
      line_count: 1,
      items: []
    }
  }
}
