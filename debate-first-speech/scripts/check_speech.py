# -*- coding: utf-8 -*-
"""一辩稿复核：时长估算 + 五项去AI味指标。

用法:
    python check_speech.py 稿件.txt [--seconds 210] [--mode A|B]

字数一律按 Word 「字数」口径（与 Word 状态栏显示一致），语速 290 字/分。

--mode A = 人味自然（宽松阈值）
--mode B = 官方正式（严格阈值）
Windows 下建议先 set PYTHONIOENCODING=utf-8（脚本输出不用 emoji，GBK 安全）。
"""
import re
import sys
import argparse

A_BAD = ['赋能', '颠覆', '革命性', '里程碑', '深刻', '深远', '综上所述', '总而言之',
         '众所周知', '值得一提的是', '具有重要意义', '具有重要的理论意义']
B_BAD_CTX = ['闭环', '打通', '驱动', '引领', '抓手', '落地', '深化', '深入', '助推', '着力', '大力']
CONNECTORS = ['此外', '同时', '然而', '但是', '值得注意的是', '由此可见', '总体来看',
              '综上所述', '另外', '其次', '首先', '最后', '进一步', '整体来看']
UNITS = ['万', '亿', '年', '℃', 'mm', 'cm', 'kg', '%', '级', '代', '版']

THRESHOLDS = {
    'A': dict(b_per_k=4, conn_per_k=12, start_dup=0.08, var=200, digit_per_k=6),
    'B': dict(b_per_k=2, conn_per_k=8, start_dup=0.05, var=300, digit_per_k=6),
}
MODE_LABEL = {'A': 'A档·人味自然（宽松）', 'B': 'B档·官方正式（严格）'}

# 口播语速（Word 字数口径，见 word_count）：290 字/分钟；慢 270 / 快 310
RATE_SLOW, RATE_MID, RATE_FAST = 270, 290, 310

HAN_RE = re.compile(r'[\u4e00-\u9fff]')
CJK_PUNCT_RE = re.compile(r'[\u3000-\u303f\uff00-\uffef]')
LATIN_TOKEN_RE = re.compile(r'[A-Za-z0-9]+(?:[.\-][A-Za-z0-9]+)*')


def word_count(text):
    """按 Word 「字数」口径统计，结果与 Word 状态栏显示的数一致。

    Word 的规则（逐项实测校准）：
      汉字/中文标点 各算 1；西文或数字连成一段算 1 个词（10.99亿 = 2）；
      西文引号 "" 各算 1；破折号每个算 0.5（所以一对「——」算 1）。
    """
    han = len(HAN_RE.findall(text))
    punct = len(CJK_PUNCT_RE.findall(text))
    tokens = len(LATIN_TOKEN_RE.findall(text))
    quotes = text.count('"')
    dashes = text.count('\u2014') * 0.5
    return int(round(han + punct + tokens + quotes + dashes)), han


def load_paras(path):
    if path.endswith('.docx'):
        from docx import Document
        return [p.text.strip() for p in Document(path).paragraphs if p.text.strip()]
    with open(path, encoding='utf-8') as f:
        return [l.strip() for l in f if l.strip()]


def main():
    ap = argparse.ArgumentParser(description='一辩稿时长与AI味复核')
    ap.add_argument('path')
    ap.add_argument('--seconds', type=int, default=180, help='规定时长（秒），默认180')
    ap.add_argument('--mode', choices=['A', 'B'], default='A')
    args = ap.parse_args()
    th = THRESHOLDS[args.mode]

    paras = load_paras(args.path)
    body = ''.join(paras)
    wc, chars = word_count(body)   # wc = Word 口径字数（用户看到的数）；chars = 汉字数
    kw = chars / 1000.0

    print('档位:', MODE_LABEL[args.mode])
    fails = []

    # 0 时长（按 Word 口径字数计，与用户在 Word 里看到的数一致）
    lo = wc / RATE_FAST * 60
    mid = wc / RATE_MID * 60
    hi = wc / RATE_SLOW * 60
    ok0 = mid <= args.seconds
    print(f'[0] 字数 {wc}（Word 口径，含标点；汉字 {chars}）| 估计 {lo:.0f}-{hi:.0f} 秒，'
          f'标准 {mid:.0f} 秒（规定 {args.seconds} 秒）' + (' OK' if ok0 else ' 超时'))
    if not ok0:
        limit_chars = int(args.seconds / 60 * RATE_MID)
        fails.append(f'按标准语速超时 {mid - args.seconds:.0f} 秒，需压到 {limit_chars} 字以内（当前 {wc}）')
    elif hi > args.seconds:
        print('   提示: 慢语速会超时，念稿时注意节奏或再删 30-50 字')

    # 1 空洞词
    a_hits = [(w, body.count(w)) for w in A_BAD if body.count(w)]
    b_hits = [(w, body.count(w)) for w in B_BAD_CTX if body.count(w)]
    b_cnt = sum(n for _, n in b_hits)
    ok1 = not a_hits and b_cnt / max(kw, 0.001) <= th['b_per_k']
    print(f'[1] 空洞词: A级 {len(a_hits)} 处' + (f' {a_hits}' if a_hits else '') +
          f' | B级 {b_cnt} 次 / {kw:.1f}千字（阈值<={th["b_per_k"]}）' + (' OK' if ok1 else ' FAIL'))
    if a_hits:
        fails.append(f'A级禁用词必须清零: {a_hits}')
    if not ok1 and not a_hits:
        fails.append(f'B级词 {b_cnt} 次偏多: {b_hits}')

    # 2 连接词密度
    c_cnt = sum(body.count(w) for w in CONNECTORS)
    c_d = c_cnt / max(kw, 0.001)
    ok2 = c_d <= th['conn_per_k']
    print(f'[2] 连接词密度: {c_cnt} 次 / {kw:.1f}千字 = {c_d:.1f}（阈值<={th["conn_per_k"]}）'
          + (' OK' if ok2 else ' FAIL'))
    if not ok2:
        fails.append(f'连接词过密 {c_d:.1f}，改为语义承接')

    # 3 句首重复
    sents = [s.strip()[:4] for s in re.split(r'[。；]', body) if len(s.strip()) >= 8]
    dup = sum(1 for i in range(1, len(sents)) if sents[i] == sents[i - 1])
    dup_r = dup / max(len(sents), 1)
    ok3 = dup_r <= th['start_dup']
    print(f'[3] 句首重复率: {dup}/{len(sents)} = {dup_r * 100:.1f}%'
          f'（阈值<={th["start_dup"] * 100:.0f}%）' + (' OK' if ok3 else ' FAIL'))
    if not ok3:
        fails.append('句首重复过多，改写相邻句开头')

    # 4 段落长度方差
    lens = [len(re.findall(r'[\u4e00-\u9fff]', t)) for t in paras
            if len(re.findall(r'[\u4e00-\u9fff]', t)) > 50]
    var_min = th['var'] if chars >= 2000 else max(100, th['var'] - 100)
    if len(lens) >= 3:
        avg = sum(lens) / len(lens)
        var = sum((x - avg) ** 2 for x in lens) / len(lens)
        ok4 = var >= var_min
        print(f'[4] 段落长度方差: {var:.0f}（阈值>={var_min}）' + (' OK' if ok4 else ' FAIL'))
        if not ok4:
            fails.append('段落长度过于均匀，长短段混搭')
    else:
        ok4 = True
        print('[4] 段落长度方差: 有效段落不足 3 段，跳过（一辩稿正常，段落本就少）')

    # 5 数字密度
    digit = len(re.findall(r'[0-9]', body)) + sum(body.count(u) for u in UNITS)
    d_d = digit / max(kw, 0.001)
    ok5 = d_d >= th['digit_per_k']
    print(f'[5] 具体性(数字+单位): {digit} 处 / {kw:.1f}千字 = {d_d:.1f}'
          f'（阈值>={th["digit_per_k"]}）' + (' OK' if ok5 else ' FAIL'))
    if not ok5:
        fails.append('数据不足，补具体数字或案例')

    # 一辩稿专属检查
    print('\n一辩稿结构提示（人工核对）:')
    # 跳过标题段（短且无句号）
    start_i = 0
    if paras and len(paras[0]) < 30 and '。' not in paras[0]:
        start_i = 1
    head = ''.join(paras[start_i:start_i + 2])
    print('  · 开头两段是否直接报立场:', '是' if ('我方' in head or '观点' in head) else '待查 ->', head[:50])
    print('  · 是否出现"综上所述/总而言之":', '有，删掉' if ('综上所述' in body or '总而言之' in body) else '无')
    print('  · 是否含攻防词汇（网暴/对方会说/即便对方）:',
          '可能有，确认是否为正文误入' if any(k in body for k in ['网暴', '对方会说', '即便对方', '但是如果对方']) else '无')
    print('  · 段落数:', len(paras), '（3 分钟语义段落建议 5-8 个）')

    print('\n问题清单:')
    if fails:
        for f in fails:
            print('  -', f)
    else:
        print('  无')
    passed = all([ok0, ok1, ok2, ok3, ok4, ok5])
    print('\n结论:', 'PASS（可交付）' if passed else 'FAIL（按清单改后重跑）')
    return 0 if passed else 1


if __name__ == '__main__':
    sys.exit(main())
