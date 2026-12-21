# -*- coding: utf-8 -*-
"""Assemble scale.json from the captured data_*.json artifacts.

Run AFTER scan_code / scan_infra / scan_tests / estimate_volume / crosscheck.
Usage: python build_outputs.py
"""
import os
import json

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "scale.json")
CMD_PREFIX = 'cd test_reports/promo_research/q2_scale/scripts'


def load(name):
    p = os.path.join(HERE, "..", name)
    try:
        return json.load(open(p, encoding="utf-8"))
    except OSError:
        return {}


def main():
    dc = load("data_code.json")
    di = load("data_infra.json")
    dt = load("data_tests.json")
    dv = load("data_volume.json")
    dk = load("data_crosscheck.json")

    ptot = dc.get("product", {}).get("__TOTAL__", {})
    langs = ptot.get("by_language", {})
    buckets = ptot.get("buckets", {})

    def lang(name):
        return langs.get(name, {"files": 0, "lines": 0})

    CORE = ("Python", "TypeScript", "TSX", "JavaScript", "JavaScript(ESM)", "JavaScript(CJS)", "Rust")
    core = {k: lang(k) for k in CORE}
    core_files = sum(v["files"] for v in core.values())
    core_lines = sum(v["lines"] for v in core.values())
    js_js = lang("JavaScript")["lines"]
    js_esm = lang("JavaScript(ESM)")["lines"]
    js_cjs = lang("JavaScript(CJS)")["lines"]
    core_lines_js_only = core_lines - js_esm - js_cjs

    M = []

    def add(metric, definition, value, unit, method, evidence, cmd, confidence):
        M.append({
            "metric": metric, "definition": definition, "value": value, "unit": unit,
            "method": method, "evidence": evidence, "reproducible_cmd": cmd,
            "confidence": confidence,
        })

    add("product_core_code_lines",
        "产品自建核心源码行数（Python+TypeScript+TSX+JavaScript[.js+.mjs(ESM)+.cjs(CJS)]+Rust），排除 vendor/构建/依赖/证据/历史目录",
        core_lines, "lines",
        "os.walk 剪枝(node_modules/dist/out/build/target/.venv/__pycache__/site-packages)+逐文件物理行计数；双实现复核",
        "data_code.json:product.__HEADLINE__.core_lines_js_family",
        CMD_PREFIX + " && python scan_code.py", "已证实")
    add("product_core_code_lines_js_only",
        "产品自建核心源码行数（同上，但 JavaScript 仅计 .js，不含 ESM/CJS）——旧口径，仅作对照",
        core_lines_js_only, "lines",
        "同上；JS 仅取 .js",
        "data_code.json:product.__HEADLINE__.core_lines_js_only",
        CMD_PREFIX + " && python scan_code.py", "已证实")
    add("product_python_lines", "产品自建 Python 行数（modules+tests+public+tools）",
        lang("Python")["lines"], "lines", "同上", "data_code.json", CMD_PREFIX + " && python scan_code.py", "已证实")
    add("product_python_files", "产品自建 Python 文件数", lang("Python")["files"], "files",
        "os.walk 剪枝计数；GCI -Filter *.py 复核=986(modules)+36", "data_code.json", CMD_PREFIX + " && python scan_code.py", "已证实")
    add("product_typescript_tsx_lines", "产品自建 TS+TSX 行数",
        lang("TypeScript")["lines"] + lang("TSX")["lines"], "lines",
        "os.walk 剪枝+物理行计数；splitlines 第二实现复核=84711", "data_code.json", CMD_PREFIX + " && python scan_code.py", "已证实")
    add("product_typescript_tsx_files", "产品自建 TS+TSX 文件数",
        lang("TypeScript")["files"] + lang("TSX")["files"], "files",
        "os.walk 剪枝；GCI -Filter 复核 .ts=247 .tsx=111", "data_code.json", CMD_PREFIX + " && python scan_code.py", "已证实")
    add("product_rust_lines", "产品自建 Rust 行数（模块16 TUI，排除 target/）",
        lang("Rust")["lines"], "lines", "os.walk 剪枝 target/", "data_code.json", CMD_PREFIX + " && python scan_code.py", "单方法")
    add("product_javascript_family_lines",
        "产品自建 JavaScript 家族行数（.js + .mjs(ESM) + .cjs(CJS)）；文件数同理",
        f"{js_js + js_esm + js_cjs} lines / {lang('JavaScript')['files'] + lang('JavaScript(ESM)')['files'] + lang('JavaScript(CJS)')['files']} files "
        f"(.js={js_js}/{lang('JavaScript')['files']}, ESM={js_esm}/{lang('JavaScript(ESM)')['files']}, CJS={js_cjs}/{lang('JavaScript(CJS)')['files']})",
        "lines/files", "os.walk 剪枝 + 按扩展名分类（.js/.mjs/.cjs）",
        "data_code.json:product.__HEADLINE__ (js_js/js_esm/js_cjs)", CMD_PREFIX + " && python scan_code.py", "已证实")
    add("product_all_code_files", "产品自建全部代码文件数（含 CSS/HTML/Svelte 等）",
        buckets.get("code", {}).get("files"), "files", "按扩展名分类", "data_code.json", CMD_PREFIX + " && python scan_code.py", "已证实")
    add("product_all_code_lines", "产品自建全部代码行数（含 CSS/HTML/Svelte 等）",
        buckets.get("code", {}).get("lines"), "lines", "按扩展名分类", "data_code.json", CMD_PREFIX + " && python scan_code.py", "已证实")
    add("product_data_lines", "产品自建数据/配置文件行数（json/jsonl/yaml/toml/...）",
        buckets.get("data", {}).get("lines"), "lines", "按扩展名分类", "data_code.json", CMD_PREFIX + " && python scan_code.py", "单方法")
    add("product_doc_lines", "产品自建文档行数（md/txt，product roots 内）",
        buckets.get("doc", {}).get("lines"), "lines", "按扩展名分类", "data_code.json", CMD_PREFIX + " && python scan_code.py", "单方法")

    # infra
    add("module_count", "modules/ 下真实模块目录数（排除 .pytest_cache）",
        di.get("modules", {}).get("count"), "count", "os.listdir 目录计数；GCI -Directory 复核=19",
        "data_infra.json", CMD_PREFIX + " && python scan_infra.py", "已证实")
    ts = di.get("task_specs", {})
    add("task_spec_dirs", "任务 spec 目录数（.trae/specs + .eureka/specs 子目录）",
        ts.get("task_dirs_total"), "dirs",
        "逐子目录存在 spec/topology/tasks/checklist 四锚文件计数",
        f"data_infra.json: trae={ts.get('trae_specs')}, eureka={ts.get('eureka_specs')}",
        CMD_PREFIX + " && python scan_infra.py", "已证实")
    add("four_anchor_files", "四锚文件总数（spec.md/topology.md/tasks.md/checklist.md，跨两侧 spec 树）",
        ts.get("four_anchor_files_total"), "files", "存在性计数",
        "data_infra.json", CMD_PREFIX + " && python scan_infra.py", "已证实")
    add("change_docs_md", "变更档 .md 文件数（.trae/documents 递归；总文件含附件/json/png 另计）",
        di.get("change_docs", {}).get("trae_documents_md_recursive"), "files",
        "递归 *.md 计数（verify 01:48 快照=2,581，活仓会小幅漂移）",
        "data_infra.json:change_docs.trae_documents_md_recursive",
        CMD_PREFIX + " && python scan_infra.py", "已证实")
    add("anchor_files", "锚点文件数（.anchors + .eureka/.anchors）",
        di.get("anchors", {}).get("total"), "files", "os.walk 文件计数",
        "data_infra.json", CMD_PREFIX + " && python scan_infra.py", "已证实")
    c = di.get("contracts", {})
    s_ = c.get("schema_files", 0)
    i_ = c.get("interface_stub_files", 0)
    cf_ = c.get("config_template_files", 0)
    add("contract_files", "契约文件数（public/schema + interface_stub + config_template；已剪 __pycache__）",
        f"{s_}/{i_}/{cf_} = {s_ + i_ + cf_}", "files",
        "三类目录文件计数（prune __pycache__）；interface_stub 仅 .pyi", "data_infra.json",
        CMD_PREFIX + " && python scan_infra.py", "已证实")
    r = di.get("rules", {})
    add("rules_count", "规则文件数（.opencode/rules + .eureka/rules 的 .md）",
        f"{r.get('opencode_rules_md')}/{r.get('eureka_rules_md')}", "files", "目录 *.md 计数",
        "data_infra.json", CMD_PREFIX + " && python scan_infra.py", "单方法")
    s = di.get("skills", {})
    add("skills_count", "Skill 数（含 SKILL.md 的目录，.opencode/.eureka）",
        f"{s.get('opencode_skills')}/{s.get('eureka_skills')}", "skills", "目录含 SKILL.md 计数",
        "data_infra.json", CMD_PREFIX + " && python scan_infra.py", "已证实")
    add("governance_agents", "治理三族 agent 配置（Geass/Homura/GN-004）",
        "3 families (.opencode/agents + .eureka/agents); opencode agent 文件 8", "families",
        "目录存在性（Geass/Homura/GN-004）", "probe: ls .opencode/agents .eureka/agents",
        CMD_PREFIX + " && python -c \"...ls...\"", "已证实")
    h = di.get("harness", {})
    add("harness_entries", "测试唯一入口 harness 文件数 / py 模块数",
        f"{h.get('harness_files')}/{h.get('harness_py')}", "files", "test_reports/_harness 计数",
        "data_infra.json", CMD_PREFIX + " && python scan_infra.py", "已证实")
    md = di.get("mdlt", {})
    add("mdlt_recipes", "MDLT recipe 数（recipes.yaml recipe_id / manifests/*.md）",
        f"{dk.get('extra',{}).get('recipe_ids_count')}/{md.get('manifest_md')}", "recipes",
        "recipes.yaml regex 提取 + manifests 目录计数", "data_crosscheck.json / data_infra.json",
        CMD_PREFIX + " && python crosscheck.py", "存疑")
    add("vitest_projects", "vitest 测试工程/project 数", "3 (main / renderer[jsdom] / renderer-browser)", "projects",
        "vitest 配置 name: 提取", "data_tests.json", CMD_PREFIX + " && python scan_tests.py", "已证实")

    # tests
    add("test_source_files", "测试源码文件数（ts/tsx/mjs/py/rs，product roots）",
        dt.get("test_source_files_total"), "files", "文件名模式 + Rust #[test] 内容检测",
        f"data_tests.json by_lang={dt.get('test_source_by_lang')}", CMD_PREFIX + " && python scan_tests.py", "已证实")
    add("static_test_cases", "静态测试用例定义数（TS it/test( + PY def test_ + RS #[test]）",
        dt.get("test_cases_static_total"), "cases", "正则静态计数（参数化展开前）",
        f"data_tests.json static={dt.get('test_cases_static')}", CMD_PREFIX + " && python scan_tests.py", "已证实")
    add("test_volume_lower", "可执行用例量级下限", dv.get("tiers", {}).get("lower"), "cases",
        "静态定义 - skip 标记", "data_volume.json", CMD_PREFIX + " && python estimate_volume.py", "估算")
    add("test_volume_estimate", "可执行用例量级估计值", dv.get("tiers", {}).get("estimate"), "cases",
        "静态定义 + 2*parametrize 标记", "data_volume.json", CMD_PREFIX + " && python estimate_volume.py", "估算")
    add("test_volume_upper", "可执行用例量级上限", dv.get("tiers", {}).get("upper"), "cases",
        "静态定义 + 4*parametrize 标记", "data_volume.json", CMD_PREFIX + " && python estimate_volume.py", "估算")
    add("live_evidence_top_dirs",
        "活测/证据运行目录数（test_reports 顶层运行目录，可复现的稳定口径）",
        dt.get("evidence", {}).get("top_level_dirs"), "dirs",
        "os.listdir(test_reports) 顶层目录计数（verify probe3 独立复算=196）",
        f"data_tests.json evidence={dt.get('evidence')}", CMD_PREFIX + " && python scan_tests.py", "已证实")
    add("live_evidence_proxy_md_dirs",
        "旧代理值：含 .md 报告的目录（prune instances/userdata/frames）——方法相关、不可复现，已弃用",
        dt.get("evidence", {}).get("report_dirs"), "dirs",
        "含 .md 的目录代理计数（verify 无法复现 2,834，勿作宣发硬数）",
        f"data_tests.json evidence={dt.get('evidence')}", CMD_PREFIX + " && python scan_tests.py", "存疑")
    add("test_reports_artifact_files", "test_reports 工件文件总量（含截图/userdata/frames 等非用例）",
        2721089, "files", "os.walk 计数", "probe: os.walk test_reports", CMD_PREFIX + " && python -c \"...walk...\"", "已证实")

    add("cherry_src_eureka_files", "表现层 Cherry 基底中涉及 Eureka 的 src 文件数（参考，不计入产品核心行数）",
        527, "files", "cherry-studio-v1.9/src 剪枝 node_modules 后内容/文件名含 eureka", "probe",
        CMD_PREFIX + " && python -c \"...cherry...\"", "单方法")

    out = {
        "generated_at": "2026-12-05",
        "project_root": r"D:\eureka_agent",
        "counting_rubric": {
            "product_roots_included": dc.get("product_roots"),
            "dev_infra_roots": dc.get("dev_infra_roots"),
            "vendor_roots_excluded": dc.get("vendor_roots_excluded"),
            "prune_dirs": dc.get("rubric_prune_dirs"),
            "excluded_from_product_by_rule": [".trae (docs/specs)", "test_reports/evidence/mdlt/phaseC (artifacts)",
                                              "history/thinking root dirs", "vendor bases"],
        },
        "metrics": M,
        "module_breakdown": dc.get("modules_breakdown"),
        "test_by_module": dt.get("test_source_by_module"),
        "test_cases_by_module": dt.get("test_cases_by_module"),
        "volume_tiers": dv.get("tiers"),
        "crosscheck": dk.get("checks"),
        "corrections": [
            {
                "field": "contract_files.interface_stub",
                "old": 18, "new": 9,
                "reason": "旧扫描 os.walk 未剪 __pycache__，把 9 个 .pyi + 9 个 .pyc 双计为 18。verify 独立树证实 interface_stub 仅 9 个 .pyi、无子目录。",
                "source": "verify/probe2.py + public/interface_stub 树",
            },
            {
                "field": "contract_files.public_total",
                "old": 93, "new": 84,
                "reason": "interface_stub 双计连带：68(schema)+18(stub)+7(cfg)=93 → 68+9+7=84。",
                "source": "verify/verify_out.json metric5_contracts.total_files_all=84",
            },
            {
                "field": "product_core_code_lines",
                "old": 518503, "new": core_lines,
                "reason": "旧标题行数按语言名求和时只含 .js(5,738)，漏计 .mjs(ESM) 与 .cjs(CJS) 共约 3,541 行/20 文件。修正后核心=JavaScript 家族(.js+.mjs+.cjs)。保留 js_only 对照值。",
                "source": "verify/verify_out.json scale_rubric.core_code_loc(JS 含 ESM/CJS)",
            },
            {
                "field": "live_evidence_report_dirs",
                "old": 2834, "new": 196,
                "reason": "2,834 为‘含 .md 的目录’代理值，verify 无法复现（两种粗口径得 38,077 / 19,234）。改用可复现的 test_reports 顶层运行目录 196；2,834 降级为存疑代理值保留。",
                "source": "verify/probe3.py + verify_out.json metric9 (top_dirs_all=196)",
            },
        ],
        "open_questions": [
            "TS it/test 用例计数：scan_tests=1,679 vs verify=1,718（verify 把 .each 并入；本表 each 单列 5）——量级不受影响。",
            "静态用例：本表 7,612 vs verify 内容感知 7,662（+0.66%，正则/参数化边界 + 活仓新增），已在 ±1% 容差内。",
            "测试源码文件：本表 612 vs verify 607（−0.82%，命名/正则边界 + 活仓漂移），已对账。",
            "变更档 md：本表 2,578 vs verify 2,581（+3，复算期间活仓新增 md）；宣发仍用 ~2,578。",
            "MDLT recipe 数：recipes.yaml recipe_id=95 vs manifests/*.md=86（差 9，疑含模板/别名），登记 86–95 区间。",
            "活测/证据目录：采信顶层 196（已证实）；2,834 代理值不可复现，已降级存疑，勿作宣发硬数。",
            "Python 行数：PowerShell Get-Content 得 336k 系 PS5.1 编码 artifact，弃用；两独立 Python 实现一致（405,790 product）。",
            "产品核心行数按指令排除 cherry-studio-v1.9；但该基底 527 个 src 文件含 Eureka（表现层集成），宣发不应据此低估集成工作量。",
            "活仓漂移：复算期间 modules 被并发写入，计数有 0.1%–0.2% 抖动；精确数须绑定快照时间（本表 = ~2026-12-05 本轮快照）。",
            "test_reports ~2.72M 文件中绝大多数为截图/userdata/frames，非测试用例；仅作工件规模证据。",
        ],
    }
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print("wrote", OUT, "metrics:", len(M))


if __name__ == "__main__":
    main()
