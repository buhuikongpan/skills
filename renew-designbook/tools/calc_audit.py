#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""calc_audit.py — 说明书计算链自动校验

设计说明书最容易翻车的不是排版，是**数值链不闭合**：
正文说"k1 取 1.2、k4 取 1.1"，代入 F=377 得 541 N，却写结果 920 N；
正文说"G 取 100 kg、f 取 0.1"，算出 98 N（其实用了 980 N 的重量）；
公式写 δ≤10，正文却解释成 D/δ≤10。

本工具干三件事：
  1. expr    —— 自动复算正文里所有裸算式（"1.1×3.140=3.454"）
  2. chain   —— 按 --params 参数表，对 --spec 指定的公式做代入校验
  3. report  —— 抽取所有"公式编号 + 结果数值"断言，生成人工核对表

用法：
  python calc_audit.py expr   --md 正文.md
  python calc_audit.py chain  --md 正文.md --params params.json
  python calc_audit.py report --md 正文.md --out 计算核对表.md
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

# 全角→半角，便于表达式解析
TRANS = str.maketrans({
    "×": "*", "✕": "*", "·": "*", "÷": "/",
    "（": "(", "）": ")", "－": "-", "＋": "+",
    "＝": "=", "～": "-", "—": "-", "−": "-",
    "０": "0", "１": "1", "２": "2", "３": "3", "４": "4",
    "５": "5", "６": "6", "７": "7", "８": "8", "９": "9",
    "．": ".",
})

# 允许出现在算式里的字符
SAFE = re.compile(r"^[\d\.\s\+\-\*/\(\)√π]+$")

NUM = r"\d+(?:\.\d+)?"


def _norm(s: str) -> str:
    return s.translate(TRANS).replace(" ", "")


def _safe_eval(expr: str) -> float | None:
    e = expr.replace("√", "sqrt")
    e = re.sub(r"sqrt\(([^()]*)\)", r"__SQRT__(\1)", e)
    try:
        return eval(e, {"__builtins__": {}},
                    {"sqrt": math.sqrt, "__SQRT__": math.sqrt, "math": math,
                     "pi": math.pi, "π": math.pi})
    except Exception:
        return None


# ---------------------------------------------------------------- expr 模式

def audit_expressions(md_text: str) -> list[dict]:
    """扫描形如 a×b=c / a+b=c 的裸算式并复算。

    同时处理两种写法：
      纯文本  1.1×3.140=3.454
      LaTeX   $q_{p}=1.1\\times 3.140=3.454$
    """
    # 先把 LaTeX 数学环境里的命令化开：\times/\cdot -> *，去掉花括号与下标
    # 三个坑：
    #   ① 写入通道可能吞掉连续双反斜杠 → 用 BS=chr(92) 拼接；
    #   ② re.sub 的 pattern 里 BS 是转义符 → 匹配字面反斜杠用 re.escape(BS)；
    #   ③ 独立公式块 $$...$$ 会打乱行内 $ 配对 → 先整块移走再处理行内。
    BS = chr(92)
    RE_BS = re.escape(BS)          # 匹配一个字面反斜杠用的正则片段
    RE_DOLLAR = re.escape("$")

    def flatten(m):
        s = m.group(1)
        s = s.replace(BS + "times", "*").replace(BS + "cdot", "*")
        s = s.replace(BS + ",", "").replace(BS + " ", "")
        s = s.replace(BS + "mathrm", "")        # 正体命令直接去掉，花括号后续清掉
        s = re.sub(RE_BS + "[A-Za-z]+", "", s)   # 其余命令（phi 等）剔除
        # 先去掉花括号，再把上标 ^ 转成幂运算 **（直接删 ^ 会把 0.10^{2} 变成 0.102）
        s = s.replace("{", "").replace("}", "")
        s = s.replace("^", "**")
        return " " + s + " "

    # 独立公式块整块移走（其中的算式由 chain 模式按公式校验，不做裸算式复算）
    core = re.sub(RE_DOLLAR * 2 + "(.+?)" + RE_DOLLAR * 2, " ", md_text,
                  flags=re.S)
    flat = re.sub(RE_DOLLAR + "([^$]+)" + RE_DOLLAR, flatten, core)

    # 左右边界都要排除「字母/数字/下划线/运算符」：
    #   否则 A_1/2=1420 会被当成 1/2=1420；πd^4/64=1.917 会被当成 4/64=1.917
    BORDER = r"[\w.*/+\-×·]"
    pat = re.compile(
        r"(?<!" + BORDER + r")(" + NUM + r"(?:\s*[\+\-\*/×·]\s*" + NUM + r")+)"
        r"\s*[=＝]\s*(" + NUM + r")(?!" + BORDER + r")")
    out = []
    for m in pat.finditer(flat):
        expr, res = m.group(1), m.group(2)
        ne = _norm(expr)
        if not SAFE.match(ne):
            continue
        val = _safe_eval(ne)
        if val is None:
            continue
        got = float(res)
        diff = abs(val - got)
        rel = diff / max(abs(val), 1e-9)
        out.append({
            "expr": expr.strip(),
            "stated": got,
            "computed": val,
            "rel_err_pct": rel * 100,
            "ok": diff <= max(abs(val) * 0.02, 0.05),
            "context": md_text[max(0, m.start() - 60):m.end() + 20].replace("\n", " "),
        })
    # 去重（同一算式可能被两种写法各抓一次）
    seen, uniq = set(), []
    for x in out:
        k = (x["expr"], x["stated"])
        if k not in seen:
            seen.add(k)
            uniq.append(x)
    return uniq


# ---------------------------------------------------------------- chain 模式
#
# 参数表格式（params.json）：
# {
#   "formulas": [
#     {"eq": "2-3", "name": "F_sf", "expr": "dpf * A1",
#      "vars": {"dpf": 0.2, "A1": 2827.43}, "stated": 565,
#      "note": "启动时密封阻力"},
#     ...
#   ]
# }
#
# expr 里可用符号：+ - * / ** sqrt min max pi，变量名来自 vars。
# 支持从其他公式结果引用：vars 里写 "A1": "pi/4*60**2"

def audit_chain(params: dict) -> list[dict]:
    env: dict[str, float] = dict(params.get("constants", {}))
    out = []
    for f in params.get("formulas", []):
        local = dict(env)
        for k, v in f.get("vars", {}).items():
            if isinstance(v, str):
                val = _safe_eval(_norm(v))
                local[k] = val if val is not None else float("nan")
            else:
                local[k] = float(v)
        expr = _norm(f["expr"])
        val = _safe_eval(expr) if _safe_eval(expr) is not None else None
        if val is None:
            # 尝试用 local 里的变量求值
            try:
                e = expr
                for k in sorted(local, key=len, reverse=True):
                    e = re.sub(r"\b%s\b" % re.escape(k), repr(local[k]), e)
                e = e.replace("^", "**")
                val = eval(e, {"__builtins__": {}}, {"sqrt": math.sqrt,
                                                     "min": min, "max": max,
                                                     "pi": math.pi})
            except Exception:
                val = None
        stated = f.get("stated")
        ok = None
        rel = None
        if val is not None and stated is not None:
            rel = abs(val - stated) / max(abs(stated), 1e-9) * 100
            ok = rel <= 2.0
        if val is not None:
            env[f["name"]] = val
        out.append({
            "eq": f.get("eq", ""),
            "name": f["name"],
            "expr": f["expr"],
            "vars": f.get("vars", {}),
            "unit": f.get("unit", ""),          # 结果单位，用于人工核对量纲
            "dim": f.get("dim", ""),            # 量纲链条，如 "N = kg*m/s^2"
            "computed": val,
            "stated": stated,
            "rel_err_pct": rel,
            "ok": ok,
            "note": f.get("note", ""),
        })
    return out


# ---------------------------------------------------------------- report 模式

# 公式编号识别：既认「式（2-1）」这种正文提法，也认 markdown 独立公式块尾部的 $${2-1}
RE_EQ = re.compile(r"式\s*[（(]?\s*(\d+[-－]\d+)\s*[）)]?|\$\$\{(\d+[-－]\d+)\}")
RE_ASSERT = re.compile(
    r"\$(?:[^$]{0,40})?([A-Za-z](?:_\{?[A-Za-z0-9]+\}?)?(?:\^\{?\d+\}?)?)"
    r"\s*=\s*(" + NUM + r")")


def build_report(md_text: str) -> str:
    """列出正文里每个「公式编号 → 结果数值」断言，供人工逐条复算。"""
    lines = md_text.split("\n")
    rows = []
    cur_eq = ""
    for ln in lines:
        m = RE_EQ.search(ln)
        if m:
            cur_eq = m.group(1) or m.group(2)
        for a in RE_ASSERT.finditer(ln):
            sym, num = a.group(1), a.group(2)
            tail = ln[max(0, a.start() - 50):a.end() + 30].replace("|", "/").strip()
            rows.append((cur_eq or "-", sym, num, tail))

    out = ["# 计算核对表", "",
           "由 `calc_audit.py report` 自动抽取。逐条确认：公式取式正确、参数取值与正文一致、结果可复算。",
           "", "| 所属公式 | 符号 | 正文数值 | 上下文 | 复算 | 结论 |",
           "|---|---|---|---|---|---|"]
    for eq, sym, num, tail in rows:
        out.append("| %s | `%s` | %s | %s | | |" % (eq, sym, num, tail[:70]))
    return "\n".join(out)


# ---------------------------------------------------------------- CLI

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="说明书计算链自动校验")
    sub = ap.add_subparsers(dest="cmd", required=True)

    e = sub.add_parser("expr", help="复算正文里的裸算式")
    e.add_argument("--md", required=True)

    c = sub.add_parser("chain", help="按参数表对指定公式做代入校验")
    c.add_argument("--params", required=True, help="params.json")
    c.add_argument("--json-out", default="", help="把结果另存 JSON")

    r = sub.add_parser("report", help="生成人工核对表")
    r.add_argument("--md", required=True)
    r.add_argument("--out", required=True)

    args = ap.parse_args(argv)

    if args.cmd == "expr":
        text = Path(args.md).read_text(encoding="utf-8")
        rows = audit_expressions(text)
        bad = [x for x in rows if not x["ok"]]
        print("裸算式 %d 条，其中 %d 条复算不通过\n" % (len(rows), len(bad)))
        for x in rows:
            flag = "OK " if x["ok"] else "XX "
            print("%s %-34s 正文 %-10s 复算 %.6g  (偏差 %.2f%%)"
                  % (flag, x["expr"], x["stated"], x["computed"], x["rel_err_pct"]))
            if not x["ok"]:
                print("     …%s" % x["context"][:120])
        return 0 if not bad else 1

    if args.cmd == "chain":
        params = json.loads(Path(args.params).read_text(encoding="utf-8"))
        rows = audit_chain(params)
        bad = [x for x in rows if x["ok"] is False]
        print("公式 %d 条，其中 %d 条代入复算不通过\n" % (len(rows), len(bad)))
        for x in rows:
            flag = "OK " if x["ok"] else ("?? " if x["ok"] is None else "XX ")
            comp = "%.6g" % x["computed"] if x["computed"] is not None else "无法复算"
            err = "%.2f%%" % x["rel_err_pct"] if x["rel_err_pct"] is not None else "-"
            unit = (" [" + x.get("unit", "") + "]") if x.get("unit") else ""
            print("%s (%s) %-12s = %-14s 正文 %-12s 偏差 %-8s%s %s"
                  % (flag, x["eq"], x["name"], comp, x["stated"], err, unit,
                     x["note"]))
            if x.get("dim"):
                print("      量纲: %s" % x["dim"])
        if args.json_out:
            Path(args.json_out).write_text(
                json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        return 0 if not bad else 1

    if args.cmd == "report":
        text = Path(args.md).read_text(encoding="utf-8")
        Path(args.out).write_text(build_report(text), encoding="utf-8")
        print("已生成 %s" % args.out)
        return 0

    return 2


if __name__ == "__main__":
    sys.exit(main())
