# F701 E0-M4 coordination anchor (baseline arm)

- generated_at: 2026-11-11T15:55:24+0800
- offset: 49
- adapter_base_url: http://127.0.0.1:5057 (pid=23208)
- opencode_executor_pid: 21968
- fake_provider_pid: 36880
- ports: {"adapter": 5057, "opencode": 23382, "fake": 5037}
- pool.shards[0].pid: 21968
- shard_pid == opencode_pid: True
- target_not_in_shared_ports: True
- shared_port_owners: {"shared_kernel_4096": [19804], "bridge_8770": [3084], "cherry_23333": [23248]}

**声明**：仅注入本实例唯一 executor（opencode_pid 如上）；
不触碰共享核 4096 / 桥 8770 / Cherry 23333；只按记录的 PID 精确终止，不按进程名。
依据：AGENTS §4.15 / metrics_contract@0 §二 M4 / execution_contract@0 §4。
