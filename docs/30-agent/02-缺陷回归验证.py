# -*- coding: utf-8 -*-
"""Agent Studio 缺陷修复验证脚本。

原则：
* 源文件只读，不修改。
* 所有测试写入都发生在工作区内的临时目录（TMP），测试结束清理。
* main.BACKUP_DIR 被重定向到 TMP，避免写到工作区外。
"""
import difflib
import importlib.util
import re
import shutil
import sys
from pathlib import Path

SRC = Path(r"E:\claudeProjects\agent-studio\backend\main.py")
BAK = Path(r"D:\AgentManageSystem\30-agent\引入-AgentStudio\backend-修复前备份\main.py")
TMP = Path(r"D:\AgentManageSystem\30-agent\引入-AgentStudio\_tmp_verify")

FAILS = []
PASSES = []


def check(name, cond, detail=""):
    if cond:
        PASSES.append(name)
        print(f"  [PASS] {name}")
    else:
        FAILS.append(f"{name} :: {detail}")
        print(f"  [FAIL] {name}  {detail}")


# ---------------------------------------------------------------- 1. 差异核对
print("=" * 72)
print("[1] 修复前备份 vs 修复后（只看增删行，n=0）")
print("=" * 72)
old = BAK.read_text(encoding="utf-8").splitlines()
new = SRC.read_text(encoding="utf-8").splitlines()
diff = list(difflib.unified_diff(old, new, "backup/main.py", "current/main.py", lineterm="", n=0))
adds = sum(1 for l in diff if l.startswith("+") and not l.startswith("+++"))
dels = sum(1 for l in diff if l.startswith("-") and not l.startswith("---"))
print(f"旧 {len(old)} 行 → 新 {len(new)} 行；+{adds} / -{dels}；差异块 {sum(1 for l in diff if l.startswith('@@'))} 个")
print("-" * 72)
for l in diff:
    if l.startswith(("+++", "---")):
        continue
    print(l)
print("-" * 72)

# ---------------------------------------------------------------- 载入模块
spec = importlib.util.spec_from_file_location("agentstudio_main", SRC)
main = importlib.util.module_from_spec(spec)
sys.modules["agentstudio_main"] = main
spec.loader.exec_module(main)
# pydantic v2 + from __future__ import annotations：非标准导入路径下需重建模型
# （正常 uvicorn 以 backend.main 导入时不会出现，仅影响本验证脚本）
for _m in ("SaveAgentReq", "DeleteAgentReq", "SaveSettingsReq", "PreviewReq",
           "ValidateReq", "ScanReq", "ImportReq"):
    getattr(main, _m).model_rebuild()

if TMP.exists():
    shutil.rmtree(TMP)
TMP.mkdir(parents=True)
main.BACKUP_DIR = TMP / "backups"

try:
    import yaml  # noqa
    HAVE_YAML = True
except Exception:
    HAVE_YAML = False
print(f"\nPyYAML 可用: {HAVE_YAML}")


def fm_yaml(text):
    """只解析 frontmatter 段。

    Claude Code 的 agent .md 是 '--- fm --- body' 结构，
    整篇交给 yaml.safe_load 会被当成多文档流而报错。
    """
    m = re.match(r"^---\r?\n(.*?)\r?\n---", text, re.S)
    return yaml.safe_load(m.group(1)) if m else None


# ================================================================ 0. 原有符号不得丢失
print("\n" + "=" * 72)
print("[0] 回归防线：原有常量/函数必须全部还在")
print("=" * 72)
for sym in ["PERMISSION_MODES", "EDITABLE_ENV_KEYS", "SECRET_ENV_KEYS",
            "KNOWN_FIELDS", "LIST_FIELDS", "SCALAR_FIELDS", "INT_FIELDS",
            "BOOL_FIELDS", "MODEL_ALIASES", "SKIP_DIRS", "ILLEGAL_FILENAME_CHARS"]:
    check(f"常量 {sym} 存在", hasattr(main, sym))
for fn in ["read_json", "write_json", "backup_file", "atomic_write", "yaml_scalar",
           "extract_blocks", "parse_frontmatter", "normalize_agent", "_as_list",
           "render_agent", "scope_agents_dir", "read_agent_file", "read_scope_agents",
           "discover_project_roots", "build_scope", "build_global_scope",
           "build_project_scope", "build_all_scopes", "global_agents_of",
           "collect_models", "read_user_settings", "mask_secret", "write_user_env",
           "validate_agent", "tool_config", "save_tool_config"]:
    check(f"函数 {fn} 存在", callable(getattr(main, fn, None)))
check("MODEL_ALIASES 含 opus[1m]", "opus[1m]" in main.MODEL_ALIASES, str(main.MODEL_ALIASES))
check("EDITABLE_ENV_KEYS 共 9 键", len(main.EDITABLE_ENV_KEYS) == 9, str(len(main.EDITABLE_ENV_KEYS)))
check("SECRET_ENV_KEYS 共 2 键", len(main.SECRET_ENV_KEYS) == 2, str(len(main.SECRET_ENV_KEYS)))
check("PERMISSION_MODES 共 7 值（与原文一致）", len(main.PERMISSION_MODES) == 7, str(len(main.PERMISSION_MODES)))
check("yaml_scalar 布尔渲染为 true", main.yaml_scalar(True) == "true", main.yaml_scalar(True))
check("yaml_scalar 整数渲染为数字", main.yaml_scalar(42) == "42", main.yaml_scalar(42))

# ================================================================ 1. 修复①：嵌套字段不丢
print("\n" + "=" * 72)
print("[1] 修复①：mcpServers / hooks 往返不丢")
print("=" * 72)
RAW_NESTED = """---
name: with-nested
description: "带嵌套配置的 agent"
model: kimi-k3.1-pro
tools: Read, Grep
mcpServers:
  my-server:
    command: npx
    args:
      - -y
      - my-mcp
hooks:
  PreToolUse:
    - matcher: Bash
      hooks:
        - type: command
          command: echo hi
---

这是 body 正文。
"""

fm, body, blocks = main.parse_frontmatter(RAW_NESTED)
agent = main.normalize_agent(fm, body, blocks)
out = main.render_agent(agent)

for frag in ["mcpServers:", "my-server:", "command: npx", "- -y", "- my-mcp",
             "hooks:", "PreToolUse:", "- matcher: Bash", "type: command", "command: echo hi"]:
    check(f"渲染结果保留片段 {frag!r}", frag in out, "缺失")

if HAVE_YAML:
    parsed = fm_yaml(out)
    check("输出 frontmatter 是合法 YAML", isinstance(parsed, dict))
    check("yaml 后 mcpServers 完整",
          isinstance(parsed.get("mcpServers"), dict)
          and parsed["mcpServers"].get("my-server", {}).get("command") == "npx",
          str(parsed.get("mcpServers")))
    check("yaml 后 hooks 完整",
          isinstance(parsed.get("hooks"), dict) and "PreToolUse" in parsed["hooks"],
          str(parsed.get("hooks")))
    check("yaml 后 description 正确（引号已去）",
          parsed.get("description") == "带嵌套配置的 agent", repr(parsed.get("description")))
    check("yaml 后 tools 为 Claude Code 的逗号分隔写法",
          parsed.get("tools") == "Read, Grep", repr(parsed.get("tools")))

fm2, body2, blocks2 = main.parse_frontmatter(out)
out2 = main.render_agent(main.normalize_agent(fm2, body2, blocks2))
check("二次往返内容一致（幂等）", out2 == out, "两次渲染结果不同")

# ================================================================ 2. 修复②：引号标量
print("\n" + "=" * 72)
print("[2] 修复②：带引号的标量值正确解析，不二次转义")
print("=" * 72)
RAW_Q = '---\nname: "worker"\ndescription: \'只读审查子 agent\'\nmodel: "kimi-k3.1-pro"\n---\n\nbody\n'
fmq, bodyq, bq = main.parse_frontmatter(RAW_Q)
agq = main.normalize_agent(fmq, bodyq, bq)
check("解析出的 name 不含引号", agq["name"] == "worker", repr(agq["name"]))
check("解析出的 description 不含引号", agq["description"] == "只读审查子 agent", repr(agq["description"]))
outq = main.render_agent(agq)
check("渲染结果不含二次转义", '\\"worker\\"' not in outq, outq.splitlines()[1:4])
check("渲染结果 name 为裸值", "name: worker" in outq, outq.splitlines()[1:4])
if HAVE_YAML:
    yq = fm_yaml(outq)
    check("yaml 后 name == worker", yq.get("name") == "worker", repr(yq.get("name")))
    check("yaml 后 description 正确", yq.get("description") == "只读审查子 agent", repr(yq.get("description")))

fmz, _, _ = main.parse_frontmatter('---\ndescription: ""\n---\n\nb\n')
check('description: "" 解析为空字符串（不是列表）', fmz.get("description") == "", repr(fmz.get("description")))

# 行内数组
fma, _, _ = main.parse_frontmatter('---\ntools: [Read, Write]\n---\n\nb\n')
check("行内数组 tools: [Read, Write] 解析为列表", fma.get("tools") == ["Read", "Write"], repr(fma.get("tools")))

# ================================================================ 3. 修复③：跨作用域同名
print("\n" + "=" * 72)
print("[3] 修复③：跨作用域同名遮蔽提示")
print("=" * 72)
ag = {"name": "worker", "description": "d", "body": "b"}
rep = main.validate_agent(ag, [], [], [{"name": "worker"}])
check("有全局同名 → 产生遮蔽警告",
      any("全局作用域已有同名" in w for w in rep["warnings"]), str(rep["warnings"]))
check("遮蔽提示是 warning 不是 error", rep["ok"] and not rep["errors"], str(rep))
rep2 = main.validate_agent(ag, [], [], [])
check("无全局同名 → 不产生该警告",
      not any("全局作用域已有同名" in w for w in rep2["warnings"]), str(rep2["warnings"]))

# ================================================================ 4. 修复④：文件名非法字符
print("\n" + "=" * 72)
print("[4] 修复④：name 含 Windows 非法文件名字符 → error")
print("=" * 72)
for bad in ['bad/name', 'bad\\name', 'bad"name', 'bad?name']:
    r = main.validate_agent({"name": bad, "description": "d", "body": "b"}, [], [])
    check(f"{bad!r} 被判为 error",
          any("Windows 文件名非法字符" in e for e in r["errors"]), str(r["errors"]))

# ================================================================ 5. 端到端：真实路由
print("\n" + "=" * 72)
print("[5] 端到端：save / import / delete 真实路由（工作区临时作用域内）")
print("=" * 72)
tmp_root = TMP / "proj"
agents_dir = tmp_root / ".claude" / "agents"
agents_dir.mkdir(parents=True, exist_ok=True)
GLOBAL_AGENT = {"name": "worker", "description": "全局的 worker", "body": "gb"}

scope_project = {
    "id": "p-tmp", "kind": "project", "label": "tmp", "root": str(tmp_root),
    "agentsDir": str(agents_dir), "settingsPath": str(tmp_root / ".claude" / "settings.json"),
    "mainModel": "", "baseUrl": "", "hasSettings": False, "agents": [],
}
scope_global = {
    "id": "global", "kind": "global", "label": "全局", "root": str(TMP),
    "agentsDir": str(TMP / "global-agents"), "settingsPath": str(TMP / "global-settings.json"),
    "mainModel": "", "baseUrl": "", "hasSettings": False, "agents": [GLOBAL_AGENT],
}
main.build_all_scopes = lambda roots: [scope_global, scope_project]

_fm, _body, _blocks = main.parse_frontmatter(RAW_NESTED)
payload = main.normalize_agent(_fm, _body, _blocks)
res = main.save_agent(main.SaveAgentReq(scopeId="p-tmp", agent=payload))
check("save 返回 ok", bool(res.get("ok")), str(res)[:200])
written = agents_dir / "with-nested.md"
check("目标文件已写入", written.exists(), str(written))
if written.exists():
    content = written.read_text(encoding="utf-8")
    check("写盘结果含 mcpServers", "mcpServers:" in content, content[:400])
    check("写盘结果含 hooks", "hooks:" in content, content[:400])
    if HAVE_YAML:
        y = fm_yaml(content)
        check("写盘结果 frontmatter 合法且 mcpServers 完整",
              isinstance(y.get("mcpServers"), dict) and "my-server" in y["mcpServers"], str(y.get("mcpServers")))
        check("写盘结果 frontmatter 合法且 hooks 完整",
              isinstance(y.get("hooks"), dict) and "PreToolUse" in y["hooks"], str(y.get("hooks")))

payload2 = main.normalize_agent({"name": "worker", "description": "项目级的 worker"}, "b", {})
res2 = main.save_agent(main.SaveAgentReq(scopeId="p-tmp", agent=payload2))
check("save 成功", bool(res2.get("ok")), str(res2)[:200])
check("save 报告含遮蔽警告",
      any("全局作用域已有同名" in w for w in res2.get("report", {}).get("warnings", [])),
      str(res2.get("report")))

bad_agent = {"name": "bad", "description": "", "body": "x"}
res3 = main.import_agents(main.ImportReq(scopeId="p-tmp", agents=[bad_agent, payload]))
check("import 返回 ok", bool(res3.get("ok")), str(res3)[:200])
check("非法 agent 被跳过并回报错误",
      len(res3.get("skipped", [])) == 1 and res3["skipped"][0]["name"] == "bad", str(res3.get("skipped")))
check("合法 agent 被写入", len(res3.get("written", [])) == 1, str(res3.get("written")))

baks = list((TMP / "backups").rglob("*.bak"))
check("写盘前产生了备份文件", len(baks) >= 1, str([str(b) for b in baks]))

res4 = main.delete_agent(main.DeleteAgentReq(scopeId="p-tmp", name="with-nested"))
check("delete 返回 ok", bool(res4.get("ok")), str(res4)[:200])
check("删除后文件不存在", not (agents_dir / "with-nested.md").exists())

# ---------------------------------------------------------------- 收尾
shutil.rmtree(TMP, ignore_errors=True)

print("\n" + "=" * 72)
print(f"结果：{len(PASSES)} 通过 / {len(FAILS)} 失败")
print("=" * 72)
for f in FAILS:
    print("  FAIL:", f)
sys.exit(1 if FAILS else 0)
