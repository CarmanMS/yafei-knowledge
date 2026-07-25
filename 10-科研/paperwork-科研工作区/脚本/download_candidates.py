#!/usr/bin/env python3
"""下载候选论文"""

import arxiv
import yaml
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).parent.parent / "papers" / "arxiv_candidates"
METADATA_FILE = BASE_DIR / "metadata.yaml"


def download_candidates(top_n=20):
    """下载 TOP N 候选论文"""
    with open(METADATA_FILE, "r", encoding="utf-8") as f:
        metadata = yaml.safe_load(f)

    papers = metadata.get("papers", {})

    # 按分数排序
    sorted_papers = sorted(
        papers.items(), key=lambda x: x[1].get("value_score", 0), reverse=True
    )[:top_n]

    print(f"📥 准备下载 TOP {top_n} 候选论文...\n")

    client = arxiv.Client()
    downloaded = 0

    for arxiv_id, paper in sorted_papers:
        output_dir = BASE_DIR / "papers"
        output_dir.mkdir(parents=True, exist_ok=True)

        filename = f"{arxiv_id.replace('/', '_')}.pdf"
        filepath = output_dir / filename

        if filepath.exists():
            print(f"  ✓ 已存在: {paper['title'][:50]}...")
            continue

        try:
            print(f"  ↓ 下载: {paper['title'][:50]}...")
            search = arxiv.Search(id_list=[arxiv_id.split("v")[0]])
            result = next(client.results(search))
            result.download_pdf(dirpath=str(output_dir), filename=filename)

            # 更新元数据
            paper["local_path"] = str(filepath.relative_to(BASE_DIR))
            paper["downloaded_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
            downloaded += 1

        except Exception as e:
            print(f"    ⚠️ 下载失败: {e}")

    # 保存更新后的元数据
    with open(METADATA_FILE, "w", encoding="utf-8") as f:
        yaml.dump(metadata, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

    print(f"\n✅ 完成! 新下载 {downloaded} 篇论文")
    print(f"📁 论文位置: {BASE_DIR / 'papers'}")


if __name__ == "__main__":
    download_candidates()