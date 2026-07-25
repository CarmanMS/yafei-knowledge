#!/usr/bin/env python3
"""
论文管理工具
用法:
    python paper_manager.py list [status]      # 列出论文
    python paper_manager.py mark <id> <status> # 标记状态
    python paper_manager.py note <id> "备注"   # 添加笔记
    python paper_manager.py relevance <id> <level> # 设置相关度
    python paper_manager.py stats              # 统计
"""

import yaml
import sys
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).parent.parent / "papers" / "arxiv_new"
METADATA_FILE = BASE_DIR / "metadata.yaml"

STATUS_COLORS = {
    "unread": "🔴",
    "reading": "🟡",
    "analyzed": "🟢",
    "referenced": "🔵",
}

STATUS_OPTIONS = ["unread", "reading", "analyzed", "referenced"]
RELEVANCE_OPTIONS = ["high", "medium", "low", "pending"]


def load_metadata():
    if METADATA_FILE.exists():
        with open(METADATA_FILE, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {"papers": {}}
    return {"papers": {}}


def save_metadata(data):
    with open(METADATA_FILE, "w", encoding="utf-8") as f:
        yaml.dump(data, f, allow_unicode=True, default_flow_style=False, sort_keys=False)


def list_papers(status_filter=None):
    """列出论文"""
    metadata = load_metadata()
    papers = metadata.get("papers", {})

    if not papers:
        print("暂无论文")
        return

    # 排序：按日期降序
    sorted_papers = sorted(
        papers.items(), key=lambda x: x[1].get("downloaded_at", ""), reverse=True
    )

    for arxiv_id, paper in sorted_papers:
        status = paper.get("status", "unread")
        if status_filter and status != status_filter:
            continue

        icon = STATUS_COLORS.get(status, "⚪")
        title = paper.get("title", "Unknown")[:60]
        relevance = paper.get("relevance", "pending")
        tags = ", ".join(paper.get("tags", []))

        print(f"\n{icon} [{status}] {arxiv_id}")
        print(f"   标题: {title}")
        print(f"   作者: {', '.join(paper.get('authors', [])[:3])}")
        print(f"   相关度: {relevance} | 标签: {tags}")

        if paper.get("notes"):
            print(f"   📝 笔记: {paper['notes'][:100]}...")


def mark_paper(arxiv_id, status):
    """标记论文状态"""
    if status not in STATUS_OPTIONS:
        print(f"❌ 无效状态，可选: {STATUS_OPTIONS}")
        return

    metadata = load_metadata()
    papers = metadata.get("papers", {})

    # 模糊匹配
    matches = [pid for pid in papers if arxiv_id in pid]
    if not matches:
        print(f"❌ 未找到论文: {arxiv_id}")
        return

    target_id = matches[0] if len(matches) == 1 else None
    if not target_id:
        print(f"找到多个匹配:")
        for i, m in enumerate(matches, 1):
            print(f"  {i}. {m}")
        return

    papers[target_id]["status"] = status
    if status == "analyzed":
        papers[target_id]["analyzed_date"] = datetime.now().strftime("%Y-%m-%d")

    save_metadata(metadata)
    icon = STATUS_COLORS.get(status, "⚪")
    print(f"{icon} 已标记 {target_id} 为 {status}")


def add_note(arxiv_id, note):
    """添加笔记"""
    metadata = load_metadata()
    papers = metadata.get("papers", {})

    matches = [pid for pid in papers if arxiv_id in pid]
    if not matches:
        print(f"❌ 未找到论文: {arxiv_id}")
        return

    target_id = matches[0]
    papers[target_id]["notes"] = note
    save_metadata(metadata)
    print(f"📝 已添加笔记到 {target_id}")


def set_relevance(arxiv_id, relevance):
    """设置相关度"""
    if relevance not in RELEVANCE_OPTIONS:
        print(f"❌ 无效相关度，可选: {RELEVANCE_OPTIONS}")
        return

    metadata = load_metadata()
    papers = metadata.get("papers", {})

    matches = [pid for pid in papers if arxiv_id in pid]
    if not matches:
        print(f"❌ 未找到论文: {arxiv_id}")
        return

    target_id = matches[0]
    papers[target_id]["relevance"] = relevance
    save_metadata(metadata)
    print(f"⭐ 已设置 {target_id} 相关度为 {relevance}")


def show_stats():
    """显示统计"""
    metadata = load_metadata()
    papers = metadata.get("papers", {})

    if not papers:
        print("暂无论文")
        return

    # 状态统计
    status_count = {}
    relevance_count = {}
    for paper in papers.values():
        status = paper.get("status", "unread")
        status_count[status] = status_count.get(status, 0) + 1
        rel = paper.get("relevance", "pending")
        relevance_count[rel] = relevance_count.get(rel, 0) + 1

    print("\n📊 论文统计")
    print("=" * 40)
    print(f"总数: {len(papers)} 篇\n")

    print("状态:")
    for status, count in sorted(status_count.items()):
        icon = STATUS_COLORS.get(status, "⚪")
        print(f"  {icon} {status}: {count} 篇")

    print("\n相关度:")
    for rel, count in sorted(relevance_count.items()):
        print(f"  ⭐ {rel}: {count} 篇")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return

    cmd = sys.argv[1]

    if cmd == "list":
        status = sys.argv[2] if len(sys.argv) > 2 else None
        list_papers(status)
    elif cmd == "mark" and len(sys.argv) >= 4:
        mark_paper(sys.argv[2], sys.argv[3])
    elif cmd == "note" and len(sys.argv) >= 4:
        add_note(sys.argv[2], sys.argv[3])
    elif cmd == "relevance" and len(sys.argv) >= 4:
        set_relevance(sys.argv[2], sys.argv[3])
    elif cmd == "stats":
        show_stats()
    else:
        print(__doc__)


if __name__ == "__main__":
    main()