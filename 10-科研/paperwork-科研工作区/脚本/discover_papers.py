#!/usr/bin/env python3
"""
论文发现工具 - 寻找高关注度但质量存疑的论文
策略：
  1. 获取引用数（Semantic Scholar API）
  2. 识别带版本号的论文（v2, v3 → 有修正）
  3. 筛选 2010-2015 年代（足够老，有时间验证）
  4. 标记勘误/改进/反例类后续论文
"""

import arxiv
import yaml
import requests
import time
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).parent.parent / "papers" / "arxiv_candidates"
METADATA_FILE = BASE_DIR / "metadata.yaml"

# 目标：算子空间 + 核性 + 精确性领域
SEARCH_QUERIES = [
    ("cat:math.OA AND \"operator space\"", 30),
    ("cat:math.OA AND nuclearity", 20),
    ("cat:math.OA AND exactness", 20),
    ("cat:math.OA AND \"local reflexivity\"", 15),
    ("cat:math.OA AND \"completely bounded\"", 15),
    ("cat:math.OA AND \"tensor product\"", 10),
]


def load_metadata():
    if METADATA_FILE.exists():
        with open(METADATA_FILE, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {"papers": {}}
    return {"papers": {}}


def save_metadata(data):
    METADATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(METADATA_FILE, "w", encoding="utf-8") as f:
        yaml.dump(data, f, allow_unicode=True, default_flow_style=False, sort_keys=False)


def get_citation_count(arxiv_id):
    """通过 Semantic Scholar API 获取引用数"""
    try:
        # arxiv ID 格式转换
        clean_id = arxiv_id.replace("v1", "").replace("v2", "").replace("v3", "").replace(
            "v4", ""
        )
        url = f"https://api.semanticscholar.org/graph/v1/paper/arXiv:{clean_id}?fields=citationCount"
        resp = requests.get(url, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            return data.get("citationCount", 0)
    except Exception as e:
        print(f"    ⚠️ 引用数获取失败: {e}")
    return 0


def has_multi_versions(arxiv_id):
    """检查是否有多个版本（有修正）"""
    return "v2" in arxiv_id or "v3" in arxiv_id or "v4" in arxiv_id


def is_old_enough(published_date, min_year=2010, max_year=2018):
    """是否在目标年代（足够老但不过时）"""
    year = published_date.year
    return min_year <= year <= max_year


def calculate_value_score(paper, citation_count):
    """计算论文价值分数（高关注 + 可能有问题）"""
    score = 0
    reasons = []

    # 1. 高引用（受关注）
    if citation_count >= 50:
        score += 40
        reasons.append(f"高引用({citation_count})")
    elif citation_count >= 20:
        score += 20
        reasons.append(f"中引用({citation_count})")

    # 2. 有多版本说明有修正
    if has_multi_versions(paper.entry_id):
        score += 30
        reasons.append("有版本修订")

    # 3. 年代适中
    if is_old_enough(paper.published):
        score += 20
        reasons.append(f"年代适中({paper.published.year})")

    # 4. 关键词暗示可能有改进空间
    title_lower = paper.title.lower()
    if any(kw in title_lower for kw in ["proof", "characterization", "equivalence"]):
        score += 10
        reasons.append("证明类论文")

    return score, reasons


def discover_papers():
    client = arxiv.Client()
    metadata = load_metadata()
    all_candidates = []

    print("🔍 开始扫描论文...\n")

    for query, max_results in SEARCH_QUERIES:
        print(f"搜索: {query}")
        print("-" * 60)

        search = arxiv.Search(
            query=query, max_results=max_results * 2, sort_by=arxiv.SortCriterion.Relevance
        )

        batch = []
        for result in client.results(search):
            arxiv_id = result.entry_id.split("/")[-1]

            # 年代过滤
            if not is_old_enough(result.published):
                continue

            batch.append(
                {
                    "id": arxiv_id,
                    "paper": result,
                }
            )

        all_candidates.extend(batch)
        print(f"  找到 {len(batch)} 篇候选论文")

    # 去重
    seen = set()
    unique_candidates = []
    for c in all_candidates:
        clean_id = c["id"].split("v")[0]  # 去掉版本号比较
        if clean_id not in seen:
            seen.add(clean_id)
            unique_candidates.append(c)

    print(f"\n📊 共 {len(unique_candidates)} 篇独立论文待分析\n")

    # 获取引用数并计算价值分
    print("📈 获取引用数据...")
    scored_papers = []

    for i, candidate in enumerate(unique_candidates[:30]):  # 限制API调用
        arxiv_id = candidate["id"]
        paper = candidate["paper"]

        print(f"  [{i+1}/30] {paper.title[:40]}...", end=" ")

        # 获取引用数
        citation_count = get_citation_count(arxiv_id)
        score, reasons = calculate_value_score(paper, citation_count)

        print(f"引用:{citation_count} 分数:{score}")

        if score >= 30:  # 只保留高价值候选
            scored_papers.append(
                {
                    "arxiv_id": arxiv_id,
                    "title": paper.title,
                    "authors": [a.name for a in paper.authors],
                    "published": paper.published.strftime("%Y-%m-%d"),
                    "categories": list(paper.categories),
                    "pdf_url": str(paper.pdf_url),
                    "abstract": paper.summary[:300] + "...",
                    "citation_count": citation_count,
                    "value_score": score,
                    "value_reasons": reasons,
                    "has_versions": has_multi_versions(arxiv_id),
                    "status": "candidate",
                    "priority": "high" if score >= 60 else "medium",
                    "analyzed": False,
                    "potential_issues": None,
                }
            )

        time.sleep(0.5)  # API 限速

    # 按分数排序
    scored_papers.sort(key=lambda x: x["value_score"], reverse=True)

    # 保存
    for p in scored_papers:
        metadata["papers"][p["arxiv_id"]] = p

    save_metadata(metadata)

    # 输出报告
    print(f"\n✅ 发现 {len(scored_papers)} 篇高价值候选论文")
    print(f"📄 元数据: {METADATA_FILE}\n")

    print("=" * 70)
    print("🏆 TOP 10 候选论文（高关注 + 可能有改进空间）")
    print("=" * 70)

    for i, p in enumerate(scored_papers[:10], 1):
        print(f"\n[{i}] {p['title'][:60]}")
        print(f"    ID: {p['arxiv_id']} | 引用: {p['citation_count']} | 分数: {p['value_score']}")
        print(f"    原因: {', '.join(p['value_reasons'])}")
        print(f"    优先级: {p['priority']}")


if __name__ == "__main__":
    discover_papers()