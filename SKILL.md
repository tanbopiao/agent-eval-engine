---
name: agent-eval-engine
description: 可验证评测引擎：确定性判分优先、哈希链台账、判分与被测分离。出题封印、受控作答、级联判分、报告根印全链路，纯标准库零依赖，MCP 服务壳即装即用。
---

# 明镜 · 可验证评测引擎

当需要给 AI 智能体做评测、并要求「判分过程可复核、结果不可虚报」时使用。题项封印后判分前复核哈希，任何改动当场现形；判分模型与被测对象分离是硬约束，同源即拒；全部动作（含拒绝路径）入哈希链台账，报告附根印可对印复算。

## 用法

```bash
# 安装（PyPI）
pip install agent-eval-engine

# 冒烟自测（23 项）与端到端演示
agent-eval-engine selftest
agent-eval-engine demo

# 或从源码运行（零第三方依赖，Python >= 3.7）
python3 评测引擎.py selftest
python3 评测引擎.py demo
```

作为 MCP 服务接入客户端时，安装后即得 STDIO 传输入口 `agent-eval-engine`，已收录于官方 MCP Registry（`io.github.tanbopiao/agent-eval-engine`）。

Python 侧核心流程：

```python
from 评测引擎 import 评测引擎

eng = 评测引擎(judge_name="grader-a", judge_version="1.0")  # 裁判身份在册
eng.登记被测对象("agent-under-test")                        # 拒绝换名、与裁判同源即拒
eng.出题(...)   # 判据封印入链
eng.提交作答(...)  # 必须归属在册身份
eng.判分(...)   # 确定性优先；语义题挂裁判，未挂载按 PENDING_SEMANTIC 挂起
eng.verify_ledger()  # 验链；报告附 eng.报告根印()
```

独立算子可单用：试题集组织校验器（占比/覆盖矩阵/统计门槛）、AEM 三轴评级、双轨评分聚合、认知内核算子组＋五维加权评分。架构逻辑见 ARCHITECTURE.md，路线图见 ROADMAP.md。

## 输出说明

- `selftest`：23 项冒烟自测逐项结果（封印稳定、判分规则、分离纪律、验链、篡改现形等）；
- `demo`：确定性题一轮端到端演示，输出台账与报告根印；
- 判分结果：确定性题直接落判；语义题未挂裁判按 PENDING_SEMANTIC 挂起，双裁判不一致按 UNCERTAIN 记录——不猜测分数；
- 台账：逐级哈希，任何一条改动验链即失败；拒绝动作同样入链留痕。
