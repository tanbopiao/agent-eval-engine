# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/), and this project adheres to [Semantic Versioning](https://semver.org/).

## [0.2] - 2026-11-22

### Added
- 确定性判分优先、哈希链台账、判分与被测分离三大机制。
- 单文件引擎，纯 Python 标准库，零第三方依赖。
- 社区标准件：CONTRIBUTING、CODE_OF_CONDUCT、SECURITY。

## [Unreleased]

### Changed
- 许可证由 AGPL-3.0 调整为 Apache-2.0（版权持有人唯一，重许可合规）。
- 标题移除「骨架版」字样。

## [0.4.6] - 2026-12-06

### Fixed
- 灾难性回溯正则挂死族第二形态收口（交替重叠族，0.4.5 同族漏网）：`_regex_dangerous` 此前只查嵌套量词（量词化组内再含量词），`(a|aa)+$` 类交替重叠形态组内无任何量词字符，静态闸判定 False 漏网入册；判分侧实测 34 个不匹配字符即 >20s 挂死（零留痕零恢复，MCP score_question 被单题拖死）。修法沿用纯静态检查并扩展：量化组内顶层交替分支首 token 重复（如 a|aa）或存在空分支（原分支以转义/字符类开头被剥离，如 \w|a，与任意分支可能重叠）即判危险，宁拒勿挂；`(?:` 非捕获组归一为 `(` 参与扫描。已知残留：分支首 token 不同但可达重叠的形态（如 (ab|ba)+）不在闸内，由 pattern 长度上限与列表上限兜底。
- 新增回归 3 例（封印即拒＋非捕获组同族＋合法交替放行）；复现 1/1→0/1（34 字符级联即时拒绝），selftest 118/118 全绿，pytest 107/107 全绿。

## [0.4.5] - 2026-12-06

### Fixed
- 灾难性回溯正则挂死族收口（ReDoS）：封印侧此前对判据正则只验 `re.compile` 可编译性，`(a+)+$` 类可编译回溯正则照常入册；判分侧 `re.search` 无超时，遇非匹配尾部指数回溯，判分永不返回——零留痕（criterion_error 都走不到）、零恢复，整个评测场不可用。修法为纯静态危险形态检查：嵌套量词（量词化组内再含量词且组外为无界量词）是灾难性回溯必要结构，平衡括号扫描命中即拒，宁拒勿挂（误拒可改写为有界形式绕开）。封印侧 SEAL_REJECTED（reason=regex_backtracking_risk）拒绝入册，覆盖顶层 regex 判据与 binary_rubric 的 must_regex/must_mention_confound/must_be_absent 全部入口；判分侧（兜旧版路径）危险 pattern 抛 ValueError 走既有 criterion_error 响亮失败入链。另设 pattern 长度上限 1000、列表数量上限 32。反教训留痕：线程超时方案对 CPython re 无效（回溯在 C 层执行不释放 GIL，worker 挂死后 join 超时同样永不返回），故换轨静态检查。
- 新增回归 4 例；复现脚本 2/2→0/2（封印侧快速拒绝，exit=1 而非挂死），selftest 115/115 全绿。

## [0.4.4] - 2026-12-05

### Fixed
- 挂载入参侧浅引用收口（浅引用族第八落点，0.4.2 元数据入账同族、0.4.3 读出口快照出户镜像）：挂载语义判分器此前把调用方传入的 cross_check 字典按引用存入内存，调用方持有同一引用可在挂载后原地私改 callable/judge_id/version——假交叉裁静默翻转判分（主裁 PASS＋诚实副裁 FAIL 本应 UNCERTAIN，私改后翻成 PASS），台账 SEMANTIC_JUDGE_MOUNTED 记的仍是挂载时身份，审计不可分辨。挂载即 copy.deepcopy 快照入内存，内外脱钩，换交叉裁判只能走显式重挂（重挂拒绝留痕）。
- 新增回归 2 例；复现脚本 4/4→0/4，pytest 107/107 全绿。

## [0.4.3] - 2026-12-05

### Fixed
- 读出口浅引用族收口（constraint-runtime 0.7.1 get_request 同款）：三个返回口此前直接返回内部可变对象引用——①挂载语义判分器返回裁判配置引用，调用方原地私改 `callable` 即静默换裁判，假裁判结果以真裁判身份入账（台账 SCORED 身份不变，审计不可分辨）；②判分返回内部结果引用，私改 `verdict` 即令报告摘要与台账 SCORED 静默错位（报告 PASS、台账 FAIL，验链全绿零痕迹）；③出题返回的封印回执与内存封印记录同一引用，私改回执哈希即改写封印失合防线本身。三口统一 `copy.deepcopy` 快照出户，内外脱钩。
- 新增回归 3 例；复现脚本 2/2→0/2，pytest 105/105 全绿。

## [0.4.2] - 2026-12-05

### Fixed
- 元数据深拷贝入账（浅拷贝泄漏可变引用族）：提交作答的元数据此前按引用存留并随台账载荷入链，提交方原地私改即毒化哈希链验链（整链报篡改、与真实篡改不可分辨），内存记录与台账元数据亦静默错位；深拷贝收口后入账快照与外部引用脱钩。
- 判分模型备注同构面同口径深拷贝：dict 备注随 ENGINE_INIT 入链后私改同族毒化，一并封堵。
- 引擎 `__version__` 与包版本对齐（此前停在 0.4.0，报告根印携带的 engine_version 与发布版本错位）。
- 新增回归 3 例；复现脚本 2/2→0/2，selftest 111/111、pytest 102/102 全绿。
