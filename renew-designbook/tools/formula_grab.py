#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""formula_grab.py — 说明书公式抓取与图文锚定工具（CLI 双模式）

extract  从 .docx 中按文档顺序抽出全部公式（OLE 矢量预览图），高清渲染 PNG，
         并记录每个公式的「所在小节 + 段落文本 + 公式编号 + 前后文」，
         使公式与正文位置严格绑定，绝不脱离上下文散提。
shot     鼠标拉框截屏，兜底处理 PDF / 扫描件 / 截图件等无法直接提取的场景。

为什么主路径是 extract 而不是截屏：
  Word/WPS 里插入的公式对象（Equation.3 / MathType）在 docx 中都带一张
  矢量预览图（WMF/EMF）。直接取原图按排版尺寸放大渲染，是无损的；
  屏幕截屏受分辨率、缩放、抗锯齿影响，反而更糊。

用法：
  python formula_grab.py extract --docx 说明书.docx --out work/
  python formula_grab.py extract --docx 说明书.docx --out work/ --scale 8 --sheet 24
  python formula_grab.py shot --out work/shot [--delay 3] [--region x,y,w,h]

输出（--out 目录下）：
  images/f0001.png ...   每个公式一张高清图
  images/p0001.png ...   普通插图（非公式）单独存
  contact/sheet01.png    网格拼图，带编号，用于批量识别
  anchors.json           机器可读锚定清单（图文配对的核心产物）
  index.md               人读清单（小节 / 编号 / 上下文 / 图片路径）
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

# ---------------------------------------------------------------- 命名空间

NS = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
    "v": "urn:schemas-microsoft-com:vml",
    "o": "urn:schemas-microsoft-com:office:office",
    "m": "http://schemas.openxmlformats.org/officeDocument/2006/math",
}
W = "{%s}" % NS["w"]
V = "{%s}" % NS["v"]
O = "{%s}" % NS["o"]

# 公式编号形如（2-1）(3-5)：中文或英文括号
RE_EQNO = re.compile(r"[（(]\s*(\d+)\s*[-－—]\s*(\d+)\s*[）)]")
# 小节标题形如 2.1 / 2.6.2 / 3.1.5（数字编号 + 空格 + 文字）
RE_HEADING = re.compile(r"^\s*(\d+(?:\.\d+){0,3})\s+(\S.{0,38})$")
# 章标题形如「1  绪论」
RE_CHAPTER = re.compile(r"^\s*([一二三四五六七八九十]+、|\d+)\s+\S")


# ---------------------------------------------------------------- 工具函数

def _style_size(shape) -> tuple[float, float] | None:
    """从 v:shape style="width:101pt;height:34pt" 取排版尺寸（pt）。"""
    if shape is None:
        return None
    style = shape.get("style") or ""
    mw = re.search(r"width:\s*([\d.]+)pt", style)
    mh = re.search(r"height:\s*([\d.]+)pt", style)
    if mw and mh:
        try:
            return float(mw.group(1)), float(mh.group(1))
        except ValueError:
            return None
    return None


def _docpr_size(el) -> tuple[float, float] | None:
    """DrawingML 兜底：wp:extent cx/cy 为 EMU，1pt = 12700 EMU。"""
    ext = el.find(".//{%s}extent" % NS["wp"])
    if ext is None:
        return None
    try:
        return int(ext.get("cx")) / 12700.0, int(ext.get("cy")) / 12700.0
    except (TypeError, ValueError):
        return None


def _pt_to_px(pt: float, scale: float) -> int:
    """pt → 像素。scale=8 表示 96dpi 的 8 倍采样。"""
    return max(24, min(6000, int(round(pt * 96.0 / 72.0 * scale))))


def _charbag(stream: bytes) -> str:
    """从 MTEF（Equation Native）流里粗提字符袋，用作视觉识别的交叉提示。

    只认两种模式：连续可打印 ASCII 片段；以及「高位标记字节 + 1 字符 + 0x00」
    的 16-bit 小端字符。这不是正式 MTEF 解码，仅供人工/模型判断时参考。
    """
    chars: list[str] = []
    # 模式一：连续 ASCII
    cur = []
    for b in stream:
        if 0x20 <= b <= 0x7E:
            cur.append(chr(b))
        else:
            if len(cur) >= 2:
                chars.append("".join(cur))
            cur = []
    if len(cur) >= 2:
        chars.append("".join(cur))
    # 模式二：XX YY 00（16-bit 小端，低字节可打印）
    for i in range(len(stream) - 2):
        if stream[i + 2] == 0x00 and 0x20 <= stream[i + 1] <= 0x7E and stream[i] & 0x80:
            chars.append(chr(stream[i + 1]))
    # 去重保序，过滤明显噪声
    seen, out = set(), []
    for c in chars:
        key = c.strip()
        if not key or key in seen:
            continue
        if re.fullmatch(r"[A-Za-z\\/+=<>_^{}.\\\-\u00b0\u03b1-\u03c9]{1,24}", key):
            seen.add(key)
            out.append(key)
    return " ".join(out)


# ---------------------------------------------------------------- 解析 docx

def _load_rels(unpack: Path) -> dict[str, str]:
    from lxml import etree as ET

    rels_path = unpack / "word" / "_rels" / "document.xml.rels"
    rid2target: dict[str, str] = {}
    if not rels_path.exists():
        return rid2target
    root = ET.parse(str(rels_path)).getroot()
    for rel in root:
        rid2target[rel.get("Id")] = rel.get("Target")
    return rid2target


def _para_text_with_marks(p, mark_map: dict[int, str]) -> str:
    """拼出段落文本，并把公式/图片占位符插在原位置（图文顺序不丢）。"""
    from lxml import etree as ET

    buf: list[str] = []
    for el in p.iter():
        if el.tag == W + "t":
            buf.append(el.text or "")
        elif el.tag == W + "tab":
            buf.append("\t")
        elif el.tag in (W + "object", W + "pict"):
            fid = mark_map.get(id(el))
            if fid:
                buf.append("⟦%s⟧" % fid)
            else:
                buf.append("⟦图⟧")
        elif el.tag == W + "drawing":
            fid = mark_map.get(id(el))
            if fid:
                buf.append("⟦%s⟧" % fid)
    return "".join(buf)


def scan_docx(docx: Path, unpack: Path, scale: float):
    """遍历文档，返回 (公式列表, 插图列表, 段落快照)。"""
    from lxml import etree as ET

    rid2target = _load_rels(unpack)
    tree = ET.parse(str(unpack / "word" / "document.xml"))
    body = tree.getroot().find(W + "body")
    if body is None:
        raise SystemExit("document.xml 里找不到 w:body")

    formulas, pictures, paras = [], [], []
    cur_chapter, cur_section = "", ""
    f_seq = p_seq = 0

    for p_idx, p in enumerate(body.iter(W + "p")):
        raw_text = "".join(t.text or "" for t in p.iter(W + "t")).strip()

        headings: list[dict] = []
        # 先判定当前段落是不是标题（用「数字编号 + 空格 + 文字 + 短」判定，
        # 不依赖样式名，Word/WPS 导出的样式编号各家不同）
        if raw_text and len(raw_text) <= 46 and not raw_text.endswith(("。", "，", "；")):
            m = RE_HEADING.match(raw_text)
            if m:
                num, title = m.group(1), m.group(2).strip()
                depth = num.count(".") + 1
                if depth == 1:
                    cur_chapter = raw_text
                    cur_section = raw_text
                else:
                    cur_section = ("%s  %s" % (num, title)) if title else num
                headings.append({"level": depth, "text": raw_text})
            else:
                mc = RE_CHAPTER.match(raw_text)
                if mc:
                    cur_chapter = raw_text
                    cur_section = raw_text

        # 收集本段的公式对象与插图
        mark_map: dict[int, str] = {}
        items: list[dict] = []

        for obj in p.iter(W + "object"):
            shape = obj.find(".//" + V + "shape")
            img = obj.find(".//" + V + "imagedata")
            ole = obj.find(".//" + O + "OLEObject")
            rid = None
            if img is not None:
                rid = img.get("{%s}id" % NS["r"])
            target = rid2target.get(rid, "") if rid else ""
            size = _style_size(shape) or _docpr_size(obj) or (120.0, 24.0)
            f_seq += 1
            fid = "f%04d" % f_seq
            ole_rid = ole.get("{%s}id" % NS["r"]) if ole is not None else None
            items.append({
                "id": fid,
                "kind": "formula",
                "progid": ole.get("ProgID") if ole is not None else None,
                "media": target.replace("\\", "/"),
                "ole": rid2target.get(ole_rid, "").replace("\\", "/") if ole_rid else "",
                "w_pt": round(size[0], 2),
                "h_pt": round(size[1], 2),
                "_el": obj,
            })
            mark_map[id(obj)] = fid

        for pict in p.iter(W + "pict"):
            if pict.find(".//" + O + "OLEObject") is not None:
                continue  # 已按公式处理
            img = pict.find(".//" + V + "imagedata")
            if img is None:
                continue
            rid = img.get("{%s}id" % NS["r"])
            target = rid2target.get(rid, "")
            shape = pict.find(".//" + V + "shape")
            size = _style_size(shape) or _docpr_size(pict) or (0.0, 0.0)
            p_seq += 1
            pid = "p%04d" % p_seq
            items.append({
                "id": pid,
                "kind": "picture",
                "media": target.replace("\\", "/"),
                "w_pt": round(size[0], 2),
                "h_pt": round(size[1], 2),
                "_el": pict,
            })
            mark_map[id(pict)] = pid

        for dr in p.iter(W + "drawing"):
            blip = dr.find(".//{%s}blip" % NS["a"])
            if blip is None:
                continue
            rid = blip.get("{%s}embed" % NS["r"])
            target = rid2target.get(rid, "")
            size = _docpr_size(dr) or (0.0, 0.0)
            p_seq += 1
            pid = "p%04d" % p_seq
            items.append({
                "id": pid,
                "kind": "picture",
                "media": target.replace("\\", "/"),
                "w_pt": round(size[0], 2),
                "h_pt": round(size[1], 2),
                "_el": dr,
            })
            mark_map[id(dr)] = pid

        text_marked = _para_text_with_marks(p, mark_map)
        paras.append({
            "i": p_idx,
            "text": text_marked,
            "section": cur_section,
            "chapter": cur_chapter,
            "heading": headings[0]["level"] if headings else None,
        })

        if not items:
            continue

        m_eqno = RE_EQNO.search(raw_text)
        eqno = "（%s-%s）" % (m_eqno.group(1), m_eqno.group(2)) if m_eqno else ""
        stripped = re.sub(r"⟦[^⟧]*⟧", "", text_marked).strip()

        for it in items:
            if it["kind"] != "formula":
                pictures.append(it)
                continue
            it["para_index"] = p_idx
            it["chapter"] = cur_chapter
            it["section"] = cur_section
            it["para_text"] = text_marked.strip()
            it["eqno"] = eqno
            # 段落里除了该公式（及其编号）别无他字 → 独立成行的块级公式
            rest = re.sub(r"⟦%s⟧" % it["id"], "", text_marked)
            rest = RE_EQNO.sub("", rest).strip()
            it["display"] = "block" if rest == "" else "inline"
            formulas.append(it)

    # 前后文补全（块级公式靠前后段落定位语义）
    for it in formulas:
        i = it["para_index"]
        it["before"] = re.sub(r"\s+", " ", paras[i - 1]["text"]).strip()[-110:] if i > 0 else ""
        it["after"] = re.sub(r"\s+", " ", paras[i + 1]["text"]).strip()[:110] if i + 1 < len(paras) else ""

    return formulas, pictures, paras


# ---------------------------------------------------------------- 渲染

PS_TEMPLATE = r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$jobs = Get-Content -LiteralPath '__JOBS__' -Encoding ASCII
$ok = 0; $fail = 0
foreach ($line in $jobs) {
  if ($line.Trim() -eq '') { continue }
  $p = $line.Split('|')
  $src = $p[0]; $dst = $p[1]; $w = [int]$p[2]; $h = [int]$p[3]
  try {
    $mf = New-Object System.Drawing.Imaging.Metafile($src)
    $bmp = New-Object System.Drawing.Bitmap($w, $h)
    $bmp.SetResolution(96, 96)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.Clear([System.Drawing.Color]::White)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $rect = New-Object System.Drawing.Rectangle(0, 0, $w, $h)
    $g.DrawImage($mf, $rect)
    $bmp.Save($dst, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose(); $mf.Dispose()
    $ok++
  } catch {
    $fail++
    Write-Output ("FAIL|" + $src + "|" + $_.Exception.Message)
  }
}
Write-Output ("RENDER_OK=" + $ok + " FAIL=" + $fail)
"""


def render_metafiles(jobs: list[tuple[str, str, int, int]], tmp: Path) -> str:
    """用 GDI+ 批量把 WMF/EMF 渲染成 PNG（矢量无损放大）。"""
    if not jobs:
        return "no metafile jobs"
    jobs_file = tmp / "jobs.txt"
    jobs_file.write_text(
        "\n".join("%s|%s|%d|%d" % j for j in jobs), encoding="ascii"
    )
    ps1 = tmp / "render.ps1"
    ps1.write_text(PS_TEMPLATE.replace("__JOBS__", str(jobs_file).replace("\\", "\\\\")),
                   encoding="utf-8-sig")
    proc = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
         "-File", str(ps1)],
        capture_output=True, text=True, timeout=1800,
    )
    out = (proc.stdout or "") + (proc.stderr or "")
    return out.strip()


def copy_plain_images(jobs: list[tuple[str, str]], tmp: Path) -> None:
    """位图（png/jpg）直接拷贝，必要时按排版尺寸放大。"""
    from PIL import Image

    for src, dst in jobs:
        try:
            im = Image.open(src)
            im.load()
            im.save(dst)
        except Exception:
            shutil.copyfile(src, dst)


# ---------------------------------------------------------------- 网格拼图

def build_contact_sheets(images: list[dict], out_dir: Path, per_sheet: int, cols: int) -> list[Path]:
    """把公式图拼成带编号的网格，便于一次性批量识别，避免逐张读图的低效。"""
    from PIL import Image, ImageDraw, ImageFont

    contact = out_dir / "contact"
    contact.mkdir(parents=True, exist_ok=True)
    sheets: list[Path] = []

    try:
        font = ImageFont.truetype("arial.ttf", 13)
    except Exception:
        font = ImageFont.load_default()

    groups = [images[i:i + per_sheet] for i in range(0, len(images), per_sheet)]
    for gi, group in enumerate(groups, 1):
        cell_w, cell_h, label_h, pad = 300, 78, 16, 8
        rows = (len(group) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * cell_w + pad, rows * (cell_h + label_h) + pad), "white")
        draw = ImageDraw.Draw(sheet)
        for ci, it in enumerate(group):
            r, c = divmod(ci, cols)
            x = pad + c * cell_w
            y = pad + r * (cell_h + label_h)
            draw.text((x + 2, y), it["id"], fill=(140, 140, 140), font=font)
            try:
                im = Image.open(it["png_path"]).convert("RGB")
            except Exception:
                continue
            # 等比缩放到 cell 内
            ratio = min((cell_w - 12) / im.width, (cell_h - 6) / im.height, 3.0)
            if ratio <= 0:
                continue
            nw, nh = max(1, int(im.width * ratio)), max(1, int(im.height * ratio))
            im = im.resize((nw, nh), Image.LANCZOS)
            if nw < 12 and nh < 12:  # 过小的符号放大，保证可读
                im = im.resize((max(nw, 24), max(nh, 24)), Image.LANCZOS)
            sheet.paste(im, (x + 6, y + label_h))
            draw.rectangle([x, y, x + cell_w - 2, y + cell_h + label_h - 2], outline=(225, 225, 225))
        path = contact / ("sheet%02d.png" % gi)
        sheet.save(path)
        sheets.append(path)
    return sheets


# ---------------------------------------------------------------- 主流程 extract

def cmd_extract(args) -> int:
    docx = Path(args.docx).expanduser().resolve()
    if not docx.exists():
        raise SystemExit("找不到文件：%s" % docx)
    out_dir = Path(args.out).expanduser().resolve()
    (out_dir / "images").mkdir(parents=True, exist_ok=True)

    # 解压与渲染都在英文临时目录里做：PowerShell 对含中文的命令行参数不可靠
    tmp = Path(tempfile.mkdtemp(prefix="fgrab_"))
    try:
        src_copy = tmp / "source.docx"
        shutil.copyfile(docx, src_copy)
        unpack = tmp / "x"
        with zipfile.ZipFile(src_copy) as zf:
            zf.extractall(unpack)

        formulas, pictures, paras = scan_docx(src_copy, unpack, args.scale)
        print("扫描完成：公式 %d 个，插图 %d 个，段落 %d 个"
              % (len(formulas), len(pictures), len(paras)))

        # ---- 渲染公式矢量预览图
        # 渲染目标一律先落在英文临时目录（PowerShell/GDI+ 对中文路径不稳），
        # 渲染完成后再由 Python 拷回项目目录 —— 中文路径只走 Python 这一侧。
        stage = tmp / "out"
        stage.mkdir(exist_ok=True)
        meta_jobs, plain_jobs, records, staged = [], [], [], []
        for it in formulas + pictures:
            media = it["media"]
            src_media = unpack / "word" / media if media else None
            if src_media is None or not src_media.exists():
                it["png_path"] = ""
                it["error"] = "预览图缺失"
                records.append(it)
                continue
            dst = stage / (it["id"] + ".png")
            ext = src_media.suffix.lower()
            is_vector = ext in (".wmf", ".emf")
            if is_vector:
                scale = args.scale if it["kind"] == "formula" else max(2.0, args.scale / 2)
                w_px = _pt_to_px(it["w_pt"] or 120.0, scale)
                h_px = _pt_to_px(it["h_pt"] or 24.0, scale)
                meta_jobs.append((str(src_media), str(dst), w_px, h_px))
            else:
                plain_jobs.append((str(src_media), str(dst)))
            it["png_path"] = str(dst)
            staged.append(it)
            records.append(it)

        if meta_jobs:
            print(render_metafiles(meta_jobs, tmp))
        if plain_jobs:
            copy_plain_images(plain_jobs, tmp)
            print("位图直拷 %d 张" % len(plain_jobs))

        # 拷回项目目录
        for it in staged:
            src_png = Path(it["png_path"])
            if src_png.exists():
                final = out_dir / "images" / src_png.name
                shutil.copyfile(src_png, final)
                it["png_path"] = str(final)
            else:
                it["png_path"] = ""
                it["error"] = it.get("error") or "渲染失败"

        # ---- 补 MTEF 字符袋（交叉提示，非权威）
        for it in formulas:
            ole = it.get("ole") or ""
            bag = ""
            if ole:
                ole_path = unpack / "word" / ole
                if ole_path.exists():
                    try:
                        import olefile
                        with olefile.OleFileIO(str(ole_path)) as o:
                            for name in o.listdir():
                                if name and name[0].lower().endswith("equation native"):
                                    bag = _charbag(o.openstream(name[0]).read())
                                    break
                    except Exception as exc:  # 缺 olefile 或格式异常都不致命
                        bag = ""
            it["charbag"] = bag

        # ---- 清理内部字段后落盘
        for it in records:
            it.pop("_el", None)
            if it.get("png_path"):
                it["png_path"] = str(Path(it["png_path"]).relative_to(out_dir)).replace("\\", "/")

        anchors = {
            "source": str(docx),
            "scale": args.scale,
            "count": {"formula": len(formulas), "picture": len(pictures), "paragraph": len(paras)},
            "formulas": [{k: v for k, v in it.items() if k != "kind"} for it in formulas],
            "pictures": [{k: v for k, v in it.items() if k != "kind"} for it in pictures],
            "paragraphs": paras,
        }
        (out_dir / "anchors.json").write_text(
            json.dumps(anchors, ensure_ascii=False, indent=1), encoding="utf-8")

        # ---- 网格拼图
        ok_images = [it for it in formulas if it.get("png_path")]
        sheets = build_contact_sheets(
            [{"id": it["id"], "png_path": str(out_dir / it["png_path"])} for it in ok_images],
            out_dir, args.sheet, args.cols)

        # ---- 人读清单
        lines = ["# 公式图文锚定清单", "",
                 "来源：`%s`" % docx.name, "",
                 "共 %d 个公式、%d 张插图；网格拼图 %d 张。" % (len(formulas), len(pictures), len(sheets)), ""]
        for it in formulas:
            lines.append("## %s  %s" % (it["id"], ("· " + it["eqno"]) if it["eqno"] else "· 行内"))
            lines.append("- 位置：%s → %s" % (it["chapter"] or "-", it["section"] or "-"))
            lines.append("- 尺寸：%s×%s pt（%s）" % (it["w_pt"], it["h_pt"], it["display"]))
            lines.append("- 段落：%s" % (it["para_text"][:300] or "（空）"))
            if it["charbag"]:
                lines.append("- 字符袋：`%s`" % it["charbag"])
            lines.append("- 图：`%s`" % (it["png_path"] or "（缺失）"))
            lines.append("")
        (out_dir / "index.md").write_text("\n".join(lines), encoding="utf-8")

        print("输出目录：%s" % out_dir)
        print("  anchors.json / index.md / images/ / contact/")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------- 截屏兜底

def cmd_shot(args) -> int:
    """鼠标拉框截屏；也可 --region x,y,w,h 直接截指定矩形。"""
    from PIL import ImageGrab

    out_dir = Path(args.out).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.region:
        x, y, w, h = (int(v) for v in args.region.split(","))
        dst = out_dir / (args.name + ".png")
        ImageGrab.grab(bbox=(x, y, x + w, y + h), all_screens=True).save(dst)
        print("已保存：%s" % dst)
        return 0

    import time
    import tkinter as tk

    print("请拖拽选择区域（Esc 取消）……")
    time.sleep(max(0.0, args.delay))

    state = {"x0": 0, "y0": 0, "x1": 0, "y1": 0, "drag": False}

    root = tk.Tk()
    root.attributes("-fullscreen", True)
    root.attributes("-alpha", 0.25)
    root.attributes("-topmost", True)
    root.configure(bg="#202020")
    canvas = tk.Canvas(root, cursor="cross", bg="#202020", highlightthickness=0)
    canvas.pack(fill="both", expand=True)
    canvas.create_text(root.winfo_screenwidth() // 2, 30,
                       text="拖拽选择公式区域，松开即截屏，Esc 取消",
                       fill="#ffffff", font=("Microsoft YaHei", 16))
    rect = canvas.create_rectangle(0, 0, 0, 0, outline="#00ff88", width=2)

    def on_press(e):
        state.update(x0=e.x_root, y0=e.y_root, drag=True)
        canvas.coords(rect, e.x, e.y, e.x, e.y)

    def on_move(e):
        if state["drag"]:
            canvas.coords(rect, state["x0"], state["y0"], e.x_root, e.y_root)

    def on_release(e):
        state.update(x1=e.x_root, y1=e.y_root, drag=False)
        root.destroy()

    def on_escape(_):
        state["drag"] = False
        root.destroy()

    canvas.bind("<ButtonPress-1>", on_press)
    canvas.bind("<B1-Motion>", on_move)
    canvas.bind("<ButtonRelease-1>", on_release)
    root.bind("<Escape>", on_escape)
    root.mainloop()

    x0, y0 = min(state["x0"], state["x1"]), min(state["y0"], state["y1"])
    x1, y1 = max(state["x0"], state["x1"]), max(state["y0"], state["y1"])
    if x1 - x0 < 4 or y1 - y0 < 4:
        print("未选择有效区域，已取消。")
        return 1
    dst = out_dir / (args.name + ".png")
    ImageGrab.grab(bbox=(x0, y0, x1, y1), all_screens=True).save(dst)
    print("已保存：%s（%d×%d）" % (dst, x1 - x0, y1 - y0))
    return 0


# ---------------------------------------------------------------- CLI

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="说明书公式抓取与图文锚定工具（双模式）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    e = sub.add_parser("extract", help="从 docx 按顺序抽出公式并渲染高清图 + 建立图文锚定")
    e.add_argument("--docx", required=True, help="源 .docx（.doc 请先用 Word 另存为 docx）")
    e.add_argument("--out", required=True, help="输出目录")
    e.add_argument("--scale", type=float, default=8.0, help="矢量渲染倍率，默认 8（96dpi 的 8 倍）")
    e.add_argument("--sheet", type=int, default=24, help="每张网格拼图容纳的公式数，默认 24")
    e.add_argument("--cols", type=int, default=3, help="网格列数，默认 3")
    e.set_defaults(func=cmd_extract)

    s = sub.add_parser("shot", help="鼠标拉框截屏（兜底：PDF / 扫描件 / 截图件）")
    s.add_argument("--out", required=True, help="输出目录")
    s.add_argument("--name", default="shot", help="文件名（不含扩展名）")
    s.add_argument("--delay", type=float, default=0.0, help="等待秒数，便于先切窗口")
    s.add_argument("--region", default="", help="跳过拉框，直接截 x,y,w,h")
    s.set_defaults(func=cmd_shot)

    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
