#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""md_to_docx.py — 结构化 Markdown → 学术规范 Word 文档

专为中文设计说明书/技术报告设计，输出的是**可续写的活文档**：
  · 公式 = Word 原生 OMML（双击可编辑），不是图片
  · 正文引用 = 上标 REF 域 + 超链接，Ctrl+单击跳到文末对应文献
  · 参考文献编号 = SEQ 域，增删条目自动重排
  · 目录 = TOC 域，配合 <w:updateFields/> 打开即自动更新

支持的 Markdown 子集：
  # 文档题名          ## 一级标题（一、二、…）      ### 二级标题（1.1 / 2.3）
  $$latex$${2-1}     独立公式 + 编号
  $latex$            行内公式
  ![](图.png){12cm}  插图 + 图题
  表 2-1 表题        紧跟一行 markdown 管道表 → 三线表
  [[R1]]             文献引用（按首次出现顺序自动编号）
  [[REFS]]           其后每行 "R1 | 著录" 为文献池

用法：
  python md_to_docx.py --md 正文.md --out 说明书.docx [--cover 封面.json] [--images .]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

sys.path.insert(0, str(Path(__file__).parent))
from latex_omml import latex_to_omml  # noqa: E402

# 版式常量（课程设计/报告通行值，可被 --cover 里的配置覆盖）
BODY_EA, BODY_ASCII, BODY_PT = "宋体", "Times New Roman", 12        # 正文：宋体小四
HEAD_PT = 12                                                         # 标题：宋体小四加粗（按模板要求）
CAPTION_PT = 10.5                                                    # 图题/表题：五号
EQ_PT = 14.0                                                         # 独立公式字号（抵消分式缩尺）
REF_PT = 10.5                                                        # 参考文献：五号
LINE_SPACING = 1.5
PAGE_W_CM, PAGE_H_CM = 21.0, 29.7
MAR_TB_CM, MAR_LR_CM = 2.54, 3.17


# ---------------------------------------------------------------- 基础工具

def set_run_font(run, ea: str = BODY_EA, ascii_font: str = BODY_ASCII,
                 size: float | None = None, bold: bool | None = None):
    run.font.name = ascii_font
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), ascii_font)
    rFonts.set(qn("w:hAnsi"), ascii_font)
    rFonts.set(qn("w:eastAsia"), ea)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold


def style_font(style, ea: str, ascii_font: str, size: float, bold: bool):
    style.font.name = ascii_font
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.color.rgb = RGBColor(0, 0, 0)
    rPr = style.element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), ascii_font)
    rFonts.set(qn("w:hAnsi"), ascii_font)
    rFonts.set(qn("w:eastAsia"), ea)


def add_text_run(p, text: str, size: float = BODY_PT, bold: bool = False,
                 ea: str = BODY_EA, ascii_font: str = BODY_ASCII):
    r = p.add_run(text)
    set_run_font(r, ea, ascii_font, size, bold)
    return r


def add_field(p, instr: str, placeholder: str, superscript: bool = False,
              size: float = BODY_PT):
    """插入 Word 域（REF / SEQ / PAGE），placeholder 为未更新时显示的文本。"""
    def mk_run():
        r = p.add_run()
        set_run_font(r, BODY_EA, BODY_ASCII, size, False)
        if superscript:
            r.font.superscript = True
        return r, r._r

    r1, e1 = mk_run()
    fc = OxmlElement("w:fldChar")
    fc.set(qn("w:fldCharType"), "begin")
    e1.append(fc)

    r2, e2 = mk_run()
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = instr
    e2.append(it)

    r3, e3 = mk_run()
    sep = OxmlElement("w:fldChar")
    sep.set(qn("w:fldCharType"), "separate")
    e3.append(sep)

    r4, e4 = mk_run()
    t = OxmlElement("w:t")
    t.set(qn("xml:space"), "preserve")
    t.text = placeholder
    e4.append(t)

    r5, e5 = mk_run()
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    e5.append(end)


def add_omml(paragraph, latex: str, size_pt: float = 0):
    """把 LaTeX 转成原生公式并挂到段落上。

    size_pt 用于独立公式：Word 把行内公式的分子/分母压到约 70%、上下标约 58%，
    提一档字号可让分式回到与正文相称的尺寸。
    """
    from docx.oxml import parse_xml
    el = parse_xml(latex_to_omml(latex, size_pt=size_pt))
    paragraph._p.append(el)


def enable_update_fields(doc):
    """打开文档即提示/自动更新域（目录、编号、引用）。"""
    settings = doc.settings.element
    for tag in ("w:updateFields",):
        if settings.find(qn(tag)) is None:
            uf = OxmlElement(tag)
            uf.set(qn("w:val"), "true")
            settings.append(uf)


# ---------------------------------------------------------------- 封面

def build_cover(doc, cfg: dict):
    def blank(n=1, size=12):
        for _ in range(n):
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            add_text_run(p, "", size)

    blank(2)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(18)
    add_text_run(p, cfg.get("school", "哈尔滨工程大学"), 22, True, ea="黑体", ascii_font="黑体")

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(30)
    add_text_run(p, cfg.get("course", "专业综合创新设计与实践"), 16, True, ea="黑体", ascii_font="黑体")

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(60)
    add_text_run(p, cfg.get("report_title", "“×自由度机械手”结构本体设计报告"),
                 22, True, ea="黑体", ascii_font="黑体")

    # 信息栏：无边框表格，标签右对齐 + 值左对齐，整体居中
    fields = cfg.get("fields", [])
    if fields:
        table = doc.add_table(rows=len(fields), cols=2)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        for idx, (label, value) in enumerate(fields):
            c0, c1 = table.rows[idx].cells
            c0.width, c1.width = Cm(4.2), Cm(8.0)
            p0 = c0.paragraphs[0]
            p0.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            p0.paragraph_format.space_after = Pt(8)
            add_text_run(p0, label, 14, False)
            p1 = c1.paragraphs[0]
            p1.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p1.paragraph_format.space_after = Pt(8)
            add_text_run(p1, value, 14, False)

    blank(3)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_text_run(p, cfg.get("date", "2025年1月"), 14, False)


# ---------------------------------------------------------------- 结构件

def build_toc(doc):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(18)
    add_text_run(p, "目  录", 16, True, ea="黑体", ascii_font="黑体")

    p = doc.add_paragraph()
    add_field(p, ' TOC \\o "1-3" \\h \\z \\u ', "（请按 Ctrl+A 后 F9 更新目录）")


def setup_heading_styles(doc):
    h1 = doc.styles["Heading 1"]
    style_font(h1, "宋体", BODY_ASCII, HEAD_PT, True)
    h1.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h1.paragraph_format.space_before = Pt(18)
    h1.paragraph_format.space_after = Pt(12)
    h1.paragraph_format.line_spacing = LINE_SPACING
    h1.paragraph_format.first_line_indent = Pt(0)

    h2 = doc.styles["Heading 2"]
    style_font(h2, "宋体", BODY_ASCII, HEAD_PT, True)
    h2.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    h2.paragraph_format.space_before = Pt(12)
    h2.paragraph_format.space_after = Pt(6)
    h2.paragraph_format.line_spacing = LINE_SPACING
    h2.paragraph_format.first_line_indent = Pt(0)

    normal = doc.styles["Normal"]
    style_font(normal, BODY_EA, BODY_ASCII, BODY_PT, False)
    normal.paragraph_format.line_spacing = LINE_SPACING
    normal.paragraph_format.space_after = Pt(0)


def build_table(doc, header: list[str], rows: list[list[str]], caption: str = "",
                total_width_cm: float = 15.0):
    if caption:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.keep_with_next = True
        add_text_run(p, caption, CAPTION_PT, False)

    table = doc.add_table(rows=len(rows) + 1, cols=len(header))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    table.autofit = False

    # 按表头与内容的较长者分配列宽；中文按双宽计，否则列宽会偏窄
    def disp_len(s: str) -> int:
        return sum(2 if ord(ch) > 0x2E80 else 1 for ch in str(s))

    weights = []
    for j, h in enumerate(header):
        maxlen = max([disp_len(h)] + [disp_len(r[j]) for r in rows if j < len(r)])
        weights.append(max(8, maxlen))
    tot = float(sum(weights))
    widths = [Cm(total_width_cm * w / tot) for w in weights]
    for j, w in enumerate(widths):
        table.columns[j].width = w

    for j, h in enumerate(header):
        cell = table.rows[0].cells[j]
        cell.width = widths[j]
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        add_text_run(p, h, CAPTION_PT, True, ea="黑体", ascii_font="黑体")

    for i, row in enumerate(rows, start=1):
        for j, val in enumerate(row):
            cell = table.rows[i].cells[j]
            cell.width = widths[j]
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.first_line_indent = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            add_text_run(p, val, CAPTION_PT, False)

    apply_three_line(table)
    apply_fixed_layout(table, total_width_cm)
    # 短表整体留在同一页：所有行（除末行）设 keep_with_next，避免表被拆到两页
    if len(rows) <= 6:
        for row in table.rows[:-1]:
            for cell in row.cells:
                for para in cell.paragraphs:
                    para.paragraph_format.keep_with_next = True
    # 表头行跨页重复，且单行不拆页（避免表头孤零零留在页尾）
    trPr = table.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader")
    trPr.append(th)
    for row in table.rows:
        rp = row._tr.get_or_add_trPr()
        cs = OxmlElement("w:cantSplit")
        rp.append(cs)
    # 表后留白
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(6)
    add_text_run(p, "", 6)


def apply_fixed_layout(table, total_width_cm: float):
    """强制固定布局并显式给出表宽，否则 Word 会忽略 python-docx 设的列宽。"""
    tbl = table._tbl
    tblPr = tbl.tblPr
    for old in tblPr.findall(qn("w:tblLayout")):
        tblPr.remove(old)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    for old in tblPr.findall(qn("w:tblW")):
        tblPr.remove(old)
    tw = OxmlElement("w:tblW")
    tw.set(qn("w:type"), "dxa")
    tw.set(qn("w:w"), str(int(total_width_cm / 2.54 * 1440)))
    tblPr.append(tw)
    # 网格列宽与单元格宽度必须一致，否则仍会回弹到均分
    grid = tbl.find(qn("w:tblGrid"))
    if grid is not None:
        for gc, w in zip(grid.findall(qn("w:gridCol")), table.columns):
            gc.set(qn("w:w"), str(int(w.width.cm / 2.54 * 1440)))


def apply_three_line(table):
    """三线表：顶线粗、表头下细线、底线粗，其余无框线。"""
    tbl = table._tbl
    tblPr = tbl.tblPr
    for old in tblPr.findall(qn("w:tblBorders")):
        tblPr.remove(old)
    borders = OxmlElement("w:tblBorders")
    for edge, sz in (("top", "12"), ("bottom", "12"),
                     ("left", "0"), ("right", "0"),
                     ("insideH", "0"), ("insideV", "0")):
        el = OxmlElement("w:" + edge)
        if sz == "0":
            el.set(qn("w:val"), "none")
            el.set(qn("w:sz"), "0")
            el.set(qn("w:space"), "0")
        else:
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), sz)
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), "000000")
        borders.append(el)
    tblPr.append(borders)

    for cell in table.rows[0].cells:
        tcPr = cell._tc.get_or_add_tcPr()
        for old in tcPr.findall(qn("w:tcBorders")):
            tcPr.remove(old)
        tcB = OxmlElement("w:tcBorders")
        bottom = OxmlElement("w:bottom")
        bottom.set(qn("w:val"), "single")
        bottom.set(qn("w:sz"), "6")
        bottom.set(qn("w:space"), "0")
        bottom.set(qn("w:color"), "000000")
        tcB.append(bottom)
        tcPr.append(tcB)


# ---------------------------------------------------------------- 行内解析

INLINE_RE = re.compile(r"\$(.+?)\$|\[\[(R\d+)\]\]")

# 常见单位：与前面的数字/公式之间用不换行空格相连，
# 避免 "R=240" 与 "mm"、"F_m=10" 与 "N" 被拆到两行（Word 会断在空格处）
UNITS = [
    "N·m²", "N·m", "kW·h", "m/s²", "m/s", "mm²", "cm²",
    "m³/h", "L/min", "r/min", "kgf", "kN", "MPa", "kW", "mm", "cm",
    "kg", "ms", "L", "W", "N", "s", "°", "h",
]
UNIT_GLUE = re.compile(
    r"(\$[^$]*\$|\d(?:\.\d+)?)\s+(" +
    "|".join(re.escape(u) for u in UNITS) + r")(?![一-鿿\w])")
NBSP = " "


def glue_units(text: str) -> str:
    """把『数值或公式 + 空格 + 单位』的空格换成不换行空格，防止单位掉行。"""
    return UNIT_GLUE.sub(lambda m: m.group(1) + NBSP + m.group(2), text)


def emit_inline(p, text: str, cite_num: dict[str, int], size: float = BODY_PT):
    """把一段文字里的行内公式与文献引用解析出来，其余按普通文字排。"""
    text = glue_units(text)
    pos = 0
    for m in INLINE_RE.finditer(text):
        if m.start() > pos:
            add_text_run(p, text[pos:m.start()], size)
        if m.group(1) is not None:
            add_omml(p, m.group(1))
        else:
            key = m.group(2)
            num = cite_num.get(key)
            if num:
                add_field(p, " REF _Ref%d \\h " % num, "[%d]" % num,
                          superscript=True, size=size)
        pos = m.end()
    if pos < len(text):
        add_text_run(p, text[pos:], size)


# ---------------------------------------------------------------- Markdown 解析

def parse_blocks(text: str):
    lines = text.split("\n")
    blocks = []
    i, n = 0, len(lines)
    while i < n:
        raw = lines[i]
        s = raw.strip()
        if not s:
            i += 1
            continue

        if s.startswith("### "):
            blocks.append(("h2", s[4:].strip()))
            i += 1
            continue
        if s.startswith("## "):
            blocks.append(("h1", s[3:].strip()))
            i += 1
            continue
        if s.startswith("# "):
            blocks.append(("title", s[2:].strip()))
            i += 1
            continue

        # 独立公式 $$ ... $${编号}
        if s.startswith("$$"):
            if s == "$$":
                i += 1
                buf = []
                while i < n and not lines[i].strip().startswith("$$"):
                    buf.append(lines[i].strip())
                    i += 1
                tail = lines[i].strip()[2:] if i < n else ""
                i += 1
                latex = " ".join(x for x in buf if x)
            else:
                body = s[2:]
                if body.endswith("$$"):
                    latex, tail = body[:-2], ""
                else:
                    latex, tail = body, ""
                i += 1
            m = re.match(r"\{([^}]+)\}", tail.strip())
            blocks.append(("eq", latex, m.group(1) if m else ""))
            continue

        # 插图 ![](path){16cm}
        m = re.match(r"!\[(.*?)\]\((.*?)\)(?:\{([\d.]+)cm\})?", s)
        if m:
            blocks.append(("img", m.group(1), m.group(2), m.group(3)))
            i += 1
            continue

        # 表题 + 管道表
        if s.startswith("表") and re.match(r"^表\s*\d+[-－]\d+", s):
            caption = s
            i += 1
            while i < n and not lines[i].strip():
                i += 1
            table_lines = []
            while i < n and lines[i].strip().startswith("|"):
                table_lines.append(lines[i].strip())
                i += 1
            blocks.append(("table", caption, table_lines))
            continue

        # 参考文献池
        if s.startswith("[[REFS]]"):
            i += 1
            refs = []
            while i < n:
                line = lines[i].strip()
                if line and "|" in line:
                    key, val = line.split("|", 1)
                    refs.append((key.strip(), val.strip()))
                i += 1
            blocks.append(("refs", refs))
            continue

        # 普通段落：合并到空行为止
        buf = [s]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if (not nxt or nxt.startswith(("#", "$$", "![", "[[REFS]]"))
                    or re.match(r"^表\s*\d+[-－]\d+", nxt)):
                break
            buf.append(nxt)
            i += 1
        blocks.append(("p", "".join(buf)))
    return blocks


# ---------------------------------------------------------------- 主流程

def build(md_path: Path, out_path: Path, cover_cfg: dict, image_root: Path):
    text = md_path.read_text(encoding="utf-8")
    blocks = parse_blocks(text)

    # 引用编号：按全文首次出现顺序
    cite_num: dict[str, int] = {}
    for m in INLINE_RE.finditer(text):
        key = m.group(2)
        if key and key not in cite_num:
            cite_num[key] = len(cite_num) + 1

    refs = []
    for b in blocks:
        if b[0] == "refs":
            refs = b[1]
            break
    refs_sorted = sorted(refs, key=lambda kv: cite_num.get(kv[0], 999))
    # 校验：文献池与正文引用必须一一对应
    cited = set(cite_num)
    pool = {k for k, _ in refs}
    missing = cited - pool
    unused = pool - cited
    if missing:
        print("⚠ 正文引用但文献池缺失：", sorted(missing))
    if unused:
        print("⚠ 文献池有但正文未引用：", sorted(unused))

    doc = Document()
    setup_heading_styles(doc)

    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(PAGE_W_CM), Cm(PAGE_H_CM)
    sec.top_margin = sec.bottom_margin = Cm(MAR_TB_CM)
    sec.left_margin = sec.right_margin = Cm(MAR_LR_CM)

    # ---- 封面节（无页码）
    build_cover(doc, cover_cfg)
    sec.footer.is_linked_to_previous = False

    # ---- 目录节
    doc.add_section(WD_SECTION.NEW_PAGE)
    build_toc(doc)

    # ---- 正文节（页码从 1 开始）
    body_sec = doc.add_section(WD_SECTION.NEW_PAGE)
    body_sec.footer.is_linked_to_previous = False
    pg = OxmlElement("w:pgNumType")
    pg.set(qn("w:start"), "1")
    body_sec._sectPr.append(pg)

    fp = body_sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_field(fp, " PAGE ", "1", size=CAPTION_PT)

    text_w_cm = PAGE_W_CM - 2 * MAR_LR_CM
    center_cm = text_w_cm / 2.0

    first_h1 = True
    for blk in blocks:
        kind = blk[0]

        if kind == "title":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(18)
            p.paragraph_format.first_line_indent = Pt(0)
            add_text_run(p, blk[1], 16, True, ea="黑体", ascii_font="黑体")

        elif kind == "h1":
            p = doc.add_paragraph(style="Heading 1")
            if not first_h1:
                p.paragraph_format.page_break_before = True
            first_h1 = False
            add_text_run(p, blk[1], HEAD_PT, True, ea="宋体")

        elif kind == "h2":
            p = doc.add_paragraph(style="Heading 2")
            add_text_run(p, blk[1], HEAD_PT, True, ea="宋体")

        elif kind == "p":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            txt = blk[1]
            if re.match(r"^（[1-9]）", txt):
                # 编号条目：首行缩进 2 字符 + 悬挂，续行对齐到条目文字，不顶左边距
                p.paragraph_format.left_indent = Pt(BODY_PT * 2)
                p.paragraph_format.first_line_indent = Pt(-BODY_PT * 2)
            else:
                p.paragraph_format.first_line_indent = Pt(BODY_PT * 2)
            emit_inline(p, txt, cite_num)

        elif kind == "eq":
            _, latex, no = blk
            p = doc.add_paragraph()
            p.paragraph_format.first_line_indent = Pt(0)
            # 行距保持 1.5：Word 2007 把 oMath 按内联公式渲染，加大行距只会撑出空白，
            # 分式本身不会变大（要变大须用 m:oMathPara，但那会使右侧编号掉到下一行）
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(8)
            p.paragraph_format.keep_together = True
            p.paragraph_format.tab_stops.add_tab_stop(Cm(center_cm), WD_TAB_ALIGNMENT.CENTER)
            p.paragraph_format.tab_stops.add_tab_stop(Cm(text_w_cm), WD_TAB_ALIGNMENT.RIGHT)
            add_text_run(p, "\t")
            add_omml(p, latex, size_pt=EQ_PT)
            if no:
                add_text_run(p, "\t（%s）" % no)

        elif kind == "img":
            _, caption, rel, width = blk
            img_path = (image_root / rel).resolve()
            if not img_path.exists():
                print("⚠ 图片缺失：", img_path)
                continue
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.first_line_indent = Pt(0)
            p.paragraph_format.keep_with_next = True
            want = float(width) if width else 12.0
            if want > text_w_cm:
                print("⚠ 图片宽度 %.2fcm 超出版心 %.2fcm，已自动收窄：%s"
                      % (want, text_w_cm, rel))
                want = text_w_cm
            run = p.add_run()
            run.add_picture(str(img_path), width=Cm(want))

            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(8)
            p.paragraph_format.first_line_indent = Pt(0)
            add_text_run(p, caption, CAPTION_PT, False)

        elif kind == "table":
            _, caption, rows = blk
            cells = []
            for line in rows:
                parts = [c.strip() for c in line.strip("|").split("|")]
                if all(set(c) <= set("-: ") and c for c in parts):
                    continue  # 分隔行
                cells.append(parts)
            if not cells:
                continue
            build_table(doc, cells[0], cells[1:], caption, total_width_cm=text_w_cm)

        elif kind == "refs":
            p = doc.add_paragraph()
            p.paragraph_format.first_line_indent = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            for idx, (key, val) in enumerate(refs_sorted, start=1):
                p = doc.add_paragraph()
                pf = p.paragraph_format
                pf.first_line_indent = Pt(0)
                pf.left_indent = Pt(0)
                pf.space_after = Pt(0)
                pf.space_before = Pt(0)
                pf.line_spacing = 1.15
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT

                bm = OxmlElement("w:bookmarkStart")
                bm.set(qn("w:id"), str(idx))
                bm.set(qn("w:name"), "_Ref%d" % idx)
                p._p.append(bm)

                add_text_run(p, "[", REF_PT)
                add_field(p, " SEQ 参考文献 \\* ARABIC ", str(idx), size=REF_PT)
                add_text_run(p, "]", REF_PT)

                bme = OxmlElement("w:bookmarkEnd")
                bme.set(qn("w:id"), str(idx))
                p._p.append(bme)

                # 知网导出样式：编号与条目顶格紧凑排，编号后不加空格
                add_text_run(p, val, REF_PT)

    enable_update_fields(doc)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))
    print("已生成：%s" % out_path)
    print("  文献 %d 条，正文引用 %d 处（去重后 %d 个来源）"
          % (len(refs_sorted), sum(1 for _ in INLINE_RE.finditer(text) if _.group(2)),
             len(cite_num)))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="结构化 Markdown → 学术规范 Word 文档")
    ap.add_argument("--md", required=True, help="源 markdown")
    ap.add_argument("--out", required=True, help="输出 docx")
    ap.add_argument("--cover", default="", help="封面配置 json（可选）")
    ap.add_argument("--images", default=".", help="图片根目录，默认 markdown 同级")
    args = ap.parse_args(argv)

    md_path = Path(args.md).expanduser().resolve()
    cover_cfg = {}
    if args.cover:
        cover_cfg = json.loads(Path(args.cover).expanduser().read_text(encoding="utf-8"))

    return build(md_path, Path(args.out).expanduser().resolve(), cover_cfg,
                 Path(args.images).expanduser().resolve())


if __name__ == "__main__":
    sys.exit(main())
