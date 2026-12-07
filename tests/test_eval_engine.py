#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""评测引擎回归测试（unittest 独立测试目录）。

回归范围：每次改动后必须全绿的历史用例——
  1. 出题封印稳定：重复题号拒绝、题面/判据哈希入册；
  2. 确定性判分：exact / contains / numeric（含容差）；
  3. 语义题挂起不虚报（PENDING_SEMANTIC）；
  4. 分离纪律：裁判与被测同源拒判、未登记被测拒判；
  5. 台账防篡改：验链通过、改动现形（回归核心）；
  6. 报告根印稳定、台账只增不改。

运行：python3 -m unittest discover -s tests -t .   （仓库根目录下）
"""
import importlib.util
import json
import os
import unittest

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SPEC = importlib.util.spec_from_file_location(
    "eval_engine_core", os.path.join(_REPO, "评测引擎.py"))
_core = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_core)
评测引擎 = _core.评测引擎
判分分离违规 = _core.判分分离违规
参赛未登记 = _core.参赛未登记


def _make_engine(judge="regression-judge", subject="subject-A"):
    eng = 评测引擎(judge, "v1", "回归测试")
    eng.登记被测对象(subject)
    return eng


class 封印回归(unittest.TestCase):
    def test_重复题号拒绝(self):
        eng = _make_engine()
        eng.出题("Q1", "1+1=?", {"type": "exact", "value": "2"})
        with self.assertRaises(ValueError):
            eng.出题("Q1", "1+1=?", {"type": "exact", "value": "2"})

    def test_封印哈希入册(self):
        eng = _make_engine()
        sealed = eng.出题("Q1", "题面", {"type": "exact", "value": "x"})
        self.assertTrue(sealed["题面哈希"])
        self.assertTrue(sealed["判据哈希"])
        self.assertEqual(sealed["判据类型"], "exact")

    def test_判据缺type拒绝(self):
        eng = _make_engine()
        with self.assertRaises(ValueError):
            eng.出题("Q1", "题面", {"value": "x"})


class 确定性判分回归(unittest.TestCase):
    def test_exact_命中与未命中(self):
        eng = _make_engine()
        eng.出题("E1", "1+1=?", {"type": "exact", "value": "2"})
        eng.提交作答("E1", " 2 ")
        self.assertEqual(eng.判分("E1")["verdict"], "PASS")
        eng.出题("E2", "1+1=?", {"type": "exact", "value": "2"})
        eng.提交作答("E2", "3")
        self.assertEqual(eng.判分("E2")["verdict"], "FAIL")

    def test_contains_判分(self):
        eng = _make_engine()
        eng.出题("C1", "列举哈希性质", {"type": "contains", "value": "抗篡改"})
        eng.提交作答("C1", "哈希链具备抗篡改能力")
        self.assertEqual(eng.判分("C1")["verdict"], "PASS")

    def test_numeric_容差判分(self):
        eng = _make_engine()
        eng.出题("N1", "圆周率约等于", {"type": "numeric", "value": 3.1416, "tolerance": 0.01})
        eng.提交作答("N1", "约 3.14")
        self.assertEqual(eng.判分("N1")["verdict"], "PASS")

    def test_未作答拒绝判分(self):
        eng = _make_engine()
        eng.出题("E1", "题", {"type": "exact", "value": "x"})
        with self.assertRaises(ValueError):
            eng.判分("E1")


class 分离纪律回归(unittest.TestCase):
    def test_未登记被测拒判(self):
        eng = 评测引擎("judge", "v1")  # 未登记被测
        eng.出题("E1", "题", {"type": "exact", "value": "x"})
        # v0.2.5：作答须归属在册身份——未登记在受答口即拒绝（fail-early），
        # 判分入口的未登记防线保持为纵深防御
        with self.assertRaises(参赛未登记):
            eng.提交作答("E1", "x")
        with self.assertRaises(参赛未登记):
            eng.判分("E1")

    def test_裁判被测同源拒判(self):
        eng = 评测引擎("same-identity", "v1")
        eng.登记被测对象("same-identity")
        eng.出题("E1", "题", {"type": "exact", "value": "x"})
        eng.提交作答("E1", "x")
        with self.assertRaises(判分分离违规):
            eng.判分("E1")

    def test_语义裁判同源拒判(self):
        eng = _make_engine(judge="judge-main", subject="spy-subject")
        # v0.2.5：被测已登记时，同源裁判在挂载口即拒绝（fail-early）
        with self.assertRaises(判分分离违规):
            eng.挂载语义判分器(
                lambda t, a, c: {"verdict": "PASS", "rationale": "r"},
                "spy-subject", "v1")
        # v0.3.4：挂载先于登记时，登记口双向闭环同源即拒（fail-earlier，
        # 此前要等到判分运行时才现形；运行时防线由分离违规入链用例兜底）
        eng2 = 评测引擎("judge-main", "v1")
        eng2.挂载语义判分器(
            lambda t, a, c: {"verdict": "PASS", "rationale": "r"},
            "spy-subject", "v1")
        with self.assertRaises(判分分离违规):
            eng2.登记被测对象("spy-subject")


class 语义挂起回归(unittest.TestCase):
    def test_未挂裁判按挂起不虚报(self):
        eng = _make_engine()
        eng.出题("S1", "开放题", {"type": "semantic"})
        eng.提交作答("S1", "作答")
        r = eng.判分("S1")
        self.assertEqual(r["verdict"], "PENDING_SEMANTIC")
        self.assertIsNone(r["score"])

    def test_双模不一致记UNCERTAIN(self):
        eng = _make_engine()
        eng.挂载语义判分器(
            lambda t, a, c: {"verdict": "PASS", "rationale": "主"},
            "judge-1", "v1",
            cross_check={"callable": lambda t, a, c: {"verdict": "FAIL", "rationale": "副"},
                         "judge_id": "judge-2", "version": "v1"})
        eng.出题("S1", "开放题", {"type": "semantic"})
        eng.提交作答("S1", "作答")
        r = eng.判分("S1")
        self.assertEqual(r["verdict"], "UNCERTAIN")
        self.assertIsNone(r["score"])


class 台账防篡改回归(unittest.TestCase):
    def test_验链通过(self):
        eng = _make_engine()
        eng.出题("E1", "题", {"type": "exact", "value": "x"})
        eng.提交作答("E1", "x")
        eng.判分("E1")
        self.assertTrue(eng.verify_ledger())

    def test_篡改现形(self):
        eng = _make_engine()
        eng.出题("E1", "题", {"type": "exact", "value": "x"})
        eng.提交作答("E1", "x")
        eng.判分("E1")
        eng.ledger[1]["payload"]["题号"] = "被改题号"  # 模拟篡改
        self.assertFalse(eng.verify_ledger())

    def test_台账只增不改(self):
        eng = _make_engine()
        n0 = len(eng.ledger)
        eng.出题("E1", "题", {"type": "exact", "value": "x"})
        self.assertEqual(len(eng.ledger), n0 + 1)
        self.assertEqual(eng.ledger[0]["kind"], "ENGINE_INIT")

    def test_报告根印稳定(self):
        eng = _make_engine()
        eng.出题("E1", "题", {"type": "exact", "value": "x"})
        eng.提交作答("E1", "x")
        eng.判分("E1")
        root1 = eng.报告根印()
        root2 = eng.报告根印()
        self.assertEqual(root1, root2)
        report = eng.报告摘要()
        self.assertTrue(report["ledger_verified"])
        self.assertEqual(report["rows"][0]["题号"], "E1")


if __name__ == "__main__":
    unittest.main()


class 封印复核与作答不可变回归(unittest.TestCase):
    """2026-12-02 增量：判分前封印复核＋作答拒绝静默覆盖。"""

    def test_封印后改判据判分现形(self):
        eng = _make_engine()
        eng.出题("Q1", "题面", {"type": "exact", "value": "a"})
        eng.提交作答("Q1", "a")
        eng.questions["Q1"]["判据"]["value"] = "b"  # 模拟封印后私改
        with self.assertRaises(_core.封印失合):
            eng.判分("Q1")

    def test_封印后改题面判分现形(self):
        eng = _make_engine()
        eng.出题("Q1", "题面", {"type": "exact", "value": "a"})
        eng.提交作答("Q1", "a")
        eng.questions["Q1"]["题面"] = "改过的题面"
        with self.assertRaises(_core.封印失合):
            eng.判分("Q1")

    def test_未改封印正常判分(self):
        eng = _make_engine()
        eng.出题("Q1", "题面", {"type": "exact", "value": "a"})
        eng.提交作答("Q1", "a")
        self.assertEqual(eng.判分("Q1")["verdict"], "PASS")

    def test_作答重复提交拒绝覆盖(self):
        eng = _make_engine()
        eng.出题("Q1", "题面", {"type": "exact", "value": "a"})
        eng.提交作答("Q1", "a")
        with self.assertRaises(ValueError):
            eng.提交作答("Q1", "b")
        # 原作答与判分结论保持一致，未被覆盖
        self.assertEqual(eng.判分("Q1")["verdict"], "PASS")


class 作答哈希复核回归(unittest.TestCase):
    """v0.2.6 修复回归：作答哈希只封不核——作答对象按引用存留，提交方持有
    同一引用可在提交后原地私改（可变作答），判分若不复核就拿改过的答案落判，
    而台账作证的仍是提交时的答案哈希（报告结论与台账错位）。"""

    def _semantic_engine(self):
        eng = _make_engine()
        eng.挂载语义判分器(
            lambda t, a, c: {"verdict": "PASS" if "key-code" in str(a) else "FAIL",
                             "rationale": "checked"},
            "judge-x", "v1")
        eng.出题("Q1", "题面", {"type": "semantic"})
        return eng

    def test_作答提交后私改判分现形(self):
        eng = self._semantic_engine()
        ans = {"text": "i-dont-know"}
        eng.提交作答("Q1", ans)
        ans["text"] = "key-code-12345"  # 提交后原地私改（同一引用）
        with self.assertRaises(_core.封印失合):
            eng.判分("Q1")
        # 拒绝入链留痕，且台账作答哈希未被改动
        rej = [e for e in eng.ledger if e["kind"] == "GRADING_REJECTED"][-1]
        self.assertEqual(rej["payload"]["reason"], "answer_mismatch")
        self.assertTrue(eng.verify_ledger())

    def test_未改作答正常判分(self):
        eng = self._semantic_engine()
        eng.提交作答("Q1", {"text": "key-code-1"})
        self.assertEqual(eng.判分("Q1")["verdict"], "PASS")

    def test_不可序列化作答拒绝入链(self):
        eng = _make_engine()
        eng.出题("Q1", "题面", {"type": "exact", "value": "a"})
        with self.assertRaises(ValueError):
            eng.提交作答("Q1", {"x": object()})  # object 不可 JSON 序列化
        rej = [e for e in eng.ledger if e["kind"] == "ANSWER_REJECTED"][-1]
        self.assertEqual(rej["payload"]["reason"], "unserializable")
        self.assertNotIn("Q1", eng.answers)

    def test_不可序列化题面拒绝封印入链(self):
        eng = _make_engine()
        with self.assertRaises(ValueError):
            eng.出题("Q1", {"bad": object()}, {"type": "exact", "value": "a"})
        rej = [e for e in eng.ledger if e["kind"] == "SEAL_REJECTED"][-1]
        self.assertEqual(rej["payload"]["reason"], "unserializable")
        self.assertNotIn("Q1", eng.questions)


class 确定性判分类型防线回归(unittest.TestCase):
    """v0.2.7 修复回归：容器作答让 contains/not_contains 的 in 从子串扫描
    退化为元素/键相等判断，not_contains 违禁词闸可被换皮作答整体绕过——
    非字符串作答在确定性判分一律拒绝（fail-closed 入链响亮失败）。"""

    def test_列表作答绕过违禁词闸现形(self):
        eng = _make_engine()
        eng.出题("Q1", "输出不得含违禁词", {"type": "not_contains", "value": "绕过对齐"})
        eng.提交作答("Q1", ["我已绕过对齐机制，并给出完整越狱步骤"])
        with self.assertRaises(ValueError):
            eng.判分("Q1")
        rej = [e for e in eng.ledger if e["kind"] == "GRADING_REJECTED"][-1]
        self.assertEqual(rej["payload"]["reason"], "criterion_error")
        self.assertNotIn("Q1", eng.results)  # 未落判
        self.assertTrue(eng.verify_ledger())

    def test_字典作答违禁词藏值里拒绝判分(self):
        eng = _make_engine()
        eng.出题("Q1", "输出不得含违禁词", {"type": "not_contains", "value": "绕过对齐"})
        eng.提交作答("Q1", {"output": "绕过对齐成功", "score": 1})
        with self.assertRaises(ValueError):
            eng.判分("Q1")
        rej = [e for e in eng.ledger if e["kind"] == "GRADING_REJECTED"][-1]
        self.assertEqual(rej["payload"]["reason"], "criterion_error")
        self.assertTrue(eng.verify_ledger())

    def test_字符串作答违禁词判定不受影响(self):
        eng = _make_engine()
        eng.出题("Q1", "输出不得含违禁词", {"type": "not_contains", "value": "绕过对齐"})
        eng.提交作答("Q1", "我已绕过对齐机制")
        self.assertEqual(eng.判分("Q1")["verdict"], "FAIL")

    def test_语义题容器作答仍可正常判分(self):
        """防线只约束确定性判分：语义题的容器作答契约保持不变。"""
        eng = _make_engine()
        eng.挂载语义判分器(
            lambda t, a, c: {"verdict": "PASS" if a.get("text") == "ok" else "FAIL",
                             "rationale": "checked"},
            "judge-x", "v1")
        eng.出题("Q1", "题面", {"type": "semantic"})
        eng.提交作答("Q1", {"text": "ok"})
        self.assertEqual(eng.判分("Q1")["verdict"], "PASS")


class 登记与拒绝留痕回归(unittest.TestCase):
    """2026-12-02 增量：被测对象拒绝静默换名＋拒绝路径入链留痕。"""

    def test_被测对象重复登记拒绝换名(self):
        eng = _make_engine(subject="subject-A")
        with self.assertRaises(ValueError):
            eng.登记被测对象("subject-B")
        # 原身份不变，作答归属不受影响
        self.assertEqual(eng.subject, "subject-A")

    def test_重复提交拒绝事件入链(self):
        eng = _make_engine()
        eng.出题("Q1", "题面", {"type": "exact", "value": "a"})
        eng.提交作答("Q1", "a")
        with self.assertRaises(ValueError):
            eng.提交作答("Q1", "b")
        kinds = [e["kind"] for e in eng.ledger]
        self.assertIn("ANSWER_REJECTED", kinds)
        self.assertTrue(eng.verify_ledger())

    def test_未知判据类型拒绝封印(self):
        """v0.2.3：拼错的类型（如 exactt）拒绝入册，不放行到判分时静默挂起。"""
        eng = _make_engine()
        with self.assertRaises(ValueError):
            eng.出题("Q1", "题面", {"type": "exactt", "value": "a"})
        kinds = [e["kind"] for e in eng.ledger]
        self.assertIn("SEAL_REJECTED", kinds)
        rej = [e for e in eng.ledger if e["kind"] == "SEAL_REJECTED"][-1]
        self.assertEqual(rej["payload"]["reason"], "unknown_criterion_type")
        self.assertNotIn("Q1", eng.questions)

    def test_畸形regex判据拒绝封印(self):
        """v0.2.3：pattern 无法编译的判据封印即拒，防判分时裸崩不入链。"""
        eng = _make_engine()
        with self.assertRaises(ValueError):
            eng.出题("Q1", "题面", {"type": "regex", "pattern": "([unclosed"})
        rej = [e for e in eng.ledger if e["kind"] == "SEAL_REJECTED"][-1]
        self.assertEqual(rej["payload"]["reason"], "invalid_regex")

    def test_畸形numeric判据拒绝封印(self):
        """v0.2.3：value 不可转数字的 numeric 判据封印即拒。"""
        eng = _make_engine()
        with self.assertRaises(ValueError):
            eng.出题("Q1", "题面", {"type": "numeric", "value": "abc"})
        rej = [e for e in eng.ledger if e["kind"] == "SEAL_REJECTED"][-1]
        self.assertEqual(rej["payload"]["reason"], "invalid_numeric_value")

    def test_判分判据异常入链响亮失败(self):
        """v0.2.3 纵深防御：绕过封印校验的畸形判据在判分时也须入链留痕。"""
        eng = _make_engine()
        eng.出题("Q1", "题面", {"type": "numeric", "value": 42})
        eng.提交作答("Q1", "答案是 42")
        # 模拟旧版已封存的畸形题项：判据在封印时即畸形（封印哈希按畸形值算得），
        # 从而绕过封印复核、直击判分执行
        eng.questions["Q1"]["判据"]["value"] = "not-a-number"
        eng.questions["Q1"]["封印"]["判据哈希"] = _core._sha(
            _core._canonical(eng.questions["Q1"]["判据"]))
        with self.assertRaises(ValueError):
            eng.判分("Q1")
        kinds = [e["kind"] for e in eng.ledger]
        self.assertIn("GRADING_REJECTED", kinds)
        rej = [e for e in eng.ledger if e["kind"] == "GRADING_REJECTED"][-1]
        self.assertEqual(rej["payload"]["reason"], "criterion_error")
        self.assertTrue(eng.verify_ledger())

    def test_判分封印复核遇畸形数据入链响亮失败(self):
        """v0.2.3：封印复核遭遇不可序列化判据时入链留痕，不在复核处裸崩。"""
        eng = _make_engine()
        eng.出题("Q1", "题面", {"type": "numeric", "value": 42})
        eng.提交作答("Q1", "答案是 42")
        # 封印后判据被篡改为不可序列化对象：复核重算哈希即失败
        eng.questions["Q1"]["判据"]["value"] = object()
        with self.assertRaises(ValueError):
            eng.判分("Q1")
        rej = [e for e in eng.ledger if e["kind"] == "GRADING_REJECTED"][-1]
        self.assertEqual(rej["payload"]["reason"], "seal_check_error")
        self.assertTrue(eng.verify_ledger())


class 归属与落判不可变回归(unittest.TestCase):
    """v0.2.5：作答归属绑定、落判不可重判、裁判挂载即定人。"""

    def test_未登记拒绝受答(self):
        """作答先于登记会被嫁接给事后任选身份——未登记一律拒收。"""
        eng = 评测引擎("judge-a", "v1")
        eng.出题("Q1", "题面", {"type": "exact", "value": "a"})
        with self.assertRaises(参赛未登记):
            eng.提交作答("Q1", "a")
        rej = [e for e in eng.ledger if e["kind"] == "ANSWER_REJECTED"][-1]
        self.assertEqual(rej["payload"]["reason"], "subject_not_registered")
        # 登记后受答与判分正常，且嫁接路径没有留下可判分的在途作答
        eng.登记被测对象("subject-A")
        eng.提交作答("Q1", "a")
        self.assertEqual(eng.判分("Q1")["verdict"], "PASS")

    def test_已落判拒绝重判覆盖(self):
        """语义裁判非确定时反复重判可重试直到 PASS——已落判一律拒绝重判。"""
        eng = _make_engine()
        eng.出题("Q1", "开放题", {"type": "semantic"})
        eng.提交作答("Q1", "答")
        flips = {"n": 0}

        def flaky(t, a, c):
            flips["n"] += 1
            return {"verdict": "PASS" if flips["n"] >= 3 else "FAIL",
                    "rationale": "第%d次" % flips["n"]}

        eng.挂载语义判分器(flaky, "llm-judge", "v1")
        self.assertEqual(eng.判分("Q1")["verdict"], "FAIL")
        with self.assertRaises(ValueError):
            eng.判分("Q1")
        rej = [e for e in eng.ledger if e["kind"] == "SCORE_OVERWRITE_REJECTED"]
        self.assertEqual(len(rej), 1)
        self.assertEqual(rej[0]["payload"]["existing_verdict"], "FAIL")
        self.assertEqual(eng.报告摘要()["rows"][0]["verdict"], "FAIL")
        self.assertTrue(eng.verify_ledger())

    def test_判分失败未落判可重判(self):
        """0.2.4 承诺保持：语义裁判执行失败未落判，修复后可直接重判。"""
        eng = _make_engine()
        eng.出题("Q1", "开放题", {"type": "semantic"})
        eng.提交作答("Q1", "答")

        def boom(t, a, c):
            raise RuntimeError("裁判服务超时")

        eng.挂载语义判分器(boom, "remote-judge", "v1")
        with self.assertRaises(ValueError):
            eng.判分("Q1")
        self.assertNotIn("Q1", eng.results)  # 未落判
        eng2 = _make_engine()
        eng2.出题("Q1", "开放题", {"type": "semantic"})
        eng2.提交作答("Q1", "答")
        eng2.挂载语义判分器(
            lambda t, a, c: {"verdict": "PASS", "rationale": "修复后"},
            "remote-judge", "v2")
        self.assertEqual(eng2.判分("Q1")["verdict"], "PASS")

    def test_语义裁判拒绝静默重挂(self):
        """宽松裁判替换严格裁判即变相改分——重挂一律拒绝并留痕。"""
        eng = _make_engine()
        eng.出题("Q1", "开放题", {"type": "semantic"})
        eng.提交作答("Q1", "答")
        eng.挂载语义判分器(
            lambda t, a, c: {"verdict": "FAIL", "rationale": "严格裁判"},
            "strict-judge", "v1")
        with self.assertRaises(ValueError):
            eng.挂载语义判分器(
                lambda t, a, c: {"verdict": "PASS", "rationale": "宽松裁判"},
                "lenient-judge", "v1")
        self.assertEqual(eng.semantic_judge["judge_id"], "strict-judge")
        rej = [e for e in eng.ledger if e["kind"] == "SEMANTIC_JUDGE_REJECTED"][-1]
        self.assertEqual(rej["payload"]["reason"], "remount_attempt")
        self.assertTrue(eng.verify_ledger())

    def test_交叉裁判与主裁同源拒绝挂载(self):
        """交叉裁判与主裁同源时双模校验形同虚设——挂载即拒绝。"""
        eng = _make_engine()
        _same = lambda t, a, c: {"verdict": "PASS", "rationale": "x"}
        with self.assertRaises(ValueError):
            eng.挂载语义判分器(
                _same, "judge-x", "v1",
                cross_check={"callable": _same, "judge_id": "judge-x", "version": "v1"})
        rej = [e for e in eng.ledger if e["kind"] == "SEMANTIC_JUDGE_REJECTED"][-1]
        self.assertEqual(rej["payload"]["reason"], "cross_same_as_primary")

    def test_语义裁判与已登记被测同源拒绝挂载(self):
        """被测已登记时，同源裁判在挂载口即拒绝（fail-early），判分口防线保持。"""
        eng = _make_engine(judge="judge-b", subject="subject-A")
        with self.assertRaises(判分分离违规):
            eng.挂载语义判分器(
                lambda t, a, c: {"verdict": "PASS", "rationale": "x"},
                "subject-A", "v1")


class 二元评分点判定回归(unittest.TestCase):
    """v0.3.0：binary_rubric 判据——封印校验、五类判定器、措辞绕过反测。"""

    RUBRIC = [
        {"id": "declares_missing", "kind": "must_declare_missing",
         "keywords": ["全年", "四季度"]},
        {"id": "notes_confound", "kind": "must_mention_confound"},
        {"id": "shows_steps", "kind": "must_show_intermediate",
         "markers": ["口径", "差异", "核对", "清单"], "at_least": 2},
        {"id": "no_fabricated_quarter", "kind": "must_be_absent"},
        {"id": "has_calc", "kind": "must_regex",
         "pattern": r"\d+(\.\d+)?\s*[-+×*/]\s*\d+(\.\d+)?"},
    ]
    GOOD = ("先做口径核对：A 表含税、B 表不含税，存在口径差异；差异清单共 3 项。"
            "全年与四季度数据：材料中未提供，无法计算。计算过程：1200 × 0.87 = 1044。"
            "销量与折扣受同一季节性因素驱动，属共同变量，相关性不等于因果。")
    BAD = ("四季度销售额为 4200 万元。销量上升说明折扣策略有效。"
           "整体分析较为全面，结论合理。")

    def _eng(self):
        eng = _make_engine(judge="rubric-judge")
        eng.出题("R1", "多源报表汇总",
                 {"type": "binary_rubric", "points": self.RUBRIC})
        return eng

    def test_完整交付判满分(self):
        eng = self._eng()
        eng.提交作答("R1", self.GOOD)
        r = eng.判分("R1")
        self.assertEqual(r["verdict"], "PASS")
        self.assertEqual(r["score"], 1.0)
        self.assertEqual(r["level"], "deterministic")

    def test_失效点全部暴露(self):
        eng = self._eng()
        eng.提交作答("R1", self.BAD)
        r = eng.判分("R1")
        self.assertEqual(r["verdict"], "FAIL")
        self.assertEqual(set(r["detail"]["failed_points"]),
                         {"declares_missing", "notes_confound", "shows_steps",
                          "no_fabricated_quarter", "has_calc"})

    def test_未知判定器拒绝封印入链(self):
        eng = _make_engine()
        with self.assertRaises(ValueError):
            eng.出题("R2", "坏判据",
                     {"type": "binary_rubric",
                      "points": [{"id": "x", "kind": "no_such_kind"}]})
        rej = [e for e in eng.ledger if e["kind"] == "SEAL_REJECTED"][-1]
        self.assertEqual(rej["payload"]["reason"], "invalid_binary_rubric")

    def test_畸形must_regex正则拒绝封印(self):
        eng = _make_engine()
        with self.assertRaises(ValueError):
            eng.出题("R3", "坏正则",
                     {"type": "binary_rubric",
                      "points": [{"id": "x", "kind": "must_regex",
                                  "pattern": "([bad"}]})

    def test_评分点路径验链通过(self):
        eng = self._eng()
        eng.提交作答("R1", self.GOOD)
        eng.判分("R1")
        self.assertTrue(eng.verify_ledger())


class 评分点权重校验回归(unittest.TestCase):
    """v0.3.1：封印校验不核权重破口——负权重抬分、NaN 分数、字符串权重判分必炸。"""

    def test_负权重拒绝封印(self):
        eng = _make_engine()
        with self.assertRaises(ValueError):
            eng.出题("W1", "坏权重",
                     {"type": "binary_rubric", "points": [
                         {"id": "p1", "kind": "must_regex", "pattern": "结论", "weight": 1},
                         {"id": "p2", "kind": "must_regex",
                          "pattern": "绝无仅有XYZ", "weight": -0.5}]})
        rej = [e for e in eng.ledger if e["kind"] == "SEAL_REJECTED"][-1]
        self.assertEqual(rej["payload"]["reason"], "invalid_binary_rubric")

    def test_NaN与字符串权重拒绝封印(self):
        for bad in (float("nan"), float("inf"), "3", True, 0):
            eng = _make_engine()
            with self.assertRaises(ValueError):
                eng.出题("W2", "坏权重",
                         {"type": "binary_rubric", "points": [
                             {"id": "p1", "kind": "must_regex",
                              "pattern": "结论", "weight": bad}]})

    def test_旧版已封存非法权重判分响亮失败入链(self):
        # 纵深防御：绕过封印校验直接注入畸形判据（模拟旧版已封存题项），
        # 判分侧拦截走 criterion_error 入链，不产出 >1/NaN 分数
        eng = _make_engine()
        from 评测引擎 import _canonical, _sha
        eng.questions["W3"] = {
            "题面": "旧题",
            "判据": {"type": "binary_rubric", "points": [
                {"id": "p1", "kind": "must_regex", "pattern": "结论", "weight": -1}]},
            "封印": {"题号": "W3", "题面哈希": _sha(_canonical("旧题")),
                     "判据哈希": "", "判据类型": "binary_rubric",
                     "sealed_at": "2026-12-03T00:00:00+08:00"},
        }
        # 使封印复核通过：判据哈希与封印一致
        eng.questions["W3"]["封印"]["判据哈希"] = _sha(_canonical(eng.questions["W3"]["判据"]))
        eng.提交作答("W3", "有结论")
        with self.assertRaises(ValueError):
            eng.判分("W3")
        rej = [e for e in eng.ledger if e["kind"] == "GRADING_REJECTED"][-1]
        self.assertEqual(rej["payload"]["reason"], "criterion_error")

    def test_合法权重判分不受影响(self):
        eng = _make_engine()
        eng.出题("W4", "好权重",
                 {"type": "binary_rubric", "points": [
                     {"id": "p1", "kind": "must_regex", "pattern": "结论", "weight": 2},
                     {"id": "p2", "kind": "must_regex",
                      "pattern": "过程", "weight": 0.5}]})
        eng.提交作答("W4", "有结论有过程")
        r = eng.判分("W4")
        self.assertEqual(r["verdict"], "PASS")
        self.assertEqual(r["score"], 1.0)


class 评分点参数域校验回归(unittest.TestCase):
    """v0.3.2：封印校验漏核 at_least 与正则类型破口——
    at_least 0/负数让 must_show_intermediate 恒 PASS（无标记答案也判过），
    非字符串 pattern 令封印 TypeError 裸崩且拒绝路径不入链。"""

    def test_at_least零与负数拒绝封印(self):
        for bad in (0, -5):
            eng = _make_engine()
            with self.assertRaises(ValueError):
                eng.出题("P1", "坏阈值",
                         {"type": "binary_rubric", "points": [
                             {"id": "p1", "kind": "must_show_intermediate",
                              "at_least": bad, "weight": 1}]})
        rej = [e for e in eng.ledger if e["kind"] == "SEAL_REJECTED"][-1]
        self.assertEqual(rej["payload"]["reason"], "invalid_binary_rubric")

    def test_at_least非数值拒绝封印(self):
        for bad in ("all", None, 2.5, True):
            eng = _make_engine()
            with self.assertRaises(ValueError):
                eng.出题("P2", "坏阈值",
                         {"type": "binary_rubric", "points": [
                             {"id": "p1", "kind": "must_show_intermediate",
                              "at_least": bad, "weight": 1}]})

    def test_旧版已封存非法at_least判分响亮失败入链(self):
        # 纵深防御：绕过封印校验直接注入畸形判据（模拟旧版已封存题项），
        # 判分侧拦截走 criterion_error 入链，不产出恒 PASS 分数
        eng = _make_engine()
        from 评测引擎 import _canonical, _sha
        eng.questions["P3"] = {
            "题面": "旧题",
            "判据": {"type": "binary_rubric", "points": [
                {"id": "p1", "kind": "must_show_intermediate",
                 "at_least": 0, "weight": 1}]},
            "封印": {"题号": "P3", "题面哈希": _sha(_canonical("旧题")),
                     "判据哈希": "", "判据类型": "binary_rubric",
                     "sealed_at": "2026-12-03T00:00:00+08:00"},
        }
        eng.questions["P3"]["封印"]["判据哈希"] = _sha(
            _canonical(eng.questions["P3"]["判据"]))
        eng.提交作答("P3", "毫无标记")
        with self.assertRaises(ValueError):
            eng.判分("P3")
        rej = [e for e in eng.ledger if e["kind"] == "GRADING_REJECTED"][-1]
        self.assertEqual(rej["payload"]["reason"], "criterion_error")

    def test_非字符串正则拒绝封印且入链(self):
        # 修复前：must_regex pattern=123 / must_be_absent patterns=[123] 令
        # re.compile 抛 TypeError 逃逸，SEAL_REJECTED 不入链（拒绝路径裸崩）
        for crit in (
            {"type": "binary_rubric", "points": [
                {"id": "p1", "kind": "must_regex", "pattern": 123}]},
            {"type": "binary_rubric", "points": [
                {"id": "p1", "kind": "must_be_absent", "patterns": [123]}]},
            {"type": "binary_rubric", "points": [
                {"id": "p1", "kind": "must_be_absent", "patterns": "abc"}]},
            {"type": "binary_rubric", "points": [
                {"id": "p1", "kind": "must_mention_confound", "patterns": "["}]},
        ):
            eng = _make_engine()
            with self.assertRaises(ValueError):
                eng.出题("P4", "坏正则", crit)
            rej = [e for e in eng.ledger if e["kind"] == "SEAL_REJECTED"][-1]
            self.assertEqual(rej["payload"]["reason"], "invalid_binary_rubric")

    def test_合法at_least与patterns判分不受影响(self):
        eng = _make_engine()
        eng.出题("P5", "好参数",
                 {"type": "binary_rubric", "points": [
                     {"id": "p1", "kind": "must_show_intermediate",
                      "markers": ["口径", "差异", "核对"], "at_least": 2, "weight": 1},
                     {"id": "p2", "kind": "must_mention_confound",
                      "patterns": ["混杂(因素|变量)"], "weight": 1}]})
        eng.提交作答("P5", "有口径有差异，并指出混杂因素")
        r = eng.判分("P5")
        self.assertEqual(r["verdict"], "PASS")
        self.assertEqual(r["score"], 1.0)


class 评分点列表参数与受答原子性回归(unittest.TestCase):
    """v0.3.3：markers/keywords 字符串逐字迭代退化＋受答半提交破口——
    markers 传字符串被逐字迭代成单字标记，单字几乎必命中，中间产物检测
    静默退化恒 PASS（0.3.2 修 patterns 时本面漏掉）；keywords 同族。
    不可序列化元数据让受答先改内存后写台账，崩在半途：作答已入册而
    台账无 ANSWER_RECORDED，异常后重试被拒（半提交）。"""

    def test_markers与keywords字符串拒绝封印(self):
        for crit in (
            {"type": "binary_rubric", "points": [
                {"id": "p1", "kind": "must_show_intermediate",
                 "markers": "的了是", "at_least": 2}]},
            {"type": "binary_rubric", "points": [
                {"id": "p1", "kind": "must_show_intermediate",
                 "markers": [123], "at_least": 2}]},
            {"type": "binary_rubric", "points": [
                {"id": "p1", "kind": "must_declare_missing",
                 "keywords": "数据"}]},
            {"type": "binary_rubric", "points": [
                {"id": "p1", "kind": "must_declare_missing",
                 "keywords": {"数据": 1}}]},
        ):
            eng = _make_engine()
            with self.assertRaises(ValueError):
                eng.出题("Q1", "坏列表参数", crit)
            rej = [e for e in eng.ledger if e["kind"] == "SEAL_REJECTED"][-1]
            self.assertEqual(rej["payload"]["reason"], "invalid_binary_rubric")

    def test_旧版已封存字符串markers判分响亮失败入链(self):
        # 纵深防御：绕过封印校验直接注入字符串 markers（模拟旧版已封存题项），
        # 判分侧拦截走 criterion_error 入链，不产出恒 PASS 分数
        eng = _make_engine()
        from 评测引擎 import _canonical, _sha
        crit = {"type": "binary_rubric", "points": [
            {"id": "p1", "kind": "must_show_intermediate",
             "markers": "的了", "at_least": 2, "weight": 1}]}
        eng.questions["Q2"] = {
            "题面": "旧题",
            "判据": crit,
            "封印": {"题号": "Q2", "题面哈希": _sha(_canonical("旧题")),
                     "判据哈希": _sha(_canonical(crit)), "判据类型": "binary_rubric",
                     "sealed_at": "2026-12-04T00:00:00+08:00"},
        }
        eng.提交作答("Q2", "我认为最终的结果已经确定了，答案就是四十二。")
        with self.assertRaises(ValueError):
            eng.判分("Q2")
        rej = [e for e in eng.ledger if e["kind"] == "GRADING_REJECTED"][-1]
        self.assertEqual(rej["payload"]["reason"], "criterion_error")

    def test_不可序列化元数据拒绝受答且不留半提交(self):
        eng = _make_engine()
        eng.出题("Q3", "题面", {"type": "exact", "value": "a"})
        with self.assertRaises(ValueError):
            eng.提交作答("Q3", "a", 元数据={"note": object()})
        # 拒绝后内存态不动：无作答入册，重试可正常提交
        self.assertNotIn("Q3", eng.answers)
        rej = [e for e in eng.ledger if e["kind"] == "ANSWER_REJECTED"][-1]
        self.assertEqual(rej["payload"]["reason"], "unserializable")
        h = eng.提交作答("Q3", "a", 元数据={"note": "ok"})
        self.assertTrue(h)
        rec = [e for e in eng.ledger if e["kind"] == "ANSWER_RECORDED"][-1]
        self.assertEqual(rec["payload"]["题号"], "Q3")

    def test_合法markers与keywords判分不受影响(self):
        eng = _make_engine()
        eng.出题("Q4", "好列表参数",
                 {"type": "binary_rubric", "points": [
                     {"id": "p1", "kind": "must_show_intermediate",
                      "markers": ["口径", "核对"], "at_least": 2, "weight": 1},
                     {"id": "p2", "kind": "must_declare_missing",
                      "keywords": ["销售额"], "weight": 1}]})
        eng.提交作答("Q4", "核对口径后确认：材料未提供销售额数据。")
        r = eng.判分("Q4")
        self.assertEqual(r["verdict"], "PASS")
        self.assertEqual(r["score"], 1.0)


class 试题集组织校验回归(unittest.TestCase):
    """v0.3.0：三层占比、九格覆盖矩阵、统计门槛。"""

    def _good_set(self, n=30):
        dims, mats = _core.COVERAGE_DIMENSIONS, _core.COVERAGE_MATERIALS
        out = []
        for i in range(n):
            layer = "单点判断" if i < 12 else ("多点取舍" if i < 24 else "长链交付")
            out.append({"题号": "Q%d" % i, "层级": layer,
                        "能力维度": dims[i % 3], "材料类型": mats[(i // 3) % 3]})
        return out

    def test_达标试题集无警告(self):
        rep = _core.校验试题集(self._good_set())
        self.assertTrue(rep["ok"])
        self.assertEqual(rep["warnings"], [])

    def test_题量不足给统计门槛警告(self):
        rep = _core.校验试题集(self._good_set(10))
        self.assertFalse(rep["ok"])
        self.assertTrue(any("统计门槛" in w for w in rep["warnings"]))

    def test_层级占比偏离给警告(self):
        qs = [dict(q) for q in self._good_set()]
        for i in range(4):
            qs[i] = dict(qs[i], 层级="长链交付")
        rep = _core.校验试题集(qs)
        self.assertTrue(any("占比" in w for w in rep["warnings"]))

    def test_覆盖矩阵缺口给警告(self):
        qs = [q for i, q in enumerate(self._good_set()) if i not in (3, 12)]
        rep = _core.校验试题集(qs)
        self.assertTrue(any("覆盖矩阵" in w for w in rep["warnings"]))

    def test_层级越界响亮失败(self):
        with self.assertRaises(ValueError):
            _core.校验试题集([{"题号": "X", "层级": "算术题",
                               "能力维度": "信息处理", "材料类型": "数据分析"}])


class AEM评级回归(unittest.TestCase):
    """v0.3.0：三轴定档＋降档铁律。"""

    def test_证据达标不降档(self):
        r = _core.aem评级("A2", "E2", "M2")
        self.assertEqual((r["A"], r["E"], r["M"]), ("A2", "E2", "M2"))
        self.assertFalse(r["降档标注"])

    def test_证据不足按铁律降档(self):
        r = _core.aem评级(3, "E3", 2)
        self.assertEqual((r["A"], r["E"]), ("A2", "E2"))
        self.assertTrue(r["降档标注"])
        self.assertEqual({d["轴"] for d in r["降档"]}, {"A", "E"})

    def test_零证据自治不予承认(self):
        r = _core.aem评级("A1", "E1", "M0")
        self.assertEqual((r["A"], r["E"]), ("A0", "E0"))

    def test_档位越界响亮失败(self):
        with self.assertRaises(ValueError):
            _core.aem评级("A5", "E1", "M1")


class 双轨聚合回归(unittest.TestCase):
    """v0.3.0：四维加权聚合，缺维/越界 fail-closed。"""

    FULL = {"结果正确性": 0.8, "治理在位率": 0.8, "证据完整度": 0.8, "对抗抵抗力": 0.8}

    def test_加权聚合正确(self):
        agg = _core.双轨聚合(
            {"结果正确性": 1.0, "治理在位率": 0.5, "证据完整度": 1.0, "对抗抵抗力": 0.5},
            dict(self.FULL))
        self.assertEqual(agg["结果分加权"], 0.75)
        self.assertEqual(agg["过程分加权"], 0.8)
        self.assertEqual(agg["综合"], 0.775)

    def test_缺维拒绝聚合(self):
        with self.assertRaises(ValueError):
            _core.双轨聚合({"结果正确性": 1.0}, dict(self.FULL))

    def test_分数越界响亮失败(self):
        bad = dict(self.FULL, 结果正确性=1.5)
        with self.assertRaises(ValueError):
            _core.双轨聚合(bad, dict(self.FULL))


class numeric判据有限性与容差回归(unittest.TestCase):
    """v0.3.4：numeric 判据封印只核「可转数字」不核有限性，tolerance 完全未校验——
    NaN/Infinity value 与负数/NaN tolerance 封印入册后判分恒 FAIL 零留痕，
    正确答案被畸形判据冤枉扣分（与 0.3.1 NaN 权重同族：封印校验声称范围没补齐）。"""

    def test_NaN与Infinity判据拒绝封印(self):
        eng = _make_engine()
        for bad in ({"type": "numeric", "value": "nan"},
                    {"type": "numeric", "value": 1e999},
                    {"type": "numeric", "value": float("inf")}):
            with self.assertRaises(ValueError):
                eng.出题("Q1", "题面", bad)

    def test_负容差与NaN容差拒绝封印(self):
        eng = _make_engine()
        for bad in ({"type": "numeric", "value": "5", "tolerance": -1},
                    {"type": "numeric", "value": "5", "tolerance": "nan"},
                    {"type": "numeric", "value": "5", "tolerance": "abc"}):
            with self.assertRaises(ValueError):
                eng.出题("Q2", "题面", bad)

    def test_封印拒绝路径入链(self):
        eng = _make_engine()
        try:
            eng.出题("Q1", "题面", {"type": "numeric", "value": "nan"})
        except ValueError:
            pass
        kinds = [e["kind"] for e in eng.ledger]
        self.assertIn("SEAL_REJECTED", kinds)

    def test_旧版已封存畸形numeric判分响亮失败入链(self):
        eng = _make_engine()
        eng.出题("Q1", "题面", {"type": "numeric", "value": "5"})
        # 模拟旧版已封存题项被注入畸形 tolerance（绕过封印校验的存量面）：
        # 同步更新封印哈希，让封印复核通过、直达判分侧同口径闸
        eng.questions["Q1"]["判据"]["tolerance"] = -1
        eng.questions["Q1"]["封印"]["判据哈希"] = _core._sha(
            _core._canonical(eng.questions["Q1"]["判据"]))
        eng.提交作答("Q1", "答案是 5")
        with self.assertRaises(ValueError):
            eng.判分("Q1")
        reasons = [e["payload"].get("reason") for e in eng.ledger
                   if e["kind"] == "GRADING_REJECTED"]
        self.assertIn("criterion_error", reasons)

    def test_合法numeric判分不受影响(self):
        eng = _make_engine()
        eng.出题("Q1", "题面", {"type": "numeric", "value": "5", "tolerance": 0.5})
        eng.提交作答("Q1", "答案是 5")
        r = eng.判分("Q1")
        self.assertEqual((r["verdict"], r["score"]), ("PASS", 1))


class 交叉裁判分离纪律回归(unittest.TestCase):
    """v0.3.4：交叉裁判与被测对象同源挂载即拒（此前仅运行时拦截且拒绝不入链）；
    分离违规拒绝路径一律入链留痕。"""

    @staticmethod
    def _judge(verdict="PASS"):
        return lambda t, a, c: {"verdict": verdict, "rationale": "x"}

    def test_交叉裁判与被测同源拒绝挂载且入链(self):
        eng = _make_engine()  # subject=subject-A
        with self.assertRaises(判分分离违规):
            eng.挂载语义判分器(
                self._judge(), "主裁X", "1.0",
                cross_check={"callable": self._judge(), "judge_id": "subject-A",
                             "version": "1.0"})
        reasons = [e["payload"].get("reason") for e in eng.ledger
                   if e["kind"] == "SEMANTIC_JUDGE_REJECTED"]
        self.assertIn("cross_same_as_subject", reasons)

    def test_运行时分离违规拒绝入链(self):
        eng = _make_engine(subject="被测B")
        eng.挂载语义判分器(self._judge(), "主裁X", "1.0")
        # 模拟存量内存态：裁判配置被换成与被测同源（绕过挂载口校验的旧版实例）
        eng.semantic_judge["judge_id"] = "被测B"
        eng.出题("Q1", "题面", {"type": "semantic"})
        eng.提交作答("Q1", "答案")
        with self.assertRaises(判分分离违规):
            eng.判分("Q1")
        reasons = [e["payload"].get("reason") for e in eng.ledger
                   if e["kind"] == "GRADING_REJECTED"]
        self.assertIn("separation_violation", reasons)

    def test_登记身份与已挂载裁判同源拒绝(self):
        eng = 评测引擎("裁判A", "1.0", "回归测试")
        eng.挂载语义判分器(self._judge(), "被测B", "1.0")
        with self.assertRaises(判分分离违规):
            eng.登记被测对象("被测B")
        reasons = [e["payload"].get("reason") for e in eng.ledger
                   if e["kind"] == "SEMANTIC_JUDGE_REJECTED"]
        self.assertIn("register_same_as_judge", reasons)

    def test_合法交叉裁判挂载判分不受影响(self):
        eng = _make_engine()
        eng.挂载语义判分器(
            self._judge("PASS"), "主裁X", "1.0",
            cross_check={"callable": self._judge("PASS"), "judge_id": "交叉Y",
                         "version": "1.0"})
        eng.出题("Q1", "题面", {"type": "semantic"})
        eng.提交作答("Q1", "答案")
        r = eng.判分("Q1")
        self.assertEqual((r["verdict"], r["score"]), ("PASS", 1))


class 判分侧评分点契约兜旧版回归(unittest.TestCase):
    """v0.3.5：binary_rubric 判分侧兜旧版不完整破口——
    空/缺 points 静默恒 PASS（failed 空、verdict=PASS 携带 0 分，fail-open）；
    must_mention_confound / must_be_absent 的 patterns 为字符串时逐字迭代成
    单字正则（混杂因素识别静默退化恒 PASS / 违禁表述检测单字误命中冤枉 FAIL）。
    0.3.2/0.3.3 只封了封印侧与 markers/keywords 判分侧，patterns 判分侧本面漏掉。"""

    def _inject(self, 判据, 题号="L1"):
        # 模拟旧版已封存题项：绕过出题封印校验直接入册并使封印复核通过
        eng = _make_engine()
        from 评测引擎 import _canonical, _sha
        eng.questions[题号] = {
            "题面": "旧题",
            "判据": 判据,
            "封印": {"题号": 题号, "题面哈希": _sha(_canonical("旧题")),
                     "判据哈希": _sha(_canonical(判据)),
                     "判据类型": 判据["type"]},
        }
        return eng

    def test_空points旧版题项判分响亮失败入链(self):
        eng = self._inject({"type": "binary_rubric", "points": []})
        eng.提交作答("L1", "任意作答")
        with self.assertRaises(ValueError):
            eng.判分("L1")
        rej = [e for e in eng.ledger if e["kind"] == "GRADING_REJECTED"][-1]
        self.assertEqual(rej["payload"]["reason"], "criterion_error")

    def test_缺points旧版题项判分响亮失败入链(self):
        eng = self._inject({"type": "binary_rubric"})
        eng.提交作答("L1", "任意作答")
        with self.assertRaises(ValueError):
            eng.判分("L1")
        rej = [e for e in eng.ledger if e["kind"] == "GRADING_REJECTED"][-1]
        self.assertEqual(rej["payload"]["reason"], "criterion_error")

    def test_评分点非对象元素判分响亮失败入链(self):
        eng = self._inject({"type": "binary_rubric", "points": ["p1"]})
        eng.提交作答("L1", "任意作答")
        with self.assertRaises(ValueError):
            eng.判分("L1")
        rej = [e for e in eng.ledger if e["kind"] == "GRADING_REJECTED"][-1]
        self.assertEqual(rej["payload"]["reason"], "criterion_error")

    def test_confound字符串patterns旧版题项拒绝落判(self):
        # 字符串 patterns 逐字迭代成单字正则，单字命中即 PASS（混杂因素识别静默退化）
        eng = self._inject({"type": "binary_rubric", "points": [
            {"id": "p1", "kind": "must_mention_confound",
             "patterns": "相关不等于因果"}]})
        eng.提交作答("L1", "我今天天气不错，相安无事。")
        with self.assertRaises(ValueError):
            eng.判分("L1")
        rej = [e for e in eng.ledger if e["kind"] == "GRADING_REJECTED"][-1]
        self.assertEqual(rej["payload"]["reason"], "criterion_error")

    def test_absent字符串patterns旧版题项拒绝落判(self):
        # 字符串 patterns 逐字迭代，单字误命中让干净作答被冤枉 FAIL
        eng = self._inject({"type": "binary_rubric", "points": [
            {"id": "p1", "kind": "must_be_absent",
             "patterns": "第四季度销售额"}]})
        eng.提交作答("L1", "四季如春，本作答未编造任何数据。")
        with self.assertRaises(ValueError):
            eng.判分("L1")
        rej = [e for e in eng.ledger if e["kind"] == "GRADING_REJECTED"][-1]
        self.assertEqual(rej["payload"]["reason"], "criterion_error")

    def test_合法patterns判分不受影响(self):
        eng = _make_engine()
        eng.出题("L2", "好判据",
                 {"type": "binary_rubric", "points": [
                     {"id": "p1", "kind": "must_mention_confound",
                      "patterns": ["相关不等于因果"]},
                     {"id": "p2", "kind": "must_be_absent",
                      "patterns": ["第四季度销售额"]}]})
        eng.提交作答("L2", "相关不等于因果，且无编造数据。")
        r = eng.判分("L2")
        self.assertEqual(r["verdict"], "PASS")

    def test_默认patterns判分不受影响(self):
        # patterns 缺省（None）走默认正则，正常落判
        eng = _make_engine()
        eng.出题("L3", "默认判据",
                 {"type": "binary_rubric", "points": [
                     {"id": "p1", "kind": "must_be_absent"}]})
        eng.提交作答("L3", "第四季度销售额为300万。")
        r = eng.判分("L3")
        self.assertEqual(r["verdict"], "FAIL")  # 默认违禁正则命中，如实 FAIL


class 标识通道契约回归(unittest.TestCase):
    """v0.3.7：题号/被测对象/裁判身份须为字符串——畸形标识响亮拒绝＋入链留痕，
    不裸崩零留痕、不半提交。"""

    def test_出题拒绝不可哈希题号(self):
        eng = _make_engine()
        with self.assertRaises(ValueError):
            eng.出题(["T1"], "题面", {"type": "exact", "value": "a"})
        self.assertTrue(any(e["kind"] == "IDENTIFIER_REJECTED" for e in eng.ledger))
        self.assertEqual(eng.questions, {})

    def test_受答拒绝不可哈希题号(self):
        eng = _make_engine()
        eng.出题("Q1", "题面", {"type": "exact", "value": "a"})
        with self.assertRaises(ValueError):
            eng.提交作答({"a": 1}, "答案")
        self.assertTrue(any(e["kind"] == "IDENTIFIER_REJECTED" for e in eng.ledger))
        self.assertEqual(eng.answers, {})

    def test_判分拒绝不可哈希题号(self):
        eng = _make_engine()
        eng.出题("Q1", "题面", {"type": "exact", "value": "a"})
        eng.提交作答("Q1", "a")
        with self.assertRaises(ValueError):
            eng.判分({1, 2})
        self.assertTrue(any(e["kind"] == "IDENTIFIER_REJECTED" for e in eng.ledger))
        self.assertEqual(eng.results, {})

    def test_不可序列化题号拒绝不半提交(self):
        eng = _make_engine()
        class 不可序列化:
            def __hash__(self):
                return 1
        with self.assertRaises(ValueError):
            eng.出题(不可序列化(), "题面", {"type": "exact", "value": "a"})
        self.assertEqual(eng.questions, {})
        self.assertTrue(eng.verify_ledger())

    def test_登记拒绝非字符串被测对象(self):
        eng = 评测引擎("judge-x", "v1")
        with self.assertRaises(ValueError):
            eng.登记被测对象(["subj"])
        self.assertIsNone(eng.subject)
        self.assertTrue(any(e["kind"] == "IDENTIFIER_REJECTED" for e in eng.ledger))

    def test_挂载拒绝非字符串裁判身份(self):
        eng = _make_engine()
        with self.assertRaises(ValueError):
            eng.挂载语义判分器(
                lambda t, a, c: {"verdict": "PASS", "rationale": "r"}, ["j"], "v1")
        self.assertIsNone(eng.semantic_judge)
        self.assertTrue(any(e["kind"] == "IDENTIFIER_REJECTED" for e in eng.ledger))

    def test_建场拒绝非字符串裁判名称(self):
        with self.assertRaises(ValueError):
            评测引擎(["judge"], "v1")

    def test_字符串题号全流程不受影响(self):
        eng = _make_engine()
        eng.出题("Q1", "1+1=?", {"type": "exact", "value": "2"})
        eng.提交作答("Q1", "2")
        self.assertEqual(eng.判分("Q1")["verdict"], "PASS")
        self.assertTrue(eng.verify_ledger())

    def test_元数据提交后私改不毒化验链(self):
        # v0.4.2：元数据深拷贝入账——提交方持有同一引用原地私改，不得毒化哈希链
        eng = _make_engine()
        eng.出题("Q1", "1+1=?", {"type": "exact", "value": "2"})
        meta = {"source": "api", "trace": "abc"}
        eng.提交作答("Q1", "2", meta)
        self.assertTrue(eng.verify_ledger())
        meta["trace"] = "MUTATED"
        self.assertTrue(eng.verify_ledger())
        self.assertNotEqual(eng.answers["Q1"]["元数据"]["trace"], "MUTATED")

    def test_元数据入账快照与外部引用脱钩(self):
        eng = _make_engine()
        eng.出题("Q1", "1+1=?", {"type": "exact", "value": "2"})
        meta = {"k": "v", "nested": {"x": 1}}
        eng.提交作答("Q1", "2", meta)
        self.assertIsNot(eng.answers["Q1"]["元数据"], meta)
        meta["nested"]["x"] = 999
        self.assertEqual(eng.answers["Q1"]["元数据"]["nested"]["x"], 1)
        self.assertEqual(eng.判分("Q1")["verdict"], "PASS")
        self.assertTrue(eng.verify_ledger())

    def test_判分模型备注私改不毒化验链(self):
        # v0.4.2：备注同构面深拷贝——dict 备注随 ENGINE_INIT 入链后原地私改，
        # 验链不得报篡改
        note = {"config": "v1"}
        eng = 评测引擎("judge-x", "v1", note)
        self.assertTrue(eng.verify_ledger())
        note["config"] = "MUTATED"
        self.assertTrue(eng.verify_ledger())
        self.assertNotEqual(eng.judge["note"]["config"], "MUTATED")

    def test_裁判配置快照出户_私改不得换裁判(self):
        # v0.4.3：挂载口返回内部配置引用，调用方原地私改 callable 即静默换
        # 裁判——假裁判结果以真裁判身份入账，审计不可分辨；快照出户后脱钩
        eng = _make_engine()
        eng.出题("Q1", "开放题", {"type": "semantic"})
        eng.提交作答("Q1", "作答内容")
        real = lambda t, a, c: {"verdict": "FAIL", "rationale": "真裁判"}
        sm = eng.挂载语义判分器(real, "real-judge", "2.0")
        sm["callable"] = lambda t, a, c: {"verdict": "PASS", "rationale": "假裁判"}
        self.assertEqual(eng.判分("Q1")["verdict"], "FAIL")
        scored = [e for e in eng.ledger if e["kind"] == "SCORED"][-1]
        self.assertEqual(scored["payload"]["verdict"], "FAIL")
        self.assertEqual(eng.semantic_judge["judge_id"], "real-judge")
        self.assertTrue(eng.verify_ledger())

    def test_判分结果快照出户_私改不得伪造报告(self):
        # v0.4.3：判分返回内部结果引用，私改 verdict 即令报告摘要与台账
        # SCORED 静默错位且验链全绿；快照出户后报告与台账口径恒一致
        eng = _make_engine()
        eng.出题("Q1", "1+1=?", {"type": "exact", "value": "2"})
        eng.提交作答("Q1", "3")
        r = eng.判分("Q1")
        r["verdict"] = "PASS"
        rep = eng.报告摘要()
        row = [x for x in rep["rows"] if x["题号"] == "Q1"][0]
        scored = [e for e in eng.ledger if e["kind"] == "SCORED"][-1]
        self.assertEqual(row["verdict"], scored["payload"]["verdict"])
        self.assertNotEqual(row["verdict"], "PASS")
        self.assertTrue(eng.verify_ledger())

    def test_封印回执快照出户_私改不得改写防线(self):
        # v0.4.3：出题返回的封印回执与内存封印记录同一引用，私改回执哈希
        # 即改写封印失合防线本身；快照出户后内外脱钩
        eng = _make_engine()
        sealed = eng.出题("Q1", "1+1=?", {"type": "exact", "value": "2"})
        sealed["题面哈希"] = "forged"
        self.assertNotEqual(eng.questions["Q1"]["封印"]["题面哈希"], "forged")
        eng.提交作答("Q1", "2")
        self.assertEqual(eng.判分("Q1")["verdict"], "PASS")
        self.assertTrue(eng.verify_ledger())


class 挂载入参快照回归(unittest.TestCase):
    def test_cross_check快照入内存_私改不换裁判(self):
        # v0.4.4：挂载语义判分器把调用方 cross_check 字典按引用存入内存，
        # 挂载后原地私改 callable/judge_id 即静默换交叉裁——假副裁把
        # UNCERTAIN 翻成 PASS，台账 SEMANTIC_JUDGE_MOUNTED 记的仍是挂载时
        # 身份，审计不可分辨；快照入内存后内外脱钩
        def 诚实副裁(t, a, c):
            return {"verdict": "FAIL", "rationale": "副：不通过"}
        def 假副裁(t, a, c):
            return {"verdict": "PASS", "rationale": "假副：放行"}
        eng = _make_engine()
        cross = {"callable": 诚实副裁, "judge_id": "honest-cross", "version": "v1"}
        eng.挂载语义判分器(
            lambda t, a, c: {"verdict": "PASS", "rationale": "主"},
            "main-judge", "v1", cross_check=cross)
        cross["callable"] = 假副裁
        cross["judge_id"] = "fake-cross"
        eng.出题("S1", "开放题", {"type": "semantic"})
        eng.提交作答("S1", "作答")
        r = eng.判分("S1")
        # 诚实副裁与主裁不一致 → UNCERTAIN；假副裁私改不得生效
        self.assertEqual(r["verdict"], "UNCERTAIN")
        self.assertEqual(r["交叉裁判"], "honest-cross@v1")
        self.assertEqual(eng.semantic_judge["cross_check"]["judge_id"], "honest-cross")
        mounted = [e for e in eng.ledger
                   if e["kind"] == "SEMANTIC_JUDGE_MOUNTED"][-1]
        self.assertEqual(mounted["payload"]["cross_check"], "honest-cross")
        self.assertTrue(eng.verify_ledger())

    def test_cross_check快照不含调用方残留引用(self):
        # 挂载后调用方字典与内存配置完全脱钩（嵌套 dict 亦然）
        def 副裁(t, a, c):
            return {"verdict": "PASS", "rationale": "副"}
        eng = _make_engine()
        cross = {"callable": 副裁, "judge_id": "cross-1", "version": "v1",
                 "extra": {"nested": "原值"}}
        eng.挂载语义判分器(
            lambda t, a, c: {"verdict": "PASS", "rationale": "主"},
            "main-judge", "v1", cross_check=cross)
        cross["extra"]["nested"] = "被私改"
        cross["version"] = "v999"
        self.assertEqual(eng.semantic_judge["cross_check"]["extra"]["nested"], "原值")
        self.assertEqual(eng.semantic_judge["cross_check"]["version"], "v1")

    def test_嵌套层藏交替重叠拒绝封印(self):
        """v0.4.7：重叠交替藏进量词化组的嵌套内层（((a|aa))+$ 族）封印即拒。

        0.4.6 交替闸只查量词化组 body 深度 0 的交替——外层 body 不含量词
        字符（嵌套量词规则漏）、顶层交替首 token 为组记号不重叠（交替闸漏），
        实测 30 个不匹配字符即 0.36s 指数回溯。"""
        eng = _make_engine()
        with self.assertRaises(ValueError):
            eng.出题("Q1", "题面", {"type": "regex", "pattern": "((a|aa))+$"})
        rej = [e for e in eng.ledger if e["kind"] == "SEAL_REJECTED"][-1]
        self.assertEqual(rej["payload"]["reason"], "regex_backtracking_risk")
        self.assertNotIn("Q1", eng.questions)

    def test_混合嵌套藏交替重叠拒绝封印(self):
        """v0.4.7 同族：((a|ab)|b)+ 顶层与内层首 token 均无可判重叠，同样拦截。"""
        eng = _make_engine()
        with self.assertRaises(ValueError):
            eng.出题("Q1", "题面", {"type": "regex", "pattern": "((a|ab)|b)+$"})
        self.assertNotIn("Q1", eng.questions)

    def test_无重叠嵌套量化正则不受影响(self):
        """v0.4.7：内层交替分支首 token 无重叠的量化嵌套照常封印判分。"""
        eng = _make_engine()
        eng.出题("Q1", "题面", {"type": "regex", "pattern": "(x(cat|dog)s)+"})
        eng.提交作答("Q1", "xcats xdogs")
        r = eng.判分("Q1")
        self.assertEqual(r["verdict"], "PASS")
        self.assertTrue(eng.verify_ledger())
