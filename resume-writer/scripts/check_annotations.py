#!/usr/bin/env python3
"""
resume-writer - 批注扫描器

扫描 SVG/HTML（或目录）里带 data-edit-target / data-edit-annotation 的元素，
输出可读摘要，供 AI agent 发现待改点（批注返工闭环）。

用法:
    python check_annotations.py <svg|html 文件>
    python check_annotations.py <项目目录>          # 扫描目录下所有 .svg/.html

SVG 是良构 XML，用 ElementTree 解析；HTML 用标准库 HTMLParser 容错解析，
两者都只提取带批注属性的元素。

依赖: 仅标准库
"""

import argparse
import sys
from html.parser import HTMLParser
from pathlib import Path
from typing import Optional
import xml.etree.ElementTree as ET


def _configure_utf8_stdio() -> None:
    """Windows 控制台默认 GBK，重配为标准 UTF-8 保证中文批注可读。"""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass


_configure_utf8_stdio()


class _HtmlAnnoParser(HTMLParser):
    """抓取带 data-edit-target/data-edit-annotation 的元素（HTML 容错解析）。"""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.annotations = []

    def handle_starttag(self, tag, attrs):
        d = dict(attrs) if attrs else {}
        if d.get('data-edit-target') == 'true':
            self.annotations.append({
                'element_id': d.get('id', '(no id)'),
                'tag': tag,
                'annotation': d.get('data-edit-annotation', ''),
                'content_preview': '',
            })


def scan_html_file(path: Path) -> list[dict]:
    parser = _HtmlAnnoParser()
    try:
        parser.feed(path.read_text(encoding='utf-8', errors='replace'))
    except Exception:
        return []
    # 给 text 型元素补内容预览（HTMLParser 下用其后续文本不顺，留空即可）
    return parser.annotations


def scan_svg_file(path: Path) -> list[dict]:
    try:
        tree = ET.parse(path)
    except ET.ParseError:
        # 不是良构 XML（多半是无 XML 头的 HTML），走 HTML 解析
        return scan_html_file(path)

    annotations = []
    for elem in tree.getroot().iter():
        if elem.get('data-edit-target') == 'true':
            tag = elem.tag.split('}')[-1]  # 去掉命名空间
            content_preview = ''
            if tag in ('text', 'tspan') and elem.text:
                content_preview = elem.text.strip()[:60]
            annotations.append({
                'element_id': elem.get('id', '(no id)'),
                'tag': tag,
                'annotation': elem.get('data-edit-annotation', ''),
                'content_preview': content_preview,
            })
    return annotations


def scan_directory(dir_path: Path) -> dict[str, list[dict]]:
    results = {}
    for pat in ('*.svg', '*.html', '*.htm'):
        for f in sorted(dir_path.rglob(pat)):
            anns = scan_svg_file(f)
            if anns:
                results[f.name] = anns
    return results


def print_results(results: dict[str, list[dict]]) -> None:
    if not results:
        print('[OK] No annotations found.')
        return
    total = sum(len(v) for v in results.values())
    print(f'Found {total} annotation(s) in {len(results)} file(s):\n')
    for filename, anns in results.items():
        print(f'== {filename}')
        for i, a in enumerate(anns, 1):
            preview = f' "{a["content_preview"]}"' if a['content_preview'] else ''
            ann = a['annotation'].strip() or '(no annotation text)'
            print(f'  [{i}] <{a["tag"]} id="{a["element_id"]}">{preview}')
            print(f'      → {ann}')
        print()


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description='Scan SVG/HTML for resume edit annotations',
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument('path', help='SVG/HTML file or directory')
    return p


def main(argv: Optional[list[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    target = Path(args.path).resolve()
    if not target.exists():
        print(f'Error: Path not found: {target}', file=sys.stderr)
        return 1
    if target.is_file() and target.suffix in ('.svg', '.html', '.htm', '.xml'):
        results = {target.name: scan_svg_file(target)}
    elif target.is_dir():
        results = scan_directory(target)
    else:
        print(f'Error: Expected a .svg/.html file or directory, got: {target}', file=sys.stderr)
        return 1
    print_results(results)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())