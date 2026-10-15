<!-- ppt-master-schema: design-spec/v1 -->
# lesson2-agent - Design Spec

## I. Project Information

| Item | Value |
| --- | --- |
| Project Name | lesson2-agent |
| Canvas Format | PPT 16:9 (1280×720) |
| Page Count | 10 |
| Primary Language | zh-CN |
| Target Audience | 完全零基础的 AI 新手（萌新）：已看过第一讲，理解"agent = 工具 + 大脑"，对提示词只有模糊概念 |
| Communication Intent | 教学启蒙：讲清"系统提示词 vs 全局提示词"，让学员理解 AI 的"规矩"从哪来、怎么自定义；衔接第一讲概念，为后续记忆/工作流铺垫 |
| Desired Audience Outcome | 学员能分清系统提示词（软件自带、精简）和全局提示词（用户自定义、长期生效），能说出至少 2 条有用的全局提示词规则 |
| Core Message / Ask / Action | 系统提示词告诉 AI"你是谁"（软件自带、写得好 AI 才省钱）；全局提示词告诉 AI"守什么规矩"（你来定、长期生效） |
| Delivery Context | 主要为有演讲人（小小磐）的视频讲解，配合实操视频演示；次要为学员课后回顾的课程资料 |
| Artifact Afterlife | 系列课第二讲的存档与复习资料，版式风格与第一讲完全一致（按《AI Agent 新手实践课·课件风格规范.md》） |
| Reading Mode | balanced |
| Content Strategy | balanced（源为已定稿的第二讲课件 10 页结构，按源 1:1 保留，表达做演示化精炼） |
| Design Style | 亲和教学风（继承第一讲，严格按风格规范） |
| Formula Policy | text-only |
| AI Image Acquisition Path | not applicable（不使用 AI 生图） |
| Generation Mode | continuous |
| Spec Refinement | disabled |
| Speaker Notes | disabled — 延续第一讲用户选择 |
| Custom Animations | disabled — 工作流默认 |
| Narration Audio | disabled — 工作流默认 |
| Created Date | 2026-08-11 |

## II. Canvas Specification

| Property | Value |
| --- | --- |
| Format | ppt169 |
| Dimensions | 1280 × 720 |
| viewBox | `0 0 1280 720` |
| Margins | 左右 48px，上下 40px |
| Content Area | 1184 × 640 |

## III. Visual Theme

### Theme Style

- **Mode**: custom
- **Mode References**: instructional
- **Mode Behavior**: 概念拆解节奏：回顾第一讲疑问（P03）→ 提示词有三种（P04）→ 系统提示词（P05）→ 问题：系统提示词是自带的（P06）→ 全局提示词（P07）→ 更多技巧（P08）→ 总结（P09）→ 实操过渡（P10）。每页一问一答一比喻，先给结论再解释，标题用直白判断句或问句。
- **Visual style**: custom
- **Visual Style References**: soft-rounded, editorial
- **Visual Style Behavior**: 与第一讲完全一致：圆角卡片（16px）、温和浅色分层、轻投影、大留白；细规则线与编号做层次；装饰克制。严格按《风格规范.md》执行：顶部 8px 蓝条、页脚（课程名·演讲人·页码）、卡片配色、比喻标签（橙 FEF3C7 / 蓝 DBEAFE）。
- **Theme**: 亲和教学风（同第一讲）
- **Tone**: 通俗、轻松、有画面感（"自我介绍""立规矩""长期记忆"比喻）

### Color Scheme

| Role | HEX | Purpose |
| --- | --- | --- |
| Background | #FFFFFF | 页面主底 |
| Secondary background | #F2F6FB | 卡片/分区浅底 |
| Primary | #2456A6 | 标题强调、按钮、步骤圆点、蓝卡底 |
| Accent | #F59E0B | 比喻标签、公式符号、箭头、提示 |
| Secondary accent | #5B8DEF | 备用 |
| Body text | #1F2937 | 正文、卡片标题 |

派生色（按规范，页面局部使用）：深蓝文字 #1D4ED8、蓝卡底 #DBEAFE、蓝卡辅助 #1E40AF、橙底 #FEF3C7、橙文字 #B45309、浅灰 #6B7280、更浅灰 #9CA3AF、中性灰 #4B5563、分隔线 #E5E7EB、成功绿 #16A34A、占位红 #E11D48。

## IV. Typography System

### Font Plan

| Role | Character (Reference) | Primary | English if non-English | Fallback tail |
| --- | --- | --- | --- | --- |
| Title | 粗黑体、醒目 | Microsoft YaHei | Arial | sans-serif |
| Body | 常规黑体、清晰 | Microsoft YaHei | Arial | sans-serif |

- **Title stack**: "Microsoft YaHei", "Arial", sans-serif
- **Body stack**: "Microsoft YaHei", "Arial", sans-serif

### Font Size Hierarchy

| Purpose | Anchor Size (px) |
| --- | ---: |
| Body | 24 |
| Title | 42 |
| Subtitle | 32 |
| Annotation | 18 |

（页面内派生：Lead 30、卡片说明 20-22、页脚/页码 16、封面主标题 46——随页面上下文取整，沿用第一讲实际使用值。）

## V. Layout Principles

### Page Structure

- **Header area**: 页眉左上小节标签（18-20px，灰，如"第二讲 · 教学目标"）；顶部 8px 蓝条。
- **Content area**: 一页一主题；圆角卡片 16px、浅底 #F2F6FB、轻投影；版式沿用第一讲 12 种模板。
- **Footer area**: 页脚左"AI Agent 新手实践课 · 演讲人：小小磐"，右页码（16px，灰），与第一讲完全一致。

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
| tabler-outline/brain | 模型大脑、本讲目标卡① |
| tabler-outline/message-chatbot | 你对它说的话、聊天 |
| tabler-outline/copy | 上下文、对话记录 |
| tabler-outline/robot | 系统提示词（软件自带）、AI 身份 |
| tabler-outline/book | 学习/分清 |
| tabler-outline/tool | 立规矩、工具 |
| tabler-outline/help-circle | 疑问、不确定先问 |
| tabler-outline/alert-triangle | 注意、为什么重要 |
| tabler-outline/circle-check | 完成、能做什么 |
| tabler-outline/bulb | 提示、预告 |
| tabler-outline/arrow-right | 箭头、流程 |
| tabler-outline/bell | "主人"探测 |
| tabler-outline/trash | 清理临时文件 |
| tabler-outline/settings | 系统、配置 |
| tabler-outline/terminal | 实操、代码 |
| tabler-outline/file | 文件 |
| tabler-outline/pencil | 写 |
| tabler-outline/edit | 编辑 |

（内容性 emoji 保留：🧠🤖📜✍️📖✏️💻💡❓→ 等。）

## VII. Visualization Reference List

| Page | Family | Template | Usage |
| --- | --- | --- | --- |

（无数据图表/表格，省略。）

## VIII. Image Resource List

| Filename | Dimensions | Ratio | Purpose | Type | Layout pattern | Crop Policy | Acquire Via | Status | Reference | text_policy | page_role |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| cover_hero.png | 待定 | 16:9 | 封面主视觉 | Illustration/Photo | `#P1-01 右侧主视觉区 5:5 分栏，占位框居中，圆角卡片底` | adaptive | placeholder | Placeholder | AI 智能体主题主视觉（与第一讲同一素材位）：机器人/数字助手形象，亲和可爱、圆润线条；画面右侧留 1/3 安静区 | none | local |

Status: **Placeholder**——导出以红色虚线占位框 + 红色文字标注呈现，用户找到素材后替换。页面其余设计不依赖图片。

## IX. Content Outline

### Part 1: 开场

#### Slide 01 - 封面

- **Audience move**: 好奇 → 知道第二讲讲"提示词的规矩"，想听下去
- **Layout**: 左信息区右视觉区：课程名、节次胶囊、主标题、副标题、比喻钩子双标签、演讲人；右侧红色占位框
- **Title**: 系统提示词与全局提示词
- **Core message**: 让 AI 记住"你是谁、守什么规矩"
- **Content**:
  - 顶部小字：AI Agent 新手实践课
  - 节次：第二讲
  - 主标题：系统提示词与全局提示词
  - 副标题：让 AI 记住"你是谁、守什么规矩"
  - 钩子标签（橙）：🧠 系统提示词 · "你是谁"
  - 钩子标签（蓝）：📜 全局提示词 · "守规矩"
  - 演讲人：小小磐
  - 右侧占位框：【素材位】封面主视觉：AI 智能体主题插画（待提供，与第一讲同素材）
- **Images**: cover_hero.png（右侧占位框）
- **Cover impact**: 以"系统提示词 = 自我介绍 / 全局提示词 = 立规矩"的对比钩子开场
- **page_rhythm**: anchor

#### Slide 02 - 本讲目标

- **Audience move**: 不知道学啥 → 明确三件事
- **Layout**: 标题 + 引导句（蓝粗）+ 三张圆角卡片横排
- **Title**: 本讲目标
- **Core message**: 让 AI 记住"你是谁、守什么规矩"
- **Content**:
  - 引导：让 AI 记住"你是谁、守什么规矩"
  - 卡①（brain 图标）：弄懂——模型为什么"知道自己叫 reasonix"
  - 卡②（book 图标）：分清——系统提示词 vs 全局提示词，谁写的
  - 卡③（tool 图标）：学会——用全局提示词给 AI「立规矩」
- **page_rhythm**: dense

#### Slide 03 - 回顾一个疑问

- **Audience move**: 想起第一讲 → 产生疑问 → 得到答案钩子
- **Layout**: 呼吸式问答：回顾行 + 橙问号疑问 + 追问 + 蓝卡答案
- **Title**: 先回顾一个疑问
- **Core message**: 模型每次回答前，都会读一遍「系统提示词」
- **Content**:
  - 回顾：上一讲——agent = 工具库（壳）+ 模型（大脑）
  - 疑问（橙）：DeepSeek 模型，怎么知道自己叫 reasonix？
  - 追问：换一个模型，它还会说自己叫 reasonix 吗？它不该叫 DeepSeek 吗？
  - 答案（蓝卡）：因为它每次回答前，都会先读一遍「系统提示词」
- **page_rhythm**: breathing

#### Slide 04 - 提示词，其实有三种

- **Audience move**: 只知道"提问" → 看到完整提示词体系
- **Layout**: 标题 + 三张横排卡片（① ② ③）+ 底部结论条
- **Title**: 提示词，其实有三种
- **Core message**: 你说话是提示词，上下文是提示词，系统给的也是提示词
- **Content**:
  - 卡①（message-chatbot 图标）：你对它说的话——你发的指令
  - 卡②（copy 图标）：上下文——你们的对话记录
  - 卡③（robot 图标）：系统提示词——软件本身给它的"自我介绍"
  - 结论条（橙）：模型每次回答前，都会把这些读一遍
- **page_rhythm**: dense

### Part 2: 系统提示词与全局提示词

#### Slide 05 - 系统提示词（System Prompt）

- **Audience move**: 知道有系统提示词 → 明白它是什么、为什么重要
- **Layout**: 标题 + 一句话概括（蓝粗）+ 三个要点（图标行）+ 橙色注意条
- **Title**: 系统提示词（System Prompt）
- **Core message**: 软件系统自带的"自我介绍"，写得好 AI 才省心
- **Content**:
  - 一句话：软件系统自带的"自我介绍"
  - 告诉模型：你是谁（你是 reasonix，不是 DeepSeek）、你能干什么
  - 为什么重要（⚠ 橙条）：系统提示词写得好坏，基本决定 AI 好不好用、省不省钱
  - 现在的趋势：追求精简——大家普遍认为系统提示词不应该太臃肿
- **page_rhythm**: dense

#### Slide 06 - 问题来了：系统提示词是"自带"的

- **Audience move**: 觉得"那就这样了" → 意识到有些规矩想自定义
- **Layout**: 标题 + 场景说明行 + 左右对比卡（笨办法 vs 好办法）+ 结论
- **Title**: 问题来了：系统提示词是"自带"的
- **Core message**: 有些规矩，我们想自定义——但要靠另一套提示词
- **Content**:
  - 场景：生成贪吃蛇时，AI 生成了一堆代码文件、脚本文件，东一块西一块；最终文件在桌面
  - 左灰卡（笨办法）：每次都手动说"帮我清一下临时文件"——很麻烦
  - 右蓝卡（好办法）：能不能让 AI 每次生成完，自己自动清理？
  - 结论：→ 能，写进「全局提示词」
- **page_rhythm**: dense

#### Slide 07 - 全局提示词（Global Prompt）

- **Audience move**: 理解问题 → 掌握"立规矩"的工具
- **Layout**: 标题 + 一句话概括（蓝粗）+ 示例卡（橙）+ 对比行 + 记忆衔接条
- **Title**: 全局提示词（Global Prompt）
- **Core message**: 你给 AI 立的"长期规矩"，每次回答都生效
- **Content**:
  - 一句话：你给 AI 立的"长期规矩"，每次回答都生效
  - 第一条全局提示词（橙卡）："每次生成完，自动清理临时文件"
  - 对比行：系统提示词告诉它"你是谁" ↔ 全局提示词告诉它"守什么规矩"
  - 记忆衔接（橙条）：这就是给 AI 装「记忆」——让它一直记得你的规矩
- **page_rhythm**: dense

#### Slide 08 - 更多好用的全局提示词

- **Audience move**: 会一条 → 会一组，理解全局提示词的可玩性
- **Layout**: 标题 + 引导 + 三张横排卡片（①②③）+ 底部提示条
- **Title**: 更多好用的全局提示词
- **Core message**: 全局提示词既能"省事"，也能"防跑偏"
- **Content**:
  - 引导：还有哪些规矩值得立？
  - 卡①（bell 图标）：加一声"主人"——每次回答都加；哪天不叫了，你就发现它可能忽略了全局提示词
  - 卡②（help-circle 图标）：不确定就先问——拿不准的事先提问，不要先动手，保障效率不跑偏
  - 卡③（trash 图标）：自动清理临时文件——生成完自动清理，桌面不再一地文件
- **page_rhythm**: dense

### Part 3: 收束

#### Slide 09 - 总结：给 AI「立规矩」

- **Audience move**: 概念满满 → 两句话收进脑子里
- **Layout**: 两张收束卡 + 金句大条（蓝底白字）
- **Title**: 总结：给 AI「立规矩」
- **Core message**: 系统提示词告诉"你是谁"，全局提示词告诉"守什么规矩"
- **Content**:
  - 卡①（灰卡）：系统提示词——软件自带，告诉 AI"你是谁、你能干什么"
  - 卡②（橙卡）：🧠→📜 全局提示词——你来定，告诉 AI"守什么规矩、怎么干活"
  - 金句条（深蓝底白字 32px）：一句话记住：会立规矩，AI 才省心——省时间、省文件、省返工
- **page_rhythm**: anchor

#### Slide 10 - 接下来：动手实操

- **Audience move**: 懂了概念 → 想动手
- **Layout**: 标题 + 引导 + 三步横向流程卡 + 温馨提示条
- **Title**: 接下来：动手实操
- **Core message**: 亲手看看系统提示词，配好你自己的全局提示词
- **Content**:
  - 引导：刚才讲的是"是什么"，接下来是"怎么用"
  - 步骤①（terminal 图标）：调出系统提示词——亲眼看看它写了什么
  - 步骤②（settings 图标）：配置全局提示词——清理临时文件 + 你的自定义规矩
  - 步骤③（circle-check 图标）：测试——AI 是不是每次都乖乖守规矩
  - 温馨提示条（橙）：先想清楚"要立什么规矩"，再写进全局提示词
- **page_rhythm**: dense

## X. Speaker Notes Requirements

- **Generation**: disabled
