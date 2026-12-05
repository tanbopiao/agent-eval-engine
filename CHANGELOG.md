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

## [0.4.2] - 2026-12-05

### Fixed
- 元数据深拷贝入账（浅拷贝泄漏可变引用族）：提交作答的元数据此前按引用存留并随台账载荷入链，提交方原地私改即毒化哈希链验链（整链报篡改、与真实篡改不可分辨），内存记录与台账元数据亦静默错位；深拷贝收口后入账快照与外部引用脱钩。
- 判分模型备注同构面同口径深拷贝：dict 备注随 ENGINE_INIT 入链后私改同族毒化，一并封堵。
- 引擎 `__version__` 与包版本对齐（此前停在 0.4.0，报告根印携带的 engine_version 与发布版本错位）。
- 新增回归 3 例；复现脚本 2/2→0/2，selftest 111/111、pytest 102/102 全绿。
