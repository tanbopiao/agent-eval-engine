#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MCP 壳层回归测试（v0.3.9：重置型操作零回传）。

覆盖：new_engine 在场重开的显式回传与入链留痕——
  1. 首建零噪音（无 replaced 键）；
  2. 在场重开回传 replaced=true＋旧场摘要（根印/条数/进度可对印）；
  3. 新场台账入链 FIELD_REPLACED 且验链通过；
  4. 旧场根印与回传摘要一致（重置证据可追溯）。

运行：python3 -m unittest discover -s tests -t .   （仓库根目录下）
"""
import importlib.util
import json
import os
import unittest

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SPEC = importlib.util.spec_from_file_location(
    "eval_mcp_shell", os.path.join(_REPO, "mcp_server.py"))
mcp_server = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(mcp_server)


def _build_field(qid="Q1"):
    mcp_server.new_engine("裁判A", "v1")
    mcp_server.register_subject("选手X")
    mcp_server.seal_question(qid, "1+1?", {"type": "exact", "value": "2"})
    mcp_server.submit_answer(qid, "2")


class 重置回传回归(unittest.TestCase):
    def tearDown(self):
        mcp_server._engine = None

    def test_首建零噪音(self):
        out = json.loads(mcp_server.new_engine("裁判A", "v1"))
        self.assertTrue(out["ok"])
        self.assertNotIn("replaced", out)
        self.assertNotIn("previous", out)

    def test_在场重开显式回传旧场摘要(self):
        _build_field()
        old = mcp_server._engine
        old_root = old.报告根印()
        out = json.loads(mcp_server.new_engine("裁判B", "v1"))
        self.assertTrue(out.get("replaced"))
        prev = out["previous"]
        self.assertEqual(prev["root_seal"], old_root)
        self.assertEqual(prev["ledger_entries"], 4)   # INIT+登记+封印+作答
        self.assertEqual(prev["questions"], 1)
        self.assertEqual(prev["answers"], 1)
        self.assertEqual(prev["scored"], 0)
        self.assertEqual(prev["judge"], "裁判A@v1")

    def test_新场台账入链重置留痕且验链通过(self):
        _build_field()
        mcp_server.new_engine("裁判B", "v1")
        eng = mcp_server._engine
        kinds = [e["kind"] for e in eng.ledger]
        self.assertIn("FIELD_REPLACED", kinds)
        self.assertTrue(eng.verify_ledger())

    def test_重置留痕携带旧场根印可追溯(self):
        _build_field()
        old_root = mcp_server._engine.报告根印()
        mcp_server.new_engine("裁判B", "v1")
        eng = mcp_server._engine
        entry = [e for e in eng.ledger if e["kind"] == "FIELD_REPLACED"][0]
        self.assertEqual(entry["payload"]["previous"]["root_seal"], old_root)
        # 台账事件统计出口可见重置事件（读路径闭环）
        stats = eng.台账事件统计()
        self.assertIn("FIELD_REPLACED", json.dumps(stats, ensure_ascii=False))


if __name__ == "__main__":
    unittest.main()
