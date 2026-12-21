p = r'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\components\ClusterTreeIso.tsx'
s = open(p, encoding='utf-8').read()
s = s.replace("  running: '运行',\n  completed: '完成',\n  terminated: '终止',\n  total: '总计'", "  running: '运行中',\n  completed: '已完成',\n  terminated: '被终止',\n  total: '总计'")
needle = "  if (isLarge) {"
insert = """  if (vm.order.length === 0) {
    return (
      <PanelRoot data-cluster-iso="empty" data-cluster-iso-total={0}>
        <IsoHeader>
          <HeaderTitle>集群树</HeaderTitle>
          <HeaderSub>SOLVER FIELD / 等轴测</HeaderSub>
        </IsoHeader>
        <StatsRow vm={vm} />
        <EmptyState data-cluster-empty="true">无会话节点</EmptyState>
      </PanelRoot>
    )
  }

  if (isLarge) {"""
assert needle in s
s = s.replace(needle, insert, 1)
# add EmptyState styled component
anchor = "const LargeBanner = styled.div`"
empty = """const EmptyState = styled.div`
  padding: 18px 10px;
  color: #8a857c;
  font-size: 11px;
`

"""
assert anchor in s
s = s.replace(anchor, empty + anchor, 1)
open(p, 'w', encoding='utf-8').write(s)
print('patched empty/labels')
