#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""派工器：读字典 -> 注入环境变量 -> 执行 claude -p -> 回传输出。

职责单一：只管"怎么派"，不管"该不该派"（该不该派按派工决策表判断，主 agent 负责；
决策表见 30-agent/01-方案层/01-多厂商集群-功能设计.md，入口纪律见 AGENTS.md §二·6）。

用法:
  python 00-派工器.py <模型条目名> "<任务书>" [--allowedTools "Read,Grep,Glob"]
                      [--resume <子会话id>] [--cwd <目录>] [--timeout 秒]
                      [--task-file <任务书路径>] [--json]
  python 00-派工器.py --role <角色条目名> --task-file "<任务书路径>" [--resume <子会话id>] [--json]

  给了 --role，工具档、目录、权限模式、上限只认角色字典条目（30-agent/01-方案层/03-子agent字典.md），
  命令行不再接受 entry / --allowedTools / --cwd / --timeout——否则字典写一套、实际跑另一套，权限就没集中。
  模型条目 = ~/.claude/model-dict/<名>.json；角色条目 = ~/.claude/agent-dict/<名>.json。

关键设计（2026-12-01 实测得出）:
  本机 settings.json 注入的第三方模型 env 会压掉派工时传入的端点环境变量，
  故必须用隔离的 CLAUDE_CONFIG_DIR（~/.claude-dispatch）启动子会话，
  否则子 agent 会静默走回默认 GLM 通道。该目录同时是子会话的持久家，
  --resume 的会话 id 在其中跨次保留。
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone

DICT_DIR = os.path.join(os.path.expanduser("~"), ".claude", "model-dict")
ROLE_DIR = os.path.join(os.path.expanduser("~"), ".claude", "agent-dict")
DISPATCH_CONFIG_DIR = os.path.join(os.path.expanduser("~"), ".claude-dispatch")
RUN_LOG = os.path.join(DISPATCH_CONFIG_DIR, "dispatch-log.jsonl")

TOOL_TIERS = {
    "read": "Read,Grep,Glob",
    "edit": "Read,Grep,Glob,Edit,Write",
    "exec": "Read,Grep,Glob,Edit,Write,Bash",
}
# 值取跨启动器的规范名，适配层再翻成各家旗标；全放行（bypass）不在表里 = 一律拒绝。
PERMISSION_MODES = {"deny-ask": None, "accept-edits": "acceptEdits"}
# 启动器 -> (CLI 名, 适配段是否已实现)。「适配未实现」与「CLI 未安装」分开判：
# 装上 Qoder 后只需补适配段，这段判断不用再改。
LAUNCHERS = {"claude": ("claude", True), "qoder": ("qoder", False)}
# 子会话只该拿到本次这一家的凭据。其余厂商的 key 若留在父环境里，执行档子 agent
# 一条 env 就能全读走并写进回报单，故按变量名形态一并剔除（2026-12-11 红队结论）。
SECRET_PREFIXES = ("ANTHROPIC_", "CLAUDE_CODE_", "QODER_")
SECRET_SUFFIXES = ("_KEY", "_TOKEN", "_SECRET", "_PASSWORD", "_PAT")
ROLE_REQUIRED = ("name", "role", "launcher", "tools", "permission_mode", "cwd",
                "timeout_sec", "report", "egress")


def die(msg):
    sys.exit(f"[派工器] {msg}")


def load_json(path, what):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        die(f"{what}不存在: {path}")
    except json.JSONDecodeError as e:
        die(f"{what}不是合法 JSON: {path}（{e}）")


def build_env(model_entry, key):
    env, dropped = {}, []
    for k, v in os.environ.items():
        if k.startswith(SECRET_PREFIXES) or k.upper().endswith(SECRET_SUFFIXES):
            dropped.append((k, v))
            continue
        env[k] = v
    env.update(
        ANTHROPIC_BASE_URL=model_entry["url"],
        ANTHROPIC_AUTH_TOKEN=key,
        ANTHROPIC_MODEL=model_entry["model"],
        CLAUDE_CONFIG_DIR=DISPATCH_CONFIG_DIR,
    )
    return env, dropped


def scrub(text, secrets):
    for s in secrets:
        if s:
            text = text.replace(s, "***")
    return text


def as_int(r, field):
    try:
        return int(r[field])
    except (TypeError, ValueError):
        die(f"字段 {field} 必须是整数，当前: {r[field]!r}")


def as_float(r, field):
    try:
        return float(r[field])
    except (TypeError, ValueError):
        die(f"字段 {field} 必须是数字，当前: {r[field]!r}")


def resolve_role(name):
    r = load_json(os.path.join(ROLE_DIR, name + ".json"), "角色字典条目")
    missing = [f for f in ROLE_REQUIRED if not r.get(f)]
    if missing:
        die(f"角色条目 {name} 缺字段: {', '.join(missing)}")
    launcher = r["launcher"]
    if launcher not in LAUNCHERS:
        die(f"角色条目 {name} 的启动器未知: {launcher}")
    binary, implemented = LAUNCHERS[launcher]
    if not implemented:
        die(f"角色条目 {name} 的启动器 {launcher} 适配段尚未实现，不静默改用别的启动器")
    if not shutil.which(binary):
        die(f"角色条目 {name} 的启动器 {launcher} 未安装：PATH 上找不到 {binary}")
    if launcher == "claude" and not r.get("model_entry"):
        die(f"角色条目 {name} 启动器为 claude，必须填 model_entry")
    if launcher == "claude" and not r.get("max_budget_usd"):
        die(f"角色条目 {name} 启动器为 claude，必须填 max_budget_usd——没有预算闸门就只剩超时")
    if r["tools"] not in TOOL_TIERS:
        die(f"角色条目 {name} 的 tools 必须是 read / edit / exec 之一，当前: {r['tools']}")
    if r["permission_mode"] not in PERMISSION_MODES:
        die(f"角色条目 {name} 的 permission_mode 必须是 deny-ask / accept-edits 之一"
            f"（全放行一律拒绝），当前: {r['permission_mode']}")
    if r["egress"] not in ("internal", "external"):
        die(f"角色条目 {name} 的 egress 必须是 internal / external 之一，当前: {r['egress']}")
    if not os.path.isdir(r["cwd"]):
        die(f"角色条目 {name} 的 cwd 不是已存在的目录: {r['cwd']}")
    r["timeout_sec"] = as_int(r, "timeout_sec")
    if r.get("max_budget_usd"):
        r["max_budget_usd"] = as_float(r, "max_budget_usd")
    return r


def main():
    # Windows 控制台默认 GBK，子会话回报单里的 emoji 会炸编码——强制 UTF-8
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    ap = argparse.ArgumentParser()
    ap.add_argument("entry", nargs="?", help="模型字典条目名（= model-dict 下的 json 文件名去后缀）")
    ap.add_argument("task", nargs="?", help="任务书文本；与 --task-file 二选一")
    ap.add_argument("--role", help="角色字典条目名；给了它，权限/目录/上限只认条目")
    ap.add_argument("--task-file", help="任务书文件路径（推荐，长任务书走文件）")
    ap.add_argument("--allowedTools", default=None, help="工具白名单，默认只读")
    ap.add_argument("--resume", help="子会话 id，追加指令时复用同一会话")
    ap.add_argument("--cwd", default=None, help="子会话工作目录（决定其加载哪个项目的规则文件）")
    ap.add_argument("--timeout", type=int, default=None)
    ap.add_argument("--json", action="store_true", help="透传 --output-format json（取 session_id 用）")
    args = ap.parse_args()

    if args.role:
        clash = [n for n, v in (("entry", args.entry), ("--allowedTools", args.allowedTools),
                                ("--cwd", args.cwd), ("--timeout", args.timeout)) if v is not None]
        if clash:
            die(f"给了 --role 就不要再给 {', '.join(clash)}：工具档、目录、上限只认角色字典条目")
        role = resolve_role(args.role)
        entry_name = role["model_entry"]
        tools = TOOL_TIERS[role["tools"]]
        cwd = role["cwd"]
        timeout = role["timeout_sec"]
        permission_flag = PERMISSION_MODES[role["permission_mode"]]
        budget = role.get("max_budget_usd") or 0
        model_override = role.get("model") or ""
    else:
        if not args.entry:
            die("缺模型字典条目名（或用 --role 点名角色字典条目）")
        role = None
        entry_name = args.entry
        tools = args.allowedTools or TOOL_TIERS["read"]
        cwd = args.cwd or os.getcwd()
        timeout = args.timeout or 600
        permission_flag = None
        budget = 0
        model_override = ""

    d = load_json(os.path.join(DICT_DIR, entry_name + ".json"), "模型字典条目")
    key = os.environ.get(d["key_env"], "")
    if not key:
        die(f"环境变量 {d['key_env']} 为空——先在系统层设置（key 本体不进字典、不进 git）")

    task = args.task
    if args.task_file:
        with open(args.task_file, encoding="utf-8") as f:
            task = f.read()
    if not task:
        die("缺任务书：位置参数或 --task-file 二选一")
    if role and role["egress"] == "external" and "涉密自查" not in task:
        die("该条目 egress=external（任务书与子 agent 读到的内容会发给外厂商）："
            "任务书必须含一行「涉密自查」，写明已确认不含涉密材料")

    claude = shutil.which("claude")
    if not claude:
        die("PATH 上找不到 claude CLI")

    model = model_override or d["model"]
    os.makedirs(DISPATCH_CONFIG_DIR, exist_ok=True)
    env, dropped = build_env(d, key)
    if dropped:
        sys.stderr.write("[派工器] 已剔除疑似凭据环境变量: "
                         + ", ".join(sorted(k for k, _ in dropped)) + "\n")

    cmd = [claude, "-p", "--model", model, "--allowedTools", tools]
    if permission_flag:
        cmd += ["--permission-mode", permission_flag]
    if budget:
        cmd += ["--max-budget-usd", str(budget)]
    if args.resume:
        cmd += ["--resume", args.resume]
    if args.json:
        cmd += ["--output-format", "json"]

    started = time.time()
    timed_out = False
    try:
        # 任务书经 stdin 传入，不进 argv：Windows 下 claude.CMD 经 cmd.exe /c
        # 转发命令行，多行/含特殊字符的长 argv 会被拆坏（实测：尾部 --output-format 丢失）
        r = subprocess.run(cmd, env=env, cwd=cwd, input=task,
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout)
        code, out, err = r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        timed_out = True
        code, out = 124, ""
        err = f"[派工器] 超时（{timeout}s）——子会话可能卡住，检查任务书是否自包含"

    # 只记元数据：任务书正文与密钥都不落盘，否则运行记录会绕过出网边界判断
    record = {
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "role": args.role or "",
        "entry": entry_name,
        "model": model,
        "launcher": "claude",
        "tools": tools,
        "permission_mode": role["permission_mode"] if role else "",
        "egress": role["egress"] if role else "",
        "cwd": cwd,
        "timeout_sec": timeout,
        "resume": args.resume or "",
        "exit_code": code,
        "duration_ms": int((time.time() - started) * 1000),
        "status": "timeout" if timed_out else ("ok" if code == 0 else "failed"),
    }
    with open(RUN_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")

    secrets = [key] + [v for _, v in dropped]
    sys.stdout.write(scrub(out, secrets))
    if code != 0:
        sys.stderr.write(f"\n[派工器] exit={code}\n{scrub(err, secrets)[-2000:]}")
    sys.exit(code)


if __name__ == "__main__":
    main()
