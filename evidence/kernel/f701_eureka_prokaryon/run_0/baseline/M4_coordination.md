# F701 E0-M4 coordination anchor (baseline arm)

- generated_at: 2026-11-10T17:25:30+0800
- offset: 49
- adapter_base_url: http://127.0.0.1:3569 (pid=1300)
- opencode_executor_pid: 33488
- fake_provider_pid: 5268
- ports: {"adapter": 3569, "opencode": 23382, "fake": 3553}
- pool.shards[0].pid: 33488
- shard_pid == opencode_pid: True
- target_not_in_shared_ports: True
- shared_port_owners: {"shared_kernel_4096": [19804], "bridge_8770": [3084], "cherry_23333": []}

**声明**：仅注入本实例唯一 executor（opencode_pid 如上）；
不触碰共享核 4096 / 桥 8770 / Cherry 23333；只按记录的 PID 精确终止，不按进程名。
依据：AGENTS §4.15 / metrics_contract@0 §二 M4 / execution_contract@0 §4。
