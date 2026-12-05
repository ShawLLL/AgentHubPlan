# AgentManageSystem

AI 工具栈的管理与设计工作台。这里给 Claude Code 在用的三类工具做方案设计和评审用原型：

- **skill**：技能包（`SKILL.md` + 配套资源）
- **memory**：记忆系统
- **agent**：多 agent 配置

本仓库放**文档和代码**：方案文档在 `docs/`，代码在 `apps/`（Python 应用）和 `web/`（前端），开发文档在 `docs/50-开发/`（2026-12-05 决定并入，2026-12-06 执行并重排）。

## 目录结构

```
AgentHubPlan/
├── AGENTS.md      工作区规范：任务怎么干、文档怎么写、各类文档的权威版本在哪
├── CLAUDE.md      Claude Code 的项目记忆：用户画像、基础规范、工作判断
├── README.md      本文件
├── .gitignore
├── docs/          方案、需求、设计文档
│   ├── 00-管理模型/   全局机制、规划方法、真相源声明、工作台进度总表
│   ├── 05-规划/       各任务的计划与拍板记录（<日期>-<主题>.md）
│   ├── 10-skill/      skill 域的方案文档
│   ├── 20-memory/     memory 域的方案文档
│   ├── 30-agent/      agent 域的方案文档
│   ├── 40-预览/       可评审的 HTML 原型
│   └── 50-开发/       开发文档：M1 三件套、总体计划、项目管理计划、前端重做计划、开发规范、阶段 0 标准 + 开发规则 AGENTS.md
├── apps/          所有 Python 应用：后端宿主、将来的三域模块 / Worker / 派工器
│   ├── main.py        FastAPI 宿主入口
│   ├── config.py      存储侧路径注入 + 项目枚举规则
│   ├── routers/       各域只读路由
│   └── scripts/       验收脚本
└── web/           前端（React + TypeScript + Vite）
```

## 从哪读起

1. `AGENTS.md`：工作区规范，先读这篇。
2. `docs/00-管理模型/04-工作台开发进度总表.md`：当前做到哪一步。
3. `docs/05-规划/`：每个任务的计划和拍板结论。
4. `docs/40-预览/AI工具栈工作台-总览原型.html`：现行原型，双击即可在浏览器打开，不需要联网。

## 约定

- `docs/` 里的文档写的相对路径，都相对于 `docs/`。
- `docs/40-预览/` 下的 HTML 是评审用的模拟页面，不是正式前端。
- **代码只写在 `apps/` 和 `web/` 里**；带密钥的文件（如 `.claude/settings.json`）已在 `.gitignore` 里，不提交。
- 开发文档在 `docs/50-开发/`。其中 M1 三件套等旧文档写于目录重排之前，文中的旧路径这样对应：`D:\AgentManageSystem\` 即本仓库 `docs/`；`backend/` 即 `apps/`；`frontend/` 即 `web/`；`scripts/` 即 `apps/scripts/`；`src/docs/` 即 `docs/50-开发/`。
- 对话和文档里的拍板结论以 `docs/05-规划/` 和 `AGENTS.md` 为准。
