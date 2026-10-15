<!-- ppt-master-schema: spec-lock/v1 -->
# Execution Lock

## canvas
- viewBox: 0 0 1280 720
- format: PPT 16:9

## communication
- primary_language: zh-CN
- audience: 零基础 AI 新手（萌新）：已看过第一讲，理解"agent = 工具 + 大脑"，对提示词只有模糊概念
- objective: 用"自我介绍 vs 立规矩"的对比讲清系统提示词与全局提示词，让学员能分清两者来源、说出至少 2 条有用的全局提示词规则。
- core_message: 系统提示词告诉 AI"你是谁"（软件自带、写得好 AI 才省钱）；全局提示词告诉 AI"守什么规矩"（你来定、长期生效）。
- consumption_mode: balanced

## mode
- mode: custom
- mode_references: instructional
- mode_behavior: 概念拆解：回顾疑问（P03）→ 提示词有三种（P04）→ 系统提示词（P05）→ 问题：系统提示词是自带的（P06）→ 全局提示词（P07）→ 更多技巧（P08）→ 总结（P09）→ 实操过渡（P10）；每页一问一答一比喻，先给结论再解释。

## visual_style
- visual_style: custom
- visual_style_references: soft-rounded, editorial
- visual_style_behavior: 与第一讲完全一致：圆角卡片（16px）、温和浅色分层、轻投影、大留白、顶部 8px 蓝条、页脚（课程名·演讲人·页码）、比喻标签（橙/蓝）；按《风格规范.md》执行。

## colors
- background: #FFFFFF
- secondary_bg: #F2F6FB
- primary: #2456A6
- accent: #F59E0B
- secondary_accent: #5B8DEF
- body_text: #1F2937

## typography
- font_family: "Microsoft YaHei", "Arial", sans-serif
- title_family: "Microsoft YaHei", "Arial", sans-serif
- body_family: "Microsoft YaHei", "Arial", sans-serif
- body: 24
- title: 42
- subtitle: 32
- annotation: 18

## icons
- library: tabler-outline
- stroke_width: 2
- inventory: brain, book, tool, pencil, edit, terminal, copy, bulb, help-circle, arrow-right, alert-triangle, circle-check, robot, file, message, message-chatbot, bell, trash, settings

## page_rhythm
- P01: anchor
- P02: dense
- P03: breathing
- P04: dense
- P05: dense
- P06: dense
- P07: dense
- P08: dense
- P09: anchor
- P10: dense

## pptx_structure
- mode: flat

## images
- p01: images/cover_hero.png | source=placeholder | pattern=#P1-01 右侧主视觉区 5:5 分栏，占位框居中，圆角卡片底 | crop=adaptive

## forbidden
- `mask`, `<style>`, `class`, external CSS, `<foreignObject>`, `textPath`, `@font-face`, `<animate*>`, `<set>`, `<script>` / event attributes, `<iframe>`
- HTML named entities in text; write typography as raw Unicode and escape XML reserved characters
