# Agent Studio · 功能产品文档

> 本文档定义 Agent Studio 的当前设计基线，并记录实现现状与待办。
> 层级：L1 · agent 类 ｜ 状态：**草案，待后续评审**
> 代码项目由独立仓库维护；本文档是本工作区的设计真相源，代码可反向引用本文档。下列实现事实来自既有盘点与修复记录，本轮未访问外部代码项目。

---

## [文档索引与决策摘要]

### 位置

```
L0 管理模型
└─ L1 · agent
   ├─ 00-agent总览.md          ← 台账
   ├─ 01-AgentStudio功能产品文档.md   ← 本文
   └─ 引入-AgentStudio/mockup/index.html  ← 静态模拟原型
```

- 代码源（不在本工作区，仅只读引用）：`E:\claudeProjects\agent-studio\`
- 原文模拟稿：[`引入-AgentStudio/mockup/index.html`](引入-AgentStudio/mockup/index.html)
- 模型环境配置档评审原型：[`引入-AgentStudio/mockup/model-profiles.html`](引入-AgentStudio/mockup/model-profiles.html)

### 已确认的事实（非提议，均来自实读）

> 以下为既有盘点记录的实现快照，不代表本轮重新核验了外部代码项目。

| # | 事实 |
|---|---|
| 1 | 项目**实际只有 4 个文件**（排除 `node_modules`）：`backend/main.py`(24668B)、`frontend/package.json`(407B)、`frontend/package-lock.json`(30790B)、`mockup/index.html`(38178B) |
| 2 | 后端是**完整可运行实现**，非桩：FastAPI，端口 4317，9 个 API 路由，含扫描/解析/渲染/校验/备份/原子写/导入导出 |
| 3 | **React 前端一行没写**：`frontend/` 只有依赖清单，无 `src/`、无 `index.html`、无 `vite.config`、无 `tsconfig`、无 `dist/`。`npm install` 跑过（`node_modules` 在），但没有任何源码 |
| 4 | `frontend/package.json` 的 `scripts` 只有一条失败的 `test`（`echo "Error: no test specified" && exit 1`），**连 `build` 脚本都没有** → 后端的 `npm run build` 提示无法执行 |
| 5 | 后端启动时若 `frontend/dist` 不存在，`/` 返回 JSON 提示「前端还没构建」→ **当前启动后端只能拿到 API，不能拿到界面** |
| 6 | `data/` 目录存在（含空的 `data/backups/`），但 `data/settings.json` 不存在 → 工具自身配置尚未落盘，首次运行走代码内默认值（扫描根 `E:\claudeProjects`，端口 4317） |
| 7 | 项目**不是 git 仓库**（无 `.git`），无 README、无任何设计文档 |

### 待定项

| # | 待定 | 我的倾向 | 为什么需要拍板 |
|---|---|---|---|
| 1 | 第一阶段界面实现路径（React 或其他方案） | 待讨论 | 用户尚未确认实现技术与启动方式 |
| 2 | 安全闭环首版边界：差异预览、备份恢复、备份保留、并发冲突保护的优先级 | 建议先确定最小安全闭环 | 这些能力影响真实配置写入的可恢复性 |
| 3 | 本地工具的访问保护方式 | 待讨论 | 回环绑定、身份鉴别及本机其他进程访问风险需结合实际使用方式决定 |
| 4 | 未来个人管理系统外壳的模块接入约定 | 暂不设计实现，只记录为上层背景 | 多个子项目未来由统一壳子或看板承载 |
| 5 | 模型环境配置档的凭据安全存储方式，以及模型配置能否对子 Agent 单独生效 | 待技术验证 | URL + Key 属敏感信息；Claude Code 是否支持子 Agent 独立连接配置尚未核实 |

### 模型环境配置档（草案）

- 模型字典有三种来源：本机现有 Claude Code 配置自动发现、用户手动新增、从指定项目的 Claude Code 设置导入。
- 每条配置档可包含名称、`ANTHROPIC_MODEL`、`ANTHROPIC_BASE_URL`、`API_TIMEOUT_MS`、`autoCompactEnabled` 和凭据状态。Agent 仅选择配置档，不复制其他项目 Agent 的定义。
- 从项目导入时只预览非敏感字段。若源配置含 Key，由用户明确选择是否连同凭据一起安全导入；不导入时需单独录入 Key。两种路径都不显示 Key 内容。凭据的技术存储机制仍待方案设计。
- Key 新增或替换时只允许密码输入；保存后不显示明文、掩码值或可复制内容。留空表示保留已有凭据。测试仅显示状态和脱敏错误摘要，不暴露请求头或响应中的凭据。
- Agent 定义继续管理角色、提示词、tools 和权限；项目导入不能覆盖这些字段。
- 页面分为“Agent 模型分配”和“模型字典”两个入口。分配页默认展示当前项目多个子 Agent，可逐个选档或批量选择后统一保存/取消。字典页管理配置档来源、模型参数、测试状态和引用关系；仍被 Agent 使用的配置档不可直接删除，需先改派。
- 将配置档逐 Agent 应用的目标交互放入原型；Claude Code 是否支持对子 Agent 独立设置 URL/Key 尚待技术验证，不能当作已实现能力。
- 静态评审原型：[`model-profiles.html`](引入-AgentStudio/mockup/model-profiles.html)。

---

## [产品与功能需求]

### 1. 产品定位

**一句话**：作为未来个人管理系统中的 Agent 配置模块，先把 Claude Code 子 agent 与必要设置的查看、编辑、校验和安全写入做简单可靠；未来可能扩展 Codex、Kimi 等 agent。

它不是 agent 运行时，也不是调度中心 —— 它是**配置面**。当前只落地 Claude Code 的具体配置语义；未来扩展作为方向保留，不提前建设通用 Agent 协议。真正的执行仍由对应 agent 工具负责。统一壳子或看板属于未来个人管理系统，不在本阶段实现。

### 2. 目标用户与场景

| 用户 | 场景 | 当前痛点 |
|---|---|---|
| 单人重度 agent 用户（本机主要用户） | 写一个新的执行型子 agent 并立刻生效 | 要手写 frontmatter，字段名/枚举值记错 → agent 启动失败，报错信息不直观 |
| 同上 | 调整全局模型映射（opus/sonnet/haiku 别名 → 实际模型） | 要手改 `~/.claude/settings.json`，改错影响所有会话 |
| 同上 | 排查「为什么这个 agent 没被派工」 | 看不懂 description 写得够不够、model id 对不对、是否被同名遮蔽 |

### 3. 核心价值主张（代码里已经兑现的）

| 主张 | 兑现方式 |
|---|---|
| **所见即 Claude Code 所读** | 不维护影子数据库，直接读写 `~/.claude/agents/*.md` 与 `settings.json` |
| **改坏了也能回来** | 每次写盘前自动备份到 `data/backups/<时间戳>/`，再原子替换 |
| **不让工具成为配置丢失者** | 未知 frontmatter 字段原样保留（`extra` 通道），不因工具不懂就删掉 |
| **写之前先拦一道** | 保存前跑结构校验，有 error 直接拒绝写入并返回 400 |
| **模型选项来自实际配置** | 扫所有 `settings*.json` 收集真实出现过的模型 id 与端点，不硬编码清单 |
| **密钥不进操作面** | `ANTHROPIC_AUTH_TOKEN` / `ANTHROPIC_API_KEY` 只读且脱敏，不进入可编辑字段 |

### 4. 能力盘点矩阵

> 「后端」= `backend/main.py` 是否实现；「界面」= mockup 是否提供交互入口。

#### A. 已实现且两端都通（12 项）

| # | 能力 | 备注 |
|---|---|---|
| A1 | 作用域发现：全局 `~/.claude/agents` + 各项目 `<root>/.claude/agents` | `os.walk` 扫扫描根，深度上限 4，命中含 `.claude` 的目录 |
| A2 | frontmatter 解析 → 结构化对象 | 手写正则解析器，非 YAML 库；支持 `key: value`、`key:` + `- item` 列表、行内数组 |
| A3 | 结构化对象 → frontmatter 渲染 | 15 个字段固定顺序输出，未知字段追加在末尾 |
| A4 | 未知字段往返保真 | `extra` 通道 |
| A5 | 写盘前自动备份 | `data/backups/<时间戳>/<文件名>.<sha1前8>.bak` |
| A6 | 原子替换写盘 | 先写 `.tmp` 再 `replace()`，避免半截文件 |
| A7 | 改名时清理旧文件 | `name` 改了但文件名没改 → 备份后删旧文件，避免同目录重名 |
| A8 | 结构校验 | **9 条 error 检查 + 4 条 warning 检查**（见「技术架构方案」§2） |
| A9 | 模型目录 | 从实际 `settings*.json` 收集模型 id / 端点 / 来源文件 |
| A10 | 全局 settings 编辑 | 后端白名单 **9 键**可编辑 |
| A11 | 密钥脱敏只读 | 2 个密钥键不进入可编辑集合 |
| A12 | 删除 agent | 先备份再删 |

#### B. 后端有、界面无入口（4 项）

| # | 能力 | 后端 API | 界面现状 |
|---|---|---|---|
| B1 | 导出作用域 agent 列表 | `GET /api/export?scopeId=` | mockup 无入口 |
| B2 | 批量导入 agent | `POST /api/agents/import` | mockup 无入口 |
| B3 | 自定义扫描根 | `POST /api/scan` | mockup 只有「重新扫描」按钮提示 |
| B4 | 改名清理旧文件 | save 内部 | 界面无感知（保存后不告知旧文件被删） |

#### C. 原型演示项（不等于当前产品范围）

> 拓扑、复制和新建模板均为静态原型交互；当前基线暂不将其作为必须交付功能。

| # | 能力 | 状态 |
|---|---|---|
| C1 | **作用域拓扑条**（主 agent → 子 agent 链路图） | 纯前端演示，后端无对应数据模型 |
| C2 | **跨作用域同名遮蔽警告** | mockup 有；**后端校验只查同目录重名，不查全局↔项目同名** → 真实缺口 |
| C3 | 复制 agent | mockup 复制为 `name-copy`；后端无对应实现（等价于另存） |
| C4 | 新建 agent 的模板骨架 | mockup 内置 `new-agent` 模板 + 提示词骨架 |

#### D. 后端能存、界面编不了（6 个字段）

`disallowedTools` / `skills` / `background` / `omitClaudeMd` / `memory` / `initialPrompt`

这 6 个字段后端 `KNOWN_FIELDS` 认识、能解析能渲染能保存，但 mockup 编辑器**没有对应输入控件** → 只能通过手改文件设置，用界面打开保存还会原样保留（除非触发 §5 的丢失缺陷）。

#### E. 完全缺失（9 项）

| # | 缺口 | 影响 |
|---|---|---|
| E1 | **React 前端全部** | 当前只有 mockup 可看，真机无界面 |
| E2 | **测试** | 既有修复记录称外部代码项目有 88 项回归断言及真实启动烟测；脚本由代码项目维护，不在本文档目录，本轮未重跑 |
| E3 | **diff 预览** | 保存前看不到改了哪几行；Skill Manager 方案明确要求「能查看操作前后文件差异」 |
| E4 | **备份恢复入口** | 备份文件在磁盘上，但界面没有「回滚到上一版」 |
| E5 | **鉴权** | 默认监听 0.0.0.0:4317，能改 `~/.claude` 的服务无任何认证 |
| E6 | **并发写保护** | 两个标签页同时编辑会互相覆盖；`.tmp` 文件名固定也会互撞 |
| E7 | **MiniMax / Codex 侧 agent 支持** | 只管 `~/.claude/`，不认 `~/.minimax/agents/` |
| E8 | **工具名白名单校验** | 后端只检查「tools 列表是否全空」，不检查工具名是否真实存在 |
| E9 | **README / 设计文档** | 本文档补第一块 |

### 5. 当前精简范围与明确暂缓项

**当前关注**：读取 Claude Code 全局/项目 agent 配置；编辑必要字段；提供结构校验；写入前备份并安全落盘；呈现可理解的错误与警告。未知配置须避免被无意破坏。

**安全优先候选**：差异预览、备份恢复、备份保留策略、并发冲突保护、本地访问保护。具体首版组合待评审确认。

**暂缓**：Codex/Kimi 等平台接入、通用 Agent 描述协议、拓扑视图、批量导入导出、复制/复杂模板、团队协作、个人管理系统统一外壳。

- 不做 agent **运行时**（不调度、不执行、不管上下文）
- 不做 **skill 管理**（skill 本体由 skill 类方案管理）
- 不做**多用户 / 团队**协作
- 不在首阶段引入跨平台抽象层；兼容性通过不破坏未知配置字段来保持扩展余地

- 不做 agent **运行时**（不调度、不执行、不管上下文）
- 不做 **skill 管理**（skill 与 agent 的耦合目前只是「都能在同一个 .md 里被读到」，未做统一界面）
- 不做**多用户 / 团队**协作（单机单用户工具）
- 不做 **settings.json 的全字段编辑**（只开放 9 个安全 env 键，其余只读展示）

---

## [技术架构方案]

### 1. 架构分层

```
┌─ 前端层 ────────────────────────────────────────────┐
│  mockup/index.html（静态演示，774 行）              │  ← 现状唯一界面
│  React 19 + Vite 8（package.json 已就位，源码为空） │  ← 待建
└──────────────┬───────────────────────────────────────┘
               │ HTTP / JSON
┌──────────────▼───────────────────────────────────────┐
│  FastAPI 后端 backend/main.py（692 行）              │
│  ├─ 作用域层   build_all_scopes / discover_project_roots │
│  ├─ 解析层     parse_frontmatter / normalize_agent        │
│  ├─ 渲染层     render_agent                                │
│  ├─ 校验层     validate_agent                              │
│  ├─ 写盘层     backup_file / atomic_write                  │
│  ├─ 配置层     read_user_settings / write_user_env        │
│  └─ 模型层     collect_models                              │
└──────────────┬───────────────────────────────────────┘
               │ 直接读写（无影子数据库）
┌──────────────▼───────────────────────────────────────┐
│  真实配置文件                                      │
│  ~/.claude/agents/*.md                              │
│  ~/.claude/settings.json                            │
│  <project>/.claude/agents/*.md                      │
│  <project>/.claude/settings.json                    │
└──────────────────────────────────────────────────────┘
```

**关键决策：不维护影子数据库。** 页面上看到的就是 Claude Code 会读的。这条决策让工具**天然无同步问题**，代价是每次操作都要解析文件、无法做增量查询。对单机配置量（几十个 agent）这个取舍是划算的。

### 2. 关键机制

#### 2.1 作用域模型

| 类型 | agents 目录 | settings 路径 | id |
|---|---|---|---|
| 全局 | `~/.claude/agents/` | `~/.claude/settings.json` | `global` |
| 项目 | `<root>/.claude/agents/` | `<root>/.claude/settings.json` | `p-` + sha1(root)[:10] |

- 扫描根可配（默认 `E:\claudeProjects`），深度上限 **4 层**
- `SKIP_DIRS` 排除 `node_modules` `.git` `.venv` `.claude` `.cache` `.gradle` `vendor` 等
- 每个作用域携带：主模型（`ANTHROPIC_MODEL` 或 `settings.model`）、`baseUrl`、是否有 settings、子 agent 列表
- 项目作用域 id 用路径哈希 —— 同一路径 id 稳定，但**改名即换 id**，无历史映射

#### 2.2 解析与渲染（往返保真）

```
.md 文件 ──parse_frontmatter──▶ { 已知字段 + extra } ──render_agent──▶ .md 文件
                │                        │
                └─ 正则解析，不走 YAML 库 ─┘
```

- 已知字段 **17 个**：`name` `description` `tools` `disallowedTools` `model` `permissionMode` `maxTurns` `autoCompactWindow` `skills` `mcpServers` `hooks` `memory` `effort` `background` `omitClaudeMd` `isolation` `initialPrompt`
- 渲染顺序固定 15 个，未知字段以 `extra` 追加在末尾
- 列表型字段（`tools` / `disallowedTools` / `skills`）支持逗号串与 `- item` 两种写法
- 布尔型（`background` / `omitClaudeMd`）自动转 `true`/`false`
- YAML 标量安全渲染：不满足安全正则的值用 `json.dumps` 加引号

#### 2.3 校验规则（9 error / 4 warning）

**error（阻断保存）**

| # | 规则 |
|---|---|
| 1 | `name` 不能为空 |
| 2 | `name` ≤ 256 字符 |
| 3 | `name` 不能含 `:`（该字符保留给插件作用域标识符） |
| 4 | 同目录内不得重名（Claude Code 只加载其中一个） |
| 5 | `description` 不能为空 —— 主 agent 靠它决定何时派工 |
| 6 | `permissionMode` 必须是枚举内值 |
| 7 | `tools` 列表若存在，不能全部为空 |
| 8 | `autoCompactWindow` 必须是 ≥ 100000 的整数 |
| 9 | `maxTurns` 必须是正整数 |

**warning（不阻断）**

| # | 规则 |
|---|---|
| 1 | `name` 建议只用字母、数字、下划线、连字符 |
| 2 | `model` 不在本机任何配置里出现过 —— 确认 id 拼写 |
| 3 | `body` 为空 —— 系统提示词是空的，agent 只会拿到通用行为 |
| 4 | `description` 估算 > 500 token —— 官方建议所有 agent 的 description 合计不超过 15000 token |

#### 2.4 写盘安全链

```
save ──▶ validate ──(有 error → 400 拒绝，不写)
         │
         ├─▶ 改名判定：name 变了但文件名没变 → 备份旧文件 → 删旧文件
         │
         └─▶ backup_file(目标) ──▶ atomic_write(目标)
                  │                      │
        data/backups/<时间戳>/      写 <name>.md.tmp
        <文件名>.<sha1前8>.bak      再 os.replace 覆盖
```

#### 2.5 模型目录

扫 `~/.claude/settings.json` + 每个作用域的 `settings.json` + `settings.json.bak.*`，收集 `env` 里的：

- `ANTHROPIC_MODEL` → 标记为 `session`
- `ANTHROPIC_DEFAULT_*_MODEL` → 标记为 `alias:<sonnet|opus|haiku|fable>`

别名本身（`default` `best` `fable` `sonnet` `opus` `haiku` `inherit` `opusplan` `sonnet[1m]`）不计入目录。

### 3. 已知技术债与风险

> **修复状态（2026-11-26）** —— 本节描述的是**修复前**的状态。
> ✅ 已修：3.1 数据丢失（缩进块原文透传）、3.3 跨作用域同名检测、3.6 导入跳过校验；新增 3.9「`name` 含 Windows 非法文件名字符」。
> ⚠️ 部分修：3.4 无鉴权 → 运行命令改绑 `127.0.0.1`，**真正的鉴权仍未加**。
> ❌ 结论更正：3.2「带引号二次转义」**原结论有误** —— 原代码本就有去引号处理，未改动。
> 未修：3.5 密钥脱敏口径、3.7 并发覆盖、3.8 扫描深度与路径覆盖。
> 逐项改法、验证证据与回滚方式见 [03-缺陷修复记录.md](03-缺陷修复记录.md)。

#### 3.1 🔴 数据丢失级：`mcpServers` 与 `hooks` 保存后消失

**机制**：`normalize_agent` 的收尾循环是

```python
for key, val in fm.items():
    if key in KNOWN_FIELDS:
        continue          # ← mcpServers / hooks 在 KNOWN_FIELDS 里
    agent["extra"][key] = val
```

`mcpServers` 和 `hooks` 在 `KNOWN_FIELDS` 中，**却不属于 `normalize_agent` 显式构造的任何字段**，因此它们既没进结构化对象，也没进 `extra` —— **读得进来，存不回去**。

`render_agent` 只输出已知字段 + `extra`，这两段配置在保存时被**静默删除**，用户无任何提示。

**影响面**：任何在 agent .md 里挂 MCP server 或 hooks 的用户，用 Agent Studio 打开再保存即丢失配置。

**修法**：把 `mcpServers` / `hooks` 从 `KNOWN_FIELDS` 移除（让它们走 `extra` 通道），或在 `normalize_agent` 里显式承载并在 `render_agent` 的顺序表里补上。

#### 3.2 🟠 带引号的标量值会被二次转义

**机制**：解析 `key: value` 时 **kv 分支不做去引号**（只有列表项分支做了 `.strip("\"'")`）。于是 `name: "worker"` 解析后是 `"worker"`（含引号）；渲染时 `yaml_scalar` 因首字符是 `"` 判定为不安全，输出 `json.dumps('"worker"')` → `"\"worker\""`。

**后果**：值被污染；且文件名由 `f"{name}.md"` 生成 → `"worker".md` 含双引号，**Windows 文件名非法**，写盘会抛异常。

**修法**：解析时对 kv 值做对称去引号（与列表项分支一致），或渲染前先判断值是否已被引号包裹。

#### 3.3 🟠 跨作用域同名遮蔽未检测

mockup 的 `scopeShadowNotice()` 会提示「全局作用域已有同名 agent —— 项目级优先，同名时全局那份会被遮蔽」，但**后端 `validate_agent` 只检查同一作用域内重名**（第 4 条规则）。

这正是「现状台账」发现 A 的具体表现：**UI 已经承认了这个风险，校验层却没覆盖**。用户以为工具会拦，实际不会。

#### 3.4 🟠 无鉴权

服务默认 `uvicorn backend.main:app --port 4317`（绑定 0.0.0.0）。CORS 限制只影响浏览器跨域读取，**不阻止直接 curl 调用**。而这个服务能读写 `~/.claude/settings.json` 与全部 agent 定义。

**修法**：至少绑定 `127.0.0.1`，或加一个本地 token。

#### 3.5 🟡 密钥脱敏值仍进浏览器

`/api/state` 返回的 `settings.secrets[k].masked` 是 `前4字符 + 中间星号 + 后4字符`，**这个脱敏串本身是随响应下发到前端的**。mockup 里的文案写「不进入浏览器」，与实现不符。

前后 4 字符对高熵密钥影响有限，但对短密钥（如 8 位）等于明文。

#### 3.6 🟡 导入路径跳过校验

`POST /api/agents/import` 直接 `backup_file` + `atomic_write(render_agent(...))`，**不跑 `validate_agent`**。可写入缺 `description`、非法 `permissionMode` 的 agent 文件。

#### 3.7 🟡 并发覆盖

- 两个浏览器标签页同时编辑同一 agent → 后写的覆盖先写的，无冲突检测（记忆系统的管理工具在这个点上做得更严，有「外部程序同时改动时提示冲突」的设计）
- `atomic_write` 的临时文件名固定为 `<name>.md.tmp`，并发时两个进程会互撞

#### 3.8 🟡 深度与路径覆盖有限

- 扫描深度上限 4 层 → 更深的项目扫不到
- 只读 `<root>/.claude/settings.json`，不读 `settings.local.json`（而本地项目常用后者）
- 只认 `~/.claude/`，不认 `~/.minimax/agents/`

### 4. 与 Skill Manager 方案的关系

Skill Manager 方案的「尚待确认」清单里列了：**Agent 类型 / 注册协议 / 来源平台范围 / 市场接入方式 / 权限模型 / 备份保留策略 / 签名校验策略 / 安全规则**。

Agent Studio 已经**部分回答**了其中几项：

| Skill Manager 待确认项 | Agent Studio 的现状 |
|---|---|
| Agent 类型 | 已有 —— 17 个官方 frontmatter 字段即为 agent 定义协议 |
| 注册协议 | 已有 —— 「`agents/<name>.md` + frontmatter」，无中央注册表 |
| 权限模型 | 部分 —— `permissionMode` 枚举 + `tools`/`disallowedTools` 粒度到工具名 |
| 备份保留策略 | 部分 —— 备份已实现，**保留策略（留几份、怎么清理）未定义**，界面也无恢复入口 |
| 签名 / 校验策略 | 部分 —— 结构校验已实现，**无签名、无内容哈希校验** |
| 来源平台范围 | 未覆盖 —— 只有 Claude Code 一侧 |
| 市场接入方式 | 完全未覆盖 —— 无「从别处安装 agent」的概念 |
| 安全规则 | 部分 —— 密钥脱敏 + 写前校验；无鉴权、无审计日志 |

**结论**：Agent Studio 不是 Skill Manager 的竞争品，而是它的一个**已落地的子集**。两者应该合并成一份 agent 类方案，而不是各做各的 —— 否则「Agent 类型」「权限模型」这两组问题会被解两遍。

### 5. 已否决 / 未采用的方案（从代码反推的既有决策）

| 决策 | 理由（从代码注释可见） |
|---|---|
| 不建影子数据库 | 「页面上看到的就是 Claude Code 会读的」 |
| 密钥不进浏览器 | 「token 一律脱敏只读」 |
| 写盘先备份再原子替换 | 防写坏与半截文件 |
| 手写正则解析而非引 YAML 库 | 只需支持 Claude Code 的 frontmatter 子集，避免依赖与解析歧义 |
| 未知字段保留而非丢弃 | 官方文档明确「Claude Code 会忽略无法识别的字段且不报错」，工具不应替用户清理 |

---

## [页面与核心流程]

### 模型配置页面（草案）

**默认入口：Agent 模型分配**

1. 选择当前项目，页面列出该项目已有的多个子 Agent。
2. 每行显示 Agent 名称、当前项目内的 tools 概览、模型配置档和模型 ID；tools 仅用于识别当前 Agent，不随配置档导入或修改。
3. 用户可逐行选择配置档，或勾选多个 Agent 后批量应用同一配置档。
4. 所有改动先进入未保存状态，用户检查后统一保存，也可取消恢复原值。
5. 页面明确提示：Agent 级 URL/Key 生效能力取决于 Claude Code 的配置作用域，尚待技术验证。

**模型字典入口**

1. 配置档列表显示名称、模型 ID、URL、来源、测试状态、凭据是否已保存及引用该配置档的 Agent；不展示 Key 或遮罩值。
2. 用户可手动新增/编辑，或选定项目设置文件导入白名单环境字段。
3. 导入时 Agent 文件、tools、提示词和权限不在导入范围；来源 Key 是否一并安全导入由用户明确选择，未导入时要求重新录入。
4. 连接测试显示结果、测试时间和脱敏错误摘要，不显示请求头/密钥。
5. 删除仍被引用的配置档时，说明引用位置并阻止删除；先改派或解除引用后再删。

交互原型：[`模型环境配置档原型`](引入-AgentStudio/mockup/model-profiles.html)。原型只演示流程，不连接本机文件或远程服务。

### 主体业务流程图（先看这个）

> 目的：图 + 文字看通全部业务。可视化版（可缩放、可评审）见 [AgentStudio-主体业务流程图.html](../40-预览/归档/AgentStudio-主体业务流程图.html)。

```mermaid
flowchart TD
    A["启动<br/>uvicorn · 127.0.0.1:4317"] --> B["扫描发现<br/>找出含 .claude 的目录"]
    B --> C["读取定义<br/>已知字段 + extra + _blocks"]
    C --> D["三栏展示<br/>作用域 · agent 列表 · 编辑器"]
    D --> E["编辑与校验<br/>后端校验是权威闸门"]
    E -->|有 error| E1["拒绝写入<br/>400 + 错误清单"]
    E -->|通过| F["写盘<br/>备份 → 原子替换"]
    F --> G["生效<br/>Claude Code 热加载"]
    G -.->|列表刷新，可继续编辑| D
```

**六个阶段各自在做什么**

1. **启动** —— uvicorn 起服务，默认绑 `127.0.0.1:4317`；读 `data/settings.json` 拿到扫描根与端口。
2. **扫描发现** —— os.walk 扫扫描根（默认 `E:\claudeProjects`，深度上限 4），找出含 `.claude` 的目录，生成全局 + 各项目作用域。
3. **读取定义** —— 解析 `agents/*.md`：已知字段进结构、未知字段进 `extra`、**嵌套块原文进 `_blocks`**（mcpServers / hooks 不丢）。
4. **三栏展示** —— 左：作用域列表；中：agent 卡片；右：编辑器 + 实时 `.md` 预览。顶部另有拓扑条与全局设置入口。
5. **编辑与校验** —— 前端即时校验只给反馈，**后端再校验一次才是权威闸门**（9 条 error / 4 条 warning）。
6. **写盘与生效** —— 先备份到 `data/backups/<时间戳>/`，再原子替换（写 `.tmp` 后 `replace()`）；Claude Code 热加载，数秒内生效。

阶段 04 → 05 → 06 构成**回路**：保存后列表刷新，可继续选下一个 agent 编辑，改动即时落到真实文件。

```mermaid
flowchart LR
    S1["全局设置"] --> S2["9 个白名单 env 键<br/>密钥脱敏只读"] --> S3["备份 → 原子替换"]
    I1["批量导入"] --> I2["逐条校验"] --> I3["合法写入 / 非法跳过回报"]
    X1["导出作用域"] --> X2["返回 JSON<br/>界面暂无入口"]
    D1["删除 / 改名"] --> D2["备份 → 清理旧文件 → 写入"]
```

- **全局设置** —— 顶栏入口，改 `~/.claude/settings.json` 的 env；只开放 9 个可安全编辑的键，2 个密钥键脱敏只读，「（不设置）」= 删键。
- **批量导入** —— 逐条过校验，合法写入、非法进 `skipped` 回报，不污染目录。
- **导出作用域** —— `GET /api/export?scopeId=` 返回该作用域全部 agent 的 JSON；后端已就绪，**界面暂无入口**。
- **删除 / 改名** —— 删除走「二次确认 → 备份 → 删」；改名检测 `_file ≠ name.md` 后「备份旧文件 → 删旧 → 写新」，避免同目录重名导致其中一个永远不生效。

### 1. 界面结构（mockup 四区）

```
┌─ 顶栏 ─────────────────────────────────────────────────────┐
│ Agent Studio [静态模拟·数据为演示]   扫描根 E:\claudeProjects │
│                              [重新扫描]  [全局设置]        │
├─ 拓扑条 ───────────────────────────────────────────────────┤
│ 主 AGENT（会话）──▶ 子 AGENT ──▶ 子 AGENT                   │
├──────────┬───────────────┬────────────────────────────────┤
│ 作用域    │ 子 Agent 列表  │ 编辑器                          │
│ (左 250) │ (中 320)      │ (右 flex)                       │
│          │               │  ┌─ 表单 ────┬─ 生成结果预览 ─┐ │
│ 全局      │ 卡片：名称     │  │ name      │ .md 全文       │ │
│ └ 项目组  │  description  │  │ descript. │ + 目标路径      │ │
│   └ 项目  │  模型徽章      │  │ model     │                │ │
│          │  工具 chips    │  │ permMode  ├─ 校验结果 ────┤ │
│          │  复制/删除     │  │ tools     │ ✕ / ! / ✓      │ │
│          │  [+ 新建]      │  │ maxTurns  │                │ │
│          │               │  │ compact   │                │ │
│          │               │  │ effort    │                │ │
│          │               │  │ isolation │                │ │
│          │               │  │ body      │                │ │
├──────────┴───────────────┴────────────────────────────────┤
│ 状态栏：模拟模式·不会写入任何真实文件 │ 字段遵循官方 frontmatter │
└───────────────────────────────────────────────────────────�┘
```

### 2. 核心流程

#### 2.1 打开 → 选定作用域 → 选定 agent → 编辑 → 校验 → 保存

| 步 | 界面动作 | 对应 API | 关键行为 |
|---|---|---|---|
| 1 | 启动 | `GET /api/state` | 返回全部作用域 + 模型目录 + settings + 配置 |
| 2 | 点作用域 | — | 切换 scopeId，自动选中第一个 agent |
| 3 | 点 agent 卡片 | — | 载入草稿到编辑器，右栏实时渲染 .md |
| 4 | 改字段 | — | 前端实时更新预览（不等后端） |
| 5 | 点「校验」 | `POST /api/validate` | 返回 error/warning，错误为红色、警告为黄色 |
| 6 | 点「保存」 | `POST /api/agents/save` | 后端**再校验一次**，有 error 直接 400 不写 |

> **设计要点**：前端校验只是即时反馈，**后端校验才是权威闸门**。前端绕过直接调 API 也写不进非法 agent。这个双层设计是对的。

#### 2.2 新建

`+ 新建` → 生成草稿（`name: new-agent`，默认工具 `Read/Grep/Glob`，提示词骨架含「职责 / 回报格式」）→ 填 description 与 body → 校验 → 保存 → 写入 `<scope>/.claude/agents/<name>.md`

#### 2.3 改名（易错路径）

```
原：agents/worker.md，name = worker
改：name = builder
     ↓
save 时 _file = "worker.md" ≠ "builder.md"
     ↓
备份 worker.md → 删除 worker.md → 写入 builder.md
```

**注意**：此路径要求前端回传 `_file` 字段。mockup 没有这个字段，React 前端实现时必须补上，否则改名将产生同名文件。

#### 2.4 删除

`🗑` → 二次确认 → `POST /api/agents/delete` → **先备份再删** → 返回该作用域最新列表

#### 2.5 全局设置

顶栏「全局设置」→ 弹窗 → 编辑 `~/.claude/settings.json` 的 `env`：

- 后端白名单 **9 键**：`ANTHROPIC_MODEL`、四个 `ANTHROPIC_DEFAULT_*_MODEL`、`CLAUDE_CODE_AUTO_COMPACT_WINDOW`、`CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS`、`CLAUDE_CODE_SUBAGENT_MODEL`、`API_TIMEOUT_MS`
- 密钥 2 键只读脱敏
- 保存 → 备份 → 原子替换

> mockup 只演示了 8 行，缺 `API_TIMEOUT_MS`。

### 3. mockup ↔ 后端接口对应表

| 界面元素 | 调用的 API | 后端是否实现 |
|---|---|---|
| 启动加载 | `GET /api/state` | ✅ |
| 重新扫描 | `POST /api/scan` | ✅（mockup 仅提示文案） |
| 校验 | `POST /api/validate` | ✅ |
| 保存 | `POST /api/agents/save` | ✅ |
| 删除 | `POST /api/agents/delete` | ✅ |
| 预览渲染 | `POST /api/preview` | ✅（mockup 前端本地渲染，未调后端） |
| 全局设置保存 | `POST /api/settings/save` | ✅（mockup 仅提示文案） |
| 复制 | 无 | ❌ |
| 导出 | `GET /api/export` | ✅ 但界面无入口 |
| 导入 | `POST /api/agents/import` | ✅ 但界面无入口 |

### 4. 异常与边界路径

| 情况 | 当前行为 | 期望行为（建议） |
|---|---|---|
| 后端启动但 `frontend/dist` 缺失 | `/` 返回 JSON 提示「前端还没构建」 | 保持，但提示里应给出具体命令 |
| 非法 agent 保存 | 400 + 错误列表 | ✅ 正确 |
| 导入非法 agent | 既有修复记录称已逐条校验，非法项跳过并回报；本轮未重新验证代码 |
| 目标文件被外部程序改动 | 静默覆盖 | 提示冲突（对照记忆系统的设计） |
| 磁盘写失败（权限/文件名非法） | 未捕获异常 → 500 | 应返回可读错误 |
| 同名 agent 跨作用域 | 不提示 | 补「全局↔项目同名遮蔽」检查 |
| 备份目录无限增长 | 无清理策略 | 定义保留策略（数量或天数） |

---

## [数据模型草案]

> 本节为草案，未经用户确认。

### 1. Agent 数据模型（`.claude/agents/<name>.md`）

| 字段 | 类型 | 必填 | 校验 | 说明 |
|---|---|---|---|---|
| `name` | string | ✅ | ≤256、无 `:`、同目录唯一 | 文件名由它决定 |
| `description` | string | ✅ | 估算 ≤500 token（警告） | **主 agent 靠它决定何时派工** |
| `model` | string | ❌ | 未知模型 id 警告 | 空 = 继承主模型 |
| `tools` | list\<string\> | ❌ | 非空列表 | 空 = 继承全部工具 |
| `disallowedTools` | list\<string\> | ❌ | — | 界面暂无编辑入口 |
| `permissionMode` | enum | ❌ | 枚举校验 | 空 = 继承会话 |
| `maxTurns` | int | ❌ | ≥1 | 空 = 不限 |
| `autoCompactWindow` | int | ❌ | ≥100000 | 空 = 用默认 |
| `effort` | enum | ❌ | — | low/medium/high/xhigh/max |
| `isolation` | enum | ❌ | — | 空 / worktree |
| `skills` | list\<string\> | ❌ | — | 界面暂无编辑入口 |
| `background` | bool | ❌ | — | 界面暂无编辑入口 |
| `omitClaudeMd` | bool | ❌ | — | 界面暂无编辑入口 |
| `memory` | string | ❌ | — | 界面暂无编辑入口 |
| `initialPrompt` | string | ❌ | — | 界面暂无编辑入口 |
| `mcpServers` | map | ❌ | — | 既有修复记录称通过缩进块原文透传保留；需以前后端完整链路验证为准 |
| `hooks` | map | ❌ | — | 既有修复记录称通过缩进块原文透传保留；需以前后端完整链路验证为准 |
| `body` | string | ❌ | 非空（警告） | 系统提示词 |
| `extra` | map | — | — | 未知字段原样保留 |

### 2. 作用域模型

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | string | `global` 或 `p-<sha1前10>` |
| `kind` | enum(`global` / `project`) | — |
| `label` | string | 显示名（项目名 / 「全局（所有项目）」） |
| `root` | string | 全局为 `~/.claude`，项目为项目根 |
| `agentsDir` | string | `<root>/.claude/agents` |
| `settingsPath` | string | `<root>/.claude/settings.json` |
| `mainModel` | string | 会话主模型 |
| `baseUrl` | string | `ANTHROPIC_BASE_URL` |
| `hasSettings` | bool | 是否存在 settings 文件 |
| `agents` | list\<Agent\> | 该作用域下的子 agent |

### 3. 模型环境配置档（草案）

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | string | 配置档稳定标识 |
| `name` | string | 用户可读名称 |
| `model` | string | `ANTHROPIC_MODEL` 值 |
| `baseUrl` | string | `ANTHROPIC_BASE_URL`；列表可见 |
| `timeoutMs` | string / int | `API_TIMEOUT_MS` |
| `autoCompactEnabled` | bool | 自动压缩开关 |
| `credentialRef` | string | 安全凭据存储引用；不能是明文 Key |
| `credentialState` | enum | `missing` / `saved`；仅表达是否有凭据，不返回内容 |
| `source` | object | 来源类型及源项目/设置文件位置 |
| `lastTest` | object | 测试状态、时间、脱敏摘要 |

### 4. Agent 与模型配置关联（草案）

| 字段 | 类型 | 说明 |
|---|---|---|
| `scopeId` | string | 当前 Agent 所在项目作用域 |
| `agentName` | string | 当前作用域里的 Agent 名称 |
| `profileId` | string / null | 选中的模型环境配置档；空表示继承会话默认 |
| `updatedAt` | datetime | 最近一次分配修改时间 |

配置档可被多个 Agent 引用。删除被引用配置档前必须解除或变更所有关联。以上数据模型均为草案；Claude Code 是否支持该关联的逐 Agent 生效方式待技术验证。

### 5. 备份模型

| 项 | 值 |
|---|---|
| 目录 | `data/backups/<YYYYMMDD-HHMMSS>/` |
| 文件名 | `<原文件名>.<路径sha1前8>.bak` |
| 触发时机 | save / delete / import / settings 写盘前 |
| 保留策略 | **未定义** —— 无自动清理，无数量上限 |
| 恢复入口 | **无** —— 文件在磁盘上，界面不提供回滚 |

### 6. 工具自身配置模型（`data/settings.json`）

| 字段 | 类型 | 默认 | 说明 |
|---|---|---|---|
| `scanRoots` | list\<string\> | `["E:\\claudeProjects"]` | 扫描根，可通过 `/api/scan` 改 |
| `port` | int | `4317` | 服务端口 |

> 当前该文件**尚不存在**，首次运行时由代码默认值兜底。
