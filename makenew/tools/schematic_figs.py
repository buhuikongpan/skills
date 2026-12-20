# -*- coding: utf-8 -*-
"""schematic_figs.py —— 说明书自绘插图骨架（SVG + PNG）

⚠️ 使用前提：先按 references/figure-workflow.md 判定——图纸里有对应视图就**截取**，
   不要用本脚本重画。本脚本只用于图纸没有表达的内容（液压原理图、受力简图、传动简图）。

约定（都是踩过的坑）：
  · 一次输出 PNG(300dpi, 嵌 docx) + SVG(手抄/放大参照)；
  · 中文必须显式设字体，否则出方块；
  · 画布宽 ≤7 in，否则图幅缩到 12~14cm 后字号只剩 6pt；
  · 示意图注明"（示意，元件未按比例）"；
  · 生成后必须 Read 回看 PNG：重叠箭头、压线文字、越界尺寸线只有看图才发现。

用法：
  cp tools/schematic_figs.py 项目/tools/
  改 FIGURES 里的函数 → python tools/schematic_figs.py
  产物：figs/figX-Y.png / .svg
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon, Arc
import matplotlib.font_manager as fm

# ---- 中文字体（不设就是方块）----
for cand in ("SimHei", "Microsoft YaHei", "SimSun"):
    if any(cand == f.name for f in fm.fontManager.ttflist):
        plt.rcParams["font.sans-serif"] = [cand]
        break
plt.rcParams["axes.unicode_minus"] = False

OUT = "figs"
os.makedirs(OUT, exist_ok=True)
LW, FS = 1.3, 9          # 线宽、字号（换算到 12~14cm 图幅约 7~8pt）


# ---------------------------------------------------------------- 基础设施
def new_ax(w_in, h_in, xlim, ylim, equal=True):
    """等比例坐标系：数据单位即图纸毫米数，画起来不会变形。"""
    fig, ax = plt.subplots(figsize=(w_in, h_in))
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    if equal:
        ax.set_aspect("equal")
    ax.axis("off")
    return fig, ax


def save(fig, name):
    fig.savefig(f"{OUT}/{name}.png", dpi=300, bbox_inches="tight", facecolor="white")
    fig.savefig(f"{OUT}/{name}.svg", bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("done", name)


def dim_h(ax, x1, x2, y, text, tdy=3, fs=FS):
    """水平尺寸线（带界线），箭头用 <->"""
    ax.annotate("", xy=(x1, y), xytext=(x2, y),
                arrowprops=dict(arrowstyle="<->", lw=0.9, shrinkA=0, shrinkB=0))
    for x in (x1, x2):
        ax.plot([x, x], [y - 2, y + 2], "k-", lw=0.7)
    ax.text((x1 + x2) / 2, y + tdy, text, ha="center", va="bottom", fontsize=fs)


def dim_v(ax, y1, y2, x, text, tdx=-3, fs=FS):
    ax.annotate("", xy=(x, y1), xytext=(x, y2),
                arrowprops=dict(arrowstyle="<->", lw=0.9, shrinkA=0, shrinkB=0))
    for y in (y1, y2):
        ax.plot([x - 2, x + 2], [y, y], "k-", lw=0.7)
    ax.text(x + tdx, (y1 + y2) / 2, text, ha="center", va="center",
            fontsize=fs, rotation=90)


def part_no(ax, x, y, s):
    """零件序号圈（与正文图注的 1、2、3… 对应）"""
    ax.text(x, y, str(s), fontsize=9, ha="center", va="center",
            bbox=dict(boxstyle="circle,pad=0.2", fc="white", ec="k", lw=0.7))


# ---------------------------------------------------------------- 示例：结构示意
def fig_structure():
    """侧视结构简图：底座—立柱—顶升缸—伸缩臂—腕部—夹爪 + 三轴箭头"""
    fig, ax = new_ax(6.4, 4.6, (-60, 240), (-40, 200))
    # 底座
    ax.add_patch(Rectangle((10, 0), 170, 16, fill=False, lw=LW))
    ax.text(95, -10, "底座与走行导轨", ha="center", fontsize=FS)
    part_no(ax, 28, 8, 1)
    # 立柱
    ax.add_patch(Rectangle((58, 16), 12, 80, fill=False, lw=LW))
    ax.add_patch(Rectangle((130, 16), 12, 80, fill=False, lw=LW))
    part_no(ax, 100, 20, 2)
    # 顶升缸（Φ175 / Φ147 / Φ140）
    ax.add_patch(Rectangle((74, 44), 56, 46, fill=False, lw=LW))
    ax.add_patch(Rectangle((81, 90), 42, 13, fill=False, lw=LW))
    ax.add_patch(Rectangle((85, 103), 34, 72, fill=False, lw=LW))
    part_no(ax, 102, 67, 3)
    for y, txt, x0 in ((67, "Φ175", 74), (96, "Φ147", 81), (140, "Φ140", 85)):
        ax.plot([-46, x0], [y, y], "k-", lw=0.6)
        ax.text(-48, y, txt, fontsize=8.5, ha="right", va="center")
    # 伸缩臂
    ax.add_patch(Rectangle((44, 185), 128, 16, fill=False, lw=LW))
    part_no(ax, 60, 193, 4)
    ax.plot([70, 156], [178, 178], "k-", lw=1.8)
    ax.plot([70, 156], [207, 207], "k-", lw=1.8)
    part_no(ax, 120, 212, 5)
    # 腕部与手部
    ax.add_patch(Rectangle((178, 186), 16, 14, fill=False, lw=LW))
    part_no(ax, 186, 178, 6)
    ax.add_patch(Polygon([[194, 200], [222, 197], [222, 191], [194, 193]],
                         closed=True, fill=False, lw=LW))
    ax.add_patch(Polygon([[194, 193], [222, 191], [222, 185], [194, 182]],
                         closed=True, fill=False, lw=LW))
    part_no(ax, 208, 206, 7)
    ax.add_patch(Circle((228, 191), 8, fill=False, lw=0.9, ls="--"))
    ax.text(228, 176, "工件", fontsize=8, ha="center")
    # 三轴
    ax.annotate("", xy=(236, 40), xytext=(210, 40),
                arrowprops=dict(arrowstyle="->", lw=1.1))
    ax.text(240, 40, "x", fontsize=10, va="center")
    ax.annotate("", xy=(220, 14), xytext=(220, -8),
                arrowprops=dict(arrowstyle="->", lw=1.1))
    ax.text(226, 2, "y", fontsize=10)
    ax.annotate("", xy=(220, 176), xytext=(220, 154),
                arrowprops=dict(arrowstyle="->", lw=1.1))
    ax.text(226, 168, "z", fontsize=10)
    dim_v(ax, 0, 193, -34, "658.46", -3)
    save(fig, "fig2-1")


# ---------------------------------------------------------------- 示例：受力简图
def fig_forces():
    """悬臂梁受力 + 弯矩图（受力类图的通用骨架）"""
    fig, ax = new_ax(5.6, 3.8, (-20, 210), (-100, 70))
    # 梁
    ax.add_patch(Rectangle((0, 0), 160, 13, fill=False, lw=LW))
    # 固定端剖面线
    ax.plot([0, 0], [-9, 22], "k-", lw=2.2)
    for y in range(-9, 22, 5):
        ax.plot([0, -6], [y, y + 3.5], "k-", lw=0.7)
    # 导杆
    ax.plot([0, 160], [22, 22], "k-", lw=1.9)
    ax.plot([0, 160], [28, 28], "k-", lw=1.9)
    # 端部载荷
    ax.annotate("", xy=(160, -4), xytext=(160, 30),
                arrowprops=dict(arrowstyle="-|>", lw=1.5, shrinkA=0, shrinkB=0))
    ax.text(166, 20, "$F$", fontsize=10.5, ha="left")
    # 挠曲线（三次曲线近似）
    xs = [i * 4 for i in range(41)]
    ys = [-0.055 * (x / 160) ** 3 * 160 for x in xs]
    ax.plot(xs, ys, "k--", lw=0.9)
    ax.annotate("", xy=(160, -8.9), xytext=(160, 0),
                arrowprops=dict(arrowstyle="<->", lw=0.8, shrinkA=0, shrinkB=0))
    ax.text(168, -6, "$f$", fontsize=10, ha="left")
    # 弯矩图（固定端最大）
    y0, h = -70, -18
    ax.plot([0, 160], [y0, y0], "k-", lw=0.9)
    ax.plot([0, 0], [y0, y0 + h], "k-", lw=0.9)
    ax.add_patch(Polygon([[0, y0], [0, y0 + h], [160, y0]], closed=True,
                         fill=False, lw=0.9))
    ax.text(70, y0 + h - 12, "弯矩图", fontsize=8.5)
    dim_h(ax, 0, 160, 46, "$L$")
    save(fig, "fig4-1")


if __name__ == "__main__":
    fig_structure()
    fig_forces()
