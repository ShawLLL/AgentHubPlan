# M1 · 实施计划

> 状态：**已拍板（2026-12-03）** ｜ 配套：[功能规格](./m1-feature-spec.md) · [测试清单](./m1-test-checklist.md) ｜ 架构依据：[壳子设计](D:\AgentManageSystem\00-管理模型\05-工作台壳子设计.md)

## 前置事实（已核实）

- 共享库位置：`E:\claudeProjects\my-project\Memory Project\storage-system\memory_store\`，8 动词门面自 `__init__.py` 导出；M1 用 `list` / `recall` / `stats` + `models` 数据类 + `errors` 异常层级 + `paths.data_root()`。
- 记录字段：`source`（standard|native）、`channel`（manual|session-end|import|ai-draft）——即 R-01/R-06 双字段的现成实现，不需要新表。
- 项目隔离由库内 `ProjectRequiredError` 强制；项目枚举无现成动词，管理端自扫 `data_root()` 子目录。

## 实施步骤

| # | 步骤 | 产出 |
|---|---|---|
| 1 | 后端骨架：`backend/main.py`（FastAPI，绑 127.0.0.1:8765）+ 共享库接入（`MEMORY_STORAGE_PATH` 环境变量或配置默认指向 storage-system，`sys.path` 注入，**不改 storage-system 任何文件**） | 可启动的空宿主 |
| 2 | `backend/routers/memory_admin.py`：规格表 4 个只读接口 + 错误映射 | 只读 API |
| 3 | 前端脚手架：`frontend/` Vite + React + TypeScript（`npm create vite`），双页签骨架（记忆/总览占位）；**CSS 从第一天起建语义 token 层**（分类色/状态色分离，组件只引用 token，见功能规格「UI 约束落地」表） | 可跑的前端 |
| 4 | P1 记忆日志页：项目列表 → 记忆列表（筛选/搜索）→ 详情；四态呈现 | M1 界面 |
| 5 | 联调验证：对真实 `E:\claudeMemory` 数据走测试清单全项 | M1 关账依据 |

## 涉及文件与位置

```
backend/main.py                 新建
backend/routers/memory_admin.py 新建
backend/config.py               新建（存储根路径注入，M1 唯一配置项）
frontend/                       Vite 脚手架 + src/pages/MemoryLog.tsx
```

## 架构理由

- 经共享库而非直连：项目过滤/锁/双区合并检索都在库内，绕过即失去既有防线（R-f 多进程并发约束）。
- M1 不建 `common\` 通用件、不建 Worker——只读浏览用不到；骨架留给 M2（编辑安全）再立。
- 端口取 8765（避开存储侧 MCP 与 4317 旧端口）。

## 约束

1. **只读**：代码评审时 grep 确认无 `remember/update/forget/restore/reindex` 调用。
2. **不改 storage-system**：注入路径使用，不提交任何对 `E:\claudeProjects\my-project\` 的改动。
3. 密钥不进 git；`E:\claudeMemory\` 真实数据只在验收时读。
4. 每步完成 commit 一次（本仓库内），过 .gitignore 与密钥扫描两道闸。
