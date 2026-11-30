# Skill Manager 数据模型草案

> 初稿 0.1｜概念模型，不是最终数据库 DDL；字段、基数和命名需结合后端选型评审。

## 1. 核心实体

| 实体 | 目的 | 关键字段示例 |
|---|---|---|
| Workspace | 隔离一组配置与资产视图 | id、name、storageRoot、createdAt |
| Source | 外部或本地来源 | id、type、location、credentialRef、status、lastCheckedAt |
| Skill | 逻辑身份，不等同于某个版本目录 | id、name、description、originSourceId、createdAt |
| SkillVersion | 不可变版本快照 | id、skillId、kind、versionLabel、commitId、contentHash、parentVersionId、reviewStatus |
| Candidate | 一次发现/导入待审核内容 | id、sourceId、skillId、versionId、scanStatus、createdAt |
| Project | 已注册本地项目 | id、name、rootPath、agentType、lastScannedAt |
| ProjectSkill | 项目当前 Skill 安装关系 | id、projectId、skillId、currentVersionId、baselineVersionId、localPath、localState |
| Deployment | 部署/升级批次或单项记录 | id、projectId、status、startedAt、finishedAt、backupId、rollbackStatus |
| DeploymentItem | 批次中的一个 Skill 操作 | id、deploymentId、skillId、fromVersionId、toVersionId、result |
| MergeSession | 三方差异和人工融合会话 | id、projectSkillId、baseVersionId、localSnapshotId、targetVersionId、status |
| MergeDecision | 文件/冲突点的决定 | id、mergeSessionId、filePath、hunkKey、choice、editedContentRef、reviewer |
| SecurityFinding | 扫描风险证据 | id、candidateId、ruleId、severity、filePath、evidence、disposition |
| Task | 后台任务生命周期 | id、type、status、progress、inputRef、resultRef、errorSummary |
| AuditEvent | 审计历史 | id、actor、action、objectType、objectId、inputVersion、outputVersion、timestamp |
| Backup | 可恢复快照 | id、scope、storageRef、createdAt、verifiedAt、retentionState |
| AIProvider / ModelRoute | AI 配置及任务路由 | providerId、modelId、taskType、credentialRef、enabled |

## 2. 关系

- 一个 Source 可发现多个 Skill；同一个逻辑 Skill 可由多个来源提供，需定义匹配/去重策略。
- 一个 Skill 可有多个 SkillVersion；版本应不可变，修改生成新快照。
- Candidate 指向待审核的 SkillVersion，并保存扫描状态。
- Project 与 Skill 通过 ProjectSkill 多对多关联；ProjectSkill 同时引用当前版本和部署基线。
- Deployment 包含多个 DeploymentItem；每项关联备份与输入/输出版本。
- MergeSession 关联一个项目副本、基线和目标版本；包含多个文件/冲突决策。
- SecurityFinding 属于候选或版本；AuditEvent 可关联实体、任务及部署。
- Task 的结果引用 Candidate、Deployment、MergeSession 或 Backup 等产物。

## 3. 重要建模规则

1. Skill 是稳定身份；版本是内容快照；候选是审核流程对象，三者不可混为一条记录。
2. 部署基线必须保留，即使项目文件后来发生本地变化；这是三方升级比较的必要输入。
3. 安全扫描结果绑定被扫描的内容哈希，内容改变后旧结果不能直接视为有效。
4. 版本内容应可追溯到来源、父版本及融合决策。
5. 项目本地 Skill 可以没有中央 Skill ID；提取时再建立匹配或新建身份。
6. 删除优先采用归档/软删除和历史保留；物理清理与保留政策待定。

## 4. 一致性与事务建议

- 关系数据库存元数据与状态，Git/文件系统存内容；数据库事务无法天然覆盖外部文件写入。
- 用 Task/Deployment 状态机记录跨存储操作进度，结合临时目录、内容哈希、备份和恢复点处理崩溃。
- 每个写操作记录输入版本 ID，提交前检查当前版本未变化；冲突时要求重新计算。
- 内容按哈希识别，避免同一快照被误认作不同版本；哈希算法待确认。

## 5. 待核对

- 一个 Skill 跨多个 Source 的身份匹配规则和重名处理。
- 版本标签采用语义版本、来源标签还是内部递增 ID。
- 项目安装路径是否允许一个项目内同名多份 Skill。
- MergeDecision 的粒度、文本/二进制文件处理，以及差异算法。
- Workspace 是否需要真正的多用户隔离或只是本地配置分组。
- 审计事件保留与不可篡改要求，备份保留期和清理策略。
