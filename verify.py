#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""agent-eval-engine 一键自验入口（自验层三件之二）。

外部用户克隆本仓后运行：python3 verify.py
逐项核验 VERIFY.md 判据清单，全部 PASS 退出码 0，任一 FAIL 退出码 1。
零第三方依赖，仅 Python 标准库。
"""
import ast
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENGINE = "评测引擎.py"
REQUIRED = [ENGINE, "mcp_server.py", "pyproject.toml",
            "tests/test_eval_engine.py", "tests/test_mcp_shell.py",
            "tests/test_cog_kernel.py"]
STDLIB_STDLIST = set(sys.stdlib_module_names)
# 仓内模块＋MCP壳的可选依赖（mcp SDK 仅 mcp_server.py 需要，pip install agent-eval-engine 时随装）
LOCAL = {"tests", "评测引擎", "mcp"}
# 零依赖判据的覆盖范围：引擎本体；MCP 壳单独豁免 mcp 依赖
DEP_SCOPE = [ROOT / ENGINE] + list(ROOT.glob("tests/*.py"))


def check_v1_environment():
    ok = sys.version_info >= (3, 7)
    return ok, "python %s" % sys.version.split()[0]


def check_v2_structure():
    missing = [f for f in REQUIRED if not (ROOT / f).exists()]
    return not missing, ("missing: %s" % missing) if missing else "引擎/MCP壳/回归套件齐备"


def check_v3_selftest():
    proc = subprocess.run(
        [sys.executable, ENGINE, "selftest"],
        capture_output=True, text=True, cwd=str(ROOT),
    )
    out = proc.stdout + proc.stderr
    m = re.search(r"(\d+)/(\d+)\s*全绿", out)
    if m:
        ok = proc.returncode == 0 and m.group(1) == m.group(2)
        return ok, "selftest %s/%s rc=%d" % (m.group(1), m.group(2), proc.returncode)
    return proc.returncode == 0, "rc=%d（未解析到全绿计数，按退出码判定）" % proc.returncode


def check_v4_regression():
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
        capture_output=True, text=True, cwd=str(ROOT),
    )
    m = re.search(r"Ran (\d+) tests", proc.stderr)
    ran = int(m.group(1)) if m else 0
    ok = proc.returncode == 0 and ran >= 100
    return ok, "ran=%d rc=%d" % (ran, proc.returncode)


def check_v5_deps():
    bad = []
    for py in DEP_SCOPE:
        try:
            tree = ast.parse(py.read_text(encoding="utf-8"))
        except (SyntaxError, OSError) as e:
            bad.append("%s: %s" % (getattr(py, 'name', py), e))
            continue
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name.split(".")[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                names = [node.module.split(".")[0]]
            for n in names:
                if n not in STDLIB_STDLIST and n not in LOCAL:
                    bad.append("%s: import %s" % (py.name, n))
    return not bad, ("non-stdlib: %s" % sorted(set(bad))) if bad else "仅标准库"


CHECKS = [
    ("V1", "运行环境 Python>=3.7", check_v1_environment),
    ("V2", "仓库结构完整", check_v2_structure),
    ("V3", "引擎冒烟自测全绿", check_v3_selftest),
    ("V4", "回归套件全量通过", check_v4_regression),
    ("V5", "零第三方依赖", check_v5_deps),
]


def main():
    print("=" * 56)
    print("agent-eval-engine 自验（VERIFY.md v1.0）")
    print("=" * 56)
    all_ok = True
    for vid, name, fn in CHECKS:
        try:
            ok, evidence = fn()
        except Exception as e:
            ok, evidence = False, "%s: %s" % (type(e).__name__, e)
        all_ok &= ok
        print("[{}] {} — {} | {}".format("PASS" if ok else "FAIL", vid, name, evidence))
    print("=" * 56)
    print("结论：{}".format("全部 PASS，可信交付" if all_ok else "存在 FAIL，请按 REWORK_LOG.md 留痕回炉"))
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
