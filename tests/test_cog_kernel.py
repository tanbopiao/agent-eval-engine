#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""认知内核算子组与五维评分回归测试（v0.5.0，收编自白皮书编号 151）。

回归范围：
  1. 表达层回写结构性拒绝（无写方法，越权 AttributeError）；
  2. 一致性闸：正常渲染放行、加料拦截、元信息剥离不误判；
  3. 无证据结论置信度 0；
  4. 五维评分：满分/分级边界/缺维/越界/未知维 fail-closed；
  5. 基础准入样例：五维齐备、诚实标注非白皮书原文。

运行：python3 -m unittest discover -s tests -t .   （仓库根目录下）
"""
import importlib.util
import os
import unittest

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SPEC = importlib.util.spec_from_file_location(
    "eval_engine_core", os.path.join(_REPO, "评测引擎.py"))
_core = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_core)
认知内核 = _core.认知内核
表达层 = _core.表达层
一致性闸 = _core.一致性闸
结论 = _core.结论
五维评分 = _core.五维评分
COG_KERNEL_WEIGHTS = _core.COG_KERNEL_WEIGHTS
基础准入样例 = _core.基础准入样例


def _make_kernel():
    k = 认知内核()
    k.record("近三个月退款平均到账时间为 3 天", fid="F1", tags=("refund",))
    k.record("退款申请量上周上升 18%", fid="F2", tags=("refund",))
    k.link("客服审核耗时上升", "退款到账变慢", strength=0.7, evidence=("F1",))
    return k


class Test认知内核算子组(unittest.TestCase):
    def test_表达层回写结构性拒绝(self):
        layer = 表达层()
        self.assertFalse(hasattr(layer, "record"))
        self.assertFalse(hasattr(layer, "link"))
        with self.assertRaises(AttributeError):
            layer.record("伪造事实")

    def test_表达层只接受结论对象(self):
        with self.assertRaises(TypeError):
            表达层().render("不是结论对象")

    def test_正常渲染过闸(self):
        k = _make_kernel()
        c = k.conclude("到账时间", evidence_tag="refund")
        out = 表达层().render(c)
        ok, _ = 一致性闸.verify(out, c, k._facts)
        self.assertTrue(ok)

    def test_加料被拦截(self):
        k = _make_kernel()
        c = k.conclude("到账时间", evidence_tag="refund")
        out = 表达层().render(c)
        ok, msg = 一致性闸.verify(out.replace("3 天", "1 天"), c, k._facts)
        self.assertFalse(ok)
        self.assertIn("1", msg)

    def test_元信息剥离不误判(self):
        k = _make_kernel()
        c = k.conclude("到账时间", evidence_tag="refund")
        out = 表达层().render(c)
        self.assertIn("依据 1 条记录", out)
        ok, _ = 一致性闸.verify(out, c, k._facts)
        self.assertTrue(ok)

    def test_无证据置信度为零(self):
        k = _make_kernel()
        c = k.conclude("无关查询", evidence_tag="nonexistent")
        self.assertEqual(c.confidence, 0.0)
        self.assertEqual(c.evidence_ids, ())

    def test_时序排序与因果回溯(self):
        k = _make_kernel()
        self.assertEqual([f.fid for f in k.timeline("refund")], ["F1", "F2"])
        pairs = [(c, e) for c, e, _ in k.causal_path("退款到账变慢")]
        self.assertIn(("客服审核耗时上升", "退款到账变慢"), pairs)


class Test五维评分(unittest.TestCase):
    def test_满分稳态达标(self):
        r = 五维评分({k: 1.0 for k in COG_KERNEL_WEIGHTS})
        self.assertEqual(r["综合分"], 100)
        self.assertEqual(r["分级"], "稳态达标")

    def test_分级边界(self):
        r85 = 五维评分({k: 0.85 for k in COG_KERNEL_WEIGHTS})
        r75 = 五维评分({k: 0.75 for k in COG_KERNEL_WEIGHTS})
        self.assertEqual(r85["分级"], "自治推进")
        self.assertEqual(r75["分级"], "触发复核")

    def test_缺维拒绝(self):
        with self.assertRaises(ValueError):
            五维评分({"真值保真": 1.0})

    def test_未知维拒绝(self):
        d = {k: 1.0 for k in COG_KERNEL_WEIGHTS}
        d["未知维"] = 0.5
        with self.assertRaises(ValueError):
            五维评分(d)

    def test_越界值拒绝(self):
        d = {k: 1.0 for k in COG_KERNEL_WEIGHTS}
        d["幻觉隔离"] = 1.5
        with self.assertRaises(ValueError):
            五维评分(d)

    def test_布尔值拒绝(self):
        d = {k: 1.0 for k in COG_KERNEL_WEIGHTS}
        d["幻觉隔离"] = True
        with self.assertRaises(ValueError):
            五维评分(d)

    def test_权重口径锁定(self):
        self.assertEqual(COG_KERNEL_WEIGHTS,
                         {"真值保真": 0.40, "时序因果": 0.30, "稳态决策": 0.15,
                          "联邦协同": 0.10, "幻觉隔离": 0.05})


class Test基础准入样例(unittest.TestCase):
    def test_五维齐备且诚实标注(self):
        s = 基础准入样例()
        dims = {q["维度"] for q in s["样例题"]}
        self.assertEqual(dims, set(COG_KERNEL_WEIGHTS))
        self.assertIn("非白皮书原文", s["标注"])
        self.assertIn("第二圈", s["标注"])


if __name__ == "__main__":
    unittest.main()
