#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""派工器：读 model-dict 字典 -> 注入环境变量 -> 执行 claude -p -> 回传输出。

职责单一：只管"怎么派"，不管"该不该派"（该不该按 30-agent/11 派工决策表，主 agent 判断）。

用法:
  python 04-派工器.py <条目名> "<任务书>" [--allowedTools "Read,Grep,Glob,Edit,Write,Bash"]
                      [--resume <子会话id>] [--cwd <目录>] [--timeout 秒]
                      [--task-file <任务书路径>] [--json]
条目名 = C:\\Users\\<用户>\\.claude\\model-dict\\<条目名>.json（去后缀）。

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

DICT_DIR = os.path.join(os.path.expanduser("~"), ".claude", "model-dict")
DISPATCH_CONFIG_DIR = os.path.join(os.path.expanduser("~"), ".claude-dispatch")


def main():
    # Windows 控制台默认 GBK，子会话回报单里的 emoji 会炸编码——强制 UTF-8
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    ap = argparse.ArgumentParser()
    ap.add_argument("entry", help="字典条目名（= model-dict 下的 json 文件名去后缀）")
    ap.add_argument("task", nargs="?", help="任务书文本；与 --task-file 二选一")
    ap.add_argument("--task-file", help="任务书文件路径（推荐，长任务书走文件）")
    ap.add_argument("--allowedTools", default="Read,Grep,Glob", help="工具白名单，默认只读")
    ap.add_argument("--resume", help="子会话 id，追加指令时复用同一会话")
    ap.add_argument("--cwd", default=os.getcwd(), help="子会话工作目录（决定其加载哪个项目的规则文件）")
    ap.add_argument("--timeout", type=int, default=600)
    ap.add_argument("--json", action="store_true", help="透传 --output-format json（取 session_id 用）")
    args = ap.parse_args()

    dpath = os.path.join(DICT_DIR, args.entry + ".json")
    try:
        with open(dpath, encoding="utf-8") as f:
            d = json.load(f)
    except FileNotFoundError:
        sys.exit(f"[派工器] 字典条目不存在: {dpath}")

    key = os.environ.get(d["key_env"], "")
    if not key:
        sys.exit(f"[派工器] 环境变量 {d['key_env']} 为空——先在系统层设置（key 本体不进字典、不进 git）")

    task = args.task
    if args.task_file:
        with open(args.task_file, encoding="utf-8") as f:
            task = f.read()
    if not task:
        sys.exit("[派工器] 缺任务书：位置参数或 --task-file 二选一")

    claude = shutil.which("claude")
    if not claude:
        sys.exit("[派工器] PATH 上找不到 claude CLI")

    os.makedirs(DISPATCH_CONFIG_DIR, exist_ok=True)
    env = {
        k: v for k, v in os.environ.items()
        if not k.startswith(("ANTHROPIC_", "CLAUDE_CODE_"))
    }  # 清场：本机 settings.json 注入的模型 env（如 ANTHROPIC_MODEL）会压过 --model 旗标，必须先剔除
    env.update(
        ANTHROPIC_BASE_URL=d["url"],
        ANTHROPIC_AUTH_TOKEN=key,
        ANTHROPIC_MODEL=d["model"],
        CLAUDE_CONFIG_DIR=DISPATCH_CONFIG_DIR,
    )
    cmd = [claude, "-p", "--model", d["model"], "--allowedTools", args.allowedTools]
    if args.resume:
        cmd += ["--resume", args.resume]
    if args.json:
        cmd += ["--output-format", "json"]

    try:
        # 任务书经 stdin 传入，不进 argv：Windows 下 claude.CMD 经 cmd.exe /c
        # 转发命令行，多行/含特殊字符的长 argv 会被拆坏（实测：尾部 --output-format 丢失）
        r = subprocess.run(cmd, env=env, cwd=args.cwd, input=task,
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=args.timeout)
    except subprocess.TimeoutExpired:
        sys.exit(f"[派工器] 超时（{args.timeout}s）——子会话可能卡住，检查任务书是否自包含")

    sys.stdout.write(r.stdout)
    if r.returncode != 0:
        sys.stderr.write(f"\n[派工器] exit={r.returncode}\n{r.stderr[-2000:]}")
    sys.exit(r.returncode)


if __name__ == "__main__":
    main()
