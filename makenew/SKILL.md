---
name: makenew
description: 从 0 构建中文机械/工程类设计说明书（设计报告、课程设计说明书）：先读工程图建立完整结构认知并经用户确认，再按校发模板写四章正文与可复算计算链，公式用 Word 原生公式、文献走知网。仅由用户用 /skill:makenew 显式调用，模型不自动加载。
disable-model-invocation: true
---

# 从 0 构建设计说明书（makenew）

> **仅用户调用**：已设 `disable-model-invocation: true`，不会因描述匹配被自动加载。
>
> ```
> /skill:makenew 用 整体装配图A0.pdf 从0写一份上下料机械手设计说明书
> ```

面向**「只有工程图，要从零写一份说明书」**的任务。与另两个技能的分工：

| 技能 | 场景 |
|---|---|
| `makenew`（本技能） | **从 0 构建**：输入工程图 → 结构认知 → 写四章 + 完整计算链 |
| `renew-designbook` | 旧稿重构：已有旧说明书，换格式与公式形式 |
| `chinese-academic-paper-writing` | 通用学术文档：论文/综述/课程报告的规范底座 |

---

## 一、核心原则：先读懂机器，再动笔

**铁律**：`结构认知.md` 未经用户确认，**不得开始写正文**。

工程图对 AI 是最容易读错的一类输入（标注小、视图多、配合代号密集）。
读错一个导杆数量、一个传动形式，后面的计算和结构描述全错，而且文字读起来是通的、极难自查。

所以本技能的产出顺序被强制为：

```
工程图 → 结构认知文档（含待确认清单）→ 【用户确认】→ 计算链 → 正文 → 校验
                                          ↑
                                    没有这一步不许往下
```

---

## 二、环境自检

```bash
# 1) 图纸读取能力（必须）
python -c "import fitz; print('PyMuPDF OK', fitz.__doc__[:20])"
python -c "from PIL import Image; print('PIL OK')"

# 2) 生成能力（复用 renew-designbook）
python -c "import docx, lxml; print('python-docx/lxml OK')"

# 3) 知网 MCP（有则正式流程，无则降级）
grep -A6 "mcp-cnki" ~/.dsh/profiles/web/cordis.patch.yml 2>/dev/null
pip show cnki-mcp-server 2>/dev/null | head -2

# 4) 办公软件（决定域刷新方式）
powershell -Command "try{$w=New-Object -ComObject Word.Application;Write-Host 'WORD_OK';$w.Quit()}catch{Write-Host 'WORD_FAIL'}"
```

缺失处理见 `references/drawing-reading.md` 与 `references/cnki-workflow.md`。

---

## 三、三段式工作流（强制）

```
① 询 问 —— 未确认完，绝不进入 ②
   ★ 逐项问清（拿不准宁问勿猜）：
     · 参考结构用哪份校发模板？（章序号有缺漏时怎么补）
     · 工程图范围：只有总装图，还是另有零件图/液压原理图？
     · 主体对象确认：说明书就写图纸这台机器吗？
     · 文档要素：封面/目录/摘要/致谢/附录 各要不要？（模板有则照，无则问）
     · 篇幅规模：紧凑 6000-8000 / 完整 12000+ / 自适应
     · 计算深度：完整计算链 / 关键计算 / 重结构轻计算
     · 文风档位：B 档官方正式（工科默认）/ A 档人味自然
     · 文献渠道：知网 MCP 正式流程 / 公开检索降级 / 收尾再补
     · 输出：docx+原生公式（默认）/ LaTeX 源码
        │
        ▼
② 工 作
   【阶段 A：读图 → 结构认知】（门槛）
     drawing_grab text      → 标题栏/参数表/BOM/技术要求
     drawing_grab overview  → 布局认知
     drawing_grab rect/grid → 分区高倍精读（600-900dpi）
     BOM 逐项对账 → 产出 结构认知.md（含待确认清单）
     ★ 交用户确认 ← 不确认不往下
   【阶段 B：计算链】
     按结构认知的输入写 params.json → calc_audit 复算全通
   【阶段 C：正文】
     按四章骨架写（第 2→3→4→1 章顺序，概述最后写）
   【阶段 D：生成】
     md_to_docx 出 docx → COM 转 PDF → 逐页渲染自查
        │
        ▼
③ 复 核 —— 任一 FAIL 回 ② 修
   结构一致性（正文描述 vs 结构认知） / 计算链全通 / 参数与图纸不矛盾 /
   引用编号顺序 / 版式逐页看 / AI 味评分
   → 交付说明（含参数来源清单、反推值、待核对项）+ 清理临时文件
```

**铁律**：
1. ① 没问完不生成。
2. **结构认知未确认不写作**。
3. 图纸没给的参数不许自行填值当图纸值（可标"设计取值"）。
4. ③ 计算链不过不交付。

---

## 四、工程图读取（本技能的核心工序）

### 为什么不能"看一眼就写"

A0 图纸上标注字高约 2.5～3.5mm（7～10pt），整图缩放到模型可读尺寸后标注完全看不清。
必须**分区高倍放大**，且要区分两类信息：

| 信息 | 获取方式 | 可靠性 |
|---|---|---|
| 标题栏/参数表/BOM/技术要求 | `get_text()` 文字层 | 高（真文字） |
| 尺寸标注/配合代号/结构形状 | 高 dpi 渲染读图（600-900dpi） | 中（依赖渲染清晰度） |

### 四步法令

```bash
# 1) 文字层（最可靠，先做）
python tools/drawing_grab.py text --pdf 图纸.pdf --out work/
#    → work/text.txt + work/text_blocks.json（含各文本块坐标）

# 2) 整图速览（只认布局，不读标注）
python tools/drawing_grab.py overview --pdf 图纸.pdf --out work/ --dpi 150

# 3) 分区精读（用第 1 步的坐标定位，600-900dpi）
python tools/drawing_grab.py rect --pdf 图纸.pdf --out work/ \
    --rect 1300,100,2750,750 --dpi 300 --name 水平臂
python tools/drawing_grab.py grid --pdf 图纸.pdf --out work/ --rows 4 --cols 3 --dpi 600

# 4) BOM 逐项对账（零件清单 ↔ 视图位置）
```

### 三个必须警惕的图纸陷阱

1. **参数表留空**：真实案例中"水平伸缩位移：～"就是空的（波浪线占位）。
   必须承认"图纸未给"，列为待确认，**不许**看到相似机型有 400 就写"图纸标注 400"。
2. **尺寸在矢量层**：`get_text()` 拿不到独立数字（实测 0 个），必须靠渲染读图。
3. **局部图关键**：手爪等复杂部件单独用"局部图"放大表达，必须单独放大读。

详见 `references/drawing-reading.md`。

---

## 四·补、插图工序（先截后画）

> 说明书里的图首先是**证据**，其次才是示意。能截就截，截不到才画。
> 详见 `references/figure-workflow.md`，脚本骨架 `tools/schematic_figs.py`。

| 顺序 | 来源 | 做法 |
|---|---|---|
| ① | 零件图 / 剖视图 / 局部放大图 | 有零件图就直接 `drawing_grab.py rect` 按零件轮廓截取（600～900 dpi），保留标注 |
| ② | 总装图上的对应视图 | 从主视/俯视/左视/剖视区高倍截取，图题注明取自哪个视图 |
| ③ | 自绘矢量简图 | 仅当图纸**没有**该表达时（液压原理图、受力简图、弯矩图），matplotlib 出 SVG + PNG |

三条纪律：
1. **截取不重描**——重描会丢标注、丢序号，答辩一问就露。
2. **自绘要标"示意，元件未按比例"**，且图内元件号与正文图注逐条对应。
3. 图题在图下、正文首次出现即引用"如图 2-1 所示"。

---

## 五、结构认知文档（交付门槛）

模板见 `references/structure-model.md`。必含八节：

1. 对象身份（名称/图号/设计单位）
2. 主要技术参数（**分"图纸给出"与"图面反推"两张表**）
3. 传动链（逐段，带 BOM 依据）
4. BOM 结构对账（序号/名称/数量/材料/作用/图面位置）
5. 运动时序
6. 载荷与计算需求（哪章算什么、输入是什么、缺什么）
7. **待确认问题清单**（含建议默认值）
8. 读图方法学收获

**填写纪律**：每个参数必须标来源（`参数表第N项` / `图面标注` / `反推：由…得` / `需设计确定`）。

---

## 六、计算链（完整版）

章节→公式对应见 `references/writing-from-scratch.md §2`。

**两个量纲陷阱**（已在实战中踩过）：
- 375 / 3577×10³ 常数对应 **GD² 用 kgf·m²**；若用 N·m² 需改 3679 / 3.65×10⁴
- 夹紧力计算中"重量数值直接代入"与"按 N 严格计算"差 9.8 倍，全链必须统一口径

复算命令：

```bash
python ../renew-designbook/tools/calc_audit.py chain --params params.json
python ../renew-designbook/tools/calc_audit.py expr  --md 正文源.md
```

---

## 七、写作顺序（不要从头写到尾）

```
结构认知（已确认） → 第2章方案与传动 → 计算链算通 → 第3、4章 → 第1章概述 → 文献
```

理由：计算是全局约束，先算通再写可避免写完发现数字对不上而大改。
第 1 章概述要概括全文，天然最后写。

---

## 八、反面教材库

| # | 坑 | 正确做法 |
|---|---|---|
| 1 | 只看整图就写，标注全靠猜 | 分区放大 600-900dpi，BOM 逐项对账 |
| 2 | 参数表留空却自行填值 | 标"反推值"或"设计取值"，列入待确认 |
| 3 | 手爪类型与图纸不符（图纸齿轮齿条，写成连杆杠杆） | 结构认知确认后才写，计算模型与结构一致 |
| 4 | 导杆数量写错（2 vs 4） | BOM 数量列 + 视图数点 |
| 5 | 速度/精度凭空出现 | 待确认清单里问，或标注设计取值 |
| 6 | 计算常数口径混用（kgf/N） | 全文统一，params.json 里显式标 unit |
| 7 | 第 1 章先写，写到后面方案变了 | 按推荐顺序（概述最后） |
| 8 | 只描述结构不写"为什么这么选" | 每个方案都写对比与理由 |
| 9 | 文献凑数、空挂引用 | 每条引用都有正文落点且真支撑该句 |
| 10 | 章节号缺漏自行补（模板缺"五"时） | 先问用户补还是照抄缺号 |
| 11 | 结构认知文档未确认就动笔 | 硬门槛，不确认不写 |
| 12 | 正文描述与结构认知文档矛盾 | 复核阶段逐项对照 |
| 13 | 图上明明有的视图却自己重画 | 先截零件图/总装图，截不到才自绘（`figure-workflow.md`） |

---

## 九、与另两个技能的配合

| 需要什么 | 从哪拿 | 说明 |
|---|---|---|
| 版式 | 双方技能都不再硬约束：按 Word 默认或校发模板；仅表格字体与图题表题位置见 `chinese-academic-paper-writing/references/format-layout.md` | 不要再自编版式通行值 |
| 机械公式列式、式中逐行、公差、下标规则 | `renew-designbook/references/engineering-formula-format.md` | 关键：式中变量必须逐行 |
| 文献著录 GB/T 7714-2025 | `chinese-academic-paper-writing/references/citation-refs.md` | 本技能 `cnki-workflow.md` 是检索流程 |
| 去 AI 味 | `chinese-academic-paper-writing/tools/ai_detector.py --mode course` | B 档 |
| 查重自检 | `chinese-academic-paper-writing/references/plagiarism-workflow.md` | — |
| LaTeX→OMML | `renew-designbook/tools/latex_omml.py` | 必须指定 Cambria Math |
| md→docx（原生公式+域联动+表格） | `renew-designbook/tools/md_to_docx.py` | 表格用默认网格样式 |
| 计算链校验 | `renew-designbook/tools/calc_audit.py` | 核心质检 |
| 公式图片提取（旧稿有公式图时） | `renew-designbook/tools/formula_grab.py` | 从 0 构建一般用不到 |

**本技能独有**：`tools/drawing_grab.py`（工程图分区放大读取）。

**使用纪律**：做从 0 构建任务时，需要**同时参照**另两个技能的规范文件，
不要只加载本技能——版式、文献、去 AI 味、公式格式的权威定义都在对方。

---

## 十、文件导航

| 文件 | 内容 |
|---|---|
| `SKILL.md` | 本文件：自检、三段式、读图流程、门槛、铁律 |
| `references/drawing-reading.md` | ★工程图读取方法论：四步法、五类信息读法、四类错误症状 |
| `references/structure-model.md` | ★结构认知文档模板与填写纪律 |
| `references/writing-from-scratch.md` | 四章写法、完整计算链、写作顺序、常见错误 |
| `references/figure-workflow.md` | ★插图工序：先截零件图/总装图，截不到才自绘；截取参数与自绘骨架 |
| `tools/schematic_figs.py` | 自绘插图骨架（SVG+PNG、中文字体、尺寸线、序号圈） |
| `references/cnki-workflow.md` | 知网检索流程（正式+降级），文献结构建议 |
| `tools/drawing_grab.py` | 工程图分区放大读取（text/overview/grid/rect） |
| `references/architecture.md` | 流程/架构/数据流一页图（含三技能协作视图） |

---

## 十一、交付物清单

```
说明书（新建版）.docx          主交付（原生公式+域联动+默认网格表）
说明书（新建版）.pdf           预览/打印
结构认知.md                   读图产物（含用户确认记录）
计算核对表.md                 calc_audit 输出
params.json                   计算参数表（可复跑）
正文源.md                     正文源（可重新生成）
图纸精读/                     分区放大图 + 文字层（追溯用）
交付说明.md                   参数来源清单、反推值、待核对项
```
