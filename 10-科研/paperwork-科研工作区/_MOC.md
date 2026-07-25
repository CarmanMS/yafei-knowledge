---
type: note
status: active
created: 2026-07-25
updated: 2026-07-26
topic: 科研工作区（paperwork）
---

# 科研工作区 · 地图

> 本单元对应源目录 `repos/research/paperwork`，现已将全部有价值文件复制到知识库内。
> 原始文件保留在源目录作为 Git 版本控制参考；知识库内文件供 Obsidian 直接访问。

## 研究方向（算子空间理论）
- **弱局部反射性 / 局部反射性**（已发表 + 在投姊妹篇）
- **p-Mapping Spaces**（p-算子空间在 Lp 上的映射空间）
- **p-Exactness / Nuclearity**（p-正合性、核性、OAP）
- **完全 1-和映射空间的核性**（E19-143 投稿）
- **文献追踪**（arXiv 新帖与候选论文的自动分析）

## 本单元导航

### 索引笔记
- [[论文清单]] — 每篇论文：状态 / 主文件 / 编译命令 / 对应 PDF
- [[参考文献]] — 参考文献PDF 目录下关键文献索引
- [[文献追踪]] — arXiv 新帖与候选论文跟踪说明
- [[工具脚本]] — 辅助脚本索引（工具，非知识本体）

### 研究笔记
- [[笔记-弱局部反射性]] — 已发表论文《Any dual operator space is weakly locally reflexive》要点
- [[核性OAP精确性证明]] — Nuclearity_OAP_Exactness_Proof.tex 的要点笔记
- [[p-ALLP论文]] — E19-143 投稿：完全 1-和映射空间的核性

### 文献追踪笔记
- [[arXiv候选论文分析]] — 候选论文深度分析报告汇总
- [[arXiv新论文追踪]] — 按方向分桶的 arXiv 新论文清单

## 源目录 → 知识库路径对应

| 源目录 | 知识库内路径 | 说明 |
|--------|-------------|------|
| `papers/` | `论文源码/` | LaTeX 源稿、PDF、分析报告（排除 .git 和编译产物） |
| `papers/arxiv_candidates/` | `论文源码/arxiv_candidates/` | 候选论文及分析报告 |
| `papers/arxiv_new/` | `论文源码/arxiv_new/` | 按方向分桶的新论文 PDF |
| `references/` | `参考文献PDF/` | 关键外文文献 PDF |
| `resources/` | `资源/` | 模板、PPT、申请书等 |
| `scripts/` | `脚本/` | Python 脚本及 data/ 目录 |
| `archive/` | `历史归档/` | 20201107 旧稿（仅 .tex 和 .pdf，排除 .rar） |

## 知识库结构

```
paperwork-科研工作区/
├── _MOC.md                    ← 本文件
├── _attachments/
├── 论文清单.md
├── 参考文献.md
├── 文献追踪.md
├── 笔记-弱局部反射性.md
├── 工具脚本.md
├── arXiv候选论文分析.md        ← 新增
├── arXiv新论文追踪.md          ← 新增
├── p-ALLP论文.md              ← 新增
├── 核性OAP精确性证明.md        ← 新增
├── 论文源码/                   ← 从 papers/ 复制
│   ├── arxiv_candidates/
│   ├── arxiv_new/
│   ├── E19-143/
│   ├── Local_Reflexivity/
│   ├── p-Mapping_Spaces/
│   ├── Revised_Paper/
│   └── *.tex（根目录源稿）
├── 参考文献PDF/                ← 从 references/ 复制
├── 资源/                       ← 从 resources/ 复制
├── 脚本/                       ← 从 scripts/ 复制
└── 历史归档/                   ← 从 archive/ 复制（排除 .rar）
```

## 核心技术关系

```
经典 (p=2):  nuclearity ──► exactness ──► local reflexivity
                  │              │                │
             Kirchberg      Effros-Haagerup    局部自反
                  │              │                │
                  └──────────────┴────────────────┘

p-setting (当前):
p-nuclearity ═════► p-exactness ═════► p-local reflexivity
     │  (未证明!)        │  (未证明!)       │
     │                   │                 │
  三大阻碍:          Condition C'_p    Condition C''_p
  • 无 Arveson-       的等价性?         的等价性?
    Wittstock
  • 双对偶张量范数桥接
  • M_n 的 p-nuclear
    性质未建立
```

> 关键开放问题：$B(\ell_p^n)$ 是否满足 $C'_p$？若成立则打通 p-核性→p-精确性。
