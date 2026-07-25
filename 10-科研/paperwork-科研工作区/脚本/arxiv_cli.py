#!/usr/bin/env python3
"""
arXiv CLI - 搜索和下载 arXiv 论文

用法:
    python arxiv.py search "nuclearity operator algebras" -n 5
    python arxiv.py download 2301.00001 -o papers/
    python arxiv.py info 2301.00001
"""

import argparse
import arxiv
import os
import sys


def search_papers(query: str, max_results: int = 10, category: str = None):
    """搜索 arXiv 论文"""
    if category:
        query = f"cat:{category} AND {query}"

    client = arxiv.Client()
    search = arxiv.Search(query=query, max_results=max_results, sort_by=arxiv.SortCriterion.Relevance)

    print(f"\n搜索: {query}")
    print("-" * 80)

    for i, result in enumerate(client.results(search), 1):
        print(f"\n[{i}] {result.title}")
        print(f"    ID: {result.entry_id.split('/')[-1]}")
        print(f"    作者: {', '.join(a.name for a in result.authors[:3])}{'...' if len(result.authors) > 3 else ''}")
        print(f"    发布: {result.published.strftime('%Y-%m-%d')}")
        print(f"    分类: {', '.join(c for c in result.categories)}")
        print(f"    PDF: {result.pdf_url}")
        print(f"    摘要: {result.summary[:200]}...")


def download_paper(arxiv_id: str, output_dir: str = "."):
    """下载 arXiv 论文 PDF"""
    client = arxiv.Client()
    search = arxiv.Search(id_list=[arxiv_id])
    result = next(client.results(search), None)

    if not result:
        print(f"错误: 未找到论文 {arxiv_id}")
        sys.exit(1)

    os.makedirs(output_dir, exist_ok=True)
    filename = f"{arxiv_id.replace('/', '_')}.pdf"
    filepath = os.path.join(output_dir, filename)

    print(f"下载: {result.title}")
    print(f"保存到: {filepath}")

    result.download_pdf(dirpath=output_dir, filename=filename)
    print("完成!")


def info_paper(arxiv_id: str):
    """显示论文详情"""
    client = arxiv.Client()
    search = arxiv.Search(id_list=[arxiv_id])
    result = next(client.results(search), None)

    if not result:
        print(f"错误: 未找到论文 {arxiv_id}")
        sys.exit(1)

    print(f"\n标题: {result.title}")
    print(f"ID: {result.entry_id.split('/')[-1]}")
    print(f"作者: {', '.join(a.name for a in result.authors)}")
    print(f"发布: {result.published.strftime('%Y-%m-%d')}")
    print(f"更新: {result.updated.strftime('%Y-%m-%d')}")
    print(f"分类: {', '.join(c for c in result.categories)}")
    print(f"PDF: {result.pdf_url}")
    print(f"arXiv: {result.entry_id}")
    print(f"\n摘要:\n{result.summary}")


def main():
    parser = argparse.ArgumentParser(description="arXiv 论文搜索与下载工具")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # search
    search_parser = subparsers.add_parser("search", help="搜索论文")
    search_parser.add_argument("query", help="搜索关键词")
    search_parser.add_argument("-n", "--max", type=int, default=10, help="最大结果数")
    search_parser.add_argument("-c", "--category", help="限定分类 (如 math.OA, cs.LG)")

    # download
    download_parser = subparsers.add_parser("download", help="下载论文")
    download_parser.add_argument("arxiv_id", help="arXiv ID (如 2301.00001)")
    download_parser.add_argument("-o", "--output", default=".", help="输出目录")

    # info
    info_parser = subparsers.add_parser("info", help="显示论文详情")
    info_parser.add_argument("arxiv_id", help="arXiv ID")

    args = parser.parse_args()

    if args.command == "search":
        search_papers(args.query, args.max, args.category)
    elif args.command == "download":
        download_paper(args.arxiv_id, args.output)
    elif args.command == "info":
        info_paper(args.arxiv_id)


if __name__ == "__main__":
    main()