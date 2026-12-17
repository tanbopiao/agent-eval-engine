# Agent 自装手册（agent-setup）

给智能体/Agent 看的接入手册：按顺序执行以下步骤，即可完成 评测引擎 的安装、接入与验证，无需人工干预。

## 第 0 步 · 确认环境

- Python ≥ 3.8
- 可选：`pip` 可用（用于安装）

```bash
python3 --version
```

## 第 1 步 · 安装

```bash
pip install agent-eval-engine
```

或从源码运行（克隆本仓后进入目录即可）。

## 第 2 步 · 验证安装

按 `README.md` 的「快速开始」节运行演示；能正常输出即为接入成功。

## 第 3 步 · 接入使用

## 第 4 步 · 接入 MCP（可选，推荐）

把以下片段粘进客户端的 MCP 配置（如 `claude_desktop_config.json`）：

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

命令行一键注册（Claude Code）：

```bash
claude mcp add agent-eval-engine -- python3 -m mcp_server
```

## 常见问题

| 现象 | 处理 |
| --- | --- |
| 安装后找不到命令入口 | 确认 `python3` 在 PATH 中；或从源码运行 |
| 验证脚本报错 | 按报错信息检查依赖；组件本体零第三方依赖的仓直接重跑 |
