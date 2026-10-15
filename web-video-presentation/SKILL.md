---
name: web-video-presentation
description: 把一篇文章或口播稿，做成"看起来像视频"的点击驱动 16:9 网页演示，可选合成口播音频。流程：原始文章 → **一次产出**口播稿 + outline 开发计划 → 用户**一次对齐** 5 件事（稿子 / outline / 主题 / 素材 / 开发模式）→ 网页开发（逐章 / 顺序 / 并行）→ 可选音频合成（provider-agnostic：内置 MiniMax mmx-cli + OpenAI TTS，可换 ElevenLabs / edge-tts / Azure / 自带 TTS）。**outline 只规划节奏与信息密度，不规划动画** —— 动画由章节开发时按 PRINCIPLES + ANTI-AI 法则即时设计。每次点击推进口播稿的一个节拍，每一步独占整屏，进度条平时隐藏只在悬浮时出现。适用场景：用网页做视频（动态 PPT 但不像 PPT）、把口播稿 / 文章变成可交互的解说、为 B 站 / YouTube / 视频号录屏教程、做有电影感的产品 / talk demo。本 Skill 沉淀的是设计方法论 + 协作流程 —— 不绑定任何特定样式 / 字体 / 颜色 —— 因此能复用到任意主题与美学。
disable-model-invocation: true
---

# Web Video Presentation

把一篇文章或口播稿，一步步做成可录屏的"伪装成视频的网页"，可选合成
口播音频。产出物 = Vite + React + TS 项目 + 按章节切分的音频。

## 适用场景

- "我有口播稿 / 一篇文章，帮我做成视频" —— 口播驱动的内容
- 想做 "动态 PPT"
- 16:9 横屏录屏，大字、留白、每屏都要有动效
- 教学 / 产品演示 / keynote 想要电影感
- B 站 / YouTube /抖音视频内容

本 Skill **以方法论 + 协作流程为核心**。脚手架模板提供 token 和原语，
但每个美学决策（配色、字型、动效气质）都应该针对你的主题重新设计 ——
不要照搬。

---

## 工作流总览

```
Phase 1   内容编写
   1.1  识别用户输入
   1.2  一次产出 script.md + outline.md
        （口播稿 + 开发计划，自检后）
   ▼
[Checkpoint 1 · 音频模式] ← 口播稿一完成立刻问（提前，别等文件）：
                          A) SRT（用户自己录音）→ 当场把口播稿逐句表
                             给用户去录音 —— 录音与后续开发并行
                          B) 自动（TTS 合成）→ 继续
   ▼
[Checkpoint 2 · 计划对齐] ← 一次对齐 5 件事：
                         稿子 / outline / 主题 / 素材 / 开发模式
                         主题：内置 themes-preview 脚本 → 自动开浏览器
   ▼
Phase 2   网页开发
   2.1  脚手架（按选定主题）
   2.2  第 1 屏 = 主线程 + 完整版本（强制 anchor）
        ▼
        [硬节点] 第 1 屏验收（分模式，不可跳过）：
                 自动模式 → 带 TTS 声音验收（先合成该屏）
                 SRT 模式 → 先纯动画验收（音频未到，按句顺序预览）
        ▼
   2.3  第 2~N 章（按选定模式：A 逐章 / B 顺序 / C 并行）
   ▼
[Checkpoint 3 · 音频整合] ← 原 Checkpoint Audio 拆分后移：
                         自动模式 → 合成全部音频 → 全片验收
                         SRT 模式 → 等用户交 MP3+SRT → 回填 steps 时间戳
                                    → 第 1 屏对位确认一次 → 全片验收
   ▼
Phase 3   音频合成（仅自动模式）
   ▼
Phase 4   录屏 + 后期
```

工作目录约定（agent 在用户当前目录下创建 / 编辑）：

```
my-video/
├── article.md          # 用户给原文时必有 —— 不删！开发阶段画面信息源
├── script.md           # 必有：保持原文语言的平台化口播稿（决定节拍）
├── outline.md          # 必有：开发计划（章节切分 + 每步内容 + 信息池）
└── presentation/       # 脚手架产出的 Vite + React + TS 项目
    ├── src/chapters/<NN>-<id>/
    │   ├── <Chapter>.tsx     # 视觉实现，签名 { step, beat }
    │   ├── <Chapter>.css
    │   └── steps.ts          # ★ 两级模型唯一真相源：step（屏）+ beats[]（句）
    ├── src/registry/chapters.ts  # 章节注册 + AUDIO_SRC（音频模式开关）
    ├── scripts/
    │   ├── extract-narrations.ts   # 扫所有章节 steps.ts → audio-segments.json
    │   ├── synthesize-audio.sh     # provider-agnostic runner（循环 segments）
    │   └── tts-providers/          # 每 provider 一个 .sh（内置 2 个）
    │       ├── README.md           # 三函数契约 + 5 段现成代码片段（11labs / edge-tts / say / azure / gcloud）
    │       ├── minimax.sh          # 默认 provider，用 mmx-cli
    │       └── openai.sh           # 内置 OpenAI TTS（curl + OPENAI_API_KEY）
    ├── audio-segments.json         # extract 产出（合成前 review）
    └── public/audio/<id>/<step>-<beat>.mp3   # 可选：合成的音频（每 beat 一个，自动模式）
    └── public/audio/full.mp3       # SRT 模式：整条不切配音（用户录音）
```

> **关键**：播放节奏分**两级**，两种模式共用**同一套编排**（同一数据
> 结构 + 同一 stepper + 同一场景签名），唯一差异是**音频来源和驱动**：
>
> - **自动模式**（TTS 合成）：`steps.ts` 是 step 数和音频的**唯一真相
>   源**——每章 `steps: TimedStep[]`，每 step 的 `beats[]` 每句文本由
>   TTS 合成一个独立 mp3（`public/audio/<id>/<step>-<beat>.mp3`），播放
>   层逐 beat 驱动：片段播完推进 beat，句尽换屏。章节 `.tsx` 里
>   `if (step === N)` 最大 N + 1 必须等于 `steps.length`，`{beat >= n}`
>   最大 n + 1 必须等于该 step 的 `beats.length`。
> - **SRT 模式**（用户自带 MP3 + SRT）：整条音频**不切**，同样写在
>   `steps.ts` 里 —— 每个 beat 回填 `startSec / endSec`（来自用户 SRT
>   时间戳），`AUDIO_SRC` 指向整条 MP3，播放头 `locate()` 算出当前
>   {step, beat} 回写游标，动画跟时间戳天然对齐。
>
> 两级模型是**超集**：某 step 只有 1 个 beat 时自然退化为旧"一步一屏"。
> SRT 模式完整规格见 [`references/SRT-MODE.md`](references/SRT-MODE.md)。

---

## 硬性自检协议（贯穿整个 Skill）

下面三个产出，每一个**完成后必须走自检 → 修复 → 再汇报 / 推进**：

| 产出 | 自检清单出处 |
|---|---|
| `script.md` | [`SCRIPT-STYLE.md`](references/SCRIPT-STYLE.md) 三层自检（形式 / 风骨 / 念出来） |
| `outline.md` | [`OUTLINE-FORMAT.md`](references/OUTLINE-FORMAT.md) 自检 |
| 单章实现完成 | [`CHAPTER-CRAFT.md`](references/CHAPTER-CRAFT.md) 完工自检 |

**执行方式**（按能力降级，**优先用更隔离的方式**）：

1. **分级（按产出重量，重点是别卡住用户）**：
   - **轻量产出**（`script.md` / `outline.md`，以及 <800 字或单文件小改）：
     当前 agent 直接自查（照清单逐项过），不强制开 subagent —— 这类产出
     开 reviewer 是过度工程，几十秒 vs 几分钟的差别。
   - **重量产出**（章节代码 / 大文件 / 结构变更）：按下面的 subagent 路径
     走，**且后台并行** —— 先启动 reviewer 再继续其它主线程工作
     （Checkpoint 提问 / 下一章开发），结论回来再改，不阻塞用户。
2. **subAgent（次优）**：有 subagent 就开 reviewer，传入"产出文件路径
   + 对应清单 + 关键上下文"，让它逐项核查并**严格汇报结论**（哪几条
   pass / 哪几条 fail + 证据 + 改写建议）。
3. **自检（兜底）**：没有上述能力，就自己**严格逐项**核查 —— 不允许
   目测一遍就放行。

**铁律**：拿到结论后**先按 fail 项把产出改完**，再向用户汇报"做完了
+ 自检结论 + 改了什么"。**直接拿原始结论汇报但不修复 = 违规**。

---

## 各阶段文件读取指南

不同阶段读不同的文件。**长会话里 agent 容易遗忘原则**，特别是
Phase 2.4 的"实现单章"会重复 N 次 —— 每次都要回看核心约束。

| 阶段 | 必读（每次都看） | 一次性看完 / 按需查 |
|---|---|---|
| Phase 1.1-1.2 内容编写 | `references/SCRIPT-STYLE.md` + `references/OUTLINE-FORMAT.md` + `article.md`（用户原文，如有） | —— |
| **Checkpoint 1 · 音频模式**（口播稿后立刻） | —— | 用户选 SRT（自带录音）→ 当场给口播稿逐句表 + `references/SRT-MODE.md`；选自动（TTS）→ 继续 |
| **Checkpoint 2 选主题** | —— | **跑内置脚本 `scripts/themes-preview.sh <项目目录> [推荐ids...]`**（生成色板预览 + 自动开浏览器，模板内置）；推荐理由参考 `themes/*/theme.json` 的 `bestFor`；`references/THEMES.md`（用户想了解主题系统时） |
| Phase 2.1 脚手架 | —— | SKILL.md 本节看一次 |
| **Phase 2.4 实现单章（×N 次，被 2.2 / 2.3 调用）** | **`references/CHAPTER-CRAFT.md`** 单一入口 —— Part 0 十条原则 / Part 1 开工 5 问 / Part 2 关系→动作决策树 / Part 3 视觉工具箱 / Part 4 时长参考 / Part 5 反 AI 味反模式 / Part 6 代码硬规则（**含 steps.ts 强制约束**）/ Part 7 完工自检 / Part 8 反馈速查 + **`references/DESIGN-SENSE.md`**（排版骨架 + 字号地板 22px + emoji 用法）+ 当前主题的 `themes/<id>/theme.json` + 当前章节的 outline.md 段落 + **`article.md` 本章对应段落** + 素材清单 | `references/EXAMPLES/`（结构示意，不是抄袭模板）；`references/THEMES.md` 完整 token 契约 |
| **Checkpoint 3 · 音频整合**（原 Checkpoint Audio 拆分后移） | —— | 用户自带 MP3+SRT → `references/SRT-MODE.md`（两级模型，必读）；TTS 合成 → `references/AUDIO.md` |
| Phase 3 音频合成 | `references/AUDIO.md`（含 steps.ts → segments.json → 任意 provider 流程，内置 minimax + openai） | `templates/scripts/tts-providers/README.md`（换 provider / 自带 TTS 时） |
| Phase 4 录屏 + 后期 | `references/RECORDING.md`（含 `?auto=1` 自动录屏） | —— |
| 选 / 造 / 切主题 | —— | `references/THEMES.md` |

> **写章节时只读一份 `CHAPTER-CRAFT.md`**。十条原则 / 开工 self-prompting /
> 决策树 / 反 AI 味反模式 / 完工自检全部并入这一份单一入口。`EXAMPLES/`
> **不是必读** —— 先按内容自由设计，卡壳才翻（按 anchor 翻"形"，不要照搬）。

---

## Phase 1 —— 内容编写（一次产出）

### 1.1 识别用户输入

| 用户给的东西 | 该做的 |
|---|---|
| 原始文章（书面语 / 公众号 / 论文 / 博客） | 一次产出 `script.md` + `outline.md`（1.2），过 Checkpoint 1（音频模式）→ Checkpoint 2（计划对齐） |
| 直接的口播稿 / 视频脚本 | 落盘成 `script.md`，一次产出 `outline.md`（1.2 简化版），过 Checkpoint 1 → Checkpoint 2 |
| 啥都没有，只说“帮我做个 X 主题的视频” | **反问**：先给一段素材或大纲。Skill 不替用户构思内容 |

> **产出前先定位**（新增，除非用户已明确风格 / 时长 / 平台）：在写 `script.md`
> 之前，先用 ask_question 快速问一次**口播稿定位** —— 用途（宣传钩子片 / 教程
> 讲解 / 测评对比 / 深度介绍）+ 时长档位 +（可选）平台。回答决定风格基线
> （对照 [`SCRIPT-STYLE.md`](references/SCRIPT-STYLE.md) 的「开工前定位提问」
> 节：平台变体表 + 主题类型微调 + 字数预算）。
> **跳过条件**：用户已明确（如“写个抖音 60s 宣传稿”）→ 不重复问，直接按
> 指定参数写；用户答“不确定 / 你看着办” → 按内容类型推断 + B 站默认。

### 1.2 一次产出 script.md + outline.md

**两份产出物在一次思考中完成**（如果用户未指定风格，先按 1.1 的定位提问拿
到用途 / 时长 / 平台，再动手）：

1. **生成 `script.md`**：按 [`references/SCRIPT-STYLE.md`](references/SCRIPT-STYLE.md)
   的规则把 article 转成保持原文语言的平台化口播稿。**保留 `article.md` 不删**——它是
   outline 写信息池和章节实现画面时的细节源（双源原则）。
2. **生成 `outline.md`**：按 [`references/OUTLINE-FORMAT.md`](references/OUTLINE-FORMAT.md)
   规则切章节 + 切 step + 每章首段抽**信息池**。

**outline 的边界**（关键）：

| outline 必须写 | outline 不要写 |
|---|---|
| 章节切分 / 每章 step 数 / 估时 | 具体动画类型（blur clear / wipe / 弹簧） |
| 每步屏幕内容（hero / 数据 / 标语 / 列表项） | CSS 实现手段（filter / SVG / clip-path） |
| 章节级**信息池**：从 article 抽的数字 / 引用 / 案例 / 标签 | 时长数值（不写 ~2.5s / 80~120ms） |
| 步级关系名前缀（"反差对照" / "递进列表" / "金句" 等可选 hint） | 持续微动 / 错峰量等微观节奏 |

> **outline 不写动画的理由**：写死动画 = chapter agent 退化为翻译机；
> 留白让 chapter agent 在每步开工时按 [`CHAPTER-CRAFT.md`](references/CHAPTER-CRAFT.md)
> 的"内容驱动决策树"自由设计，才有真正的视频感。详见
> [`CHAPTER-CRAFT.md`](references/CHAPTER-CRAFT.md) Part 0 原则 7。

**落盘后必须先走自检再进 Checkpoint 1（音频模式）**：按上文「硬性自检协议」分别
对 `script.md` / `outline.md` 执行（轻量产出：自查；见上方「硬性自检协议」），
按结论修复完成后再进入 Checkpoint 1。

---

## Checkpoint 1 · 音频模式 —— 口播稿一完成立刻问（**硬节点**）

`script.md` 落盘 + 自检通过后，**先问音频模式，再往下走** —— 不要等
全部做完才问。理由：选 SRT 的用户此刻就能拿着口播稿去录音，**录音和
后续开发并行**，整体省时（这是本流程刻意把音频模式提前的原因）。

### 提问模板（ask_question，单选）

```
音频怎么来？
A) SRT 模式 —— 你自己录音。我现在把逐句口播稿给你（编号 + 估时），
   你照着录一整条，剪映导出 SRT，录完丢给我。期间我继续做画面。
B) 自动模式 —— TTS 合成（minimax / openai）。不用你录音，全流程我走。
```

### 收到 A（SRT）后：当场交付口播稿，让用户去录音

把 `script.md` 按它的自然停顿（`---`）切成**逐句表**贴给用户，含编号 /
文本 / 估时，并附录音提示：

- 逐句表只是**辅助录音的提示**（按哪几处换气）；用户录的时候完全可以
  按自己的节奏自由说，不用逐字逐句卡表
- `@` 读“艾特”、`!` 读“叹号”、`pi` 读 P-I 或 /paɪ/，英文名按原文读
- 每句之间留 0.5~1 秒停顿（后面按句切 or 整条 + SRT 都行）
- 录完丢音频文件给 agent，继续开发并行进行

> 交付物：口播稿逐句表 = `script.md` 按 `---` 切分的段落 + 每段估时
> （中文 ~4 字/秒）。agent 直接在对话里贴表，不用等用户要。
> **提醒**：这些停顿来自分享的自然换气，不是为动画切的句；如果用户认为
> 某处不该断，以用户说的为准，顺带改 script.md。

---

## Checkpoint 2 · 计划对齐 —— 5 件事一次对齐（**硬节点**）

`script.md` + `outline.md` 写完后必须停下来。**用户在这一个节点同时确认
5 件事**（音频模式已在 Checkpoint 1 定过，不再重复问）。

### agent 此时要做的预备工作

1. 读所有 `themes/*/theme.json` 拿 `nameZh` / `descriptionZh` / `bestFor`
   / `mood` + `preview` 色板 —— **不要硬编码清单**
2. 根据 `script.md` 的内容类型 / 关键词 / 语气，**主动**从主题里挑 2~3
   套**最匹配的推荐**（匹配 `bestFor` 字段）
3. **一键生成主题色板预览页并自动打开浏览器**（模板内置在 skill，无需
   现场写 HTML）：
   ```bash
   bash <path-to-web-video-presentation>/scripts/themes-preview.sh \
     <项目目录> <推荐1> <推荐2> <推荐3>
   ```
   内置模板遍历全部主题渲染 `preview` 色板（shell / surface / text /
   accent 色块）+ `nameZh` + `descriptionZh` + `bestFor`，**推荐项打
   ★ 推荐标**；Windows 用 PowerShell Start-Process / macOS open /
   Linux xdg-open 自动打开。让用户**看真实颜色**再选 —— 不要只给文字
   描述（颜色只看文字选不出来）。
4. 扫一遍 `outline.md` 末尾“素材清单”部分

### 总结模板（骨架，agent 按情况填充）

```
内容计划写完，产出文件：
  📄 article.md     {若用户给原文则保留}
  📄 script.md      {X} 字 / ~{T} 分钟
  📄 outline.md     {N} 章 / {M} 步 + 每章信息池 + 末尾素材清单

章节速览：
  1. <id>     <章节标题>    <S> 步 ~<T>s
  2. ...

接下来一次对齐 5 件事：

  1. 稿子 (script.md) 要不要改？
     可以直接编辑文件，或口头告诉我修改方向。

  2. 开发计划 (outline.md) 要不要改？重点看：
     - 章节切分 / step 数 / 估时是否合理（合理判断：每章 30~60s）
     - 每步屏幕内容是否清晰
     - 每章首段「信息池」是否有足够的 article 细节供画面挂
     - 末尾素材清单是否完整

  3. 选哪个主题？已自动打开 **themes-preview.html**（色板预览 + ★推荐标），
     浏览器里看真实颜色再选：
     ★ <推荐 1：nameZh (id)> — 因为 <bestFor 命中>；<descriptionZh 摘要>
     ★ <推荐 2 / 推荐 3>
     其它可选：<剩余主题，nameZh + 一句话>
     也可以让我帮你做新主题（详见 references/THEMES.md）。

  4. 真素材怎么准备？粗看本视频要的图：<列粗略清单>
     a) 我从 <现有素材路径> 帮你挑   b) 你自己提供   c) 全部 placeholder

  5. 开发模式选哪个？

     **第 1 屏（step 0）无论哪种模式都必须主线程做完 + 用户验收**
     （强制 anchor；验收重点见 Phase 2.2）。差异在第 2 屏及之后：

     A) 默认 · 逐屏确认（推荐）
        每屏做完都暂停验收 → 风险可控 / 节奏最稳
     B) 第 1 屏后顺序开发（不并行）
        第 2~N 章主线程顺序做完后统一验收 → 速度中 / 适合 agent 不支持并行
     C) 第 1 屏后并行开发（subagent）
        第 2~N 章用 subagent 并行 → 最快 / 用户控并行数（一次几章）
        ⚠️ 风格各章会有差异（这是预期，主题禁区兜底）
```

收到反馈后：
- 稿子 / outline 要改：直接编辑文件，编辑完 ping 一次（或口头描述 agent 改）
- **主题必须明确**才进入 Phase 2。用户说"主题你帮我选" → 取你推荐的第 1 个，
  **告诉用户你选了什么、为什么**，给反悔机会
- 模式选定 → 进 Phase 2

---

## Phase 2 —— 网页开发

### 2.1 脚手架

```bash
bash <path-to-web-video-presentation>/scripts/scaffold.sh \
  ./presentation \
  --theme=<用户选的主题 id>

bash <path-to-web-video-presentation>/scripts/scaffold.sh --list-themes
```

> 自定义主题 → 先按 [`references/THEMES.md`](references/THEMES.md)
> "创作新主题"流程做一个 `themes/<my-theme>/`，再 `--theme=<my-theme>`。

脚手架带一个 `01-example` demo。在写第一屏真实内容前**删掉**：

```bash
rm -rf presentation/src/chapters/01-example
```

并把 `presentation/src/registry/chapters.ts` 里 `EXAMPLE_CHAPTER`
的 import 和数组项移除。

### 2.2 第 1 屏 —— 主线程 + 强制验收

**核心**：第 1 屏（step 0，第 1 章的第一句起） = 完整版本一次到位
（节奏 + 视觉 + 真素材齐全）。**没有"骨架版"概念** —— 第一屏就要做出
**用户能直接验收**的样板。不用等整章做完，**一屏就够验收**。

> **第 1 屏验收分模式**（Checkpoint 1 已定模式，验收方式不同）：
>
> **自动模式（TTS）**：先合成第 1 屏的音频（1 句试合成即可），验收时
> **带声音** —— 听节奏 + 看动画是否在句长内走完。
>
> **SRT 模式（用户录音）**：音频通常还没到（用户正拿着 Checkpoint 1
> 交付的口播稿在录），第 1 屏先**纯动画验收** —— 按句顺序逐个点屏内
> beat（手动模式 ←→ 或点击），确认画面节奏与估时吻合即可，**不阻塞**
> 开发。音频到位后，Checkpoint 3 会对第 1 屏做一次**真实对位确认**
> （临时切该屏音频段试听对位；成品音频永远是一条完整不切的 MP3，
> 红线见 [`SRT-MODE.md`](references/SRT-MODE.md)）。

为什么第 1 屏必须主线程：

- 它是 [`CHAPTER-CRAFT.md`](references/CHAPTER-CRAFT.md) +
  [`DESIGN-SENSE.md`](references/DESIGN-SENSE.md) 这套指引在**当前
  主题 + 当前题材**下的第一次落地
- 如果指引有盲区 / 主题颜色 / 字体 token 不够用，第 1 屏一定会暴露 ——
  这时候有人类反馈就能修指引 / 调主题，**早改成本最低**
- 后续屏 / 章都要参考第 1 屏的代码模式，所以第 1 屏 = 当次项目的
  "风格锚点"

**做完第 1 屏后必须停下来**等用户验收：

```
第 1 屏（step 0）做完了，dev server 在 localhost:5173 运行。

验收重点：
  □ 视觉气质对不对？符合 <theme nameZh> 的预期吗？
  □ 节奏对不对？某句太快 / 太慢 / 信息太薄？
  □ 内容驱动动画是否到位？还是有几步是无脑入场动画？
  □ 动画密度是否跟内容走：需要画面的地方有画面，过渡句可以无动画？
    （不是每句都要动 —— 金句、情绪点可以就是文字 + 留白）
  □ 双源原则：屏幕画面有没有"口播没念但 article 能挂"的细节？
  □ 反 AI 味检查：紫粉渐变 / 圆角彩色边框 / 假插画 / 正文堆 emoji
     是否有？（大号设计性 emoji 徽章是允许的）
  □ 设计感：kicker→标题→standfirst→数据/来源 的骨架在吗？最小
     字号 ≥22px 吗？（详见 DESIGN-SENSE.md）

问题告诉我，我针对性改。OK 了告诉我"继续"，我按选定模式做后续屏/章。
```

### 2.3 第 2~N 章 —— 按选定模式

**所有模式下的共同规则**：每章独立按 [`CHAPTER-CRAFT.md`](references/CHAPTER-CRAFT.md)
开发。**风格不强求章节间完全一致** —— 主题颜色 / 字体 token 兜底视觉
统一，动画 / 节奏 / 视觉演示由章节自由发挥是设计预期。

#### 模式 A · 默认 · 逐屏确认

第 2 屏做完 → 暂停验收 → OK → 第 3 屏 → 暂停 → ... → 最后一屏。
**每屏独立验收**，问题随时改，**风险最低，节奏最稳**。**用户不明确
选模式时默认走这个**。

#### 模式 B · 第 1 屏后顺序开发

第 2 章 → 第 3 章 → ... → 第 N 章 **主线程顺序做完，最后统一验收**。
速度中等，适合 agent 不支持并行任务的环境。

#### 模式 C · 第 1 屏后并行开发（subagent）

用 subagent 把第 2~N 章并行做完，最大并行数由用户控制（"一次 4 章"
/ "一次 2 章"）。**最快，但风格各章会有差异** —— 这是预期，因为：

1. 每个 subagent 看不到别的 subagent 产出，无法机械对齐
2. 章节代码物理分离（每章一个文件夹 / 自己的 CSS 前缀），不会互相
   破坏
3. 主题 token 兜底视觉统一（颜色 / 字体 / hero 数字 / 卡片 / 分割线
   性格 / 装饰），气质不会跑偏
4. **风格不一致 = 人手写视频的呼吸感**（多 voice / 多视角）

并行 subagent 的 prompt 必须包含：

- 当前章节 outline 段落（含信息池）
- `references/CHAPTER-CRAFT.md` + `references/DESIGN-SENSE.md` 的路径
  （**两个必读** —— 视觉演示要求 + 逐步揭示 + 双源原则 + 反 AI 味 + 设计
  感骨架 + 代码红线 + 完工自检全部在这两份里）
- 当前主题 `theme.json` 的 `descriptionZh` / `mood` / `bestFor`（参考气质
  即可，动画 / 时长 / 字号 / emoji 由 chapter agent 自由决定）
- **第 1 屏代码作为"代码风格"参考**（不是"视觉抄袭对象"）
- 硬规则：每章独立 CSS 前缀（`.cd-` / `.mg-` / `.pm-` / ...）；
  不修改 `chapters.ts`；完工跑 `npx tsc --noEmit`

**重要**：无论选哪种模式，**用户随时可以中途切换模式**。第 1 屏验收后
用户说"剩下的并行" / "剩下的逐屏" 都行。

### 2.4 实现单章（每章必走）

详细指引见 [`references/CHAPTER-CRAFT.md`](references/CHAPTER-CRAFT.md) ——
**单一必读入口**，覆盖：视觉演示要求 / 逐步揭示 / 内容取舍 / 双源原则
/ 视频演示基本审美 / 反 AI 味 / 代码红线 / 完工自检。

**核心要点**（CHAPTER-CRAFT.md 详述）：

- **每章必须有 CSS / SVG / Canvas / JS 视觉演示**，禁纯文字章节
- **逐步揭示**：清单 / 列表必须 1 项 = 1 beat（同屏内逐项），禁一次全展示
- **双源原则**：节奏跟口播稿（顺序不能乱），细节回原文章抽（信息池 +
  本章 article 段落）
- **完工自检逐项过**，不达标回去改 —— 按上文「硬性自检协议」执行
  （重量产出：后台 subAgent，轻量自查；见「硬性自检协议」），**改完再向用户汇报本章交付**

### 2.5 大改后 bump STORAGE_KEY

改动 `chapters.ts`（增加 / 删除 / 重排章节，或某章 `steps.ts`
长度变化）后，**bump** `presentation/src/hooks/useStepper.ts` 的
`STORAGE_KEY`（如 `v4` → `v5`），避免持久化游标落到不存在的 step 上。

---

## Checkpoint 3 · 音频整合（**硬节点**）

> **模式已在 Checkpoint 1 定过**（口播稿后立刻问），这里不再问模式，
> 只做整合与验收。分支取决于 Checkpoint 1 的答案：

### 自动模式（TTS）—— 合成全部音频 + 全片验收

Phase 2 结束后（或第 1 屏验收后即可开始）合成全部音频：

```
网页做完，{N} 屏 / {M} 句，dev server 在 localhost:5173 跑着。

要不要合成音频？
✓ 合成 → 扫 steps.ts 出 audio-segments.json，调 TTS provider
        合成每步一个 mp3 到 public/audio/，?auto=1 一镜到底录屏。
        • minimax (mmx-cli) —— 默认，中文音色稳
        • openai  (OPENAI_API_KEY) —— curl-based
✗ 不合成 → 跳过 Phase 3，直接 Phase 4 手动录屏 + 后期配音。
```

**自动模式防呆（合成前必做）**：缺 key 会烧到一半才失败，所以选完
provider 后**多拉一步询问**：

```
要合成。用哪个 provider？
  ① minimax（默认） —— 请把 MiniMax API key 填给我（或写进
     presentation/.env 的对应变量）
  ② openai —— 请确认 OPENAI_API_KEY 已配置
选完 key 后，agent 先跑一次**预检**（用 1 句文本试合成 / 探测 key
可用性）确认能出音频，再开始批量烧 token；预检失败就停下来让用户
换 key，不要硬烧。
```

- **自动 + 要合成** → 走 Phase 3。
- **自动 + 不合成** → 直接 Phase 4。

### SRT 模式（用户录音）—— 等文件 → 接线 → 第一屏对位确认 → 全片验收

用户录完把文件丢过来后：

1. **收文件**：整条配音 MP3（不切、不拼接的原始录音）+ 带时间戳的逐句
   字幕 SRT / VTT（剪映 → 字幕/文本 → 导出 SRT）。
2. **接线**：MP3 入库 `public/audio/full.mp3`，把 `AUDIO_SRC` 指向它，
   然后按 [`references/SRT-MODE.md`](references/SRT-MODE.md) 把每句 SRT
   时间戳**回填到各章 `steps.ts` 的 beats[].startSec / endSec**（step = 屏，
   beat = 句）。章节组件在纯动画开发阶段已按 `{beat >= n && …}` 门控写好，
   通常只需补时间戳 + 切 AUDIO_SRC，不用改组件。字幕文本里的 ASR 听写
   错误（产品名 / 术语）在 steps 里修正，**音频不动** —— 音频是真相源，
   字幕只驱动动画时机。
3. **第一屏对位确认（硬节点）**：接好线后**先只验第 1 屏** —— audio
   模式听真实录音，确认每句动画跟得上 / 不提前；句画对不上就**改 steps
   里的时间戳**，不要切音频。
4. **全片验收**：第 1 屏 OK 后整条过一遍，然后进 Phase 4（一镜到底录屏，
   无需对音轨）。

> 若录音文本与 script.md 有出入（临场改词 / 多词少词），以录音为准：
> steps 的 beat 文本按录音 SRT 校正，动画门控按实际句子数调整。

---

## Phase 3 —— 音频合成（可选）

详细流程见 [`references/AUDIO.md`](references/AUDIO.md)。简版：

```bash
cd presentation
npm run extract-narrations   # 扫所有章节 steps.ts → audio-segments.json（每 beat 一段）
# 让用户扫一眼 audio-segments.json 确认文本对
npm run synthesize-audio                       # 默认 minimax provider，增量
# 或用内置 openai (要 OPENAI_API_KEY):
PRESENTATION_TTS=openai npm run synthesize-audio
# 或自定义：写一个 scripts/tts-providers/<name>.sh，见该目录的 README.md
```

合成完告诉用户：输出位置 / 总段数 / 哪些段时长异常（太长 = 该 step 拆
分；太短 = 文案太薄）—— 给最后一次校准节奏的机会。然后进入 Phase 4。

---

## Phase 4 —— 录屏 + 后期

详见 [`references/RECORDING.md`](references/RECORDING.md)。两种路径：

| 场景 | 推荐路径 |
|---|---|
| Phase 3 已合成音频 | **Auto 模式一镜到底**：浏览器开 `localhost:5173/?auto=1` → 按 SPACE → 整片自动播完 → 停录 → 裁头尾即成片，**无需后期对音轨** |
| Phase 3 跳过 | 默认 Manual 模式手动点击推进 → 后期任意剪辑工具配音 |

> agent 在 Phase 3 / Checkpoint 3 后**主动告诉用户**适合的录屏路径。

---

## 十条原则（一句话清单）

完整展开见 [`references/CHAPTER-CRAFT.md`](references/CHAPTER-CRAFT.md)
Part 0 —— **写章节时回那里查**，下面只是索引。

| # | 原则 | 一句话 |
|---|---|---|
| 1 | 16:9 固定舞台 | 内容 1920×1080 + transform scale，没有响应式 |
| 2 | 全局 step 计数器 | 章节是 step 的纯函数，无定时器 |
| 3 | 每步独占整屏 | `if (step === N) return <FullScene />` |
| 4 | 口播节拍 = beat | 一句 = 一个 beat（播放游标推进单位）；**动画只在需要画面的句子挂**；step = 一屏 |
| 5 | 隐藏的边角控件 | 进度条 / 翻页器默认 opacity 0 |
| 6 | 舞台无 chrome | 没有 header / footer / 页码 / 品牌条 |
| 7 | **内容驱动动画** | 动画服务于内容，不是内容服务于动画 |
| 8 | 多点逐个揭示 | 1 项 = 1 beat（同屏内逐项 reveal），禁同步 stagger |
| 9 | 整片同一主题 | 章节间不翻表面色；**颜色 / 字体走 token**，其它尺度章节自由 |
| 10 | 双源原则 | script 定节拍，**article 定画面密度**（落到信息池） |

---

## 常见用户反馈速查

简化表见 [`references/CHAPTER-CRAFT.md`](references/CHAPTER-CRAFT.md)
Part 8「常见反馈速查」。**关键**：先定位是哪一层（节奏 / 视觉 / 内容
/ 代码），再改最小切片，**不要重做整章**。

---

## 相关资源

按"何时读"标注，避免一次性全读：

| 文件 | 何时读 | 内容 |
|---|---|---|
| [`references/SCRIPT-STYLE.md`](references/SCRIPT-STYLE.md) | Phase 1.2 必读 | 文章 → 口播稿规则、平台变体 |
| [`references/OUTLINE-FORMAT.md`](references/OUTLINE-FORMAT.md) | Phase 1.2 必读 | outline.md 字段 spec、命名约定、章节切分、信息池 |
| [`references/CHAPTER-CRAFT.md`](references/CHAPTER-CRAFT.md) | **Phase 2.4 每章单一必读入口** | Part 0 十条原则 / Part 1 开工 5 问 / Part 2 关系→动作决策树 / Part 3 视觉工具箱 / Part 4 时长 / Part 5 反 AI 味反模式 / Part 6 代码硬规则 / Part 7 完工自检 / Part 8 反馈速查 |
| [`references/DESIGN-SENSE.md`](references/DESIGN-SENSE.md) | **Phase 2.4 写每屏时**（设计感不足时必读） | 排版骨架（kicker→标题→standfirst→数据条→来源）+ 最小字号 22px + emoji 偏大用法（借自 ppt-master editorial / dark-tech） |
| [`references/EXAMPLES/`](references/EXAMPLES/) | **可选** —— 看结构 | 章节结构示意（hook / list-reveal / case-tech-review）；**不是抄袭模板** |
| [`references/THEMES.md`](references/THEMES.md) | 选 / 造 / 切主题时 | 完整 token 契约 + 内置主题清单 + 创作流程 |
| [`references/AUDIO.md`](references/AUDIO.md) | Phase 3 才读 | provider-agnostic 音频合成流程、内置 minimax 用法、换 provider 路径、故障排查；含 SRT 模式不切音说明 |
| [`references/SRT-MODE.md`](references/SRT-MODE.md) | **Checkpoint 1 选 SRT / Checkpoint 3 接线时必读** | 与自动模式共用 steps.ts 的统一两级模型（step=屏 / beat=句）：时间戳回填、`AUDIO_SRC` 开关、场景 `{step, beat}` 门控、不切音红线、录屏流程、纯动画预览验收 |
| [`templates/scripts/tts-providers/README.md`](templates/scripts/tts-providers/README.md) | 换 / 加 TTS provider 时 | 三函数契约 + 内置 2 个 (minimax / openai) + 5 种现成代码片段（ElevenLabs / edge-tts / macOS say / Azure / Google） |
| [`references/RECORDING.md`](references/RECORDING.md) | Phase 4 才读 | 录屏工具 + 后期合成 |
| [`themes/`](themes) | Checkpoint 2 / Phase 1.2 时翻 | 内置主题（每个含 `theme.json` + `tokens.css`） |
| [`scripts/scaffold.sh`](scripts/scaffold.sh) | Phase 2.1 跑一次 | 一键项目脚手架 |
| [`scripts/themes-preview.sh`](scripts/themes-preview.sh) | **Checkpoint 2 跑一次** | 生成主题色板预览页（内置模板）+ 自动开浏览器，传推荐主题 id 打 ★ |
