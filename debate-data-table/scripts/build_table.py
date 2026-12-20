# -*- coding: utf-8 -*-
"""把 JSON 数据整理成固定格式的三列证据表 docx（用途 / 数据内容 / 链接）。

用法:
    python build_table.py round.json             # 新建 docx
    python build_table.py round.json --append    # 追加到已有 docx 末尾（自动加分页符）
    python build_table.py 数据表.docx             # 只体检：打印每页标题与行数，不改文件

JSON 格式:
{
  "out": "数据表.docx",
  "pages": [
    {"heading": "第三页",
     "rows": [{"use": "【标签】一句结论", "data": "出处：数字。→ 推论", "link": "https://..."}]}
  ]
}

rows 里不要写表头，脚本自动加「用途/数据内容/链接」。
"""
import json
import sys

from docx import Document
from docx.enum.text import WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Emu, Pt

FONT = '微软雅黑'
HEADER = ('用途', '数据内容', '链接')
BODY_PT = 10.5


def _col_width(doc):
    """每列宽度 = 版心宽 ÷ 3。版心宽随页面尺寸/边距自动变化，绝不硬编码。"""
    s = doc.sections[0]
    usable = int(s.page_width) - int(s.left_margin) - int(s.right_margin)
    return Emu(usable // 3)


def _style_run(run, bold=False):
    run.font.size = Pt(BODY_PT)
    run.font.bold = bold
    run.font.name = FONT
    run._element.rPr.rFonts.set(qn('w:eastAsia'), FONT)


def _set_cell(cell, text, bold=False):
    p = cell.paragraphs[0]
    for r in list(p.runs):  # 清掉 python-docx 留下的空 run
        r._element.getparent().remove(r._element)
    _style_run(p.add_run(str(text)), bold)


def _add_table(doc, rows):
    width = _col_width(doc)
    table = doc.add_table(rows=0, cols=3)
    table.style = 'Table Grid'
    table.autofit = False

    tblPr = table._tbl.tblPr
    layout = OxmlElement('w:tblLayout')
    layout.set(qn('w:type'), 'fixed')
    tblPr.append(layout)

    tblW = tblPr.find(qn('w:tblW'))
    if tblW is None:
        tblW = OxmlElement('w:tblW')
        tblPr.append(tblW)
    tblW.set(qn('w:type'), 'dxa')
    tblW.set(qn('w:w'), str(int(width.twips) * 3))  # 总宽 = 版心宽，不溢出右边距

    grid = table._tbl.find(qn('w:tblGrid'))
    if grid is not None:
        for gc in grid.findall(qn('w:gridCol')):
            gc.set(qn('w:w'), str(int(width.twips)))

    for i, row in enumerate([dict(zip(('use', 'data', 'link'), HEADER))] + rows):
        tr = table.add_row()
        for j, key in enumerate(('use', 'data', 'link')):
            _set_cell(tr.cells[j], row.get(key, ''), bold=(i == 0))
            tr.cells[j].width = width

    for col in table.columns:
        col.width = width
    return table


def _add_page(doc, heading, rows, page_break=True):
    if page_break:
        p = doc.add_paragraph()
        p.add_run().add_break(WD_BREAK.PAGE)
    h = doc.add_heading(heading, level=1)
    for run in h.runs:
        run.font.name = FONT
        run._element.rPr.rFonts.set(qn('w:eastAsia'), FONT)
    _add_table(doc, rows)


def build(spec, append=False):
    out = spec['out']
    pages = spec.get('pages') or []
    if not pages:
        raise SystemExit('JSON 里没有 pages')

    if append:
        try:
            doc = Document(out)
        except Exception:
            raise SystemExit(f'--append 需要已存在的 docx：{out}')
    else:
        doc = Document()

    for page in pages:
        _add_page(doc, page['heading'], page.get('rows') or [], page_break=append or len(doc.paragraphs) > 0)
        append = True  # 多页时后续页也要分页

    doc.save(out)
    for page in pages:
        print(f"  {page['heading']}: {len(page.get('rows') or [])} 行")
    print('已写入:', out)


def inspect(path):
    doc = Document(path)
    s = doc.sections[0]
    usable = Emu(int(s.page_width) - int(s.left_margin) - int(s.right_margin))
    print('版心宽: %.2fcm  |  表数: %d' % (usable.cm, len(doc.tables)))
    headings = [p.text for p in doc.paragraphs if p.style.name.startswith('Heading') and p.text.strip()]
    for i, table in enumerate(doc.tables, 1):
        title = headings[i - 1] if i - 1 < len(headings) else '(无标题)'
        widths = [Emu(int(c.width)) for c in table.columns]
        total = Emu(sum(int(c.width) for c in table.columns))
        head = ' | '.join(c.text for c in table.rows[0].cells)
        print('  表%d 「%s」 %d 行  表头: %s' % (i, title, len(table.rows) - 1, head))
        print('    列宽 %s  总宽 %.2fcm' % (
            ' / '.join('%.2f' % w.cm for w in widths), total.cm))
        if total > usable:
            print('    ⚠ 溢出右边距 %.2fcm' % (total.cm - usable.cm))
        if max(w.cm for w in widths) - min(w.cm for w in widths) > 0.01:
            print('    ⚠ 三列宽度不等')
        blank = [n for n, row in enumerate(table.rows) if not row.cells[0].text.strip()]
        if blank:
            print('    ⚠ 空白「用途」单元格: 第 %s 行' % ', '.join(map(str, blank)))


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    target = sys.argv[1]
    if target.lower().endswith('.docx'):
        inspect(target)
        return 0

    spec = json.load(open(target, encoding='utf-8'))
    build(spec, append='--append' in sys.argv)
    return 0


if __name__ == '__main__':
    sys.exit(main())
