# -*- coding: utf-8 -*-
"""把纯文本一辩稿排成 docx（标题黑体居中 / 正文宋体小四 / 1.5 倍行距 / 首行缩进 2 字符）。

用法:
    python make_docx.py 稿件.txt [标题]

txt 约定：第一行为标题（若命令行给了标题则覆盖），其余非空行各成一段。
"""
import sys
import docx
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    src = sys.argv[1]
    lines = [l.strip() for l in open(src, encoding='utf-8') if l.strip()]
    title = sys.argv[2] if len(sys.argv) > 2 else lines[0]
    body = lines[1:] if len(sys.argv) <= 2 else lines

    d = docx.Document()
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(title)
    r.bold = True
    r.font.size = Pt(16)
    r.font.name = 'Times New Roman'
    r._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')

    for line in body:
        p = d.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0.74)
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(line)
        r.font.size = Pt(12)
        r.font.name = 'Times New Roman'
        r._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

    out = src.rsplit('.', 1)[0] + '.docx'
    d.save(out)
    print('已生成:', out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
