#!/usr/bin/env python3
"""
论文深度分析工具
功能：
  1. 定理/引理/命题提取
  2. 证明结构分析
  3. 隐含假设检测
  4. 与现有论文关联
  5. 可推广性评估
"""

import re
import yaml
import json
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Optional, Tuple

BASE_DIR = Path(__file__).parent.parent
CANDIDATES_DIR = BASE_DIR / "papers" / "arxiv_candidates"
EXISTING_PAPERS_DIR = BASE_DIR / "papers"
METADATA_FILE = CANDIDATES_DIR / "metadata.yaml"
ANALYSIS_DIR = CANDIDATES_DIR / "analysis_reports"


@dataclass
class Theorem:
    """定理/引理/命题"""

    type: str  # Theorem, Lemma, Proposition, Corollary
    number: str  # "3.1", "4.2"
    content: str  # 定理内容
    proof_start: int = 0  # 证明开始行号
    proof_end: int = 0  # 证明结束行号
    dependencies: List[str] = field(default_factory=list)  # 依赖的引理
    issues: List[str] = field(default_factory=list)  # 潜在问题


@dataclass
class AnalysisResult:
    """分析结果"""

    arxiv_id: str
    title: str
    main_theorems: List[Dict] = field(default_factory=list)
    proof_issues: List[Dict] = field(default_factory=list)
    hidden_assumptions: List[str] = field(default_factory=list)
    generalization_potential: str = "unknown"
    relation_to_existing: List[Dict] = field(default_factory=list)
    recommendation: str = ""
    summary: str = ""


class PaperAnalyzer:
    """论文分析器"""

    # 数学环境关键词
    THEOREM_PATTERNS = [
        r"(Theorem|Lemma|Proposition|Corollary)\s+(\d+\.\d+)",
        r"(THEOREM|LEMMA|PROPOSITION|COROLLARY)\s+(\d+\.\d+)",
    ]

    PROOF_KEYWORDS = ["Proof.", "PROOF.", "Proof:", "proof:"]

    # 隐含假设信号词
    ASSUMPTION_SIGNALS = [
        "we may assume",
        "without loss of generality",
        "it is easy to see",
        "it is clear that",
        "obviously",
        "trivially",
        "one can show",
        "standard argument",
        "by a routine calculation",
        "it follows from",
        "similar to",
    ]

    # p-operator spaces 相关关键词
    P_OPERATOR_KEYWORDS = [
        "p-operator space",
        "p-completely bounded",
        "p-nuclearity",
        "p-exactness",
        "Lp space",
        "PFp",
        "PMp",
        "Ap(G)",
    ]

    # 与 paperwork 仓库相关的论文
    EXISTING_PAPER_TOPICS = {
        "p_nuclearity_exactness_local_theory.tex": [
            "p-nuclearity",
            "p-exactness",
            "local theory",
        ],
        "Nuclearity_OAP_Exactness_Proof.tex": ["nuclearity", "OAP", "exactness"],
        "pi1_local_reflexivity_reduction_note.tex": ["local reflexivity", "π1"],
        "p-Mapping_Spaces": ["mapping space", "p-operator space"],
    }

    def __init__(self):
        self.existing_papers = self._load_existing_papers()

    def _load_existing_papers(self) -> Dict[str, str]:
        """加载现有论文内容"""
        papers = {}
        for tex_file in EXISTING_PAPERS_DIR.glob("**/*.tex"):
            try:
                content = tex_file.read_text(encoding="utf-8", errors="ignore")
                papers[tex_file.name] = content
            except Exception:
                pass
        return papers

    def extract_text(self, pdf_path: Path) -> Optional[str]:
        """提取 PDF 文本"""
        # 优先使用已提取的文本
        txt_name = pdf_path.stem + "_content.txt"
        txt_path = BASE_DIR / "scripts" / "data" / txt_name

        if txt_path.exists():
            return txt_path.read_text(encoding="utf-8", errors="ignore")

        # 尝试使用 PyMuPDF
        try:
            import fitz

            doc = fitz.open(str(pdf_path))
            text = ""
            for page in doc:
                text += page.get_text()
            return text
        except ImportError:
            print("  ⚠️ PyMuPDF 未安装，无法提取 PDF")
            return None
        except Exception as e:
            print(f"  ⚠️ 提取失败: {e}")
            return None

    def extract_theorems(self, text: str) -> List[Theorem]:
        """提取定理/引理/命题"""
        theorems = []
        lines = text.split("\n")

        for i, line in enumerate(lines):
            for pattern in self.THEOREM_PATTERNS:
                match = re.search(pattern, line, re.IGNORECASE)
                if match:
                    theo_type = match.group(1).capitalize()
                    theo_num = match.group(2)

                    # 提取定理内容（到下一个空行或下一个定理）
                    content_lines = [line]
                    j = i + 1
                    while j < len(lines) and lines[j].strip() and not any(
                        re.search(p, lines[j], re.IGNORECASE) for p in self.THEOREM_PATTERNS
                    ):
                        content_lines.append(lines[j])
                        if any(kw in lines[j] for kw in self.PROOF_KEYWORDS):
                            break
                        j += 1

                    content = " ".join(content_lines)[:500]  # 限制长度

                    theorem = Theorem(
                        type=theo_type,
                        number=theo_num,
                        content=content,
                        proof_start=i,
                        proof_end=j,
                    )
                    theorems.append(theorem)

        return theorems

    def find_proof_issues(self, text: str, theorems: List[Theorem]) -> List[Dict]:
        """查找证明问题"""
        issues = []
        text_lower = text.lower()

        # 1. 检查证明完整性
        for theo in theorems:
            theo_text = text[theo.proof_start * 50 : (theo.proof_end + 10) * 50]

            # 缺少证明结束标记
            if "proof." in theo_text.lower() and "□" not in theo_text and "qed" not in theo_text.lower():
                issues.append(
                    {
                        "type": "incomplete_proof",
                        "location": f"{theo.type} {theo.number}",
                        "description": "证明可能不完整（缺少结束标记）",
                    }
                )

        # 2. 检查隐含假设信号
        for signal in self.ASSUMPTION_SIGNALS:
            if signal.lower() in text_lower:
                # 找到位置
                pos = text_lower.find(signal.lower())
                context = text[max(0, pos - 100) : pos + 200]
                issues.append(
                    {
                        "type": "hidden_assumption_signal",
                        "signal": signal,
                        "context": context.replace("\n", " ")[:150],
                        "description": f"发现隐含假设信号: '{signal}'",
                    }
                )

        # 3. 循环引用检测（简化版）
        # 检查定理是否引用自身
        for theo in theorems:
            if theo.number in theo.content and theo.type.lower() in theo.content.lower():
                issues.append(
                    {
                        "type": "potential_circular",
                        "location": f"{theo.type} {theo.number}",
                        "description": "定理可能引用自身",
                    }
                )

        return issues

    def assess_generalization(self, text: str) -> Tuple[str, List[str]]:
        """评估可推广性"""
        text_lower = text.lower()
        score = 0
        reasons = []

        # 检查是否与 p-operator spaces 相关
        p_keywords_found = [kw for kw in self.P_OPERATOR_KEYWORDS if kw.lower() in text_lower]
        if p_keywords_found:
            score += 2
            reasons.append(f"涉及 p-operator spaces 概念: {', '.join(p_keywords_found[:3])}")

        # 检查证明技术
        if "tensor product" in text_lower:
            score += 1
            reasons.append("使用张量积技术")

        if "approximation property" in text_lower:
            score += 1
            reasons.append("涉及逼近性质")

        if "completely bounded" in text_lower:
            score += 1
            reasons.append("完全有界映射")

        # 判断
        if score >= 4:
            return "high", reasons
        elif score >= 2:
            return "medium", reasons
        else:
            return "low", reasons

    def find_relations(self, text: str) -> List[Dict]:
        """与现有论文关联"""
        relations = []
        text_lower = text.lower()

        for paper_name, keywords in self.EXISTING_PAPER_TOPICS.items():
            matches = []
            for kw in keywords:
                if kw.lower() in text_lower:
                    matches.append(kw)

            if matches:
                relations.append(
                    {
                        "paper": paper_name,
                        "keywords_matched": matches,
                        "relevance": "high" if len(matches) >= 2 else "medium",
                    }
                )

        return relations

    def analyze_paper(self, arxiv_id: str, pdf_path: Path = None) -> AnalysisResult:
        """分析单篇论文"""
        # 加载元数据
        with open(METADATA_FILE, "r", encoding="utf-8") as f:
            metadata = yaml.safe_load(f)

        paper_info = metadata.get("papers", {}).get(arxiv_id, {})

        # 确定 PDF 路径
        if pdf_path is None:
            pdf_path = CANDIDATES_DIR / "papers" / f"{arxiv_id.replace('/', '_')}.pdf"

        if not pdf_path.exists():
            print(f"  ❌ PDF 不存在: {pdf_path}")
            return None

        print(f"\n📄 分析: {paper_info.get('title', arxiv_id)[:50]}...")

        # 提取文本
        text = self.extract_text(pdf_path)
        if not text:
            return None

        # 提取定理
        print("  📐 提取定理...")
        theorems = self.extract_theorems(text)
        print(f"     找到 {len(theorems)} 个定理/引理/命题")

        # 查找证明问题
        print("  🔍 检查证明问题...")
        issues = self.find_proof_issues(text, theorems)
        print(f"     发现 {len(issues)} 个潜在问题")

        # 评估可推广性
        print("  📊 评估可推广性...")
        gen_score, gen_reasons = self.assess_generalization(text)
        print(f"     可推广性: {gen_score}")

        # 与现有论文关联
        print("  🔗 查找关联...")
        relations = self.find_relations(text)
        print(f"     找到 {len(relations)} 个关联")

        # 生成摘要
        abstract_match = re.search(
            r"Abstract\s*(.+?)(?=Keywords|1\.|Introduction)", text, re.DOTALL | re.IGNORECASE
        )
        abstract = abstract_match.group(1).strip()[:500] if abstract_match else ""

        # 构建结果
        result = AnalysisResult(
            arxiv_id=arxiv_id,
            title=paper_info.get("title", ""),
            main_theorems=[
                {"type": t.type, "number": t.number, "content": t.content[:200]} for t in theorems[:5]  # 只取前5个
            ],
            proof_issues=issues[:10],  # 只取前10个
            hidden_assumptions=[i["description"] for i in issues if i["type"] == "hidden_assumption_signal"],
            generalization_potential=gen_score,
            relation_to_existing=relations,
            recommendation=self._generate_recommendation(issues, gen_score, relations),
            summary=f"共 {len(theorems)} 个定理, {len(issues)} 个潜在问题, 可推广性 {gen_score}",
        )

        return result

    def _generate_recommendation(
        self, issues: List[Dict], gen_score: str, relations: List[Dict]
    ) -> str:
        """生成分析建议"""
        recs = []

        if len(issues) >= 3:
            recs.append("发现多个潜在问题，建议仔细审查证明")

        if gen_score == "high":
            recs.append("与 p-operator spaces 高度相关，值得深入研究")

        if relations:
            recs.append(f"与现有论文 {relations[0]['paper']} 有技术关联")

        # 检查问题类型
        issue_types = [i["type"] for i in issues]
        if "hidden_assumption_signal" in issue_types:
            recs.append("存在隐含假设信号，需验证假设必要性")

        return " | ".join(recs) if recs else "建议快速浏览后决定是否深读"

    def save_analysis(self, result: AnalysisResult):
        """保存分析结果"""
        ANALYSIS_DIR.mkdir(parents=True, exist_ok=True)

        # 保存 YAML
        yaml_path = ANALYSIS_DIR / f"{result.arxiv_id.replace('/', '_')}_analysis.yaml"
        with open(yaml_path, "w", encoding="utf-8") as f:
            yaml.dump(asdict(result), f, allow_unicode=True, default_flow_style=False)

        # 保存 Markdown 报告
        md_path = ANALYSIS_DIR / f"{result.arxiv_id.replace('/', '_')}_analysis.md"
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(f"# 论文分析: {result.arxiv_id}\n\n")
            f.write(f"## 标题\n{result.title}\n\n")
            f.write(f"## 概要\n{result.summary}\n\n")
            f.write(f"## 主要定理 ({len(result.main_theorems)} 个)\n\n")
            for t in result.main_theorems:
                f.write(f"- **{t['type']} {t['number']}**: {t['content'][:100]}...\n")

            f.write(f"\n## 潜在问题 ({len(result.proof_issues)} 个)\n\n")
            for i, issue in enumerate(result.proof_issues[:5], 1):
                f.write(f"{i}. **{issue['type']}**: {issue['description']}\n")
                if "context" in issue:
                    f.write(f"   > {issue['context']}\n")

            f.write(f"\n## 可推广性: {result.generalization_potential}\n\n")

            f.write(f"\n## 与现有工作关联\n\n")
            for r in result.relation_to_existing:
                f.write(f"- **{r['paper']}**: {', '.join(r['keywords_matched'])}\n")

            f.write(f"\n## 建议\n{result.recommendation}\n")

        print(f"  ✅ 已保存: {yaml_path.name}")

    def analyze_all_candidates(self, top_n: int = None):
        """分析所有候选论文"""
        with open(METADATA_FILE, "r", encoding="utf-8") as f:
            metadata = yaml.safe_load(f)

        papers = metadata.get("papers", {})
        sorted_papers = sorted(
            papers.items(), key=lambda x: x[1].get("value_score", 0), reverse=True
        )

        if top_n:
            sorted_papers = sorted_papers[:top_n]

        print(f"\n🔍 开始分析 {len(sorted_papers)} 篇候选论文...\n")
        print("=" * 60)

        results = []
        for arxiv_id, _ in sorted_papers:
            result = self.analyze_paper(arxiv_id)
            if result:
                self.save_analysis(result)
                results.append(result)

                # 更新 metadata
                papers[arxiv_id]["analyzed"] = True
                papers[arxiv_id]["analysis_summary"] = result.summary

        # 保存更新的 metadata
        with open(METADATA_FILE, "w", encoding="utf-8") as f:
            yaml.dump(metadata, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

        print(f"\n\n{'=' * 60}")
        print(f"✅ 分析完成! 共 {len(results)} 篇论文")
        print(f"📁 报告位置: {ANALYSIS_DIR}")

        return results


def main():
    import sys

    analyzer = PaperAnalyzer()

    if len(sys.argv) > 1:
        # 分析指定论文
        arxiv_id = sys.argv[1]
        result = analyzer.analyze_paper(arxiv_id)
        if result:
            analyzer.save_analysis(result)
    else:
        # 分析所有候选论文
        top_n = int(sys.argv[2]) if len(sys.argv) > 2 else None
        analyzer.analyze_all_candidates(top_n)


if __name__ == "__main__":
    main()