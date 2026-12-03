# BankCompliance Week 1 Execution Tracker

## 1. Baseline

- Project: `BankCompliance`
- Tracking Window: `2026-05-04` to `2026-05-08`
- Goal: 打通最小可运行链路 `Source Registry -> Ingestion -> Candidate Rule -> Human Review -> Audit Trail`
- Tracking Rule: 每完成一项任务，必须同步更新本文件中的任务状态、实际完成时间、输出物、完成证据、影响评估、下一步
- Status Legend:
  - `Not Started`
  - `In Progress`
  - `Blocked`
  - `Done`

## 2. Weekly Status

| Item | Value |
|---|---|
| Overall Status | In Progress |
| Current Phase | Architecture Baseline |
| Last Updated | 2026-05-04 |
| Current Focus | A1 领域模型梳理与表结构设计 |
| Next Milestone | M1 Scope + DB baseline |

## 3. Milestones

| Milestone | Target | Status | Notes |
|---|---|---|---|
| M1 Scope + DB baseline | Day 1 EOD | In Progress | 计划和追踪台账已建立，待完成表结构与持久化方案 |
| M2 Source -> Document | Day 3 EOD | Not Started | 依赖 B1 B2 B3 |
| M3 Rule -> Review -> Audit | Day 4 EOD | Not Started | 依赖 C1 C2 C3 |
| M4 Frontend integration + smoke test | Day 5 EOD | Not Started | 依赖 D1 D2 D3 E1 |
| M5 Weekly closure + next backlog | Day 5 EOD | Not Started | 依赖 E2 |

## 4. Task Tracker

| ID | Status | 任务 | 工期 | 依赖 | 输出物 | 完成标准 | Plan Start | Plan Finish | Actual Finish | Evidence | Notes | Next Step |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P0 | Done | 项目启动与基线冻结 | 0.5天 | 无 | 周计划、范围、风险清单、任务台账 | 范围/目标/验收标准确认 | 2026-05-04 | 2026-05-04 | 2026-05-04 | `doc/Weekly-Execution-Tracker.md` `outputs/weekly-project-tracker-20260504/BankCompliance-Weekly-Project-Tracker.xlsx` | 已完成周目标、阶段范围、追踪方式定义 | 开始 A1 |
| A1 | In Progress | 领域模型梳理与表结构设计 | 0.5天 | P0 | ERD、核心表清单 | 覆盖 `reg_source / reg_document / candidate_rule / review_decision / audit_event / workflow_run` | 2026-05-04 | 2026-05-04 |  |  | 当前优先任务 | 完成核心表结构初稿 |
| A2 | Not Started | 持久化技术方案与迁移框架落地 | 0.5天 | A1 | DB 接入、migration 初始化 | 本地可执行迁移 | 2026-05-04 | 2026-05-04 |  |  |  | 完成 migration scaffold |
| A3 | Not Started | 仓库数据访问层改造 | 0.5天 | A2 | repository/service 骨架 | 不再依赖 `DemoStore` 主路径 | 2026-05-05 | 2026-05-05 |  |  |  | 开始 repository/service 分层 |
| B1 | Not Started | Source Registry 入库与初始化 | 0.5天 | A3 | source seed/import 脚本 | `source-registry.json` 可导入数据库 | 2026-05-05 | 2026-05-05 |  |  |  | 接入 source seed |
| B2 | Not Started | Regulatory Document 模型与入库 | 0.5天 | A3 | `reg_document` 写入链路 | 可创建并查询原始/规范化文档记录 | 2026-05-06 | 2026-05-06 |  |  |  | 完成 document persistence |
| B3 | Not Started | 最小 ingestion 流程 | 0.5天 | B1 B2 | fetch/normalize 命令或任务 | 可从 1-2 个样例源生成文档记录 | 2026-05-06 | 2026-05-06 |  |  |  | 跑通 sample source |
| C1 | Not Started | Candidate Rule 生成主链路 | 0.5天 | B3 | candidate rule service | 可从文档生成 candidate rule | 2026-05-07 | 2026-05-07 |  |  |  | 连接 candidate rule 生成 |
| C2 | Not Started | Review 决策持久化 | 0.5天 | C1 | review decision API/DB | 审批结果落库且状态可回查 | 2026-05-07 | 2026-05-07 |  |  |  | 接 review lifecycle |
| C3 | Not Started | Audit Trail 落地 | 0.5天 | C2 | audit event 记录与查询 | 每次关键动作都能追溯 | 2026-05-07 | 2026-05-07 |  |  |  | 完成 audit chain |
| D1 | Not Started | Regulatory Watch 页面切真实数据 | 0.5天 | B3 C1 | 前端联调 | 列表/详情来自真实 API | 2026-05-08 | 2026-05-08 |  |  |  | 联调 Regulatory Watch |
| D2 | Not Started | Rule Review 页面切真实数据 | 0.5天 | C2 | 前端联调 | 审批动作真实生效 | 2026-05-08 | 2026-05-08 |  |  |  | 联调 Rule Review |
| D3 | Not Started | Audit 页面切真实数据 | 0.5天 | C3 | 前端联调 | 时间线可追溯审批链路 | 2026-05-08 | 2026-05-08 |  |  |  | 联调 Audit Timeline |
| E1 | Not Started | 冒烟测试与缺陷修复 | 0.5天 | D1 D2 D3 | 测试记录、缺陷单 | 主链路通过 | 2026-05-08 | 2026-05-08 |  |  |  | 执行 smoke test |
| E2 | Not Started | 周验收与下周计划 | 0.5天 | E1 | 周报、差异分析、下周 backlog | 状态清晰，可继续推进 | 2026-05-08 | 2026-05-08 |  |  |  | 输出周总结 |

## 5. Update Log

| Date | Task ID | Change | Updated By | Evidence | Impact on Plan |
|---|---|---|---|---|---|
| 2026-05-04 | P0 | 基线建立完成，进入 A1 | Codex | `doc/Weekly-Execution-Tracker.md` | 本周计划进入执行态 |

## 6. Risks and Blockers

| ID | Type | Status | Description | Impact | Owner | Mitigation / Action | Due Date |
|---|---|---|---|---|---|---|---|
| R-01 | Risk | Open | 持久化方案和实际本地运行环境可能存在偏差 | 影响 A2/A3 节奏 | Tech Lead | 首周仅落核心表和最小迁移路径 | 2026-05-04 |
| R-02 | Risk | Open | 样例源 HTML/PDF 解析差异可能扩大实现范围 | 影响 B3 | Backend | 本周只支持 1-2 个代表性源 | 2026-05-06 |
| R-03 | Risk | Open | API DTO 若频繁变化会拖慢前端联调 | 影响 D1/D2/D3 | PM + Backend | 在 C3 完成前冻结接口字段 | 2026-05-07 |

## 7. Traceability

| Requirement | Design Reference | Task IDs | Delivery Evidence | Test Evidence | Status |
|---|---|---|---|---|---|
| 持久化核心监管工作流数据 | Detailed Technical Design / Database Design | A1 A2 A3 |  |  | In Progress |
| Source Registry 生产化基线 | System Architecture / Source Registry Module | B1 |  |  | Not Started |
| Document ingestion and normalization | Monitoring Design / Stage 1-3 | B2 B3 |  |  | Not Started |
| Candidate rule packaging | Monitoring Design / Stage 4-7 | C1 |  |  | Not Started |
| Human review and approval | Detailed Technical Design / Human Approval Flow | C2 |  |  | Not Started |
| Audit control and traceability | Monitoring Design / Audit Control | C3 D3 |  |  | Not Started |
| 真实数据驱动的前端工作台 | UX/UI Spec / Regulatory Watch / Rule Review / Audit | D1 D2 D3 |  |  | Not Started |

## 8. Update Rules

每次完成一项任务时，必须同步做以下更新：

1. 在 `Task Tracker` 中把对应任务状态改为 `Done`
2. 补充 `Actual Finish`
3. 填写 `Evidence`
4. 在 `Notes` 中记录是否有偏差、问题、范围变化
5. 更新 `Next Step`
6. 在 `Update Log` 中追加一条变更记录
7. 如果影响后续任务，更新 `Weekly Status`、`Milestones`、`Risks and Blockers`

建议更新模板：

```md
| 2026-05-XX | A1 | Completed core domain model and table list | <owner> | <file/path> | No schedule impact / or describe impact |
```

