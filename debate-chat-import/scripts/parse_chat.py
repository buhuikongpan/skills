# -*- coding: utf-8 -*-
"""把聊天记录（txt/csv/xlsx/html/md/json/docx/图片目录）解析成统一清单。

用法:
    python parse_chat.py <文件或目录> [--out chat_work]

输出:
    <out>/messages.jsonl   每行一条 {"idx","time","sender","type","text","image"}
    <out>/INDEX.md         按时间列出所有消息（人工/AI 先读这个）
    <out>/links.txt        聊天里出现过的所有 URL（去重，带消息序号）
    <out>/images/          拆出来的图片副本
"""
import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import sys

IMG_EXT = {'.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp'}
URL_RE = re.compile(r'https?://[^\s<>"\'）)】』」]+')
TIME_RE = re.compile(
    r'(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}日?)[ T]+(\d{1,2}:\d{2}(?::\d{2})?)'
)
TXT_HEAD_A = re.compile(
    r'^(\d{4}[-/]\d{1,2}[-/]\d{1,2}\s+\d{1,2}:\d{2}(?::\d{2})?)\s+(.*)$')
TXT_HEAD_B = re.compile(
    r'^(.+?)\s+(\d{4}[-/]\d{1,2}[-/]\d{1,2}\s+\d{1,2}:\d{2}(?::\d{2})?)$')
TXT_HEAD_C = re.compile(r'^\[?(\d{4}[-/]\d{1,2}[-/]\d{1,2}\s+\d{1,2}:\d{2}(?::\d{2})?)\]?\s*(.*)$')

FIELDS = {
    'text': ('StrContent', 'content', '内容', 'text', 'msg', '消息', 'body'),
    'time': ('StrTime', 'CreateTime', 'createTime', 'time', '时间', '日期', 'datetime'),
    'sender': ('NickName', 'Nickname', 'Sender', 'Remark', 'sender', 'name', '昵称', '发送人', '发送者', '备注'),
}


def _read_text(path):
    for enc in ('utf-8-sig', 'utf-8', 'gb18030', 'gbk'):
        try:
            with open(path, encoding=enc) as f:
                return f.read()
        except (UnicodeDecodeError, UnicodeError):
            continue
    with open(path, encoding='utf-8', errors='ignore') as f:
        return f.read()


def _norm_time(s):
    s = str(s or '').strip()
    if not s:
        return ''
    m = TIME_RE.search(s)
    return m.group(0) if m else s


def _pick(row, kind):
    for k in FIELDS[kind]:
        if k in row and str(row[k]).strip():
            return str(row[k]).strip()
    return ''


def _rows_to_msgs(rows):
    msgs = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        text = _pick(row, 'text')
        if not text:
            continue
        msgs.append({
            'time': _norm_time(_pick(row, 'time')),
            'sender': _pick(row, 'sender'),
            'type': 'text',
            'text': text,
            'image': '',
        })
    return msgs


def parse_txt(text):
    """兼容三种常见 txt 导出样式 + 任意粘贴文本。"""
    msgs = []
    lines = text.splitlines()
    cur = None
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        if not line.strip():
            i += 1
            continue
        m = TXT_HEAD_A.match(line)
        sender, time, rest = '', '', ''
        if m:
            time, rest = m.group(1), m.group(2).strip()
        else:
            m = TXT_HEAD_B.match(line)
            if m:
                sender, time = m.group(1).strip(), m.group(2)
            else:
                m = TXT_HEAD_C.match(line)
                if m:
                    time, rest = m.group(1), m.group(2).strip()
        if time:
            if cur:
                msgs.append(cur)
            if rest:
                if ':' in rest or '：' in rest:
                    sep = ':' if ':' in rest else '：'
                    s2, c2 = rest.split(sep, 1)
                    if len(s2.strip()) <= 24:
                        sender, rest = s2.strip(), c2.strip()
                else:
                    sender, rest = rest, ''
            cur = {'time': _norm_time(time), 'sender': sender, 'type': 'text',
                   'text': rest if rest else '', 'image': ''}
            # 发送人在时间下方一行的情况
            if not cur['sender'] and i + 1 < len(lines) and lines[i + 1].strip() \
                    and not TXT_HEAD_A.match(lines[i + 1]) and not TXT_HEAD_B.match(lines[i + 1]) \
                    and len(lines[i + 1].strip()) <= 24 and ' ' not in lines[i + 1].strip():
                cur['sender'] = lines[i + 1].strip()
                i += 1
        elif cur:
            cur['text'] = (cur['text'] + '\n' + line).strip() if cur['text'] else line
        else:
            msgs.append({'time': '', 'sender': '', 'type': 'text', 'text': line, 'image': ''})
        i += 1
    if cur:
        msgs.append(cur)
    return [m for m in msgs if m['text'].strip()]


def parse_csv(path):
    text = _read_text(path)
    reader = csv.DictReader(text.splitlines())
    rows = list(reader)
    if not rows:
        return []
    if not any(k in rows[0] for k in FIELDS['text']):
        # 无表头：按 txt 处理
        return parse_txt(text)
    return _rows_to_msgs(rows)


def parse_xlsx(path):
    from openpyxl import load_workbook
    wb = load_workbook(path, read_only=True, data_only=True)
    msgs = []
    for ws in wb.worksheets:
        it = ws.iter_rows(values_only=True)
        headers = None
        for row in it:
            if headers is None:
                headers = [str(c) if c is not None else '' for c in row]
                if not any(h in FIELDS['text'] for h in headers):
                    headers = None
                continue
            d = {headers[j]: ('' if v is None else str(v)) for j, v in enumerate(row) if j < len(headers)}
            msgs.extend(_rows_to_msgs([d]))
        if headers is None and ws.max_row:
            pass
    return msgs


def parse_json(path):
    data = json.loads(_read_text(path))
    if isinstance(data, dict):
        data = data.get('messages') or data.get('rows') or []
    return _rows_to_msgs(data)


def parse_html(path, out_images):
    text = _read_text(path)
    # 图片
    for src in re.findall(r'<img[^>]+src=["\']([^"\']+)["\']', text, re.I):
        p = os.path.join(os.path.dirname(path), src)
        if os.path.isfile(p):
            _copy_img(p, out_images)
    # 去脚本/样式
    text = re.sub(r'(?is)<(script|style)[^>]*>.*?</\1>', '', text)
    text = re.sub(r'(?i)<br\s*/?>', '\n', text)
    text = re.sub(r'(?i)</(p|div|li|h\d|tr)>', '\n', text)
    text = re.sub(r'<[^>]+>', '', text)
    import html as _h
    text = _h.unescape(text)
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return parse_txt('\n'.join(lines))


def parse_docx(path, out_images):
    from docx import Document
    doc = Document(path)
    parts = []
    for p in doc.paragraphs:
        if p.text.strip():
            parts.append(p.text)
    for rel in doc.part.rels.values():
        if 'image' in rel.reltype:
            try:
                blob = rel.target_part.blob
                ext = os.path.splitext(rel.target_part.partname)[1] or '.png'
                fn = hashlib.md5(blob).hexdigest()[:12] + ext
                with open(os.path.join(out_images, fn), 'wb') as f:
                    f.write(blob)
            except Exception:
                pass
    return parse_txt('\n'.join(parts))


def _copy_img(src, out_images):
    ext = os.path.splitext(src)[1].lower()
    if ext not in IMG_EXT:
        return None
    with open(src, 'rb') as f:
        h = hashlib.md5(f.read()).hexdigest()[:12]
    dst = os.path.join(out_images, h + ext)
    if not os.path.exists(dst):
        shutil.copy2(src, dst)
    return dst


def collect(src, out_images):
    """返回 (msgs, image_entries)。"""
    msgs = []
    imgs = []
    src = os.path.abspath(src)
    if os.path.isdir(src):
        for name in sorted(os.listdir(src)):
            p = os.path.join(src, name)
            if name.startswith('.') or not os.path.isfile(p):
                continue
            ext = os.path.splitext(name)[1].lower()
            if ext in IMG_EXT:
                dst = _copy_img(p, out_images)
                if dst:
                    imgs.append({'time': '', 'sender': '', 'type': 'image',
                                 'text': '', 'image': os.path.join(out_images, os.path.basename(dst))})
            else:
                msgs.extend(parse_file(p, out_images))
        return msgs, imgs
    msgs = parse_file(src, out_images)
    return msgs, imgs


def parse_file(path, out_images):
    ext = os.path.splitext(path)[1].lower()
    if ext == '.csv':
        return parse_csv(path)
    if ext in ('.xlsx', '.xlsm'):
        return parse_xlsx(path)
    if ext in ('.json',):
        return parse_json(path)
    if ext in ('.html', '.htm'):
        return parse_html(path, out_images)
    if ext == '.docx':
        return parse_docx(path, out_images)
    if ext in ('.txt', '.md', '.log', ''):
        return parse_txt(_read_text(path))
    return []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src')
    ap.add_argument('--out', default='chat_work')
    a = ap.parse_args()
    if not os.path.exists(a.src):
        raise SystemExit('来源不存在: ' + a.src)
    out = a.out
    out_images = os.path.join(out, 'images')
    os.makedirs(out_images, exist_ok=True)

    msgs, imgs = collect(a.src, out_images)
    # 同一条记录里混着图片：接在文本后
    msgs_all = msgs + imgs
    order = sorted(range(len(msgs_all)), key=lambda i: (msgs_all[i]['time'] == '', msgs_all[i]['time']))
    msgs_all = [msgs_all[i] for i in order]

    with open(os.path.join(out, 'messages.jsonl'), 'w', encoding='utf-8') as f:
        for i, m in enumerate(msgs_all, 1):
            m['idx'] = i
            f.write(json.dumps(m, ensure_ascii=False) + '\n')

    with open(os.path.join(out, 'INDEX.md'), 'w', encoding='utf-8') as f:
        f.write('# 聊天记录索引（%d 条）\n\n' % len(msgs_all))
        for m in msgs_all:
            if m['type'] == 'image':
                f.write('- [%d] %s %s [图片] %s\n' % (m['idx'], m['time'] or '(无时间)',
                                                    m['sender'] or '', m['image']))
            else:
                t = m['text'].replace('\n', ' ')[:120]
                f.write('- [%d] %s %s: %s\n' % (m['idx'], m['time'] or '(无时间)',
                                               m['sender'] or '(未知)', t))
    with open(os.path.join(out, 'links.txt'), 'w', encoding='utf-8') as f:
        seen = {}
        for m in msgs_all:
            for u in URL_RE.findall(m['text'] or ''):
                u = u.rstrip('.,;，。；')
                if u not in seen:
                    seen[u] = []
                seen[u].append(m['idx'])
        for u, idxs in seen.items():
            f.write('%s\t[#%s]\n' % (u, ','.join(map(str, idxs))))

    n_img = len([m for m in msgs_all if m['type'] == 'image'])
    print('消息 %d 条（文本 %d / 图片 %d）→ %s' % (len(msgs_all), len(msgs_all) - n_img, n_img, out))
    print('  %s' % os.path.join(out, 'INDEX.md'))
    print('  %s' % os.path.join(out, 'messages.jsonl'))
    print('  链接 %d 个 → %s' % (len(seen), os.path.join(out, 'links.txt')))
    print('  %s' % out_images)


if __name__ == '__main__':
    sys.exit(main())
