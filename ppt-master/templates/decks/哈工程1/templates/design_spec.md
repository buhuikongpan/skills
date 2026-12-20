---
deck_id: 哈工程1
kind: deck
category: scenario
summary: 高校本科/硕士毕业答辩与开题、中期检查等学术汇报，用五段式答辩结构讲清课题背景、意义、现状、内容与周期计划；采用深蓝学术底色与校徽品牌页眉。
keywords: [毕业答辩, 开题报告, 学术汇报, 课题背景, 周期计划]
primary_color: "#004EA2"
canvas_format: ppt169
canvas_width: 1280
canvas_height: 720
canvas_viewbox: "0 0 1280 720"
source_canvas_width: 1280
source_canvas_height: 720
source_viewbox: "0 0 1280 720"
replication_mode: standard
native_structure_mode: structured
page_count: 12
placeholders:
  01_cover: ["{{TITLE}}", "{{ADVISOR}}", "{{PRESENTER}}", "{{STUDENT_ID}}", "{{MAJOR}}"]
  02_toc: ["{{TOC_ITEM_1}}", "{{TOC_ITEM_2}}", "{{TOC_ITEM_3}}", "{{TOC_ITEM_4}}", "{{TOC_ITEM_5}}"]
  03_chapter: ["{{CHAPTER_NUM}}", "{{CHAPTER_TITLE}}"]
  04_content_paragraph: ["{{PAGE_TITLE}}", "{{BODY_1}}", "{{BODY_2}}"]
  05_content_two_block: ["{{PAGE_TITLE}}", "{{POINT_1}}", "{{POINT_2}}"]
  06_content_compare: ["{{PAGE_TITLE}}", "{{GROUP_A_LABEL}}", "{{GROUP_B_LABEL}}", "{{SUBJECT_1_NAME}}", "{{SUBJECT_1_DESC}}", "{{SUBJECT_2_NAME}}", "{{SUBJECT_2_DESC}}"]
  07_content_rows: ["{{PAGE_TITLE}}", "{{GROUP_LABEL}}", "{{ROW_1_LABEL}}", "{{ROW_1_CAPTION}}", "{{ROW_2_LABEL}}", "{{ROW_2_CAPTION}}", "{{ROW_3_LABEL}}", "{{ROW_3_CAPTION}}"]
  08_content_figure_text: ["{{PAGE_TITLE}}", "{{ITEM_1_TITLE}}", "{{ITEM_1_BODY}}", "{{ITEM_2_TITLE}}", "{{ITEM_2_BODY}}", "{{ITEM_3_TITLE}}", "{{ITEM_3_BODY}}"]
  09_content_figure_wide: ["{{PAGE_TITLE}}", "{{FIGURE_CAPTION}}"]
  10_content_figure_chart: ["{{PAGE_TITLE}}", "{{CHART_CAPTION}}"]
  11_content_timeline: ["{{PAGE_TITLE}}", "{{WEEK_1}}", "{{WEEK_2}}", "{{WEEK_3}}", "{{WEEK_4}}", "{{WEEK_5}}", "{{WEEK_6}}", "{{WEEK_7}}", "{{MILESTONE_1}}", "{{MILESTONE_2}}", "{{MILESTONE_3}}", "{{MILESTONE_4}}", "{{MILESTONE_5}}", "{{MILESTONE_6}}", "{{MILESTONE_7}}"]
  12_closing: ["{{THANK_YOU}}"]
---

# 哈工程1 — Design Specification

## I. Template Overview

| Application context | Definition |
| --- | --- |
| Recurring presentation family | 本科/硕士毕业答辩、开题报告、中期检查、结题验收等需要按「背景—意义—现状—内容—计划」推进的学术汇报 |
| Intended audiences and outcomes | 面向答辩委员会与指导教师；让评审在 10—15 分钟内抓住课题的立题逻辑、技术路线与工作量，并形成通过/修改判断 |
| Delivery and reading assumptions | 以现场讲演为主、会后归档为辅；页面需要承载可独立阅读的证据（图、表、参数），不能只靠口头补充 |
| Representative narrative/page roles | 封面、目录、章节过渡、七类正文承载页与结束页；具体选页、重复次数与内容处理由当前项目的 Strategist 决定 |

- 视觉基调为白色页面 + 深蓝结构场（#004EA2）+ 青色强调（#3494BA/#58B6C0），学术、克制、可投影辨认。
- 结构上分为两个 Master 家族：**Thesis Defense Brand** 服务封面、章节页与结束页（白色页面 + 深蓝色块 + 校徽横幅），**Thesis Defense Content** 服务目录与全部正文页（白色页眉 + 五段式导航条 + 标题区）。两者按视觉体系分工，不是按单个 Layout 拆出的重复 Master。
- 五段式导航（课题背景 / 研究意义 / 研究现状 / 课题内容 / 周期计划）是本模板的骨架：导航条固定在 Content Master 上，正文页只声明「当前所在段落」，通过蓝色高亮块表达位置。

## II. Color Scheme

| Role | Color | Application |
| --- | --- | --- |
| Deep academic blue | #004EA2 | 封面色块、章节场、导航高亮、页标题与编组胶囊 |
| Structure blue | #3494BA | 页眉分隔线、标题下划、时间轴主轨、分类标签 |
| Teal accent | #58B6C0 | 时间轴改道段与交替节点 |
| Chart blue | #0070C0 | 正文内小标题（图左文右、双栏要点） |
| Page background | #F2F2F2 | 页面底色，标题与深蓝色块之间的留白 |
| Pure white | #FFFFFF | 页眉、节点白底、反白文字 |
| Body ink | #000000 / #1A1A1A | 正文段落 |
| Muted gray | #808080 / #6B7280 | 未选中导航项、图注、说明文字 |
| Divider gray | #D9D9D9 | 段落分隔线 |

## III. Typography

| Role | Font stack | Application |
| --- | --- | --- |
| Chinese display | `"Microsoft YaHei", "PingFang SC", Arial, sans-serif` | 封面主标题、章节标题、结束语、页标题、编组胶囊 |
| Chinese body | `"Microsoft YaHei", "PingFang SC", Arial, sans-serif` | 正文段落、目录项、图注与时间轴说明 |
| Latin label | `"Microsoft YaHei", "PingFang SC", Arial, sans-serif` | CONTENTS、Part.、05 等编号 |

字号梯度：封面主标题 58.67 / 结束语 88 / 章节标题 53.33 / 页标题 42.67 / 编组胶囊与要点小标题 26.67—42.67 / 正文 21.33—24 / 图注与时间轴 16—20。字体栈只用系统字体，Windows 落到微软雅黑，macOS 回退苹方，不依赖额外安装。

## IV. Signature Design Elements

- **白色页眉 + 校徽 + 五段式导航**：Content Master 承载页眉白底、页眉阴影、校徽、三条青色分隔线与五个灰色导航标签；每个正文 Layout 只补一块蓝色高亮方块与该段落的白色文字，位置即页码。
- **标题区**：页标题左对齐深蓝 42.67 加粗，下压一条 72×5 的青色短划，作为正文区的起点信号。
- **深蓝色场**：封面与结束页用 300 高的深蓝色横场承载主文案，章节页用上方 392 高的深蓝色场 + 六边形 Part 徽标，徽标横跨蓝白交界，交代「进第 N 章」。
- **六边形章节徽标**：白色外框 + 深蓝内芯 + "Part." 小字 + 编号大字，是章节页唯一允许的强图形。
- **编号语汇**：目录用 01—05 圆角编号块 + 胶囊；正文用 ①②（段落页）、A./B.（双块页）、白色描边圆形序号（时间轴），三套编号都属于同一「学术编号」语系。
- **内容承载区**：图片、图表一律走边界完整的 `picture` / `chart` 占位槽，图上不画提示虚线；作者按槽位边界放进真实素材。
- 所有正文字块左对齐；只有深蓝色场内（封面主标题、章节标题、结束语）与目录胶囊内部居中。

## V. Page Roster

| File | Master | Layout key | PowerPoint picker name | Visual character | Reusable slots |
| --- | --- | --- | --- | --- | --- |
| `01_cover.svg` | Thesis Defense Brand | cover | Cover | 校徽居中 + 深蓝横场承载标题与导师，下方三行答辩人信息 | 标题、指导教师、答辩人、学号、专业 |
| `02_toc.svg` | Thesis Defense Brand | agenda | Agenda | 左侧蓝色大圆承载「目录 CONTENTS」，右侧五组编号+胶囊 | 五个目录项 |
| `03_chapter.svg` | Thesis Defense Brand | section | Section Header | 上方深蓝场 + 校徽，六边形 Part 徽标骑在分界线上 | 章节编号、章节标题 |
| `04_content_paragraph.svg` | Thesis Defense Content | paragraph | Two Paragraphs | ①②两段式论述，中间灰色分隔线 | 页标题、两段正文 |
| `05_content_two_block.svg` | Thesis Defense Content | two-block | Two Labeled Blocks | A./B. 圆形标签 + 右侧整段要点，上下两组 | 页标题、两个要点 |
| `06_content_compare.svg` | Thesis Defense Content | compare | Two Column Compare | 双列对比：蓝色分类条 + 图片 + 名称 + 说明 | 页标题、两组分类标签、两组图与说明 |
| `07_content_rows.svg` | Thesis Defense Content | rows | Three Row List | 分类标签 + 三行「名称胶囊 + 图片 + 说明」 | 页标题、分类标签、三组名称/说明 |
| `08_content_figure_text.svg` | Thesis Defense Content | figure-text | Figure Left Text Right | 左侧上下两张图，右侧三组小标题 + 正文 | 页标题、三组小标题与正文 |
| `09_content_figure_wide.svg` | Thesis Defense Content | figure-wide | Full Width Figure | 整幅框架图占据正文区，底部一行图注 | 页标题、图注 |
| `10_content_figure_chart.svg` | Thesis Defense Content | figure-chart | Figure And Chart | 左图右环图，用数据支撑方案 | 页标题、图表说明 |
| `11_content_timeline.svg` | Thesis Defense Content | timeline | Milestone Timeline | 蛇形轨道 + 七个白底描边节点，周次与说明交替上下 | 页标题、七组周次与里程碑 |
| `12_closing.svg` | Thesis Defense Brand | closing | Closing | 彩色校徽 + 深蓝横场承载致谢语 | 结束语 |

## VI. Assets

| File | Intended usage |
| --- | --- |
| logo_cover.png | 封面校徽校名横版（444×118 落位） |
| logo_banner.png | 章节页校徽校名白色横幅（577×148 落位，用于深蓝场） |
| logo_toc.png | 目录页左下角校徽（228×61 落位） |
| logo_header.png | 正文页页眉校徽（207×55 落位） |

封面与结束页使用彩色校徽；章节页因底色为深蓝，使用白色横幅版。替换学校时只需按相同文件名覆盖 `images/` 下四个 PNG，其余版式不动。

四个文件是同一校徽标识的四档分辨率版本，按落位尺寸分别使用，避免放大失真。使用其他学校时，用同名同比例的图片整体替换即可，Layout 无需改动。

图片占位槽（`picture`）内置透明 1px 载体，导出前必须替换为真实素材；正文页的图片区不放提示性占位文字。

## VII. Placeholder Overrides

- 封面把「指导教师」记为 `{{ADVISOR}}`、答辩人记为 `{{PRESENTER}}`，而不是通用 `{{AUTHOR}}`：答辩场景下这两者是不同角色，合并会导致填错。
- 目录使用 `{{TOC_ITEM_1}}`—`{{TOC_ITEM_5}}` 的索引式契约，与页眉五个导航标签一一对应；若项目改用别的段落划分，需同时改 Content Master 的导航文字。
- 正文页不设 `{{PAGE_NUM}}` 与 `{{SOURCE}}`：答辩讲演以口头指代为主，源页也无页码；需要页码时在 Content Master 右上角按需补一个 folio 槽。
