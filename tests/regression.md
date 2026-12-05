# 回归用例沉淀（tests/）

本目录是评测引擎的回归测试载体。每次改动（判分逻辑、台账结构、分离纪律、
MCP 壳工具面）之后，回归测试必须全绿方可提交：

```bash
python3 -m unittest discover -s tests -t .    # 仓库根目录下运行
```

## 回归范围与历史

| 日期 | 触发改动 | 回归结论 |
| --- | --- | --- |
| 2026-12-05 | v0.4.1 挂载通道身份契约补口（0.3.7 标识契约漏挂载口）：挂载语义判分器的 judge_version 传不可序列化对象时 _append 台账裸崩 TypeError，但 self.semantic_judge 已赋值——半提交（内存已挂载、SEMANTIC_JUDGE_MOUNTED 零留痕），且重挂被「已挂载」拒绝，操作者被困在台账无账的裁判上；judge_version 传非字符串（如 123）被静默收下入链，裁判身份类型失真；cross_check 缺 version 键挂载放行、判分时拼「交叉裁判」字段才 KeyError 炸（契约错位，与 0.3.6 regex/value 同族）。修复为版本同入标识通道契约：judge_version 畸形挂载即拒入链 IDENTIFIER_REJECTED（channel=裁判版本），交叉裁 version 封印即校验、畸形挂载即拒入链 SEMANTIC_JUDGE_REJECTED（reason=invalid_cross_version），两处契约均在内存赋值之前，半提交与契约错位消除 | 复现脚本修复前 4/4 HIT 修复后 0/4 封堵（半提交消除、重挂合法版本成功），自测 111/111＋单测 99 全绿 |
| 2026-12-05 | v0.4.0 挂载生效范围零回传破口：无裁判时语义题判分以 PENDING_SEMANTIC 落判（挂起也是落判），此后挂载语义判分器虽成功，存量挂起题被「已落判拒绝重判」纪律永久锁死（重判须新开实例），挂载回传与台账对「N 题已死锁」零提示——操作者以为语义题从此可判（操作成功但生效范围零回传，重置型操作零回传的镜像变体）；修复为挂载即统计在场存量挂起题，SEMANTIC_JUDGE_MOUNTED 入链携带 pending_locked 计数＋题号封顶 20，挂载返回值携带 pending_locked 与 pending_note，无存量挂起零噪音；防重判覆盖纪律保持不变（死锁须可见而非解除） | 复现脚本修复前 3/3 HIT 修复后死锁可见（零回传 2/2 封堵），自测 103/103＋单测 99 全绿 |
| 2026-12-03 | v0.2.7 确定性判分类型防线：容器作答（list/dict）让 contains/not_contains 的 in 从子串扫描退化为元素/键相等判断，not_contains 违禁词闸被换皮作答整体绕过——非字符串作答确定性判分一律拒绝（criterion_error 入链响亮失败），语义题容器作答契约不变 | 41 例全绿（自测 48/48） |
| 2026-12-03 | v0.2.6 作答哈希复核：作答对象按引用存留，提交后原地私改（可变作答）判分照常消费改过的答案而台账作证原哈希——判分前重算作答哈希与受答记录比对，失合拒绝（answer_mismatch）入链；顺带补齐出题/受答不可序列化对象的拒绝路径入链（SEAL_REJECTED / ANSWER_REJECTED reason=unserializable） | 37 例全绿（自测 48/48） |
| 2026-11-28 | 首次建立独立测试目录（自 tests/ 内嵌 selftest 沉淀而来），覆盖封印/确定性判分/分离纪律/语义挂起/台账防篡改五域 | 23 例全绿 |
| 2026-12-02 | 判据契约封印校验增量：未知判据类型/畸形 regex/畸形 numeric 出题拒绝入链，判分执行与封印复核异常入链（criterion_error / seal_check_error） | 27 例全绿 |

| 2026-12-03 | 语义裁判执行异常/畸形返回入链响亮失败（semantic_judge_error / semantic_cross_error），与确定性路径防御对齐；分离纪律违规保持直通 | 27 例全绿（自测 39/39） |

| 2026-12-03 | 不可变边界补全：作答须归属在册身份（未登记受答即拒）、已落判拒绝重判覆盖（SCORE_OVERWRITE_REJECTED）、语义裁判挂载即定人（重挂/同源交叉/同源挂载拒绝，SEMANTIC_JUDGE_REJECTED） | 33 例全绿（自测 48/48） |

| 2026-12-03 | v0.3.1 评分点权重校验（封印校验不核权重破口）：binary_rubric 封印校验核结构/kind/正则唯独不核 weight——负权重把加权得分抬过 1（权重 1 与 -0.5 过一挂一得 2.0）、NaN 权重让 verdict=PASS 携带 NaN 分数、字符串权重封印入册后判分必炸题项永久无法落判；修复为封印侧权重须为正的有限数值（bool 除外）拒绝入册，判分侧同口径拦截兜旧版已封存题项（criterion_error 入链响亮失败） | 62 例全绿（自测 68/68） |

| 2026-12-03 | v0.3.2 评分点参数域校验（at_least 恒过判定器破口）：must_show_intermediate 的 at_least 封印不核——0/负数让 len(hits)>=need 恒真，答案毫无中间产物标记也判 PASS 1.0（治「把长任务压成单步」的检测形同虚设，与负权重抬分同族），非数值判分时 int() 才炸（封印声称拒绝畸形却放行到判分）；同族修复 must_regex pattern/must_be_absent patterns 非字符串令 re.compile 抛 TypeError 逃逸（except re.error 不捕获），封印裸崩且 SEAL_REJECTED 不入链，must_mention_confound 自定义 patterns 补同口径校验；修复为封印侧 at_least 须为 ≥1 整数（bool 除外）、正则参数须为字符串（列表）且可编译拒绝入册，判分侧 at_least 同口径拦截兜旧版已封存题项 | 67 例全绿（自测 68/68） |

| 2026-12-04 | v0.3.3 评分点列表参数退化＋受答半提交破口：①must_show_intermediate 的 markers 封印不核——传字符串被逐字迭代成单字标记，单字几乎必命中，at_least 轻易凑满，毫无中间产物的答案判 PASS 1.0（0.3.2 修 must_be_absent/must_mention_confound 的 patterns 时本面同族漏掉）；must_declare_missing 的 keywords 同族，单字关键词让声明与主题的关联校验静默退化；②提交作答先改内存后写台账，不可序列化元数据让台账写入处崩在半途——作答已入册而台账无 ANSWER_RECORDED（作答哈希不入账），异常抛出调用方以为提交失败、重试又被覆盖拒绝（半提交）；顺带修正模块 __version__ 滞留 0.3.1 与 pyproject 不同步；修复为封印侧 markers/keywords 须为字符串列表拒绝入册，判分侧同口径拒绝落判（criterion_error 入链兜旧版已封存题项），元数据与作答同一 try 前置核验、畸形拒绝入链且内存态不动、重试可正常提交 | 71 例全绿（自测 68/68） |

## 回归铁律

1. **篡改现形回归**：`test_篡改现形` 永不删除——台账验链是本引擎的存在理由；
2. **分离纪律回归**：同源拒判、未登记拒判两例永不放宽——判分可复算性优先；
3. **不虚报回归**：PENDING_SEMANTIC 与 UNCERTAIN 两例锁定「不猜分」行为；
4. 新增行为先加回归用例再改实现（红→绿）。

| 2026-12-04 | v0.3.4 numeric 判据有限性与容差契约＋分离纪律双向闭环破口：①numeric 判据封印只核「可转数字」不核有限性——float("nan")/1e999(inf) 通过封印入册，判分时 abs(n-nan)<=tol 恒 False，正确答案被静默判 FAIL 零留痕（与 0.3.1 NaN 权重同族：封印校验声称范围没补齐）；tolerance 此前完全未校验，负容差/NaN 容差同样恒 FAIL；②交叉裁判与被测对象同源仅判分运行时拦截且拒绝路径不入链（静默重抛，台账无痕迹），挂载先于登记时登记口不核与已挂载裁判同源；修复为封印侧 value 须有限、tolerance 须为非负有限数值拒绝入册，判分侧同口径拦截兜旧版已封存题项（criterion_error 入链），交叉裁判同源挂载即拒（cross_same_as_subject 入链）、登记口与已挂载裁判同源即拒（register_same_as_judge 入链）、分离违规拒绝路径一律 GRADING_REJECTED 入链留痕 | 80 例全绿（自测 68/68＋demo 端到端） |

| 2026-12-04 | v0.3.5 binary_rubric 判分侧兜旧版不完整破口：①points 为空列表/缺失时判分静默恒 PASS——failed 为空、total 为 0，verdict=PASS 携带 0 分（fail-open，与 0.3.2 at_least 0 恒 PASS 同族）；②must_mention_confound / must_be_absent 的 patterns 为字符串时判分侧逐字迭代成单字正则——单字几乎必命中，混杂因素识别静默退化恒 PASS（fail-open）/ 违禁表述检测单字误命中冤枉 FAIL（0.3.2 只封了 patterns 封印侧，0.3.3 修 markers/keywords 判分侧时本面同族漏掉）；修复为判分侧 points 须为非空列表且元素为含 id/kind 的对象、patterns 须为字符串列表（缺省 None 走默认正则不受影响），畸形一律拒绝落判走 criterion_error 入链响亮失败，兜旧版已封存题项 | 87 例全绿（自测 68/68＋demo 端到端） |

| 2026-12-04 | v0.3.6 确定性判据判别值无契约破口：①regex 判据 pattern 无契约——空 pattern 可编译但 re.search 恒命中（任意作答恒 PASS，fail-open）、非字符串 pattern 封印 str() 强转后可编译即收、判分却用原值 TypeError 裸崩（封印声称拒畸形却放行到判分，契约错位，与 0.3.2 at_least 同族；同仓 rubric must_regex 0.3.2 已拒空/非字符串 pattern，顶层判据同面漏掉）；②exact/contains/not_contains 判别值 value 无契约——缺 value 封印放行、判分才 KeyError 走 criterion_error（契约错位），contains 空 value `"" in 答案` 恒 PASS、not_contains 空 value 恒 FAIL（冤枉干净作答）；修复为封印侧 regex pattern 须为非空字符串、exact/contains/not_contains value 键须在位且 contains/not_contains 判别值非空（exact 空 value 语义有效放行），判分侧同口径拦截兜旧版已封存题项（criterion_error 入链响亮失败） | 165 例全绿（自测 78/78＋单测 87/87＋demo 端到端） |

| 2026-12-04 | v0.3.7 标识通道无契约破口：题号/被测对象标识/裁判身份等标识字段没有任何类型契约——①不可哈希题号（list/dict/set）让出题/受答/判分入口成员测试裸崩 TypeError 零留痕（违反「拒绝路径入链留痕」纪律）；②可哈希但不可序列化题号（自定义对象）让出题半提交——题项已入册而 QUESTION_SEALED 未入链，且后续重复出题/受答/判分的拒绝路径携带同一题号在台账写入处二次裸崩，审计链与内存态永久错位（0.3.3 元数据半提交同族，标识通道同面漏掉）；③不可序列化被测对象/裁判身份让登记/挂载半提交（内存定人而 SUBJECT_REGISTERED / SEMANTIC_JUDGE_MOUNTED 未入链），换名/重挂拒绝路径同样二次崩；④混合类型题号（"A" 与 1）让报告摘要 sorted 裸崩；修复为标识通道统一字符串契约（_valid_identifier），出题/受答/判分/登记/挂载（主裁＋交叉裁）入口前置校验，畸形一律 ValueError 响亮拒绝＋IDENTIFIER_REJECTED 入链留痕（repr 承载保证可序列化）、内存态不动，建场口裁判名称/版本须为字符串、备注须可序列化 | 184 例全绿（自测 89/89＋单测 95/95＋demo 端到端） |

| 2026-12-04 | v0.3.8 台账事件有写无读破口：哈希链写入八类拒绝/留痕事件（SEAL_REJECTED / ANSWER_REJECTED / GRADING_REJECTED / IDENTIFIER_REJECTED / SUBJECT_SWAP_REJECTED / SEMANTIC_JUDGE_REJECTED / SCORE_OVERWRITE_REJECTED / criterion_error），但操作面两个读出口零携带——报告摘要只有逐题结论与根印、验链只有 verified 布尔与条数，MCP 操作者事后无法分辨干净运行与满是拒绝的运行，无法回答「发生过什么拒绝、影响哪些题」；报告 rows 对「从未作答」与「已作答未判分」同标 UNSCORED，评测完成度不可见（「留痕有写无读」同族，sop-retrieval-mcp 0.1.16 先例：留痕健在但没有通往操作面的读路径等于没留痕）；修复为新增台账事件统计统一出口（事件种类计数＋拒绝明细含 seq/题号/原因，详情封顶最近 50 条防膨胀，全量仍在链上可验链追溯），报告摘要与验链工具回传接入、新增 ledger_events 读出口工具，rows 补「已作答」状态字段，SCORE_OVERWRITE_REJECTED 载荷补齐 reason 键与其余拒绝事件同构 | 193 例全绿（自测 98/98＋单测 95/95＋demo 端到端） |
| 2026-12-05 | v0.3.9 重置型操作零回传（MCP 壳层）：场内作答/落判/换名均拒静默覆盖（0.2.2/0.2.5 纪律），唯独 new_engine 在场重开零提示——中途误调把已封题与已交作答无声蒸发（4 条台账整链丢弃），调用方无法分辨「正常首建」与「评测中途被重置」，与场内不可变纪律防线不对等（sop-retrieval-mcp 0.1.17「重置型操作零回传」招数的壳层同族：重置/重签类操作须在回传显式提示且证据存续）；修复为重开时捕获旧场摘要（报告根印/台账条数/题数/作答数/落判数/裁判身份），回传显式携带 replaced＋previous，且新场台账入链 FIELD_REPLACED 留痕（重置证据随新链存续、台账事件统计出口可见），首建零噪音 | 99 例全绿（自测 98/98＋单测 99/99，新增壳层回归 4 例） |
