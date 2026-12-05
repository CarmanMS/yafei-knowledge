---
type: note
status: active
created: 2026-07-25
---

# 🏠 HOME — 知识库总索引

## 领域入口

- 📥 [[00-inbox/README|收件箱]] — 随手记，每周清
- 🔬 [[10-科研/_MOC|科研]] — 课题 · 论文 · 学术阅读（已有：算子空间理论 `paperwork` 工作区）
- 📚 [[20-教学/_MOC|教学]] — 课程 · 学生指导
- 🏡 [[30-家庭/_MOC|家庭]] — 孩子的上学 · 学习 · 运动 · 健康

## 快速操作

- 新建笔记前：先想清楚属于哪个领域，再从 [[_meta/templates/笔记模板|模板]] 复制。
- 不确定放哪：先丢 `00-inbox/`，每周整理一次。
- 规则忘了看：[[_meta/命名与归档规则|命名与归档规则]]
- 插件怎么装：[[_meta/插件建议|插件建议]]

## 模板

- [[_meta/templates/笔记模板|笔记]] · [[_meta/templates/课程模板|课程]] · [[_meta/templates/课题模板|课题]] · [[_meta/templates/人物模板|人物]] · [[_meta/templates/日志模板|日志]]

## 进行中（手动维护或装 Dataview 后自动化）

> 装好 Dataview 插件后，可用以下查询自动列出所有进行中的课题/课程：
>
> ```dataview
> TABLE type, created FROM "" WHERE status = "active" AND type != "note" SORT created DESC
> ```
