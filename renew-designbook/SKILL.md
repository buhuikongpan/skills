---
name: renew-designbook
description: 中文机械/工程类设计说明书（设计报告、课程设计说明书、本体结构设计报告）的旧稿重构：把公式图片换成 LaTeX/Word 原生公式、按高校模板重排章节、图文锚定提取、图号重编、计算链逐条复算。仅由用户用 /skill:renew-designbook 显式调用，模型不自动加载。
disable-model-invocation: true
---

# 设计说明书旧稿重构（renew-designbook）

> **仅用户调用**：本技能已设 `disable-model-invocation: true`，不会因描述匹配被自动加载。
> 需要时请显式输入 `/skill:renew-designbook`，参数会追加到指令后：
> ```
> /skill:renew-designbook 把 说明书.doc 按 参考/附件2 的模板重构，公式改成 latex
> ```

面向**机械/工程类设计说明书**——不是学位论文。本技能以**旧稿重构**为主，兼做按模板新写：

1. **重构**（主）：手上有一份旧说明书，公式是 MathType/公式编辑器图片、格式粗糙，要**换成规范格式 + Word 原生公式**重排一遍。
2. **新写**（次）：按高校下发的格式要求（如哈工程《专业综合创新设计与实践》设计报告模板）从头写一份。

---

## 一、先做环境自检（每次必做，不跳过）

```bash
# 1. 装了 Word 吗（决定能否用 COM 刷新目录/域、能否 doc→docx）
powershell -Command "try{$w=New-Object -ComObject Word.Application;Write-Host 'WORD_OK' $w.Version;$w.Quit()}catch{Write-Host 'WORD_FAIL'}"
powershell -Command "try{$k=New-Object -ComObject KWPS.Application;Write-Host 'WPS_OK';$k.Quit()}catch{Write-Host 'WPS_FAIL'}"

# 2. Python 依赖
python -c "import docx, lxml, PIL; print('python-docx/lxml/PIL OK')"
python -c "import olefile; print('olefile OK')"      # 读 MathType 字符袋用
python -c "import fitz; print('pymupdf OK')"          # 转 PDF 后自查排版用
```

> **装配清单**：`pip install python-docx lxml pillow olefile pymupdf`
> 说明书写作用不到知网 MCP；文献核实按 `references/refs-and-citations.md` 走。

---

## 二、三段式工作流（强制）

```
① 询 问 —— 未确认完，绝不进入 ②（对齐 chinese-academic-paper-writing 的三段式要素确认）
   ★ 必须逐项问清（拿不准宁问勿猜，禁止默认省略）：
     · 文档类型 / 篇幅 / 校发模板哪份？模板章序号有缺漏（如缺"五"）怎么补？
     · 旧文内容如何映射到模板章节？多出来的整章（如控制系统）留/删/并？
     · 文档要素逐项确认（不能默认省略）：
       摘要与关键词？英文摘要？目录要不要（含摘要否）？
       封面 / 致谢 / 声明页 / 附录 各要不要？（声明页须用校内模板，禁止 AI 自撰）
     · 去AI味档位：B 档·官方正式（工科说明书默认）/ A 档·人味自然（必须问，不默认）
     · 参考文献：原样保留 / 逐条核实重排 / 仅留可核实项？排版用知网顶格还是悬挂缩进？
     · 引用联动：全自动域联动（默认，REF+SEQ+TOC 三域）/ 纯静态
     · 公式获取：矢量无损提取（默认）/ 屏幕截屏 / 双轨交叉
     · 公式核对表：要（默认）/ 不要
     · 输出格式：docx + 原生公式（默认）/ docx + LaTeX 源码 / LaTeX 工程
     · 办公软件环境：装了 Word / WPS / 都不确定（决定能否 COM 刷域，见 format-layout §自动刷新页码）
        │
        ▼
② 工 作
   公式链路（核心）：extract 提取 → 网格拼图 → 逐张识别 LaTeX → 核对表交用户 → 入库
   内容：按模板章节重组、按确认档位写、插入域与原生公式
   生成：md_to_docx.py 出 docx → COM 转 PDF → 渲染页面自查
        │
        ▼
③ 复 核 —— 任一 FAIL 回 ② 修
   公式全量核对（数量、编号、符号、渲染） / **计算链逐条复算** / 引用编号顺序 /
   版式逐页看（溢出页边、表格折行、图题分页）/ AI 味评分
   → 交付说明（含「与原稿差异清单」「计算待核对项」）+ 清理临时文件
```

> ⭐ **计算链校验是硬门槛**：正文写「代入得 X」就必须能由正文参数算出 X。
> 工具 `tools/calc_audit.py`，方法论见 `references/calc-verification.md`。

**铁律**：① 没问完不生成；公式未经核对表确认不写进正文；③ 没过不交付。

**反面教材库（继承 chinese-academic-paper-writing + 本技能实录）**：

| # | 坑 | 正确做法 |
|---|---|---|
| 1 | 手动预估目录页码 | TOC 域 + COM 刷新真实页码 |
| 2 | 正文引用编号乱序 [1,2,5,4,3] | 占位引用法 / 按首次出现顺序自动分配 |
| 3 | 文献加「（卷期页码待核）」 | 知网标准著录，禁自创标注 |
| 4 | 制表位强行对齐 [1]/[10] 文字起点 | 知网顶格样式：起点不同是正常的 |
| 5 | 参考文献加空格美化 | 知网导出紧凑格式，无空格 |
| 6 | 不先问参数直接生成 | 三段式 ① 必问 |
| 7 | 要素规范不确定时自行拍板 | 拉入 ① 询问清单逐项确认 |
| 8 | WPS 里依赖 COM 刷新域 | WPS COM 无这些接口；OOXML 域 + updateFields 或静态 |
| 9 | 公式图片当公式用 | 必须转原生公式（LaTeX→OMML），双击可编辑 |
| 10 | 数字/运算符斜体（1 与 l 混淆） | OMML 指定 Cambria Math + 自动判正体 |
| 11 | 写「代入得 X」却无法复算 | calc_audit 逐条复算，不通过不交付 |
| 12 | 为了让"更严谨"改数值，破坏全链自洽 | 统一口径优先；不能统一的入待核对项，不在正文展开 |
| 13 | 倒推凑数（反解参数让公式"看起来能算"） | 补不上就陈述结果 + 待核对项说明 |
| 14 | 文本解析表题用 startswith('表') | 表题识别用 `^表\d+[-－]\d+` |
| 15 | 式中变量定义合并成一段 | 逐行列出（变量——含义；），见 engineering-formula-format.md |
| 16 | 写入通道吞掉连续反斜杠（pprox 变 pprox 报 XML 错） | 拆解/替换含 \ 的文本时用 chr(92) 构造，写后全量扫控制字符 |
| 17 | 忘记配合通用学术技能（漏读 engineering-formula-format） | 开工前先读 chinese-academic-paper-writing 的相关参考，见第九章配合表 |

---

## 三、公式链路（本技能的核心，别走错）

### 为什么不能靠截屏

Word/WPS 插入的公式（MathType / 公式编辑器 3.0）在 docx 里是 **OLE 对象 + 矢量预览图（WMF/EMF）**，且 `v:shape style` 带着精确的 pt 排版尺寸。直接取原图按排版尺寸高清渲染是**无损**的；屏幕截屏受分辨率、系统缩放、抗锯齿影响，反而更糊。所以：

- **主路径**＝矢量提取（`formula_grab.py extract`）
- **兜底**＝鼠标拉框截屏（`formula_grab.py shot`），只用于 PDF / 扫描件 / 纸质照片

### 关键：公式必须与正文锚定，不能分类散提

公式离开上下文就废了——同一串符号在不同小节含义完全不同。`extract` 为每个公式记录：

| 字段 | 作用 |
|---|---|
| `chapter` / `section` | 所在章、节（靠「数字编号＋空格＋短文本」判定标题，不依赖样式名） |
| `para_text` | 公式所在整段，公式位置用 `⟦f0034⟧` 占位符标记 |
| `eqno` | 公式编号（如 `（2-1）`），从同段文字里正则抽取 |
| `display` | `block`（独立成行）/ `inline`（嵌在句中） |
| `before` / `after` | 前后段落文本，用于语义定位 |
| `charbag` | 从 MTEF 二进制粗提的字符袋，**只作交叉提示、不作依据** |

产物 `index.md` 就是人读的锚定清单，逐条带「位置 → 段落 → 图路径」。

### 操作流程

```bash
# 1) .doc 先转 .docx（Word COM；中文路径走脚本文件，别写在命令行里）
# 2) 提取 + 渲染 + 锚定
python tools/formula_grab.py extract --docx 旧说明书.docx --out work/grab --scale 8 --sheet 24
#    → images/f0001.png…（公式）images/p0001.png…（插图）
#    → contact/sheet01.png…（网格拼图，带编号，批量识别用）
#    → anchors.json（机器可读）+ index.md（人读清单）

# 3) 逐张读网格拼图识别为 LaTeX（一次读一整张，不要逐张小图读）
#    识别结果写进 formulas.json：{id, latex, note, eqno, section, para, png}

# 4) 出核对表交用户确认（原件图 | LaTeX | 所在位置 | 备注）
#    确认后才允许写入正文
```

**识别要点**
- 单位、符号（`mm`/`MPa`/`N·m`）在正文里按**正体文字**排，不当公式处理，能省掉大量噪声条目。
- `max`/`min` 用 `\max`/`\min`（正体）；变量整体用斜体，多字母变量（`GD`、`sf`）在 LaTeX 里保持原样。
- 遇**空公式对象**（原稿遗留占位）→ 记为 `""` 并备注，正文里直接跳过，不要瞎猜内容。
- 遇**原稿疑似笔误**（如制动时间公式分母该是 `T_P+T_L` 却写成 `T_P-T_L`）→ 照原稿录入，在 `note` 里标注"原稿疑笔误"，正文保留原写法，**不擅自改数据**。

### 截屏兜底

```bash
python tools/formula_grab.py shot --out work/shot --delay 3          # 拉框截屏
python tools/formula_grab.py shot --out work/shot --region 100,200,500,80
```

---

## 四、LaTeX → Word 原生公式

`tools/latex_omml.py` 把 LaTeX 子集转成 **OMML**（Word 原生公式，双击可编辑，不是图片）。

覆盖范围：`\frac \sqrt \sum \prod \int \left(...\right) \mathrm{} ^{} _{} \cdot \times \approx \le \ge \pm \infty \max \min` 全部希腊字母、常用运算符、间距。

```python
from latex_omml import latex_to_omml
latex_to_omml(r'\delta\ge\frac{D}{2}\left(\sqrt{\frac{[\sigma]+0.4P_{y}}{[\sigma]-1.5P_{y}}}-1\right)')
```

设计取舍：
- `\sum` 后面的内容整体进 `m:e`（否则 Word 会渲染出多余空白）
- 未收录的命令原样输出 `\cmd`，便于一眼发现遗漏——**跑完必须 grep 输出里有没有残留反斜杠**

---

## 五、Markdown → docx 生成器

`tools/md_to_docx.py`，输入受控 Markdown，输出可续写的活文档。

### 语法

```markdown
# 文档题名

## 一、机械手设计概述
### 1.1 机械手适用场景
正文段落，行内公式 $F=F_{w}+F_{m}$，引用 [[R1]]。

$$
F_{m}=\frac{G}{g}\cdot\frac{\Delta v}{\Delta t}
$${2-2}

![图2-1 四种机器人坐标形式](images/p0001.png){16cm}

表 2-2 各液压缸主要参数

| 液压缸 | 缸内径/mm | 壁厚/mm |
|---|---|---|
| 手爪柱塞缸 | 20 | 5 |

## 六、参考文献

[[REFS]]
R1 | 付永领, 王岩, 裴忠才. 基于CAN总线…[J]. 机床与液压, 2003(6): 90-92.
```

### 生成的三个域（自动联动）

| 位置 | 域 | 效果 |
|---|---|---|
| 正文 `[3]` | `REF _Ref3 \h` 上标 | Ctrl+单击跳到文末第 3 条；文献增删后编号自动变 |
| 参考文献编号 | `SEQ 参考文献 \* ARABIC` | 增删条目自动重排，无需手改 |
| 目录 | `TOC \o "1-3" \h \z \u` | 打开即更新，含三级标题与页码 |

配套 `<w:updateFields/>`，Word 打开时提示更新域。若提示不出现，`Ctrl+A` → `F9`。

### 版式：不做硬约束

页面、字号、行距、缩进与居中、标题字体、目录、页码、图幅、表格边框一律**按 Word 默认或用户校发模板**执行，本技能不再提供"通行值"。

唯一保留的硬要求：

| 项 | 要求 |
|---|---|
| 表格字体 | 表头黑体五号、内容宋体五号（西文 Times New Roman） |
| 图题/表题 | 图题在图下、表题在表上，均居中，编号"图 2-1""表 2-1" |

> 校发模板 > 国标明文要求 > Word 默认。详见 `references/format-layout.md`。

---

## 六、自查（交付前必跑）

```bash
# 1) 生成
python tools/md_to_docx.py --md 正文.md --out 说明书.docx --cover cover.json --images work/grab

# 2) 转 PDF 并逐页渲染（唯一能真正看见排版的办法）
#    Word COM ExportAsFixedFormat(docx, 17) → PyMuPDF 渲染 pg01.png…
#    逐页看图，重点：公式是否变形、表格是否折行、图题是否与图分页、页码起点

# 3) 引用一致性
#    正文引用按首次出现顺序连续编号；文献池与引用一一对应；无孤引用/无凑数条目

# 4) AI 味
python ../chinese-academic-paper-writing/tools/ai_detector.py 说明书.docx --mode course   # B 档
```

**⚠ AI 检测的已知误判**：`查重/AI 检测器`把「驱动、闭环」当 B 级空洞词计数，但工科说明书里"液压驱动""驱动系统""闭环控制"是**专业术语**，按 `humanizer-academic.md §2.6` 属豁免情形。命中时逐条看语境再决定改不改，不要机械删词——把"液压驱动"改成别的说法才是错的。

**版式逐页自查清单**
- [ ] 公式全部是原生公式（点一下能进编辑态），无一张公式图片
- [ ] 公式编号右对齐、位置在右边距，不与正文挤在一起
- [ ] 表头无折行，长单元格无被挤成两行
- [ ] 图与图题同页；表跨页时表头重复
- [ ] 参考文献续行不缩进（知网样式），编号与条目顶格连续
- [ ] 目录页码与正文一致（更新域后复核）
- [ ] 正文页码从 1 开始，封面与目录不编页码

---

## 七、透明保险丝（不静默损失保真）

遇到下列情况**必须在交付说明里写出来**，不许悄悄略过：

| 情况 | 标注方式 |
|---|---|
| 公式为空对象 / 原稿占位 | 正文跳过，交付说明列"原稿第 N 个公式为空" |
| 原稿公式疑笔误 | 照原文保留，`note` 里标"原稿疑笔误，未擅改" |
| 原稿数据量纲存疑 | 照原文保留，交付说明列"待核对项" |
| 参考文献无法核实 | 保留但标"待核对"，不建议编造补全 |
| 图片分辨率不足 | 照用但在交付说明提示"建议替换为原始出图" |
| 模板本身有缺漏（如缺"五"） | 按用户确认的处理方式执行，并在交付说明记录 |

---

## 八、文件导航

| 文件 | 内容 |
|---|---|
| `SKILL.md` | 本文件：自检、三段式、公式链路、铁律 |
| `references/format-layout.md` | （已瘦身）表格字体要求 + 图题表题位置；其余版式按 Word 默认 |
| `references/formula-pipeline.md` | ★公式链路详解：docx 内部结构、OLE/MTEF、渲染参数、识别准则、LaTeX 写法约定 |
| `references/refs-and-citations.md` | 设计说明书的文献规范：类型标识、著录项、引用编号、联动域、常见错误 |
| `references/engineering-formula-format.md` | ★机械类公式/公差格式（继承对方技能同名文件的设计说明书适配版）：列式、式中逐行、公差、下标规则 |
| `references/report-structure.md` | 章节骨架：四章/多章结构、每章该写什么、模板缺章怎么办 |
| `references/old-doc-refactor.md` | 旧稿重构实录：决策树、删减尺度、锚定表做法、验收 |
| `references/calc-verification.md` | ★计算链校验：量纲口径、无法复算时的诚实写法、自检清单 |
| `tools/formula_grab.py` | 公式提取 + 高清渲染 + 图文锚定 + 截屏（CLI 双模式） |
| `tools/extract_formulas.py` | 识别结果合并 / 旧 formulas.json 恢复（防重复识别） |
| `tools/latex_omml.py` | LaTeX → OMML（Word 原生公式；**必须指定 Cambria Math**，否则数字变斜体） |
| `tools/calc_audit.py` | ★计算链校验：裸算式复算 / 公式代入校验 / 生成核对表 |
| `tools/md_to_docx.py` | 受控 Markdown → docx（原生公式 + 域联动；表格用默认网格样式） |

---

## 九、与 chinese-academic-paper-writing 的配合关系（重要）

`chinese-academic-paper-writing` 是**通用学术文档母技能**（本科论文/综述/课程报告），
`renew-designbook` 是**设计说明书专精子技能**。两者是配合关系，不是平行独立：

| 事项 | 用谁的 | 说明 |
|---|---|---|
| 三段式工作流（①询问→②工作→③复核） | 双方共用 | 本技能已继承其要素确认清单与铁律 |
| 版式 | 双方都不再硬约束：按 Word 默认或校发模板 |
| 机械公式列式 / 式中逐行 / 公差 / 下标规则 | 本技能 `engineering-formula-format.md` | 对方同名文件的适配版 |
| 文献著录（GB/T 7714-2025 / 类型标识 / 诚信红线） | 对方 `citation-refs.md` | 本技能 `refs-and-citations.md` 是适配摘要 |
| 去 AI 味（humanizer + ai_detector + 两档位） | 对方 | 本技能只写豁免规则（驱动/闭环=专业术语） |
| 查重自检（生成前降重 + 生成中标引 + 报告解读） | 对方 `plagiarism-workflow.md` | 设计说明书查重宽松，但方法通用 |
| 公式提取 / LaTeX→OMML / 计算链校验 / 旧稿重构 | **本技能独有** | 对方没有 |

**使用纪律**：
1. 做设计说明书任务时，**先加载对方技能的三段式与通用规范**，再叠加本技能的公式/计算/重构能力——不要只加载本技能。
2. 本技能**不重复实现**版式常量、AI 检测、查重、文献著录——一律调对方（保持口径一致，避免两套规范打架）。
3. 遇到"规范不确定"（摘要要不要、目录含不含摘要、标题黑体还是宋体），按对方技能的铁律**先问，不默认**。
