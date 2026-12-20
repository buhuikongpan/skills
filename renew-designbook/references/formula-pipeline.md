# 公式链路详解（formula-pipeline）

> 本文件解释「为什么这么做」，以及每一步的判据。工具实现见 `tools/formula_grab.py`、`tools/latex_omml.py`。
> 核心结论：**公式必须矢量提取，且必须与正文锚定**。截屏是兜底，不是主路径。

---

## 一、docx 里的公式到底长什么样

Word / WPS 插入的公式有两类落地方式：

### 1.1 老式公式（MathType / 公式编辑器 3.0）—— 最常见的旧说明书形态

```xml
<w:object>
  <v:shape style="height:34pt;width:101pt;" o:ole="t">
    <v:imagedata r:id="rId13"/>          <!-- 矢量预览图 WMF/EMF -->
  </v:shape>
  <o:OLEObject ProgID="Equation.3" r:id="rId12"/>   <!-- 可编辑源 -->
</w:object>
```

三层信息：

| 层 | 位置 | 用途 |
|---|---|---|
| 排版尺寸 | `v:shape style="width:101pt;height:34pt"` | **渲染精度的依据**，按它放大才对 |
| 矢量预览图 | `word/media/imageNN.wmf` | 看得见的内容，高清渲染的源头 |
| OLE 源 | `word/embeddings/oleObjectNN.bin` → `Equation Native` 流 | MTEF 二进制，可粗提字符 |

> 为什么 OLE 里的 MTEF 不作依据：MTEF v3 是 MathType 私有格式，编码密集、变体多，完整解码器成本高且易错。可靠做法是**看图识别**，用 MTEF 字符袋做**交叉提示**（例如图上认不清是 `l` 还是 `1`，字符袋里有 `N l` 就能定）。

### 1.2 现代公式（Word 2010+ 原生）

公式直接以 `<m:oMath>` 写在 `document.xml` 里，没有 OLE、没有预览图。这种直接解析 XML 即可拿到结构化内容，不需要识别。

### 1.3 判别代码

```python
for obj in p.iter(W + "object"):          # 老式：公式或嵌图
    ole = obj.find(".//" + O + "OLEObject")
    img = obj.find(".//" + V + "imagedata")
for dr in p.iter(W + "drawing"):          # 现代：DrawingML 图形/图片
    blip = dr.find(".//{...drawingml}blip")
for om in p.iter(M + "oMath"):            # 现代：原生公式
    ...
```

**公式 vs 插图的判别**：段落里有 `OLEObject` 且 `ProgID` 形如 `Equation.*` / `Equation.3` / `Equation.DSMT4` → 公式；否则是工程插图。

---

## 二、渲染：为什么必须按 pt 尺寸放大

WMF 是**矢量**，本身没有"分辨率"。渲染质量取决于目标像素尺寸。

- 公式的排版尺寸是 `101pt × 34pt`（约 3.56cm × 1.2cm）
- 96dpi 下 = 135px × 45px，太糊
- `--scale 8` → 96×8 dpi ≈ 768dpi → 1080px × 363px，笔画清晰可辨

```python
w_px = pt * 96.0 / 72.0 * scale
```

渲染要点：
1. 用 **GDI+ `System.Drawing.Imaging.Metafile`** 渲染（Windows 上最稳，能正确解释 WMF 记录）
2. 目标画布**白底**，否则透明区域转 PDF 会变黑
3. `SmoothingMode/InterpolationMode = HighQuality`、`TextRenderingHint = AntiAliasGridFit`
4. **务必在英文临时目录渲染**：PowerShell 与 GDI+ 对中文路径不稳（实测 `Save` 静默失败）。做法是解压到 `%TEMP%\fgrab_xxx\`，渲染完再让 Python 拷回项目目录

> PIL 自带的 WMF 支持不可靠（把 608×608 的 WMF 读成 19×19），别用。

---

## 三、图文锚定：字段设计与判定规则

### 3.1 标题识别（不依赖样式名）

Word 导出的段落样式编号各家不同（WPS 是 `5`、`9`，Word 是 `Heading1`），不可靠。改用**文本形态**判定：

```python
RE_HEADING = re.compile(r"^\s*(\d+(?:\.\d+){0,3})\s+(\S.{0,38})$")
# 附加约束：段落 ≤46 字，且不以 。，； 结尾
```

- `2.6.2  工业机器人常用的传动机构形式` → 三级标题
- `2.1  机械手的总体设计` → 二级标题
- 正文里 `2.1 节的方案` 这类短句会被误判 → 靠"不以句号逗号结尾"+"长度上限"压住

### 3.2 块级公式 vs 行内公式

```python
rest = 段落文本去掉本公式占位符后，再去掉公式编号
display = "block" if rest == "" else "inline"
```

- `⟦f0002⟧                （2-1）` → 去掉后为空 → **block**
- `式中 ⟦f0003⟧ 为第⟦f0004⟧个齿轮…` → 还有文字 → **inline**

这个区分很重要：block 公式在正文里要居中 + 右对齐编号；inline 公式直接嵌进句子当符号用。

### 3.3 公式编号抽取

```python
RE_EQNO = re.compile(r"[（(]\s*(\d+)\s*[-－—]\s*(\d+)\s*[）)]")
```

原文可能用全角 `（）` 也可能半角 `()`，连字符可能是 `-` 或 `－` 或 `—`，都要吃。

### 3.4 占位符插回原位

拼段落文本时，遇到公式/图片元素就在原位插入 `⟦f0034⟧`，这样：

```
式中：⟦f0003⟧-----第⟦f0004⟧个齿轮所具有的转角误差；
```

一眼就能看出「哪两个公式出现在这句的什么位置」——这是"图文不脱钩"的具体实现。

---

## 四、识别准则（人读网格拼图时的判断方法）

### 4.1 批量读图，不逐张小图读

`--sheet 24 --cols 3` 生成 3×8 的网格拼图，每格左上角标 `f0034`。一张图能认 24 个公式，效率是逐张的 24 倍，且**同页公式上下文相关，识别一致性更好**（同一节的 `max` 写法不会前后不一）。

### 4.2 单位与符号不当公式

旧稿把 `mm`、`MPa`、`N·m`、`kg` 都做成了公式对象（一张说明书里能有 60 多个单位公式）。识别时统一处理：

| 原件 | 处理 |
|---|---|
| `mm` / `MPa` / `kg` / `L/min` | 正文直接写正体文字 |
| `9.81 m/s²` / `N·m` | 正文写文字，单位指数用上标或 `\mathrm{m/s^{2}}` |
| `φ6` / `φ8` | 保留为 `$\phi 6$`（管径规格，符号有意义） |

这样 193 个公式对象能压到 **40 个左右真正需要排版的公式**，正文清爽得多。

### 4.3 多字母变量的斜体规则

原图里 `GD`、`sf`、`max` 常常全斜体（MathType 默认），但排版规范要求函数名与下标正体：

| 原件 | 规范写法 |
|---|---|
| $max$ | `\max` → 正体 max |
| $F_{sf}$ | `F_{sf}` → F 斜体、sf 斜体（作变量下标） |
| $\mathrm{MPa}$ | 正体 |
| $GD_L^2$ | GD 斜体（整体是一个量） |

判据：**是运算符/函数名就正体，是变量/量符号就斜体**。`max`、`min`、`sin` 一律正体。

### 4.4 三种必须标注而不擅自处理的情形

1. **空公式对象**：宽 9pt、高 17pt 的空白图，是原稿遗留占位。识别结果记 `""`，`note` 写"空公式对象（原稿占位）"，正文跳过。
2. **原稿笔误**：同一份文档里 (3-23) 分母是 `T_P+T_L`，(3-29) 分母却是 `T_P-T_L`，后者显然是复制时漏改。**照原文录入 + 标注**，正文不改数据。
3. **量纲存疑**：`GD_l = mgD²` 左端是飞轮矩量纲、右端是力×长度²，差一个 g。同样照原文，交付说明列"待核对"。

---

## 五、LaTeX 书写约定（本技能统一口径）

```latex
% 分式：用 \frac，不要用 a/b 表示多层结构
F_{m}=\frac{G}{g}\cdot\frac{\Delta v}{\Delta t}

% 乘号：数乘与矢量乘一律 \cdot
F=F_{w}+F_{m}+F_{sf}+F_{f}+F_{b}

% 根号与定界符：\sqrt{} 与 \left( \right)
\delta\ge\frac{D}{2}\left(\sqrt{\frac{[\sigma]+0.4P_{y}}{[\sigma]-1.3P_{y}}}-1\right)

% 求和：上下限写全
\Delta\phi_{\max}=\sum_{i=1}^{n}\Delta\phi_{k}/i_{(kn)}

% 单位：正体，数字与单位之间 \, 分隔
9.81\,\mathrm{m/s^{2}}      \quad  3\,\mathrm{MPa}      \quad  \mathrm{N\cdot m^{2}}

% 希腊字母与常用符号
\Delta \phi \delta \sigma \pi \eta \mu        \le \ge \approx \times \cdot \pm \infty
```

**禁止**：把公式排成"图题式"（`图 2-1 公式`）、把编号写在公式内部、用制表位硬凑编号位置。编号靠段落制表位右对齐实现（见 `md_to_docx.py` 的 `tab_stops`）。

---

## 六、OMML 转换要点

`tools/latex_omml.py` 的输出目标：

```xml
<m:oMath>
  <m:f><m:num>…</m:num><m:den>…</m:den></m:f>          <!-- 分式 -->
  <m:rad><m:radPr><m:degHide m:val="1"/></m:radPr>…</m:rad>   <!-- 根号 -->
  <m:sSub><m:e>…</m:e><m:sub>…</m:sub></m:sSub>         <!-- 下标 -->
  <m:nary><m:naryPr><m:chr m:val="∑"/><m:limLoc m:val="undOvr"/></m:naryPr>
         <m:sub>…</m:sub><m:sup>…</m:sup><m:e>…</m:e></m:nary>   <!-- 求和 -->
  <m:d><m:dPr><m:begChr m:val="("/>…</m:dPr><m:e>…</m:e></m:d>   <!-- 定界 -->
  <m:r><m:rPr><m:sty m:val="p"/></m:rPr><m:t>max</m:t></m:r>     <!-- 正体 -->
</m:oMath>
```

三个坑：

1. **`m:nary` 的 `m:e` 不能空**。空的 `m:e` 会让 Word 在 ∑ 后面渲出一个多余的宽间隙。正确做法是把 ∑ 之后的所有兄弟节点整体塞进 `m:e`。
2. **`limLoc` 要设 `undOvr`**，否则求和上下限跑到右侧变成 `∑_{i=1}^{n}` 的行内样式。
3. **`m:sty val="p"` 是正体**（plain），不加就是默认斜体。函数名、单位必须加。

**自检**：转换后 grep 输出里有没有残留的反斜杠 `\`，有就说明有命令未收录。

---

## 七、验收：什么算做完了

| 检查 | 判据 |
|---|---|
| 数量守恒 | 正文原生公式数 ≥ 识别清单里应保留的公式数；单位符号已转文字 |
| 无图片公式 | docx 里搜不到公式图片（`word/media` 只剩工程插图） |
| 编号连续 | 每章公式编号从 1 递增，无跳号、无重号 |
| 符号正确 | 逐一比对核对表：下标、上下标位置、正斜体、括号匹配 |
| 渲染正常 | PDF 渲染逐页看：无空白公式、无变形、无溢出页边 |
| 可编辑 | 在 Word 里双击任一公式能进入编辑态 |


---

## 八、OMML 渲染的两个致命坑（实测踩过，必须避开）

### 8.1 不指定数学字体 → 数字与运算符变斜体

`<m:r>` 里只写 `<m:rPr/>` 时，Word 会用**文档默认西文字体**渲染，数字 `1` 与字母 `l`、
`0` 与 `O`、括号与运算符全部变成 Times New Roman 斜体。PDF 上实测：

- `k_2=1+a/g` 印成 `k₂ = l + a/g`
- `A_1` 印成 `A_l`
- `2.83	imes10^{3}` 印成 `2.83×lO³`
- 与正文的正体数字（`1.18 kN`、`314 mm²`）风格割裂

**修法**：每个 `m:r` 都带 `w:rPr` 指定数学字体：

```xml
<m:r>
  <m:rPr><m:sty m:val="p"/></m:rPr>                      <!-- 可选：正体 -->
  <w:rPr><w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math"
                   w:eastAsia="宋体"/></w:rPr>
  <m:t xml:space="preserve">2</m:t>
</m:r>
```

同时按数学排版惯例自动判定正体：**不含字母的串（数字、运算符、括号、标点）一律正体**；
含拉丁字母或希腊字母的按变量处理（斜体）。判定函数：

```python
def _auto_upright(text, forced):
    if forced:
        return True
    return not any(ch.isalpha() for ch in text)   # Δ、φ 是字母 → 保持斜体
```

### 8.2 行内公式的分式被自动缩尺

Word 把行内公式的分子/分母压到约 70%、上下标压到约 58%，`GD_M²`、`GD_L²` 会糊在一起。

**修法**：独立公式的字号比正文提一档（正文 12pt → 公式 14pt）。在 `w:rPr` 里加 `<w:sz w:val="28"/>`（半磅）。

不要用 `<m:oMathPara>` 换取"显示公式"的大尺寸——它会独占整行，使右侧的公式编号掉到下一行，
与"居中公式 + 右对齐编号"的制表位方案冲突。

### 8.3 其余 Word 2007 渲染局限（改不了，接受或换版本）

| 现象 | 说明 |
|---|---|
| `√` 与根号上横线之间有断口 | 2007 的根号字形缺陷，2010+ 已修 |
| `\left( 
ight)` 外层括号拉得过高 | 2007 的定界符高度算法问题 |
| `\cdot` 两侧无空隙（`G·f` 挤成 `G∙f`） | 2007 的间距处理；在 `\cdot` 前后补 `\,` 可略缓解 |
| `\sum` 后空隙过大 | `m:nary` 的 `m:e` 处理；把 ∑ 之后的兄弟节点整体塞进 `m:e` |

**交付时该做的**：在交付说明里注明「用 Word 2010 及以上版本打开，公式渲染更佳」。


---

## 七·补、从旧识别结果恢复（防止重复识别）

公式识别是整条链路里唯一需要"人/模型看图"的环节，重复做一次成本高。
如果旧稿改过、或要换一台机器重新生成，**不必重新识别**：

```bash
# 旧 formulas.json 是唯一幸存者时，直接恢复（无需重新读图）
python tools/extract_formulas.py --restore 旧formulas.json     --anchors 新grab/anchors.json --out formulas.json

# 全新识别时的合并工具
python tools/extract_formulas.py --anchors grab/anchors.json     --latex-json 识别.json --out formulas.json
```

要点：
- `--restore` 会把旧的 193 条识别结果原样带回，并把 `png` 路径重定向到新一次
  `extract` 的实际输出（重跑后图文件名变化也对得上）
- 恢复出的 formulas.json 与旧文件字段**完全一致**，可直接喂给 md_to_docx 与 calc_audit
- 识别字典支持 `{id: [latex, note]}` 与 `{id: {latex, note}}` 两种写法
- 工具会自动报出：空对象数（原稿占位，正文跳过）、识别缺失、识别多余
