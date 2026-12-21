# RUN3 raw-profile ancestry (in-window, end-anchor)

## c01
- window_ms=217.3 profiled_in_window_ms=216.93 samples=145
- drivers (ms, chain, pct):
  - 215.49 ms (99.3%) :: runWithFiberInDEV @ client-SAcpObOO.js?v=da3a581c:849
  - 1.1 ms (0.5%) :: commitRoot @ client-SAcpObOO.js?v=da3a581c:8534
  - 0.34 ms (0.2%) :: (no-driver) @ client-SAcpObOO.js?v=da3a581c:None
- driver product frames (ms, driver, product, line, pct):
- interesting leaves (ms, fn):

### deepest chains for interesting leaves

## c02
- window_ms=274.6 profiled_in_window_ms=274.06 samples=171
- drivers (ms, chain, pct):
  - 232.04 ms (84.7%) :: runWithFiberInDEV @ client-SAcpObOO.js?v=da3a581c:849
  - 28.35 ms (10.3%) :: (no-driver) @ client-SAcpObOO.js?v=da3a581c:None
  - 12.13 ms (4.4%) :: (no-driver) @ :None
  - 1.53 ms (0.6%) :: renderRootSync @ client-SAcpObOO.js?v=da3a581c:8270
- driver product frames (ms, driver, product, line, pct):
- interesting leaves (ms, fn):
  - 2.63 :: ('beginWork', 'http://127.0.0.1:5239/@fs/D:/eureka_agent/cherry-studio-v1.9/node_modules/.vite-offset-66/deps/client-SAcpObOO.js?v=da3a581c', 6083)
  - 1.54 :: ('reconcileChildren', 'http://127.0.0.1:5239/@fs/D:/eureka_agent/cherry-studio-v1.9/node_modules/.vite-offset-66/deps/client-SAcpObOO.js?v=da3a581c', 5387)

### deepest chains for interesting leaves
- **beginWork** 2.63ms
  - beginWork@client-SAcpObOO.js?v=da3a581c:6083
  - run@:-1
  - runWithFiberInDEV@client-SAcpObOO.js?v=da3a581c:849
  - performUnitOfWork@client-SAcpObOO.js?v=da3a581c:8429
  - workLoopSync@client-SAcpObOO.js?v=da3a581c:8326
  - renderRootSync@client-SAcpObOO.js?v=da3a581c:8270
  - performWorkOnRoot@client-SAcpObOO.js?v=da3a581c:7942
  - performSyncWorkOnRoot@client-SAcpObOO.js?v=da3a581c:9065
  - flushSyncWorkAcrossRoots_impl@client-SAcpObOO.js?v=da3a581c:8970
  - processRootScheduleInMicrotask@client-SAcpObOO.js?v=da3a581c:8997
  - @client-SAcpObOO.js?v=da3a581c:9079
  - (root)@:-1
- **reconcileChildren** 1.54ms
  - reconcileChildren@client-SAcpObOO.js?v=da3a581c:5387
  - beginWork@client-SAcpObOO.js?v=da3a581c:6083
  - run@:-1
  - runWithFiberInDEV@client-SAcpObOO.js?v=da3a581c:849
  - performUnitOfWork@client-SAcpObOO.js?v=da3a581c:8429
  - workLoopSync@client-SAcpObOO.js?v=da3a581c:8326
  - renderRootSync@client-SAcpObOO.js?v=da3a581c:8270
  - performWorkOnRoot@client-SAcpObOO.js?v=da3a581c:7942
  - performSyncWorkOnRoot@client-SAcpObOO.js?v=da3a581c:9065
  - flushSyncWorkAcrossRoots_impl@client-SAcpObOO.js?v=da3a581c:8970
  - processRootScheduleInMicrotask@client-SAcpObOO.js?v=da3a581c:8997
  - @client-SAcpObOO.js?v=da3a581c:9079
  - (root)@:-1

## c03
- window_ms=214.3 profiled_in_window_ms=215.09 samples=142
- drivers (ms, chain, pct):
  - 162.94 ms (75.8%) :: runWithFiberInDEV @ client-SAcpObOO.js?v=da3a581c:849
  - 29.98 ms (13.9%) :: (no-driver) @ client-SAcpObOO.js?v=da3a581c:None
  - 17.07 ms (7.9%) :: (no-driver) @ :None
  - 3.57 ms (1.7%) :: renderRootSync @ client-SAcpObOO.js?v=da3a581c:8270
  - 1.53 ms (0.7%) :: commitRoot @ client-SAcpObOO.js?v=da3a581c:8534
- driver product frames (ms, driver, product, line, pct):
- interesting leaves (ms, fn):
  - 1.6 :: ('beginWork', 'http://127.0.0.1:5239/@fs/D:/eureka_agent/cherry-studio-v1.9/node_modules/.vite-offset-66/deps/client-SAcpObOO.js?v=da3a581c', 6083)

### deepest chains for interesting leaves
- **beginWork** 1.6ms
  - beginWork@client-SAcpObOO.js?v=da3a581c:6083
  - run@:-1
  - runWithFiberInDEV@client-SAcpObOO.js?v=da3a581c:849
  - performUnitOfWork@client-SAcpObOO.js?v=da3a581c:8429
  - workLoopSync@client-SAcpObOO.js?v=da3a581c:8326
  - renderRootSync@client-SAcpObOO.js?v=da3a581c:8270
  - performWorkOnRoot@client-SAcpObOO.js?v=da3a581c:7942
  - performSyncWorkOnRoot@client-SAcpObOO.js?v=da3a581c:9065
  - flushSyncWorkAcrossRoots_impl@client-SAcpObOO.js?v=da3a581c:8970
  - processRootScheduleInMicrotask@client-SAcpObOO.js?v=da3a581c:8997
  - @client-SAcpObOO.js?v=da3a581c:9079
  - (root)@:-1

## c07
- window_ms=206.3 profiled_in_window_ms=207.08 samples=132
- drivers (ms, chain, pct):
  - 179.63 ms (86.7%) :: runWithFiberInDEV @ client-SAcpObOO.js?v=da3a581c:849
  - 21.16 ms (10.2%) :: (no-driver) @ client-SAcpObOO.js?v=da3a581c:None
  - 6.29 ms (3.0%) :: (no-driver) @ :None
- driver product frames (ms, driver, product, line, pct):
- interesting leaves (ms, fn):
  - 3.11 :: ('reconcileChildrenArray', 'http://127.0.0.1:5239/@fs/D:/eureka_agent/cherry-studio-v1.9/node_modules/.vite-offset-66/deps/client-SAcpObOO.js?v=da3a581c', 3722)
  - 1.58 :: ('beginWork', 'http://127.0.0.1:5239/@fs/D:/eureka_agent/cherry-studio-v1.9/node_modules/.vite-offset-66/deps/client-SAcpObOO.js?v=da3a581c', 6083)

### deepest chains for interesting leaves
- **reconcileChildrenArray** 3.11ms
  - reconcileChildrenArray@client-SAcpObOO.js?v=da3a581c:3722
  - reconcileChildFibersImpl@client-SAcpObOO.js?v=da3a581c:3779
  - @client-SAcpObOO.js?v=da3a581c:3866
  - reconcileChildren@client-SAcpObOO.js?v=da3a581c:5387
  - updateForwardRef@client-SAcpObOO.js?v=da3a581c:5390
  - beginWork@client-SAcpObOO.js?v=da3a581c:6083
  - run@:-1
  - runWithFiberInDEV@client-SAcpObOO.js?v=da3a581c:849
  - performUnitOfWork@client-SAcpObOO.js?v=da3a581c:8429
  - workLoopSync@client-SAcpObOO.js?v=da3a581c:8326
  - renderRootSync@client-SAcpObOO.js?v=da3a581c:8270
  - performWorkOnRoot@client-SAcpObOO.js?v=da3a581c:7942
  - performSyncWorkOnRoot@client-SAcpObOO.js?v=da3a581c:9065
  - flushSyncWorkAcrossRoots_impl@client-SAcpObOO.js?v=da3a581c:8970
  - processRootScheduleInMicrotask@client-SAcpObOO.js?v=da3a581c:8997
  - @client-SAcpObOO.js?v=da3a581c:9079
  - (root)@:-1
- **beginWork** 1.58ms
  - beginWork@client-SAcpObOO.js?v=da3a581c:6083
  - run@:-1
  - runWithFiberInDEV@client-SAcpObOO.js?v=da3a581c:849
  - performUnitOfWork@client-SAcpObOO.js?v=da3a581c:8429
  - workLoopSync@client-SAcpObOO.js?v=da3a581c:8326
  - renderRootSync@client-SAcpObOO.js?v=da3a581c:8270
  - performWorkOnRoot@client-SAcpObOO.js?v=da3a581c:7942
  - performSyncWorkOnRoot@client-SAcpObOO.js?v=da3a581c:9065
  - flushSyncWorkAcrossRoots_impl@client-SAcpObOO.js?v=da3a581c:8970
  - processRootScheduleInMicrotask@client-SAcpObOO.js?v=da3a581c:8997
  - @client-SAcpObOO.js?v=da3a581c:9079
  - (root)@:-1

## c15
- window_ms=232.4 profiled_in_window_ms=233.93 samples=156
- drivers (ms, chain, pct):
  - 177.56 ms (75.9%) :: runWithFiberInDEV @ client-SAcpObOO.js?v=da3a581c:849
  - 28.17 ms (12.0%) :: (no-driver) @ client-SAcpObOO.js?v=da3a581c:None
  - 23.43 ms (10.0%) :: (no-driver) @ :None
  - 3.17 ms (1.4%) :: renderRootSync @ client-SAcpObOO.js?v=da3a581c:8270
  - 1.6 ms (0.7%) :: commitRoot @ client-SAcpObOO.js?v=da3a581c:8534
- driver product frames (ms, driver, product, line, pct):
- interesting leaves (ms, fn):
  - 1.6 :: ('commitRoot', 'http://127.0.0.1:5239/@fs/D:/eureka_agent/cherry-studio-v1.9/node_modules/.vite-offset-66/deps/client-SAcpObOO.js?v=da3a581c', 8534)
  - 1.55 :: ('reconcileChildrenArray', 'http://127.0.0.1:5239/@fs/D:/eureka_agent/cherry-studio-v1.9/node_modules/.vite-offset-66/deps/client-SAcpObOO.js?v=da3a581c', 3722)

### deepest chains for interesting leaves
- **commitRoot** 1.6ms
  - commitRoot@client-SAcpObOO.js?v=da3a581c:8534
  - commitRootWhenReady@client-SAcpObOO.js?v=da3a581c:8061
  - performWorkOnRoot@client-SAcpObOO.js?v=da3a581c:7942
  - performSyncWorkOnRoot@client-SAcpObOO.js?v=da3a581c:9065
  - flushSyncWorkAcrossRoots_impl@client-SAcpObOO.js?v=da3a581c:8970
  - processRootScheduleInMicrotask@client-SAcpObOO.js?v=da3a581c:8997
  - @client-SAcpObOO.js?v=da3a581c:9079
  - (root)@:-1
- **reconcileChildrenArray** 1.55ms
  - reconcileChildrenArray@client-SAcpObOO.js?v=da3a581c:3722
  - reconcileChildFibersImpl@client-SAcpObOO.js?v=da3a581c:3779
  - @client-SAcpObOO.js?v=da3a581c:3866
  - reconcileChildren@client-SAcpObOO.js?v=da3a581c:5387
  - beginWork@client-SAcpObOO.js?v=da3a581c:6083
  - run@:-1
  - runWithFiberInDEV@client-SAcpObOO.js?v=da3a581c:849
  - performUnitOfWork@client-SAcpObOO.js?v=da3a581c:8429
  - workLoopSync@client-SAcpObOO.js?v=da3a581c:8326
  - renderRootSync@client-SAcpObOO.js?v=da3a581c:8270
  - performWorkOnRoot@client-SAcpObOO.js?v=da3a581c:7942
  - performSyncWorkOnRoot@client-SAcpObOO.js?v=da3a581c:9065
  - flushSyncWorkAcrossRoots_impl@client-SAcpObOO.js?v=da3a581c:8970
  - processRootScheduleInMicrotask@client-SAcpObOO.js?v=da3a581c:8997
  - @client-SAcpObOO.js?v=da3a581c:9079
  - (root)@:-1
