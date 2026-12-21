"""Single source of truth for protocol versions and root geometry."""

from __future__ import annotations

CORE_VERSION = "cui.core/1.0.0"
ROOT_VERSION = "cui.root/1.0.0"
SIGNALS_VERSION = "cui.signals/1.0.0"
TIMELINE_VERSION = "cui.timeline/1.0.0"
CONTROL_VERSION = "cui.control/1.0.0"
CONTROL_VERSION_1_1 = "cui.control/1.1.0"
UNDO_VERSION = "cui.undo/1.0.0"
RESIDUAL_VERSION = "cui.residual/1.0.0"
OPENCODE_VERSION = "cui.adapters.opencode/1.0.0"
EUREKAAGENT_VERSION = "cui.adapters.eurekaagent/1.0.0"
GIT_VERSION = "cui.adapters.git/1.0.0"
NATIVE_VERSION = "cui.native/1.0.0"

ROOT_STRUCT_VERSION = 2
SHARD_SCHEME_VERSION = 1
SHARD_TREE_FORMAT_VERSION = 1
SHARD_STRUCT_VERSION = 1
SERIALIZATION_VERSION = 1
PROOF_VERSION = 2

FANOUT_BITS = 5
FANOUT = 1 << FANOUT_BITS
MAX_DEPTH = 13
BUCKET_MAX = 64
SHARD_COUNT_FIXED = 256
SHARD_KEY_BITS = 8
SHARD_MERKLE_DEPTH = 8
SHARD_MAX_ENTRIES = 65536
PROOF_MAX_BYTES = 65536
MAX_PATH_BYTES = 4096
MAX_SEGMENT_BYTES = 255

# performance gates (pre-registered in 03/19); not to be used as soft budget
GATE_DELTA_0_MS = 10.0
GATE_DELTA_10_MS = 50.0
GATE_DELTA_100_MS = 300.0
GATE_550K_SECONDS = 600.0
GATE_550K_MERGE_MB = 150.0
GATE_550K_RSS_MB = 1024.0

# retention defaults are adapter-injected; core never hardcodes product policy
DEFAULT_RETENTION = {
    "emission_interval_s": 60,
    "horizon_days": 90,
    "keep_last_n_roots": 256,
    "keep_versions_per_path": 7,
    "compression_codec": "zstd-9",
}

# security / path policy
PROTECTED_PREFIXES = (
    "public/",
    ".eureka/",
    "opencode/",
    "cherry-studio-v1.9/",
    "vscode/",
    ".trae/rules/",
)
HARD_EXCLUDES = (
    ".git/",
    "node_modules/",
    "dist/",
    "build/",
    "out/",
    "coverage/",
    ".tmp/",
    ".cache/",
    "target/",
)
