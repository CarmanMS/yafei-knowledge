#!/usr/bin/env python3
"""候选论文分析工具"""

import yaml
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent / "papers" / "arxiv_candidates"
METADATA_FILE = BASE_DIR / "metadata.yaml"


def show_candidates():
    """显示候选论文列表"""
    with open(METADATA_FILE, "r", encoding="utf-8") as f:
        metadata = yaml.safe_load(f)

    papers = metadata.get("papers", {})
    sorted_papers = sorted(
        papers.items(), key=lambda x: x[1].get("value_score", 0), reverse=True
    )

    print("\n🎯 候选论文列表（按价值分数排序）")
    print("=" * 70)

    for i, (arxiv_id, p) in enumerate(sorted_papers, 1):
        score = p.get("value_score", 0)
        priority = p.get("priority", "medium")
        reasons = ", ".join(p.get("value_reasons", []))
        downloaded = "✓" if p.get("local_path") else " "

        icon = "🔴" if priority == "high" else "🟡"

        print(f"\n{icon} [{i}] {p['title'][:55]}...")
        print(f"    ID: {arxiv_id} | 分数: {score} | 已下载: [{downloaded}]")
        print(f"    原因: {reasons}")

        if p.get("potential_issues"):
            print(f"    ⚠️ 潜在问题: {p['potential_issues']}")


def mark_issue(arxiv_id, issue):
    """标记论文潜在问题"""
    with open(METADATA_FILE, "r", encoding="utf-8") as f:
        metadata = yaml.safe_load(f)

    papers = metadata.get("papers", {})
    matches = [pid for pid in papers if arxiv_id in pid]

    if not matches:
        print(f"❌ 未找到: {arxiv_id}")
        return

    target_id = matches[0]
    papers[target_id]["potential_issues"] = issue

    with open(METADATA_FILE, "w", encoding="utf-8") as f:
        yaml.dump(metadata, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

    print(f"✅ 已标记 {target_id} 的潜在问题")


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 2 and sys.argv[1] == "mark":
        mark_issue(sys.argv[2], " ".join(sys.argv[3:]))
    else:
        show_candidates()