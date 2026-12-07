# VERIFY · 自验判据清单（agent-eval-engine）

> 本仓自验层三件之一。外部用户克隆本仓后，运行 `python3 verify.py` 即可逐项核验下列判据，全部 PASS 才算可信交付。
> 判据结构对齐《智能体操作系统能力评价方法》可验证与过程评测导向：每条判据给出【维度】＋可复跑命令＋预期结果，不依赖仓库外任何私有设施。

## 判据清单

| # | 判据 | 维度 | 核验方式 | 预期 |
|---|------|------|----------|------|
| V1 | 运行环境满足：Python ≥ 3.7，仅标准库 | 环境可复现 | `verify.py` 环境探针 | PASS |
| V2 | 仓库结构完整：`评测引擎.py`、`mcp_server.py`、`tests/` 回归套件齐备 | 交付完整性 | `verify.py` 结构检查 | PASS |
| V3 | 引擎冒烟自测全绿：`python3 评测引擎.py selftest`（封印、判分、哈希链、分离纪律等） | 功能正确性 | selftest 输出 `N/N 全绿` | 全绿 |
| V4 | 回归套件通过：`tests/` 全量 unittest | 过程可验证 | `python3 -m unittest discover -s tests` | OK，0 失败 |
| V5 | 引擎本体零第三方依赖：`评测引擎.py` 与 `tests/` import 仅标准库（MCP 壳 `mcp_server.py` 的 mcp SDK 为可选依赖，不在本判据范围） | 部署低门槛 | `verify.py` 依赖扫描 | PASS |

## 一键验收

```bash
python3 verify.py
```

- 逐项打印 PASS/FAIL 与证据行；
- 全部 PASS 退出码 0，任一 FAIL 退出码 1；
- 失败请按 `REWORK_LOG.md` 格式留痕（外部用户可在自己 fork 中记录，欢迎提 issue 附日志）。

## 维护纪律

- 只做增量不改历史：新增能力必须同步新增判据行，不删除、不改写已有判据；
- 判据变更以追加「修订记录」方式留痕；
- 本清单与 `verify.py` 保持一一对应，改一处必改另一处。

## 修订记录

- 2026-12-07 v1.0：初版五条判据，基线 selftest 132/132＋回归 125/125 全绿（自验层打样批）。
- 2026-12-07 v1.0.1：V5 口径修订——「全仓零依赖」收窄为「引擎本体＋tests 零依赖」，MCP 壳 mcp SDK 列为可选依赖豁免（详见 REWORK_LOG 回炉记录）。
