#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""latex_omml.py — LaTeX 公式 → Word 原生公式（OMML）转换器

只覆盖说明书/技术报告里真正会出现的子集，不做通用 LaTeX 解释器：
  \\frac \\sqrt \\sum \\prod \\int \\left(...\\right) \\mathrm{} ^{} _{} \\cdot \\times
  \\approx \\le \\ge \\pm \\infty 希腊字母 \\, \\ 空格
生成的公式是 Word 原生 OMML，可双击编辑，不是图片也不是文本框。
"""
from __future__ import annotations

import re

M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"

GREEK = {
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ε",
    "zeta": "ζ", "eta": "η", "theta": "θ", "iota": "ι", "kappa": "κ",
    "lambda": "λ", "mu": "μ", "nu": "ν", "xi": "ξ", "pi": "π", "rho": "ρ",
    "sigma": "σ", "tau": "τ", "upsilon": "υ", "phi": "φ", "chi": "χ",
    "psi": "ψ", "omega": "ω",
    "Gamma": "Γ", "Delta": "Δ", "Theta": "Θ", "Lambda": "Λ", "Xi": "Ξ",
    "Pi": "Π", "Sigma": "Σ", "Upsilon": "Υ", "Phi": "Φ", "Psi": "Ψ", "Omega": "Ω",
}

SYMBOLS = {
    "cdot": "·", "times": "×", "div": "÷", "pm": "±", "mp": "∓",
    "approx": "≈", "ne": "≠", "neq": "≠", "equiv": "≡", "sim": "∼",
    "le": "≤", "leq": "≤", "ge": "≥", "geq": "≥", "ll": "≪", "gg": "≫",
    "infty": "∞", "partial": "∂", "nabla": "∇", "prime": "′",
    "rightarrow": "→", "leftarrow": "←", "Rightarrow": "⇒",
    "degree": "°", "ldots": "…", "cdots": "⋯", "dots": "…",
    "circ": "∘", "propto": "∝", "perp": "⊥", "parallel": "∥",
}

NARY = {"sum": "∑", "prod": "∏", "int": "∫", "iint": "∬", "oint": "∮"}

FUNCS = {"max", "min", "lim", "sin", "cos", "tan", "cot", "sec", "csc",
         "log", "ln", "lg", "exp", "arcsin", "arccos", "arctan", "det", "mod"}

SPACES = {",": "\u2009", ";": "\u2005", ":": "\u2005", "!": "", " ": "\u00a0",
          "quad": "\u2003", "qquad": "\u2003\u2003"}


def esc(t: str) -> str:
    return (t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


# ---------------------------------------------------------------- 节点

class Node:
    def omml(self) -> str:
        raise NotImplementedError


MATH_FONT = "Cambria Math"


def _auto_upright(text: str, forced: bool) -> bool:
    """判定该 run 是否排正体。

    数学排版惯例：数字、运算符、括号、标点一律正体；变量（拉丁字母、希腊字母）斜体。
    原稿 MathType 把数字也排成了斜体，但 GB 3102 与通行排版规范要求正体，
    且斜体数字 1 与字母 l 在低分辨率下无法区分，故此处按规范强制正体。
    """
    if forced:
        return True
    if not text:
        return False
    # 只要出现拉丁或希腊字母，就按变量/符号处理（保持斜体，如 F、sf、Δ、φ）
    return not any(ch.isalpha() for ch in text)


class Run(Node):
    """一段文字。upright=True 时正体（单位、函数名）。"""

    def __init__(self, text: str, upright: bool = False):
        self.text = text
        self.upright = upright

    def omml(self) -> str:
        up = _auto_upright(self.text, self.upright)
        m_rpr = '<m:rPr><m:sty m:val="p"/></m:rPr>' if up else ""
        # 必须给每个数学 run 指定数学字体，否则 Word 回退到正文西文字体，
        # 数字与运算符变成斜体（1 与 l 混淆）——这是实测过的渲染事故
        w_rpr = ('<w:rPr><w:rFonts w:ascii="%s" w:hAnsi="%s" w:eastAsia="宋体"/>'
                 '</w:rPr>' % (MATH_FONT, MATH_FONT))
        return ('<m:r>%s%s<m:t xml:space="preserve">%s</m:t></m:r>'
                % (m_rpr, w_rpr, esc(self.text)))


class Seq(Node):
    def __init__(self, items: list[Node]):
        self.items = items

    def omml(self) -> str:
        return "".join(i.omml() for i in self.items)


class Frac(Node):
    def __init__(self, num: Node, den: Node):
        self.num, self.den = num, den

    def omml(self) -> str:
        return "<m:f><m:num>%s</m:num><m:den>%s</m:den></m:f>" % (
            self.num.omml(), self.den.omml())


class Rad(Node):
    def __init__(self, body: Node):
        self.body = body

    def omml(self) -> str:
        return ('<m:rad><m:radPr><m:degHide m:val="1"/></m:radPr><m:deg/>'
                "<m:e>%s</m:e></m:rad>" % self.body.omml())


class Script(Node):
    def __init__(self, base: Node, sub: Node | None, sup: Node | None):
        self.base, self.sub, self.sup = base, sub, sup

    def omml(self) -> str:
        b = self.base.omml()
        if self.sub is not None and self.sup is not None:
            return ("<m:sSubSup><m:e>%s</m:e><m:sub>%s</m:sub><m:sup>%s</m:sup>"
                    "</m:sSubSup>" % (b, self.sub.omml(), self.sup.omml()))
        if self.sub is not None:
            return ("<m:sSub><m:e>%s</m:e><m:sub>%s</m:sub></m:sSub>"
                    % (b, self.sub.omml()))
        return ("<m:sSup><m:e>%s</m:e><m:sup>%s</m:sup></m:sSup>"
                % (b, self.sup.omml()))


class Nary(Node):
    def __init__(self, ch: str, sub: Node | None, sup: Node | None,
                 body: Node | None = None):
        self.ch, self.sub, self.sup = ch, sub, sup
        self.body = body

    def omml(self) -> str:
        sub = self.sub.omml() if self.sub is not None else ""
        sup = self.sup.omml() if self.sup is not None else ""
        body = self.body.omml() if self.body is not None else ""
        pr = '<m:naryPr><m:chr m:val="%s"/><m:limLoc m:val="undOvr"/>' % self.ch
        if self.sup is None:
            pr += '<m:supHide m:val="1"/>'
        if self.sub is None:
            pr += '<m:subHide m:val="1"/>'
        pr += "</m:naryPr>"
        return "<m:nary>%s<m:sub>%s</m:sub><m:sup>%s</m:sup><m:e>%s</m:e></m:nary>" % (
            pr, sub, sup, body)


class Delim(Node):
    def __init__(self, body: Node, beg: str, end: str):
        self.body, self.beg, self.end = body, beg, end

    def omml(self) -> str:
        pr = '<m:dPr><m:begChr m:val="%s"/><m:endChr m:val="%s"/></m:dPr>' % (
            esc(self.beg), esc(self.end))
        return "<m:d>%s<m:e>%s</m:e></m:d>" % (pr, self.body.omml())


# ---------------------------------------------------------------- 解析

class Parser:
    def __init__(self, src: str):
        self.s = src
        self.i = 0
        self.n = len(src)

    # -- 基础
    def peek(self) -> str:
        return self.s[self.i] if self.i < self.n else ""

    def eof(self) -> bool:
        return self.i >= self.n

    def skip_ws(self):
        while self.i < self.n and self.s[self.i] in " \t\n":
            self.i += 1

    # -- 入口
    def parse(self) -> Node:
        return Seq(self.parse_seq())

    def parse_seq(self, stop_brace: bool = False) -> list[Node]:
        nodes: list[Node] = []
        while not self.eof():
            c = self.peek()
            if stop_brace and c == "}":
                break
            if c == "\\" and self.s.startswith("\\right", self.i):
                break
            node = self.parse_scripted()
            if node is not None:
                nodes.append(node)
        # 求和/连乘符号之后的内容整体作为它的 body，避免出现空 m:e 造成的多余间隔
        for idx, nd in enumerate(nodes):
            if isinstance(nd, Nary) and nd.body is None:
                nd.body = Seq(nodes[idx + 1:])
                nodes = nodes[:idx + 1]
                break
        return nodes

    def parse_scripted(self) -> Node | None:
        base = self.parse_atom()
        if base is None:
            return None
        sub = sup = None
        while self.peek() in ("_", "^"):
            kind = self.peek()
            self.i += 1
            arg = self.parse_arg()
            if kind == "_":
                sub = arg
            else:
                sup = arg
        if sub is not None or sup is not None:
            return Script(base, sub, sup)
        return base

    def parse_arg(self) -> Node:
        self.skip_ws()
        if self.peek() == "{":
            self.i += 1
            body = self.parse_seq(stop_brace=True)
            if self.peek() == "}":
                self.i += 1
            return Seq(body)
        node = self.parse_atom()
        return node if node is not None else Run("")

    def parse_atom(self) -> Node | None:
        self.skip_ws()
        if self.eof():
            return None
        c = self.peek()

        if c == "{":
            self.i += 1
            body = self.parse_seq(stop_brace=True)
            if self.peek() == "}":
                self.i += 1
            return Seq(body)

        if c == "\\":
            return self.parse_command()

        if c in "_^":
            self.i += 1
            return Run("")

        self.i += 1
        return Run(c)

    def parse_command(self) -> Node | None:
        start = self.i
        self.i += 1  # 吃掉反斜杠
        m = re.match(r"[A-Za-z]+", self.s[self.i:])
        if m:
            name = m.group(0)
            self.i += len(name)
        else:
            if self.eof():
                return Run("\\")
            name = self.s[self.i]
            self.i += 1

        # 分式
        if name == "frac":
            num = self.parse_arg()
            den = self.parse_arg()
            return Frac(num, den)

        # 根号
        if name == "sqrt":
            return Rad(self.parse_arg())

        # 上标/下标已被 parse_scripted 消费，此处只处理裸命令
        if name in NARY:
            sub = sup = None
            while self.peek() in ("_", "^"):
                kind = self.peek()
                self.i += 1
                if kind == "_":
                    sub = self.parse_arg()
                else:
                    sup = self.parse_arg()
            return Nary(NARY[name], sub, sup)

        # 定界符
        if name == "left":
            self.skip_ws()
            lb = self.peek() if not self.eof() else "("
            self.i += 1
            if lb == ".":
                lb = ""
            body = self.parse_seq()
            rb = ""
            if self.s.startswith("\\right", self.i):
                self.i += len("\\right")
                self.skip_ws()
                if not self.eof():
                    rb = self.peek()
                    self.i += 1
                    if rb == ".":
                        rb = ""
            return Delim(Seq(body), lb, rb)

        if name == "right":  # 孤立出现时忽略
            self.skip_ws()
            if not self.eof():
                self.i += 1
            return Run("")

        # 正体文本
        if name in ("mathrm", "text", "operatorname", "mathbf", "mathit"):
            self.skip_ws()
            if self.peek() == "{":
                self.i += 1
                depth, buf = 1, []
                while not self.eof() and depth:
                    ch = self.peek()
                    self.i += 1
                    if ch == "{":
                        depth += 1
                    elif ch == "}":
                        depth -= 1
                        if depth == 0:
                            break
                    buf.append(ch)
                return Run("".join(buf), upright=(name != "mathit"))
            return Run("")

        # 希腊字母
        if name in GREEK:
            return Run(GREEK[name])

        # 运算符号
        if name in SYMBOLS:
            return Run(SYMBOLS[name])

        # 函数名（正体）
        if name in FUNCS:
            return Run(name, upright=True)

        # 间距
        if name in SPACES:
            sp = SPACES[name]
            return Run(sp) if sp else Run("")

        # 转义字符 \{ \} \% \$ \% \& \_
        if name in "{}%$&#_":
            return Run(name)

        # 未收录的命令：原样保留，便于发现遗漏
        return Run("\\" + name)


W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def latex_to_omml(latex: str, size_pt: float = 0, display: bool = False) -> str:
    """返回 <m:oMath> 片段。

    size_pt>0 时给每个 run 设定字号（单位 pt 的半磅值 = pt*2）。
    Word 对行内公式的分式会自动缩尺到约 70%，把字号提一档可抵消缩尺，
    使分式与上下标回到可读尺寸。
    display=True 时包一层 <m:oMathPara>（Word 按显示公式排版，不缩尺），
    但会独占一行，仅用于不排公式编号的场合。
    """
    body = Parser(latex).parse().omml()
    if size_pt:
        half = int(round(size_pt * 2))
        body = body.replace(
            '<w:rPr><w:rFonts',
            '<w:rPr><w:sz w:val="%d"/><w:rFonts' % half)
    core = '<m:oMath xmlns:m="%s" xmlns:w="%s">%s</m:oMath>' % (M_NS, W_NS, body)
    if display:
        return '<m:oMathPara xmlns:m="%s" xmlns:w="%s">%s</m:oMathPara>' % (
            M_NS, W_NS, core)
    return core


if __name__ == "__main__":
    import sys
    for a in sys.argv[1:]:
        print(a)
        print(latex_to_omml(a))
        print()
