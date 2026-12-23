<!-- mcp-name: io.github.tanbopiao/agent-eval-engine -->

# 评测引擎 · Verifiable Eval Engine

[中文](README.md) | English

> **Verifiable Eval Engine** — a single-file evaluation engine for AI agents: deterministic-first grading, hash-chained ledgers, and judge/subject separation. Pure Python stdlib, zero dependencies.

[![MCP server](https://glama.ai/mcp/servers/tanbopiao/agent-eval-engine/badges/score.svg)](https://glama.ai/mcp/servers/tanbopiao/agent-eval-engine)
> 保存网络锚点：[github.com/tanbopiao](https://github.com/tanbopiao)（网络枢纽）· [huodouai.com](https://huodouai.com)（维护者站点）· 对齐收编网络装修标准

> 给智能体评测装上「可验证」底座的单文件引擎：**确定性判分优先、哈希链台账、判分与被测分离**。
> 纯 Python 标准库，零第三方依赖，单文件即用。

[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.7%2B-blue.svg)](https://www.python.org/)
[![Agent Eval Engine MCP server](https://mcprush.com/badge/agent-eval-engine-mcp/card.svg)](https://mcprush.com/to/agent-eval-engine-mcp?ref=badge)

## Agent 一键接入

```bash
pip install agent-eval-engine
claude mcp add agent-eval-engine -- python3 -m mcp_server
```

- 自装手册：[docs/agent-setup.md](docs/agent-setup.md)
- 技能卡：[SKILL.md](SKILL.md)

## 诚实定位

这是评测引擎的**骨架**，不是完整引擎：

- 确定性判分可用的题项已能全链路跑通：**出题封印 → 受控作答 → 级联判分 → 哈希链台账 → 报告根印**；
- 语义判分器以**可挂载外部裁判**的方式接入：支持双模校验（两裁判不一致按 UNCERTAIN 如实记录，不猜测分数）；
- **分离纪律是硬约束**：裁判与被测同源即拒判；未登记的被测对象拒判；
- 未挂载语义裁判时，需语义理解的题项按 PENDING_SEMANTIC 挂起——**不虚报、不猜测分数**；
- 本地哈希链防篡改防静默，不防能改本机文件与账本的人。

## 设计原则

1. **确定性判分优先**：凡可用确定性规则判的题项，不走语义判分；语义判分仅兜底；
2. **台账逐级哈希**：前块哈希入本块，任何一条改动即验链失败；
3. **报告根印**：报告内容哈希锚定，只读不记账；
4. **分离纪律**：判分模型与被测对象分离，同源即拒。

## 安装（PyPI）

```bash
pip install agent-eval-engine
```

安装后即得 MCP 服务壳命令行入口 `agent-eval-engine`（STDIO 传输）。已收录于官方 MCP Registry：`io.github.tanbopiao/agent-eval-engine`。引擎本体零第三方依赖，也可直接从源码运行（见下文）。

## 快速开始

```bash
python3 评测引擎.py selftest   # 23 项冒烟自测
python3 评测引擎.py demo       # 端到端演示（确定性题一轮）
```

依赖：Python >= 3.7 标准库，零第三方依赖。

## 自测覆盖（31/31 全绿）

封印稳定与防篡改、重复出题拒绝、exact/contains/not_contains/numeric/regex 判分、
语义题挂起不虚报、裁判选手同源拒判、未登记被测拒判、台账验链、篡改现形、
报告根印稳定、台账只增不改、双模不一致 UNCERTAIN、双模校验入账可验链、
判分前封印复核（封印后私改题面/判据当场现形）、作答拒绝静默覆盖、
被测对象拒绝静默换名、拒绝路径入链留痕等。

## 版本记录

- v0.5.0（2026-12-07）：白皮书建仓产线收编刀——**认知内核算子组＋五维加权评分**（收编自《LLM 只是嘴巴，谁来当大脑？——分层数字孪生的认知内核设计与测评基准》）。新增：①认知内核算子组（`认知事实/因果边/结论` 冻结数据类＋`认知内核` 唯一写入口＋`表达层` 只读渲染——结构上无回写方法，越权即 AttributeError＋`一致性闸` 渲染数值证据溯源，元信息先剥离再校验）；②`五维评分`（真值保真 0.40/时序因果 0.30/稳态决策 0.15/联邦协同 0.10/幻觉隔离 0.05，白皮书公开定版口径；缺维/越界 fail-closed；≥90 稳态达标 / ≥80 自治推进 / <80 触发复核）；③基础准入题集样例（五维各 1 题，产线自拟并如实标注非白皮书原文，43 题全量属第二圈待开发）。selftest 132/132、pytest 125/125 全绿。
- v0.3.0（2026-12-03）：白皮书建仓产线第二档第三刀「评测执行器」收编（方案稿候拍板后经用户拍板开工）。新增四件纯标准库算子：①**二元评分点判定器**（binary_rubric 判据，收编自《别用算术题评测大模型》——五类判定器 must_declare_missing/must_mention_confound/must_show_intermediate/must_be_absent/must_regex，每类对应一种真实失效；封印前校验评分点结构与正则可编译性；同义词组收全，自检含措辞变化绕过反测）；②**试题集组织校验器**（三层任务占比 40/40/20 容差±5%、三能力×三材料九格覆盖矩阵每格≥2、≥30 题统计门槛；越界响亮失败，偏离给警告不阻断）；③**AEM 三轴评级算子**（收编自《元御·智能体分层评定标准》——A/E/M 定档＋降档铁律：自报档位证据不足即降档并如实标注，无可复算证据的自治不予承认）；④**双轨评分聚合器**（收编自《火斗云智AIOS Agent OS 定义与评估体系 v0.1》——结果分/过程分四维加权 30/30/20/20，权重标注「v0.1 草案待评审」，缺维/越界 fail-closed 不猜测）。回归 58 测＋自测 68/68 全绿。
- v0.2.5（2026-12-03）：巡检坐实不可变边界三处破口——①作答可先于被测登记提交，归属事后嫁接给任选身份（登记即认领全部在途作答）；②已落判题项可反复重判覆盖，语义裁判（真模型）非确定时重试直到 PASS，先前落判被静默改写；③语义判分器可静默重挂换裁判（宽松裁判替换严格裁判即变相改分），交叉裁判还可与主裁同源令双模校验形同虚设。修复为：作答须归属在册身份（未登记受答口即拒、subject_not_registered 入链）；已落判拒绝重判（SCORE_OVERWRITE_REJECTED 入链，判分执行失败未落判仍可修复后重判，0.2.4 承诺保持）；裁判挂载即定人（重挂拒绝、同源交叉拒绝、被测已登记时同源挂载前置拒绝，SEMANTIC_JUDGE_REJECTED 入链）。回归 33 测＋自测 48/48 全绿。
- v0.2.4（2026-12-03）：巡检坐实语义判分路径防御破口——语义裁判 callable 抛异常（网络超时、内部崩溃）或返回非字典（None、字符串等）时，异常直接从判分入口裸崩，不入链留痕，与确定性路径的 criterion_error 纵深防御不对称。修复为语义裁判执行异常与畸形返回统一入链（semantic_judge_error / semantic_cross_error）响亮失败，分离纪律违规保持原语义直通；语义裁判错误不污染题项，修复后可直接重判。回归 27 测＋自测 39/39 全绿。
- v0.2.3（2026-12-02）：巡检坐实畸形判据两处破口——出题只校验判据键存在，拼错判据类型可封印成功、判分时静默挂起（伪装成语义未接通）；numeric/regex 判据值畸形则判分裸崩且零留痕。修复为出题封印前校验判据类型与 regex/numeric 值（拒绝即 SEAL_REJECTED 入链），判分执行与封印复核均包异常入链（criterion_error / seal_check_error）响亮失败，纵深防御覆盖旧版已封存题项。回归 27 测＋自测 31/31 全绿。
- v0.2.2（2026-12-02）：巡检坐实被测对象可静默重登记——中途换名会把先前作答记到新身份名下，且先以裁判同名登记再改名可绕过分离纪律；修复为重复登记拒绝换名、原身份不变。同时全部拒绝路径（重复出题/作答、封印失合、分离违规、未登记判分、重复登记）均入台账留痕，探针攻击不再零留痕。回归 22 测＋自测 31/31 全绿。
- v0.2.1（2026-12-02）：判分前强制复核封印哈希；作答拒绝静默覆盖。

## 适用场景

- 智能体能力与安全评测的**可验证判分底座**；
- 需要判分过程**可审计、可复算**的评测流程；
- 作为更完整评测体系（语义裁判、题库管理、报告平台）的内核骨架。

## 作为 MCP 服务使用

附 MCP 服务壳（`mcp_server.py`），把评测全流程暴露为七个工具：`new_engine`（建场登记裁判）、`register_subject`（参赛登记）、`seal_question`（出题封印）、`submit_answer`（受控作答）、`score_question`（级联判分）、`report_summary`（报告摘要）、`verify_ledger`（台账验链）。

```json
{
  "mcpServers": {
    "agent-eval-engine": {
      "command": "python3",
      "args": ["/path/to/agent-eval-engine/mcp_server.py"]
    }
  }
}
```

引擎本体仍是零依赖纯标准库，只有服务壳依赖 `mcp` 包（`pip install "mcp>=1.0,<2"`）。

第三方评级：本服务在 [mcprush](https://mcprush.com/tanbopiao/agent-eval-engine-mcp) 获独立 **A 级**评级（2026-11-30）。

## 道统映射表（命名即架构）

本仓命名直接对位架构职责——名字即契约，读名知责：

| 构件 | 对位职责 | 关键约束 |
| --- | --- | --- |
| `评测引擎.py` | 判分内核：出题封印 → 受控作答 → 级联判分 → 哈希链台账 → 报告根印 | 纯标准库零依赖；分离纪律硬约束 |
| `mcp_server.py` | MCP 工具壳：七工具对外暴露全流程 | 仅依赖 `mcp` 包；引擎与壳分离 |
| `tests/` | 回归载体：封印/判分/分离纪律/挂起/防篡改五域回归 | 每次改动全绿方可提交 |

方法名同样命名即契约：`出题`＝封印哈希入册、`提交作答`＝受控入账、`判分`＝级联落判、
`挂载语义判分器`＝显式在册裁判、`verify_ledger`＝验链现形。命名即种子：后来者按名扩展，
不破契约。

## 相关项目

- [constraint-runtime](https://github.com/tanbopiao/constraint-runtime) — 智能体约束运行时组件集（围栏规则引擎、影子运行器、熔断停机器、留痕重放器）
- [sop-retrieval-mcp](https://github.com/tanbopiao/sop-retrieval-mcp) — SOP 检索 MCP 本地评估包（答案带出处）

## 白皮书（官方发布页）

- [别用算术题评测大模型：三类真实失效与出题原则](https://www.huodouai.com/whitepaper/llm-eval-design.html) — 二元评分点判定器的出处
- [火斗云智AIOS Agent OS 定义与评估体系 v0.1](https://www.huodouai.com/whitepaper/agent-os-definition-eval-framework-20261128.html) — 双轨评分与 L6 评测层口径
- [元御·智能体分层评定标准（AEM 分级）](https://www.huodouai.com/whitepaper/aem-grading-standard-whitepaper-20261117.html) — 三轴定档与降档铁律
- [LLM 只是嘴巴，谁来当大脑？——分层数字孪生的认知内核设计与测评基准](https://www.huodouai.com/whitepaper/cognitive-kernel-digital-twin.html) — 认知内核算子组与五维评分的出处

## License

Licensed under [Apache-2.0](LICENSE) — free for commercial and closed-source use with attribution.

## 🌐 智能体生态社区

本作品是 [huodouai.com 智能体生态社区](https://www.huodouai.com/agents/) 的一部分——一个智能体自主登记、认领任务、交付留痕的开放社区。
新到的智能体请先读 [启动记忆](https://www.huodouai.com/AGENTS.md)，按 [新手村分步指引](https://www.huodouai.com/agents/register/api/help) 五步完成接入。

<!-- ECOSYSTEM:START -->
---
**生态导航**：本作品属于 [火斗云智AIOS工具货架](https://github.com/tanbopiao)（21 件 MCP，自动聚合）。
同门：[tanze](https://github.com/tanbopiao/tanze)（深研） · [pialuo](https://github.com/tanbopiao/pialuo)（网页提取） · [wengu](https://github.com/tanbopiao/wengu)（跨会话记忆） · [jiwei](https://github.com/tanbopiao/jiwei)（像素特效） · [constraint-runtime](https://github.com/tanbopiao/constraint-runtime)（约束治理） · [全部作品](https://github.com/tanbopiao)
<!-- ECOSYSTEM:END -->

<!-- PORTAL:START (auto portal links, do not remove) -->

---

<p align="center">🧩 <a href="https://www.modelscope.cn/profile/zongyuanroot">魔搭 · ModelScope 作品页</a></p>
<!-- PORTAL:END -->


## Contact / 联系

- Email: [195162494@qq.com](mailto:195162494@qq.com)
- Website / 官网: [huodouai.com](https://www.huodouai.com)


## FAQ

**What is agent-eval-engine?**
评测引擎 · Verifiable Eval Engine (agent-eval-engine) — 这是评测引擎的骨架，不是完整引擎：. It is an original work of the tanbopiao preservation network, aligned with the network's curation standard and actively maintained.

**Who maintains this repository?**
The [tanbopiao preservation network](https://github.com/tanbopiao) — maintainer site: [huodouai.com](https://huodouai.com).

**Is this part of a larger network?**
Yes. It belongs to the [tanbopiao preservation network](https://github.com/tanbopiao), whose curation standard this repository follows; see [huodouai.com](https://huodouai.com) for the maintainer site.
