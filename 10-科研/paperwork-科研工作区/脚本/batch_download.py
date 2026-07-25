#!/usr/bin/env python3
"""
批量下载 arXiv 论文并生成元数据
用法: python batch_download.py
"""

import arxiv
import yaml
import os
import json
from pathlib import Path
from datetime import datetime

# 更精确的搜索配置
QUERIES = [
    # (搜索词, 分类目录, 最大数量) - 精确短语 + 限定分类
    ("cat:math.OA AND \"operator space\"", "core_authors", 12),
    ("cat:math.OA AND \"completely bounded\"", "core_authors", 8),
    ("cat:math.OA AND nuclearity", "nuclearity_exactness", 10),
    ("cat:math.OA AND exactness", "nuclearity_exactness", 10),
    ("cat:math.OA AND \"local reflexivity\"", "local_reflexivity", 5),
    ("cat:math.OA AND au:Pisier", "core_authors", 5),
    ("cat:math.OA AND au:Blecher", "core_authors", 5),
]

BASE_DIR = Path(__file__).parent.parent / "papers" / "arxiv_new"
METADATA_FILE = BASE_DIR / "metadata.yaml"


def load_metadata():
    """加载现有元数据"""
    if METADATA_FILE.exists():
        with open(METADATA_FILE, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {"papers": {}}
    return {"papers": {}}


def save_metadata(data):
    """保存元数据"""
    METADATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(METADATA_FILE, "w", encoding="utf-8") as f:
        yaml.dump(data, f, allow_unicode=True, default_flow_style=False, sort_keys=False)


def is_relevant(paper):
    """过滤不相关论文"""
    title = paper.title.lower()
    abstract = paper.summary.lower()

    # 排除关键词
    exclude = ["space weather", "space mission", "satellite", "solar", "forecast"]
    for kw in exclude:
        if kw in title:
            return False

    # 包含关键词（至少一个）
    include = [
        "operator space",
        "c*-algebra",
        "von neumann",
        "completely bounded",
        "nuclearity",
        "exactness",
        "local reflexivity",
        "tensor product",
    ]

    text = title + " " + abstract[:500]
    if not any(kw in text for kw in include):
        return False

    return True


def download_papers():
    """批量下载论文"""
    client = arxiv.Client()
    metadata = load_metadata()
    downloaded_ids = set(metadata["papers"].keys())

    total = sum(q[2] for q in QUERIES)
    count = len(downloaded_ids)

    print(f"已有 {count} 篇，目标总数约 {total} 篇...\n")

    for query, category, max_results in QUERIES:
        print(f"\n[{category}] 搜索: {query}")
        print("-" * 60)

        search = arxiv.Search(query=query, max_results=max_results, sort_by=arxiv.SortCriterion.Relevance)

        for result in client.results(search):
            arxiv_id = result.entry_id.split("/")[-1]

            # 去重
            if arxiv_id in downloaded_ids:
                continue

            # 相关性过滤
            if not is_relevant(result):
                continue

            downloaded_ids.add(arxiv_id)
            count += 1

            # 目录
            output_dir = BASE_DIR / category
            output_dir.mkdir(parents=True, exist_ok=True)

            # 文件名
            filename = f"{arxiv_id.replace('/', '_')}.pdf"
            filepath = output_dir / filename

            # 元数据
            paper_meta = {
                "title": result.title,
                "authors": [a.name for a in result.authors],
                "arxiv_id": arxiv_id,
                "published": result.published.strftime("%Y-%m-%d"),
                "categories": list(result.categories),
                "pdf_url": str(result.pdf_url),
                "abstract": result.summary[:500] + "..." if len(result.summary) > 500 else result.summary,
                "status": "unread",
                "analyzed_date": None,
                "notes": None,
                "tags": [category],
                "relevance": "pending",
                "local_path": str(filepath.relative_to(BASE_DIR)),
                "downloaded_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
            }

            # 下载
            if not filepath.exists():
                try:
                    print(f"  [{count}] 下载: {result.title[:50]}...")
                    result.download_pdf(dirpath=str(output_dir), filename=filename)
                except Exception as e:
                    print(f"    ⚠️  下载失败: {e}")
                    continue
            else:
                print(f"  [{count}] 已存在: {result.title[:50]}...")

            # 更新元数据
            metadata["papers"][arxiv_id] = paper_meta

    # 保存
    save_metadata(metadata)
    print(f"\n✅ 完成! 共 {count} 篇论文")
    print(f"📄 元数据: {METADATA_FILE}")

    # 统计
    stats = {}
    for pid, p in metadata["papers"].items():
        for tag in p.get("tags", []):
            stats[tag] = stats.get(tag, 0) + 1

    print("\n📊 分类统计:")
    for tag, num in sorted(stats.items()):
        print(f"  {tag}: {num} 篇")


if __name__ == "__main__":
    download_papers()