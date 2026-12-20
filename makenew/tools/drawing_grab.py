#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""drawing_grab.py — 工程图分区放大读取工具（makenew 核心）

从 0 构建说明书时，工程图（A0 总装图 PDF）是机械结构认知的唯一来源。
AI 直接看整图文字太小，大面积截图又不准；正确做法是**分区高倍放大 + 文字层提取**：

  1) text    整图文字层提取（标题栏/技术参数表/明细表/技术要求）
  2) overview 整图低倍速览（150dpi，建立布局认知）
  3) grid    按网格分区高倍放大（每区输出独立 PNG，可读标注/尺寸/配合）
  4) rect    指定图面坐标区域放大（精读局部视图/特定标注）

分区策略（结构导向精读，见 references/drawing-reading.md）：
  · 先 text 拿全部文字层 → 定位各功能区（参数表/明细表/主视图/局部图）的图面范围
  · 再 overview 看整体布局，确认各视图位置
  · 对需要精读的区域用 grid/rect 放大到 600-900dpi（标注字号通常 2-3mm ≈ 3.5-5.3pt）
  · 每张放大图 ≤ 4000px 宽，否则超出模型视觉分辨率

用法：
  python drawing_grab.py text    --pdf 整体装配图A0.pdf --out dir/
  python drawing_grab.py overview --pdf ... --out dir/ [--dpi 150]
  python drawing_grab.py grid    --pdf ... --out dir/ --rows 4 --cols 3 [--dpi 600]
  python drawing_grab.py rect    --pdf ... --out dir/ --rect x0,y0,x1,y1 [--dpi 900] [--name part1]

输出：
  out/text.txt          文字层（UTF-8）
  out/overview.png      整图速览
  out/grid_rNcM.png     分区放大图（N=行, M=列）
  out/rect_NAME.png     指定区域放大图
  out/zones.json        各分区坐标清单（供定位与追溯）
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

try:
    import fitz  # PyMuPDF
except ImportError as e:
    sys.exit("需要 PyMuPDF：pip install pymupdf（%s）" % e)


def load_pdf(pdf: Path):
    d = fitz.open(str(pdf))
    if d.page_count != 1:
        # 工程图通常单页；多页则取第一页并提示
        print("⚠ 文档有 %d 页，默认取第 1 页（工程图总装图通常单页）" % d.page_count)
    return d[0]


def cmd_text(args) -> int:
    pdf = Path(args.pdf).expanduser().resolve()
    out_dir = Path(args.out).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    page = load_pdf(pdf)
    text = page.get_text()
    (out_dir / "text.txt").write_text(text, encoding="utf-8")
    # 同时输出按块分组（标题栏/明细表/技术要求往往是分离的 text blocks）
    blocks = page.get_text("blocks")
    zones = []
    for i, b in enumerate(blocks):
        x0, y0, x1, y1, txt, *_ = b
        if txt.strip():
            zones.append({"block": i, "rect": [round(x0), round(y0), round(x1), round(y1)],
                          "text": txt.strip()[:60]})
    (out_dir / "text_blocks.json").write_text(
        json.dumps(zones, ensure_ascii=False, indent=1), encoding="utf-8")
    print("文字层已提取：%d 字符，%d 个文本块 → %s/text.txt" % (len(text), len(zones), out_dir))
    print("文本块坐标已存 text_blocks.json（供 grid/rect 定位精读区域）")
    return 0


def cmd_overview(args) -> int:
    pdf = Path(args.pdf).expanduser().resolve()
    out_dir = Path(args.out).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    page = load_pdf(pdf)
    pix = page.get_pixmap(dpi=args.dpi)
    (out_dir / "overview.png").write_bytes(pix.tobytes("png"))
    print("整图速览 %dx%d (dpi=%d) → %s/overview.png" % (pix.width, pix.height, args.dpi, out_dir))
    return 0


def cmd_grid(args) -> int:
    pdf = Path(args.pdf).expanduser().resolve()
    out_dir = Path(args.out).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    page = load_pdf(pdf)
    W, H = page.rect.width, page.rect.height
    zones = []
    for r in range(args.rows):
        for c in range(args.cols):
            clip = fitz.Rect(W * c / args.cols, H * r / args.rows,
                             W * (c + 1) / args.cols, H * (r + 1) / args.rows)
            pix = page.get_pixmap(dpi=args.dpi, clip=clip)
            name = "grid_r%dc%d" % (r + 1, c + 1)
            (out_dir / (name + ".png")).write_bytes(pix.tobytes("png"))
            zones.append({"name": name, "clip": [round(x) for x in clip],
                          "px": pix.width, "py": pix.height})
            print("  %s: 图面 %.0f,%.0f-%.0f,%.0f pt → %dx%d px"
                  % (name, clip.x0, clip.y0, clip.x1, clip.y1, pix.width, pix.height))
    (out_dir / "zones.json").write_text(
        json.dumps(zones, ensure_ascii=False, indent=1), encoding="utf-8")
    print("分区放大完成：%d×%d=%d 张 → %s/" % (args.rows, args.cols,
                                            args.rows * args.cols, out_dir))
    return 0


def cmd_rect(args) -> int:
    pdf = Path(args.pdf).expanduser().resolve()
    out_dir = Path(args.out).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    page = load_pdf(pdf)
    x0, y0, x1, y1 = (float(v) for v in args.rect.split(","))
    clip = fitz.Rect(x0, y0, x1, y1)
    pix = page.get_pixmap(dpi=args.dpi, clip=clip)
    name = args.name or "rect"
    (out_dir / (name + ".png")).write_bytes(pix.tobytes("png"))
    # 宽度超 4000px 时警告（超出常见模型视觉分辨率）
    if pix.width > 4000:
        print("⚠ %s 宽 %dpx 超过 4000，建议降 dpi 或缩小 rect" % (name, pix.width))
    print("区域放大 %s: %dx%d px (dpi=%d) → %s/%s.png" % (name, pix.width, pix.height, args.dpi, out_dir, name))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="工程图分区放大读取工具（makenew 核心）",
        formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    t = sub.add_parser("text", help="提取整图文字层（标题栏/参数表/明细表/技术要求）")
    t.add_argument("--pdf", required=True)
    t.add_argument("--out", required=True)
    t.set_defaults(func=cmd_text)

    o = sub.add_parser("overview", help="整图低倍速览（布局认知）")
    o.add_argument("--pdf", required=True)
    o.add_argument("--out", required=True)
    o.add_argument("--dpi", type=int, default=150)
    o.set_defaults(func=cmd_overview)

    g = sub.add_parser("grid", help="网格分区高倍放大")
    g.add_argument("--pdf", required=True)
    g.add_argument("--out", required=True)
    g.add_argument("--rows", type=int, required=True)
    g.add_argument("--cols", type=int, required=True)
    g.add_argument("--dpi", type=int, default=600)
    g.set_defaults(func=cmd_grid)

    r = sub.add_parser("rect", help="指定坐标区域放大（精读局部）")
    r.add_argument("--pdf", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--rect", required=True, help="x0,y0,x1,y1（pt）")
    r.add_argument("--dpi", type=int, default=900)
    r.add_argument("--name", default="")
    r.set_defaults(func=cmd_rect)

    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
