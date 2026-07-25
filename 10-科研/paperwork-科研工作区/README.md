---
type: note
status: active
created: 2026-07-25
---

# AI Papers Workspace

这是一个以数学论文写作与资料整理为主的工作区，主要保存 `p-operator space`、局部反射性、映射空间等方向的论文源码、历史版本、辅助文本，以及少量用于处理 PDF 的脚本。

## 目录说明

- `papers/`：当前整理中的论文源码，主要为 `LaTeX` 文件。
- `archive/`：历史版本与旧稿归档。
- `resources/`：论文编译可能需要的附加资源，例如 `actams-author.cls`。
- `scripts/`：辅助脚本。
- `scripts/data/`：由脚本提取或整理出的文本数据。

## 当前包含的主要内容

- `papers/p-Mapping_Spaces/`：`p-Mapping spaces for p-operator spaces on Lp spaces`
- `papers/Local_Reflexivity/`：与 weak `p`-local reflexivity 相关的稿件与整理文本
- `papers/Revised_Paper/`：修订稿
- `papers/E19-143/`：单独保存的一篇论文源码
- `scripts/extract_pdf.py`：使用 `PyMuPDF` 提取 PDF 文本内容的脚本

## 使用说明

### 1. 编译 LaTeX 稿件

进入对应论文目录后，使用常见的 LaTeX 工具链即可，例如：

```bash
latexmk -pdf "papers/p-Mapping_Spaces/p-Mapping spaces for p-operator spaces on Lp spaces.tex"
```

如果本机没有 `latexmk`，也可以使用 `pdflatex` 等方式手动编译。

### 2. 提取 PDF 文本

`scripts/extract_pdf.py` 依赖 `PyMuPDF`：

```bash
pip install pymupdf
python scripts/extract_pdf.py
```

注意：当前脚本中的输入、输出路径是写死的。运行前请先根据本机文件位置修改 `pdf_path` 和输出文件路径。

## 适合补充的内容

如果后续准备长期维护这个目录，建议继续补充：

- 各篇论文的状态说明，例如“初稿 / 修订中 / 已投稿 / 已发表”
- 每篇论文对应的主文件与编译方式
- PDF 原文、提取文本、LaTeX 源稿之间的对应关系
- 常用脚本的参数化说明

## 备注

这个工作区更像是个人研究资料库，而不是标准软件项目，因此 README 目前重点放在“文件用途说明”和“如何继续整理”上。后续如果你愿意，我也可以继续把它改成更正式的学术项目首页风格，或者按你的论文方向写成中文版说明。
