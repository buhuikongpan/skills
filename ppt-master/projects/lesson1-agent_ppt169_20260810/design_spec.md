<!-- ppt-master-schema: design-spec/v1 -->
# lesson1-agent - Design Spec

## I. Project Information

| Item | Value |
| --- | --- |
| Project Name | lesson1-agent |
| Canvas Format | PPT 16:9 (1280×720) |
| Page Count | 12 |
| Primary Language | zh-CN |
| Target Audience | 完全零基础的 AI 新手（萌新）：用过豆包、DeepSeek 等聊天 AI，但没接触过智能体，对技术名词有畏惧感，需要通俗比喻讲解 |
| Communication Intent | 教学启蒙：向零基础观众讲清楚"什么是智能体（Agent）"，祛除神秘感；先建立"智能体 = 会聊天的 AI（大脑）+ 工具（手脚）"的底层认知，为后续实操环节铺垫 |
| Desired Audience Outcome | 学员听完能用大白话向别人解释"智能体和聊天 AI 的区别"，能说出智能体的核心特征是"有工具、能执行"，并对接下来的实操不再害怕 |
| Core Message / Ask / Action | 智能体 = 大模型（大脑）+ 工具（手脚）；聊天 AI 只是"只会说话的植物人"，智能体能真正执行动作、产出文件 |
| Delivery Context | 主要为有演讲人（小小磐）的视频讲解，配合实操视频演示；次要为学员课后回顾的课程资料 |
| Artifact Afterlife | 系列课第一节的存档与复习资料，版式风格将延续到后续各节，保持全系列统一 |
| Reading Mode | balanced |
| Content Strategy | balanced default（源为已定稿的课件内容，结构按源 1:1 保留 12 页，表达做演示化精炼） |
| Design Style | 方向 A：亲和教学风（custom：soft-rounded 为主 + editorial 细规则点缀） |
| Formula Policy | text-only |
| AI Image Acquisition Path | not applicable（用户明确不使用 AI 生图） |
| Generation Mode | continuous |
| Spec Refinement | disabled |
| Speaker Notes | disabled — 用户显式选择关闭 |
| Custom Animations | disabled — 工作流默认 |
| Narration Audio | disabled — 工作流默认 |
| Created Date | 2026-08-10 |

## II. Canvas Specification

| Property | Value |
| --- | --- |
| Format | ppt169 |
| Dimensions | 1280 × 720 |
| viewBox | `0 0 1280 720` |
| Margins | 40px 外缘安全边距（左右 48px，上下 40px） |
| Content Area | 1184 × 640（含页脚安全区） |

## III. Visual Theme

### Theme Style

- **Mode**: custom
- **Mode References**: instructional
- **Mode Behavior**: 以 instructional 为骨架做概念拆解：先用"植物人"比喻立住聊天 AI 的本质（P04-P05），再亮出"有工具"这个核心差异（P06），接着拆解"派"的四个工具（P07-P08），破除"豆包也能读写"的疑问（P09-P10），最后总结祛魅（P11）并为实操过渡（P12）。每页一问一答一比喻，先给结论再解释；标题用直白的判断句或问句。
- **Visual style**: custom
- **Visual Style References**: soft-rounded, editorial
- **Visual Style Behavior**: 以 soft-rounded 为主：圆角卡片（16px 圆角）、温和浅色分层、轻投影、大留白；配 editorial 的细规则线与编号做证据/重点层次；装饰克制，只用于标记比喻、公式与重点；整体亲切、干净、耐看，适合系列课长期统一。
- **Theme**: 亲和教学风：暖白底 + 圆角卡片 + 蓝主色 + 橙点缀，像一节干净亲切的培训课
- **Tone**: 通俗、轻松、有画面感（"植物人""记录本""脑机接口"比喻），对新手的无知保持善意

### Color Scheme

| Role | HEX | Purpose |
| --- | --- | --- |
| Background | #FFFFFF | 页面主底 |
| Secondary background | #F2F6FB | 卡片/分区浅底、强调块底 |
| Primary | #2456A6 | 标题、主要文字强调、按钮、导航 |
| Accent | #F59E0B | 比喻标签、公式高亮、注意点、占位框提示 |
| Secondary accent | #5B8DEF | 次级强调（工具图标、对比右栏）、链接 |
| Body text | #1F2937 | 正文、卡片文字 |

附加中性角色（页面局部派生，不入锁）：占位框红 #E11D48（用户指定的"标红占位"）、成功绿 #16A34A（对比右栏辅助）。

## IV. Typography System

### Font Plan

| Role | Character (Reference) | Primary | English if non-English | Fallback tail |
| --- | --- | --- | --- | --- |
| Title | 粗黑体、现代、醒目 | Microsoft YaHei | Arial | sans-serif |
| Body | 常规黑体、清晰、亲民 | Microsoft YaHei | Arial | sans-serif |

- **Title stack**: "Microsoft YaHei", "Arial", sans-serif
- **Body stack**: "Microsoft YaHei", "Arial", sans-serif

### Font Size Hierarchy

| Purpose | Anchor Size (px) |
| --- | ---: |
| Body | 24 |
| Title | 42 |
| Subtitle | 32 |
| Annotation | 18 |

（页面内还会用到：Lead 引导句 30、FootNote/页码 16、占位框提示文字 18——均属派生角色，随页面上下文取整。）

## V. Layout Principles

### Page Structure

- **Header area**: 页眉左侧固定课程名"AI Agent 新手实践课 · 第一讲"小字标签（18px，灰色）；右侧节次徽章。
- **Content area**: 一页一主题；主标题 42px 顶部；内容区以圆角卡片、左右分栏、2×2 网格、中央公式等形式组织；卡片圆角 16px、浅底 #F2F6FB、轻投影。
- **Footer area**: 页脚左"演讲人：小小磐"，右页码（16px，灰色），全系列统一。

### Spacing Specification

| Element | Current Project |
| --- | --- |
| Safe margin | 左右 48px，上下 40px |
| Content block gap | 24px |
| Icon-text gap | 12px |

## VI. Icon Usage Specification

- **Primary bundled library**: tabler-outline
- **Stroke Width**: 2

| Icon Path | Suitable Scenarios |
| --- | --- |
| tabler-outline/brain | 大模型/大脑、智能体公式左侧 |
| tabler-outline/tool | 工具、智能体"有工具"概念 |
| tabler-outline/hand-stop 或 tool | "手脚"意象 |
| tabler-outline/write | 写代码、Write 工具 |
| tabler-outline/book 或 file-text | 读文件、Read 工具 |
| tabler-outline/edit | 修改、Edit 工具 |
| tabler-outline/terminal 或 command | Bash 终端命令 |
| tabler-outline/message-chatbot 或 message | 聊天 AI、植物人对话 |
| tabler-outline/copy | 复制、记录本 |
| tabler-outline/file-word 或 file | 产出 Word/PDF/PPT 文件 |
| tabler-outline/robot 或 device-desktop | 智能体 |
| tabler-outline/bulb | 提示/预告 |
| tabler-outline/question-mark 或 help | 疑问、破除疑问 |
| tabler-outline/arrow-right | 流程箭头、公式连接 |
| tabler-outline/alert-triangle | 注意、防坑提示 |
| tabler-outline/circle-check | 完成、智能体侧要点 |

（讲稿中的内容性 emoji 保留：🧟 植物人、🧟→🤖 觉醒、✍️📖✏️💻 工具、💡 预告等，它们属于内容修辞而非图标装饰。）

## VII. Visualization Reference List

| Page | Family | Template | Usage |
| --- | --- | --- | --- |

（无数据图表/表格，省略。）

## VIII. Image Resource List

| Filename | Dimensions | Ratio | Purpose | Type | Layout pattern | Crop Policy | Acquire Via | Status | Reference | text_policy | page_role |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| cover_hero.png | 待定 | 16:9 | 封面主视觉 | Illustration/Photo | `#P1-01 右侧主视觉区 5:5 分栏，占位框居中，圆角卡片底` | adaptive | placeholder | Placeholder | AI 智能体主题主视觉：机器人/数字助手形象，亲和可爱、圆润线条，符合零基础教学氛围；画面右侧留 1/3 安静区便于叠标题文字 | none | local |
| plant_person.png | 待定 | 4:3 | 植物人比喻插画 | Illustration | `#P2-01 左图右文 4:6 分栏，占位框在左栏` | adaptive | placeholder | Placeholder | 幽默风格"植物人"插画：一个躺在床上/轮椅上、戴呼吸面罩但头顶气泡对话框的"植物人"形象，线条简洁、暖色调，解释"只会说话不会动" | none | local |

两行均为 **Status: Placeholder**：导出以红色虚线占位框 + 红色文字标注呈现（用户明确要求"在 PPT 内标红"）。用户找到素材后提供，再替换占位框。页面其余设计完全不依赖这两张图。

## IX. Content Outline

### Part 1: 开场

#### Slide 01 - 封面

- **Audience move**: 好奇路过 → 知道这是一门讲 AI 智能体的课，想听下去
- **Layout**: 左信息区右视觉区：左侧课程名、节次、主标题、副标题、演讲人；右侧红色占位框（封面主视觉）；底部细规则线 + 系列标识
- **Title**: 什么是智能体（Agent）？
- **Core message**: 会聊天的 AI 和会干活的 AI，差在哪？
- **Content**:
  - 顶部小字：AI Agent 新手实践课
  - 节次：第一讲
  - 主标题：什么是智能体（Agent）？
  - 副标题：会聊天的 AI 和会干活的 AI，差在哪？
  - 底部：演讲人：小小磐
  - 右侧占位框标注：【素材位】封面主视觉：AI 智能体主题插画（待提供）
- **Images**: cover_hero.png（右侧占位框）
- **Cover impact**: 以"🧟 植物人 → 🤖 智能体"的对比钩子开场——聊天 AI 是"只会说话的植物人"，智能体是"长出工具手脚的觉醒者"；推荐封面右侧主视觉呼应这个对比

#### Slide 02 - 本讲目标

- **Audience move**: 不知道这节课干嘛 → 明确"给 Agent 祛魅 + 学会区分"
- **Layout**: 顶部标题 + 一句引导 + 三张圆角卡片横排（①②③）
- **Title**: 本讲目标
- **Core message**: 给 Agent 祛魅——它没有想象中那么神秘
- **Content**:
  - 引导句：给 Agent「祛魅」——它没有想象中那么神秘
  - 卡片① 智能体是什么
  - 卡片② 它和聊天 AI 有什么区别
  - 卡片③ 凭什么它能「干活」
- **page_rhythm**: dense

#### Slide 03 - 先问你一个问题

- **Audience move**: 无感 → 意识到"我天天用 AI，但可能还没用过智能体"
- **Layout**: 中央聚焦：标题 + 两行正文 + 两个问题编号；留白偏多，制造"停顿感"
- **Title**: 先问你一个问题
- **Core message**: 你天天在用 AI，但"智能体"你用过吗？
- **Content**:
  - 引导：你其实天天在用 AI
  - 正文：豆包、DeepSeek……这些 AI 手机 App 你大概率用过
  - 转折：但「智能体（Agent）」呢？用过的人其实还不多
  - 问题① 智能体到底是什么
  - 问题② 它和聊天 AI 差在哪里
- **page_rhythm**: breathing

#### Slide 04 - 聊天 AI 的本质：一个"植物人"

- **Audience move**: 觉得 AI 很神 → 接受"聊天 AI 只是会说话的脑子，没有手脚"
- **Layout**: 左图右文 4:6 分栏：左侧红色占位框（植物人插画）+ 卡片；右侧标题与要点
- **Title**: 我们现在用的 AI 聊天工具，本质是什么？
- **Core message**: 一个大模型，一个"会聊天的脑子"——但不会执行
- **Content**:
  - 一句话概括：一个大模型，一个"会聊天的脑子"
  - 能做到：理解你说的话 → 返回你想要的内容
  - 做不到：执行——没有手脚，不会做事
  - 🧟 比喻（橙色标签卡）：一个只会和你聊天的「植物人」
  - 底部小注：记住这个比喻，后面全靠它理解智能体
- **Images**: plant_person.png（左侧占位框）
- **page_rhythm**: dense

#### Slide 05 - 聊天框，其实是一本「记录本」

- **Audience move**: 理解"植物人" → 明白聊天框只是记录它说的话
- **Layout**: 中央单卡片 + 左右两小注；简洁
- **Title**: 聊天框，其实是一本「记录本」
- **Core message**: AI 说的话被记下来，我们能做的只是复制走
- **Content**:
  - AI 说的话，靠聊天框这本"记录本"存下来
  - 我们能做的：把它的回答复制走，自己拿去用
  - 这就是现在大部分人用 AI 的方式——记录、复制、粘贴
- **page_rhythm**: breathing

### Part 2: 核心差异

#### Slide 06 - 智能体最大的不同：有工具

- **Audience move**: 只知道"智能体=AI" → 锁定"有工具"这个唯一关键差异
- **Layout**: 公式页：左"聊天 AI"卡（灰）+ 右"智能体"卡（蓝）+ 中间大号"+"与"="；公式卡片圆角、轻投影
- **Title**: 智能体和聊天 AI，最大的不同是什么？
- **Core message**: 一句话：智能体「有工具」
- **Content**:
  - 聊天 AI：只能回答（植物人，只说不做）
  - 智能体：能回答，还能执行命令、执行动作（植物人长出了手脚）
  - 公式（大号，橙色高亮）：智能体 = 会聊天的 AI（大脑） + 工具（手脚）
- **Native shape suggestion**: 公式两边的圆角卡片用标准圆角矩形表达；"+"与"="用大号文本
- **page_rhythm**: anchor

#### Slide 07 - 看一个极简的智能体：「派（Pi）」

- **Audience move**: 抽象概念 → 具体看到 4 个工具长什么样
- **Layout**: 2×2 工具卡片网格（每卡：图标 + 名称 + 说明）+ 底部总结条
- **Title**: 看一个极简的智能体：「派（Pi）」
- **Core message**: 为什么拿它举例？因为它极简，只有 4 个工具，最好讲
- **Content**:
  - 引导：为什么拿它举例？因为它极简，只有 4 个工具，最好讲
  - 卡片① ✍️ Write（写）：写东西、写代码
  - 卡片② 📖 Read（读）：读文件
  - 卡片③ ✏️ Edit（编辑）：修改文件
  - 卡片④ 💻 Bash（终端命令）：执行命令
  - 底部总结条：这 4 个工具，就是它全部的"手脚"
- **page_rhythm**: dense

#### Slide 08 - 重点讲讲 Bash（终端命令）

- **Audience move**: 认识工具 → 明白 Bash 是"动手"的关键，AI 用命令代替鼠标
- **Layout**: 上下结构：标题 + 左右对比两栏（"人怎么删" vs "AI 怎么删"）+ 底部结论条
- **Title**: 重点讲讲 Bash（终端命令）
- **Core message**: 它是智能体"动手"的关键
- **Content**:
  - 引导：它是智能体"动手"的关键
  - 左栏（灰卡）：人怎么删一个文件——眼睛瞄准 → 鼠标拖进回收站（靠眼睛 + 手）
  - 右栏（蓝卡）：AI 怎么删——不用"眼睛"，知道文件地址 + 一条删除命令 = 完成
  - 补充：下载、删除、移动……计算机世界里的操作，都有对应的命令
  - 结论条：→ 这就是 AI 的"手脚"——只不过活在计算机世界里；命令，是很强大的
- **page_rhythm**: dense

#### Slide 09 - 破除疑问：豆包好像也能读写？

- **Audience move**: 觉得"豆包也能做" → 明白"说出来的 ≠ 真产出的"
- **Layout**: 问答式：上"疑问"卡 + 下"解答"卡；中间转折箭头
- **Title**: 你可能会问：豆包好像也能读文件、写代码？
- **Core message**: 它只是把结果"说"在聊天框里——说了 ≠ 真产出
- **Content**:
  - 疑问卡：没错，聊天 AI 也能 read / write / edit
  - 解答卡：但注意——它只把结果「说」在聊天框里；聊天框 = 记录本：AI 说了 ≠ 真产出了
  - 🧟 比喻升级（橙色标签）：植物人说得再热闹，也变不出真东西
- **page_rhythm**: breathing

#### Slide 10 - 真正的区别：能不能产出「文件」

- **Audience move**: 还在犹豫 → 看清"一个给你文件，一个只给一段话"
- **Layout**: 左右对比两栏（智能体蓝卡 vs 聊天 AI 灰卡）+ 底部结论 + 预告条
- **Title**: 真正的区别：能不能产出「文件」
- **Core message**: 你要的是文件本身，不是一段可以复制的文字
- **Content**:
  - 左栏（蓝卡）：有工具（如 Bash）的智能体——能直接帮你生成 Word、PDF、PPT 这类真实文件
  - 右栏（灰卡）：聊天 AI——给你一段话，然后……没有了
  - 结论条：→ 你要的是文件本身，不是一段可以复制的文字
  - 💡 预告条（橙色）：用智能体生成的 PPT，会比聊天 AI 生成的好得多（后面讲）
- **page_rhythm**: dense

### Part 3: 收束

#### Slide 11 - 总结：给 Agent 祛魅

- **Audience move**: 概念满满 → 一句话收进脑子里："壳 + 工具包"
- **Layout**: 三个收束卡片纵向/并列 + 底部金句条
- **Title**: 总结：给 Agent 祛魅
- **Core message**: Agent 就是"壳 + 工具包"，没想象中高大上
- **Content**:
  - 卡①：Agent 没有想象中高大上——本质就是一个"壳"：一套能驾驭大模型的工具包
  - 卡②：🧟→🤖 最终比喻——植物人植入「脑机接口」，获得手脚，可以操控外界
  - 金句条（大号、橙色）：一句话记住：智能体 = 大模型（大脑） + 工具（手脚）
- **page_rhythm**: anchor

#### Slide 12 - 接下来：动手实操

- **Audience move**: 懂了概念 → 想动手，对接下来的实操有预期
- **Layout**: 标题 + 三步横向流程（①②③ 圆角步骤卡 + 箭头）+ 底部温馨提示条
- **Title**: 接下来：动手实操
- **Core message**: 刚才讲"是什么"，接下来"怎么用"
- **Content**:
  - 引导：刚才讲的是"是什么"，接下来是"怎么用"
  - 步骤① 下载 reasonix（开源，官网直接下载）
  - 步骤② 申请 API Key，配置大模型
  - 步骤③ 完成，你就拥有了自己的第一个智能体
  - 温馨提示条（橙色）：遇到问题别慌，跟着演示一步步来
- **page_rhythm**: dense

## X. Speaker Notes Requirements

- **Generation**: disabled
