<!-- ppt-master-schema: spec-lock/v1 -->
# Execution Lock

## canvas
- viewBox: 0 0 1280 720
- format: PPT 16:9

## communication
- primary_language: zh-CN
- audience: 完全零基础的 AI 新手（萌新）：用过豆包、DeepSeek 等聊天 AI，但没接触过智能体，对技术名词有畏惧感
- objective: 通过通俗比喻（植物人/记录本/脑机接口）向零基础学员讲清"什么是智能体"，让学员能用自己的话解释智能体与聊天 AI 的区别、说出"有工具能执行"这一核心特征，并消除对实操的畏惧。
- core_message: 智能体 = 大模型（大脑）+ 工具（手脚）；聊天 AI 只是"只会说话的植物人"，智能体能真正执行动作、产出文件。
- consumption_mode: balanced

## mode
- mode: custom
- mode_references: instructional
- mode_behavior: 概念拆解节奏：先用"植物人"比喻立住聊天 AI 的本质（P04-P05），再亮出"有工具"这个核心差异（P06），拆解"派"的四个工具（P07-P08），破除"豆包也能读写"的疑问（P09-P10），最后总结祛魅（P11）并为实操过渡（P12）；每页一问一答一比喻，先给结论再解释，标题用直白判断句或问句。

## visual_style
- visual_style: custom
- visual_style_references: soft-rounded, editorial
- visual_style_behavior: 圆角卡片（16px）、温和浅色分层、轻投影、大留白为主；配细规则线与编号做证据/重点层次；装饰克制，只标记比喻、公式与重点；整体亲切干净，适合系列课长期统一。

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
- inventory: brain, tool, pencil, book, edit, terminal, copy, bulb, help-circle, arrow-right, alert-triangle, circle-check, robot, file, message, hand-stop, device-desktop, file-word, file-text, message-chatbot, code

## page_rhythm
- P01: anchor
- P02: dense
- P03: breathing
- P04: dense
- P05: breathing
- P06: anchor
- P07: dense
- P08: dense
- P09: breathing
- P10: dense
- P11: anchor
- P12: dense

## pptx_structure
- mode: flat

## images
- p01: images/cover_hero.png | source=placeholder | pattern=#P1-01 右侧主视觉区 5:5 分栏，占位框居中，圆角卡片底 | crop=adaptive
- p04: images/plant_person.png | source=placeholder | pattern=#P2-01 左图右文 4:6 分栏，占位框在左栏 | crop=adaptive

## forbidden
- `mask`, `<style>`, `class`, external CSS, `<foreignObject>`, `textPath`, `@font-face`, `<animate*>`, `<set>`, `<script>` / event attributes, `<iframe>`
- HTML named entities in text; write typography as raw Unicode and escape XML reserved characters
