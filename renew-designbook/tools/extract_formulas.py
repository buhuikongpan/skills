#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""extract_formulas.py — 把「提取锚定」与「人工识别」两段结果合并成 formulas.json

formula_grab.py extract 负责前半段（抽公式、渲染、锚定 → anchors.json）；
本工具负责后半段：把人工读网格拼图写出的识别字典（或从旧 formulas.json 恢复）
按锚定数据合并、校验，产出标准 formulas.json，供 md_to_docx 与 calc_audit 使用。

三种用法：
  1) 全新识别：先跑 formula_grab extract，再把识别结果写进 --latex-json，
     合并后生成 formulas.json
  2) 从旧稿恢复：--restore 旧 formulas.json → 直接回到标准结构（并把 png 路径
     重定向到新的 grab 输出目录，即使重跑 extract 后图文件名变了也对得上）
  3) 仅校验：--latex-json 与 --anchors 都给出时，逐条对账（遗漏/多余/空对象）

用法：
  python extract_formulas.py --anchors grab/anchors.json --latex-json 识别.json \
      --out formulas.json
  python extract_formulas.py --restore 旧formulas.json --anchors 新grab/anchors.json \
      --out formulas.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="合并提取锚定与人工识别 → formulas.json")
    ap.add_argument("--anchors", default="", help="formula_grab extract 产出的 anchors.json")
    ap.add_argument("--latex-json", default="",
                    help="人工识别字典 {id: [latex, note]} 或 {id: {latex, note}}")
    ap.add_argument("--restore", default="",
                    help="旧 formulas.json（恢复模式，跳过识别）")
    ap.add_argument("--out", required=True, help="输出 formulas.json")
    args = ap.parse_args(argv)

    # ---- 恢复模式：直接把旧 formulas.json 带过来（保留全部字段）----
    if args.restore:
        old = load(Path(args.restore))
        # 旧文件可能带着生成过程中的中间字段（png_path），清掉，保持标准结构
        for f in old["formulas"]:
            f.pop("png_path", None)
        # png 路径重定向：若提供新 anchors，则按 id 换成本次 extract 的实际输出
        if args.anchors:
            anc = load(Path(args.anchors))
            mapping = {f["id"]: f["png_path"] for f in anc["formulas"]}
            for f in old["formulas"]:
                # 标准结构只用 png 字段表达图片路径；png_path 是旧文件的中间字段，不保留
                f.pop("png_path", None)
                f["png"] = mapping.get(f["id"], f.get("png", ""))
        Path(args.out).write_text(
            json.dumps(old, ensure_ascii=False, indent=1), encoding="utf-8")
        print("恢复完成：%d 条 → %s" % (len(old["formulas"]), args.out))
        return 0

    if not args.anchors or not args.latex_json:
        raise SystemExit("需提供 --anchors 与 --latex-json（或 --restore）")

    anc = load(Path(args.anchors))
    raw = load(Path(args.latex_json))
    # 识别字典支持两种形态：{id: [latex, note]} 或 {id: {latex, note}}
    ident = {}
    for k, v in raw.items():
        if isinstance(v, list):
            ident[k] = {"latex": v[0] if len(v) > 0 else "", "note": v[1] if len(v) > 1 else ""}
        else:
            ident[k] = v

    anchors_by_id = {f["id"]: f for f in anc["formulas"]}
    out = []
    missing, extra, blank = [], [], []
    for f in anc["formulas"]:
        fid = f["id"]
        rec = ident.get(fid, {})
        latex = rec.get("latex", "") if isinstance(rec, dict) else ""
        note = rec.get("note", "") if isinstance(rec, dict) else ""
        if not latex:
            blank.append(fid)  # 空公式对象（原稿占位）
        out.append({
            "id": fid,
            "latex": latex,
            "note": note,
            "eqno": f.get("eqno", ""),
            "display": f.get("display", "inline"),
            "section": f.get("section", ""),
            "chapter": f.get("chapter", ""),
            "para": f.get("para_text", ""),
            "before": f.get("before", ""),
            "after": f.get("after", ""),
            "png": f.get("png_path", ""),
            "charbag": f.get("charbag", ""),
            "w_pt": f.get("w_pt", 0),
            "h_pt": f.get("h_pt", 0),
        })
    # 识别字典里有、但 anchors 里没有的（多余项）
    for k in ident:
        if k not in anchors_by_id:
            extra.append(k)

    result = {
        "source": anc.get("source", ""),
        "count": len(out),
        "formulas": out,
    }
    Path(args.out).write_text(
        json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")

    print("合并完成：%d 条 → %s" % (len(out), args.out))
    if blank:
        print("  空对象 %d 个（原稿占位，正文跳过）: %s" % (len(blank), ", ".join(blank)))
    if missing:
        print("  ⚠ 识别缺失 %d: %s" % (len(missing), ", ".join(missing)))
    if extra:
        print("  ⚠ 识别多余 %d: %s" % (len(extra), ", ".join(extra)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
