---
type: note
status: active
created: 2026-07-25
---

# 知识库（Obsidian Vault）

大学教师个人知识库：科研、教学、家庭三大领域。用 Obsidian 打开本目录（`knowledge/`）即为 vault 根。

## 目录结构

```
knowledge/
├── 00-inbox/        # 收件箱：随手记，每周清空归位
├── 10-科研/          # 课题、论文、学术阅读
├── 20-教学/          # courses/（按课程）+ students/（按学生）
├── 30-家庭/          # 孩子的上学、学习、运动、健康
└── _meta/           # 库自身的规则、模板、总索引（HOME.md）
```

## 核心约定（详见 `_meta/命名与归档规则.md`）

1. **顶层只放领域**，编号以 10 为步长，新领域只增不改（如 `40-xxx/`）。
2. **领域内新单元 = 新文件夹**（一门课、一个课题、一个孩子），从 `_meta/templates/` 复制模板创建。
3. **归档不出领域**：完结内容进本领域 `_archive/`，或仅改 frontmatter `status: archived`。
4. **附件不出领域**：Obsidian 已配置为自动存入当前笔记同级 `_attachments/`。

## 入口

- 总索引：[[_meta/HOME|HOME]]
- 每个领域根下有 `_MOC.md` 作为该领域地图页。

## 历史

2026-07-25 重构。旧内容（AI 工具链规范等）见 git 历史 `267c959`。
