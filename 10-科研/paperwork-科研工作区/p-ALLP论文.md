---
type: note
status: active
created: 2026-07-26
tags:
  - 科研/算子空间
  - 科研/核性精确性
---

# p-ALLP 论文

> 论文 *On Nuclearity of Completely 1-Summing Mapping Spaces*（Z. Dong, Y.F. Zhao）
> 投稿号：E19-143（Acta Mathematica Sinica）
> 主文件：[E19-143.tex](论文源码/E19-143/E19-143.tex) | [PDF](论文源码/E19-143/E19-143.pdf)

## 论文信息

- **标题**：On Nuclearity of Completely 1-Summing Mapping Spaces
- **作者**：Zhe Dong, Yafei Zhao
- **投稿状态**：投稿（编号 E19-143）
- **基金支持**：国家自然科学基金（No. 11871423）

## 研究内容

本文研究完全 1-和映射空间 $(\Pi_1(\cdot,\cdot), \pi_1(\cdot))$ 系统中的核性问题。

### 核心概念
- **完全 1-和映射空间** $(\Pi_1(\cdot,\cdot), \pi_1(\cdot))$
- **完全积分映射空间** $(\mathcal{I}(\cdot,\cdot), \iota(\cdot))$
- **WEP（弱期望性质）**

### 主要结果
- **归约定理（Theorem 3.1）**：WEP + $V^*$ 经典局部自反 ⇒ $V$ 在 $(\Pi_1, \pi_1)$ 系统中局部自反
- **推论（Corollary 3.2）**：满足 WEP 的 C\*-代数在 $(\Pi_1, \pi_1)$ 系统中局部自反
- **具体例子**：核 C\*-代数、交换 C\*-代数、$B(H)$、可补离散群的约化 C\*-代数

### 技术路线
1. 在积分映射系统 $(\mathcal{I}, \iota)$ 中建立局部自反性
2. 利用 $\Pi_1$ 与 $\mathcal{I}$ 在有限维空间上的重合，将结论转移到 $(\Pi_1, \pi_1)$ 系统
3. WEP 提供了从 $V$ 到 $B(H)$ 的完全压缩期望，桥接了核性与局部自反性

## 与其他工作的关联

- **[[核性OAP精确性证明]]**：本文的归约思路（通过映射空间系统）与 Nuclearity_OAP_Exactness_Proof.tex 中的 p-setting 推广尝试一脉相承
- **[[笔记-弱局部反射性]]**：弱局部反射性证明了任意对偶算子空间的自反性，本文进一步在 1-和映射系统中研究核性
- **p-Mapping Spaces（Zhao-Dong）**：p-映射空间理论为本文在 p-setting 中的推广提供了工具
  - $\Pi_1^p(V,W)$：p-完全 1-和映射（local mapping ideal）
  - $\mathcal{I}_p(V,W)$：p-完全积分映射（local mapping ideal）
  - p-local reflexivity 等价刻画：$\mathcal{I}_p(V, W^*) \cong (V \check{\otimes}_p W)^*$

## 开放问题
- $(\Pi_1^p, \pi_1^p)$ 系统中是否成立类似的归约定理？
- p-WEP 的定义与性质是否可推广？
- $B(\ell_p^n)$ 在 $(\Pi_1^p, \pi_1^p)$ 系统中的行为？

## 关联
- [[论文清单]] §4 E19-143
- [[核性OAP精确性证明]] — p-setting 推广
- [[笔记-弱局部反射性]] — 对偶空间自反性
- [[arXiv候选论文分析]] — 1008.2811v2 与本文直接相关
