# agent-workbench · 项目说明（给 AI agent 看）

## 这是什么

AgentHub 工作台（AI 工具栈管理）的开发部分。monorepo 母项目，目前只接了 memory 域。

仓库布局（2026-12-06 合并后）：

- `docs/`：方案、规划、决策记录（**真相源**）—— 只读参考，不在那儿写业务代码
- `docs/50-开发/`：开发文档（**本文件在这里**）
- `apps/`：所有 Python 应用（后端宿主 `main.py` / `config.py` / `routers/`，验收脚本 `scripts/`；将来的三域模块、Worker、派工器也放这里）
- `web/`：前端（React + TypeScript + Vite）

规则分工（2026-12-06 拍板）：根目录 `AGENTS.md` 管总则和 `docs/`；**本文件管 `apps/` 与 `web/` 的开发**。两者冲突时，写代码的事以本文件为准。新会话只会自动加载根目录的 `AGENTS.md` / `CLAUDE.md`，**本文件要主动读**。

## 先读这四份

| 文件 | 管什么 |
|---|---|
| `docs/50-开发/总体计划.md` | 做到哪：进度看板，每行带验收清单路径 |
| `docs/50-开发/项目管理计划.md` | 怎么管：角色、阶段与闸门、测试体系、风险、用户参与点 |
| `docs/50-开发/前端重做计划.md` | 当前这一步：7 个步骤 + 验收清单 8 条 |
| `docs/50-开发/开发规范.md` | 怎么写代码：注释、命名、原子结构、写法（**新写代码必须照它**） |
| `docs/50-开发/阶段0-测试地基.md` | 正在做这一步：测试断言清单 + 派工分工 |

## 当前状态（2026-12-05）

- **M1 只读浏览闭环**：代码完成，28 项自动检查全绿，**用户还没验收**
- **下一步**：阶段 0 测试地基 → 阶段 1/2 前端重做（照多主题版预览稿）
- M2 编辑安全排在前端之后；形式化验证技能跟 M2 一起做
- 两个后台服务已停（后端 127.0.0.1:8765、前端 127.0.0.1:5173），要看页面先重启

## 硬边界（不许越）

- **只读**：M1 阶段禁止调用共享库的 `remember / update / forget / restore / reindex`
- 不改 `E:\claudeProjects\my-project\`（storage-system 共享库），一律经它调用
- 不直连 Chroma / SQLite / 文件
- 后端绑 `127.0.0.1:8765`（避开存储侧 MCP 和 4317）
- **项目隔离强制**：任何接口必须带 project，不许退化成"所有项目"
- 密钥不进 git（`.claude/settings.json` 等 AI 工具配置已列入 `.gitignore`）；每块完工 commit 一次；推远程由用户发起

## 已拍板的技术底座

前端 React + TypeScript + Vite；后端 Python + FastAPI。一仓一栈：后端全域 Python，前端唯一 React+TS+Vite，任何模块不许引入第二套栈。

界面基准（用户 2026-12-05 拍板）：`docs/40-预览/AgentHub-工作台-多主题版-v2.html`（5 套皮肤 + 主题切换 + 记住选择）

## 派工按能力分档（token 有限；2026-12-06 拍板）

规则只写**能力档**，不写具体模型名和工具名——换个壳（Claude Code / GLM 等）也能照用，到用时再对应到当前壳里最强的那个。

| 档 | 干什么 | 要求 |
|---|---|---|
| **判断型** | 架构、并发/冲突逻辑、对着视觉稿抠版式（截图比对、挑色值、调间距）、评审、文档结论 | 用当前壳里最强的模型；这活靠判断，交给便宜模型会返工 |
| **照规格执行型** | 版式已定、照规格写实现；写测试断言、跑回归 | 便宜的够用；一个文件只归一个执行者 |
| **独立复核型** | 关键节点对抗式复核（视觉对齐结果、冲突检测、原子写这类错一次就出事的） | **必须交给没看过我结论的 agent**，只给代码和验收标准——不许自己验证自己 |

起子 agent 的门槛：**文件互不重叠 + 任务够大 + 规格写得清**，其余主 agent 直接做。任务书五段：背景 / 目标 / 边界 / 纪律 / 回报格式。

## 常用命令（PowerShell 5.1，不支持 `&&` 和 `||`）

```powershell
# 后端
Set-Location 'E:\claudeProjects\agent-workbench'; & 'E:\Python\python.exe' -m uvicorn main:app --app-dir apps --host 127.0.0.1 --port 8765 --log-level warning

# 前端
Set-Location 'E:\claudeProjects\agent-workbench\web'; & '.\node_modules\.bin\vite.cmd' --host 127.0.0.1 --port 5173 --strictPort

# 装前端依赖（必须走 npmmirror，直连 npmjs 会卡死）
Set-Location 'E:\claudeProjects\agent-workbench\web'; npm install --registry=https://registry.npmmirror.com --no-audit --no-fund

# 类型检查
Set-Location 'E:\claudeProjects\agent-workbench\web'; & '.\node_modules\.bin\tsc.cmd' --noEmit -p tsconfig.json

# 验收回归（需后端在跑）
Set-Location 'E:\claudeProjects\agent-workbench'; & 'E:\Python\python.exe' apps\scripts\verify_m1.py
```

## 环境事实

- Python 3.11（`E:\Python\python.exe`）、node v24、fastapi 0.124.4
- 真实记忆区 `E:\claudeMemory` 下 15 个目录，其中 `vector` 是 Chroma 根要排除，有效项目 14 个
- 共享库 `memory_store` 0.3.0：
  - `list()` **没有 channel 参数**，channel 要在内存里过滤
  - `stats.active` 只算规范区活跃条，所以口径是 `total == active + native`
  - `update()` 支持 `base_updated_at` 乐观锁，不匹配抛 `ConflictError`
  - 原子写已内置（同目录临时文件 + `os.replace`）
  - 原生区记录（id 以 `native:` 开头）任何写操作抛 `NativeReadOnlyError`
  - 落盘前会做脱敏，正文含敏感信息时存完的内容和编辑器里不完全一致

## 已拍板（2026-12-05，用户同意）

- 三份计划（`总体计划` / `项目管理计划` / `前端重做计划`）和 `开发规范.md` 已同意，**可以直接开工**
- 开发规范里两处故意不统一（React 组件用大驼峰、Python 用下划线）用户已认可，不用再问

## 等用户拍板 / 回执

1. M2 三个决策点：可编辑字段范围 / 冲突基线要不要加文件 sha256 / 脱敏会改内容怎么处理（M2 动工前再问，不阻塞前端）
2. 旧记忆管理端代码删除：`E:\claudeProjects\my-project\Memory Project\management-tool\`（在会话工作区外，agent 删不掉，必须用户自己执行）
3. 切换项目时搜索词目前保留，要不要清空
