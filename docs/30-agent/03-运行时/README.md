# 03-运行时 · 派工器用法

> 位置：30-agent/03-运行时 ｜ 性质：运行时脚本与用法说明 ｜ 最近对齐：2026-12-11
> 上位：[多厂商集群-功能设计](../01-方案层/01-多厂商集群-功能设计.md)（派工机制，已拍板）· [子agent字典](../01-方案层/03-子agent字典.md)（角色条目字段与安全默认值）

## TL;DR

- 本目录只有一个脚本：`00-派工器.py`。它只管「怎么派」，不管「该不该派」——该不该派由主 agent 按派工决策表判断。
- 两种入口：**模型条目**（命令行给权限，临时用）与 **角色条目** `--role`（权限只认字典，常规用）。
- 任务书一律经 **stdin** 传入，不进 argv（Windows 下 `claude.CMD` 经 `cmd.exe /c` 转发会拆坏长命令行）。
- 子会话用隔离的 `CLAUDE_CONFIG_DIR=~/.claude-dispatch` 启动，否则本机 settings.json 注入的第三方模型 env 会压掉派工端点，静默走回默认通道。

## 两种调用形态

```bash
# 形态一：模型条目（权限由命令行给，默认只读）
python 00-派工器.py <模型条目名> "<任务书>" [--allowedTools "Read,Grep,Glob"] \
                    [--resume <子会话id>] [--cwd <目录>] [--timeout 秒] [--task-file <路径>] [--json]

# 形态二：角色条目（权限/目录/上限只认字典条目）
python 00-派工器.py --role <角色条目名> --task-file "<任务书路径>" [--resume <子会话id>] [--json]
```

给了 `--role` 就**不许**再给 `entry` / `--allowedTools` / `--cwd` / `--timeout`：字典写一套、实际跑另一套，权限就集中不起来。缺任一项直接拒跑，不静默降级。

## 本机位置

| 东西 | 位置 | 现状（2026-12-11 实测） |
|---|---|---|
| 模型字典 | `~/.claude/model-dict/<名>.json` | 已有 3 条（ark-deepseek / minimax-m25 / minimax-m3） |
| 角色字典 | `~/.claude/agent-dict/<名>.json` | **目录不存在**——角色条目尚未落盘 |
| 子会话隔离家 | `~/.claude-dispatch` | 已存在（`--resume` 依赖它跨次保留会话 id） |
| 运行记录 | `~/.claude-dispatch/dispatch-log.jsonl` | 每次派工追加一行 |
| key 本体 | 系统环境变量（字典只存 `key_env` 变量名） | 不落盘、不进 git |

## 运行时三条硬规矩

| # | 规矩 | 实现 |
|---|---|---|
| 1 | 子会话只拿本次这一家的凭据 | 清场：剔除 `ANTHROPIC_` / `CLAUDE_CODE_` / `QODER_` 前缀与 `*_KEY` / `*_TOKEN` / `*_SECRET` / `*_PASSWORD` / `*_PAT` 后缀变量；回传按本次密钥值与被剔除变量值脱敏为 `***` |
| 2 | 出网闸门 | `egress=external` 的条目，任务书必须含一行「涉密自查」，缺了拦截（任务书与子 agent 读到的本地文档会发给外厂商） |
| 3 | 运行记录只记元数据 | 记 ts / role / entry / model / launcher / tools / permission_mode / egress / cwd / timeout_sec / resume / exit_code / duration_ms / status；**任务书正文与密钥不落盘** |

工具档只有三档：`read`（Read,Grep,Glob）/ `edit`（+Edit,Write）/ `exec`（+Bash）。权限模式只有 `deny-ask` 与 `accept-edits`，**全放行一律拒绝**。

## 启动器

| 启动器 | 适配段 | 本机 CLI |
|---|---|---|
| `claude` | 已实现 | 在 PATH |
| `qoder` | **未实现**（拒绝并说明，不静默改用别的启动器） | 不在 PATH（2026-12-11 实测） |

装上 Qoder CLI 后只需补适配段，「适配未实现」与「CLI 未安装」是分开判的，这段判断不用再改。

## 未验证项

| # | 项 | 状态 |
|---|---|---|
| 1 | `--role` 正常派工路径 | **未端到端验证**——角色字典目录与条目尚未落盘 |
| 2 | claude 侧 `--permission-mode` / `--max-budget-usd` 旗标名 | **未实测**——若 CLI 不认会显式报错，不会静默降级 |
| 3 | 运行记录里的 `launcher` 字段 | 当前恒为 `claude`（qoder 适配段未实现） |
