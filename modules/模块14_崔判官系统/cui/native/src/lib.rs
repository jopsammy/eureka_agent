//! CUI native hot paths (PyO3 extension).
//!
//! Measured on the build host via `maturin build --release`; byte layout is
//! pinned to `cui/root/hashes.py` and `cui/hash.py` (contract §16.7).  The
//! pure-Python fallback in `../fallback.py` remains the default when the
//! extension is not importable.

#![forbid(unsafe_code)]

use pyo3::prelude::*;
use pyo3::types::PyBytes;
use sha2::{Digest, Sha256};

fn sha256(data: &[u8]) -> [u8; 32] {
    let mut hasher = Sha256::new();
    hasher.update(data);
    hasher.finalize().into()
}

fn hex32(value: &[u8]) -> String {
    let mut out = String::with_capacity(value.len() * 2);
    for byte in value {
        out.push_str(&format!("{:02x}", byte));
    }
    out
}

fn digest_bytes(py: Python<'_>, value: &[u8]) -> Py<PyBytes> {
    PyBytes::new(py, value).unbind()
}

#[pyfunction]
fn sha256_hex(data: &[u8]) -> String {
    hex32(&sha256(data))
}

#[pyfunction]
fn content_oid(data: &[u8]) -> String {
    format!("sha256:{}", hex32(&sha256(data)))
}

#[pyfunction]
fn object_oid(stored: &[u8]) -> String {
    format!("sha256:{}", hex32(&sha256(stored)))
}

#[pyfunction]
fn h_leaf(py: Python<'_>, path_utf8: &[u8], entry_cbor: &[u8]) -> Py<PyBytes> {
    let mut pre = Vec::new();
    pre.extend_from_slice(b"cui.leaf\0");
    pre.extend_from_slice(&(path_utf8.len() as u32).to_le_bytes());
    pre.extend_from_slice(path_utf8);
    pre.extend_from_slice(&(entry_cbor.len() as u32).to_le_bytes());
    pre.extend_from_slice(entry_cbor);
    digest_bytes(py, &sha256(&pre))
}

#[pyfunction]
fn h_internal(
    py: Python<'_>,
    depth: u8,
    bitmap: u32,
    children: Vec<Vec<u8>>,
    subtree_count: u64,
    subtree_bytes: u64,
) -> PyResult<Py<PyBytes>> {
    let mut pre = Vec::new();
    pre.extend_from_slice(b"cui.internal\0");
    pre.push(depth);
    pre.extend_from_slice(&bitmap.to_le_bytes());
    pre.extend_from_slice(&(children.len() as u16).to_le_bytes());
    for child in &children {
        if child.len() != 32 {
            return Err(pyo3::exceptions::PyValueError::new_err(
                "child hash must be 32 bytes",
            ));
        }
        pre.extend_from_slice(child);
    }
    pre.extend_from_slice(&subtree_count.to_le_bytes());
    pre.extend_from_slice(&subtree_bytes.to_le_bytes());
    Ok(digest_bytes(py, &sha256(&pre)))
}

#[pyfunction]
#[pyo3(signature = (shard_key, shard_root_hash, entry_count, subtree_bytes, shard_struct_version = 1))]
fn h_shard(
    py: Python<'_>,
    shard_key: u8,
    shard_root_hash: &[u8],
    entry_count: u64,
    subtree_bytes: u64,
    shard_struct_version: u16,
) -> Py<PyBytes> {
    let mut pre = Vec::new();
    pre.extend_from_slice(b"cui.shard\0");
    pre.push(shard_key);
    pre.extend_from_slice(shard_root_hash);
    pre.extend_from_slice(&entry_count.to_le_bytes());
    pre.extend_from_slice(&subtree_bytes.to_le_bytes());
    pre.extend_from_slice(&shard_struct_version.to_le_bytes());
    digest_bytes(py, &sha256(&pre))
}

#[pyfunction]
fn h_shardnode(py: Python<'_>, level: u8, left: &[u8], right: &[u8]) -> Py<PyBytes> {
    let mut pre = Vec::new();
    pre.extend_from_slice(b"cui.shardnode\0");
    pre.push(level);
    pre.extend_from_slice(left);
    pre.extend_from_slice(right);
    digest_bytes(py, &sha256(&pre))
}

#[pyfunction]
#[allow(clippy::too_many_arguments)]
fn h_root(
    py: Python<'_>,
    root_struct_version: u16,
    shard_tree_format_version: u8,
    serialization_version: u8,
    shard_scheme_version: u8,
    hash_alg_id: &str,
    shard_count: u32,
    total_entry_count: u64,
    total_bytes: u64,
    shard_merkle_root: &[u8],
) -> Py<PyBytes> {
    let alg = hash_alg_id.as_bytes();
    let mut pre = Vec::new();
    pre.extend_from_slice(b"cui.root\0");
    pre.extend_from_slice(&root_struct_version.to_le_bytes());
    pre.push(shard_tree_format_version);
    pre.push(serialization_version);
    pre.push(shard_scheme_version);
    pre.push(alg.len() as u8);
    pre.extend_from_slice(alg);
    pre.extend_from_slice(&shard_count.to_le_bytes());
    pre.extend_from_slice(&total_entry_count.to_le_bytes());
    pre.extend_from_slice(&total_bytes.to_le_bytes());
    pre.extend_from_slice(shard_merkle_root);
    digest_bytes(py, &sha256(&pre))
}

#[pyfunction]
fn batch_content_oid(items: Vec<Vec<u8>>) -> Vec<String> {
    items
        .into_iter()
        .map(|item| format!("sha256:{}", hex32(&sha256(&item))))
        .collect()
}

/// Canonical CBOR is owned by Python (`cui.cbor`); reuse it rather than
/// maintaining a second serializer in Rust (12 §5.8 "语义不变").
///
/// ``bytes`` / ``bytearray`` / ``memoryview`` are returned verbatim, matching
/// ``fallback.canonical_node_bytes``; any other value is encoded by Python's
/// canonical CBOR encoder.
#[pyfunction]
fn canonical_node_bytes(py: Python<'_>, node: &Bound<'_, PyAny>) -> PyResult<Py<PyBytes>> {
    if let Ok(bytes) = node.downcast::<PyBytes>() {
        return Ok(bytes.clone().unbind());
    }
    // `memoryview(x)` succeeds exactly for buffer objects (bytearray,
    // memoryview, ...), which the fallback treats as raw bytes.
    let builtins = py.import("builtins")?;
    if let Ok(view) = builtins.getattr("memoryview")?.call1((node,)) {
        let raw = view.call_method0("tobytes")?;
        return Ok(raw.downcast_into::<PyBytes>()?.unbind());
    }
    let module = py.import("cui.cbor")?;
    let encoded = module.call_method1("dumps", (node,))?;
    Ok(encoded.downcast_into::<PyBytes>()?.unbind())
}

#[pyfunction]
fn native_version() -> &'static str {
    "cui.native/1.0.0"
}

#[pymodule]
fn _cui_native(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_function(wrap_pyfunction!(sha256_hex, module)?)?;
    module.add_function(wrap_pyfunction!(content_oid, module)?)?;
    module.add_function(wrap_pyfunction!(object_oid, module)?)?;
    module.add_function(wrap_pyfunction!(h_leaf, module)?)?;
    module.add_function(wrap_pyfunction!(h_internal, module)?)?;
    module.add_function(wrap_pyfunction!(h_shard, module)?)?;
    module.add_function(wrap_pyfunction!(h_shardnode, module)?)?;
    module.add_function(wrap_pyfunction!(h_root, module)?)?;
    module.add_function(wrap_pyfunction!(batch_content_oid, module)?)?;
    module.add_function(wrap_pyfunction!(canonical_node_bytes, module)?)?;
    module.add_function(wrap_pyfunction!(native_version, module)?)?;
    Ok(())
}
