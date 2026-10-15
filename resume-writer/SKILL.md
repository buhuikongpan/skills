---
name: resume-writer
description: 制作或改写简历（CV/Resume）。当用户提到"写简历/做简历/改简历/美化简历/针对某个JD投递定制简历/把经历整理进简历/从零做一份简历"时使用。流程：采访或解析用户真实素材，整理成 facts 事实稿，在浏览器里预览并选模板（8+套），生成带头像位的 HTML/SVG；用户可点选批注，AI 据此实时返工；内容过密时主动询问取舍；满意后本机 Edge 一键导出 PDF。强防编造：所有数字、职位、公司必须能溯源到事实稿。可产出中文或英文简历。
disable-model-invocation: true
---

# Resume Writer — 从中挖真实素材到交付可编辑简历

一套把"我给你好的简历"变成稳定流程的技能：**先挖真实素材 → 汇成一份 facts 事实稿 → 浏览器选模板+看预览 → 你批注我返工 → 导出 PDF**。核心理念继承自 WeAIClub 管道（合成单技能不拆子技能），批注闭环完整复刻 ppt-master，写作与排版规范拆到 reference 文件，需要时读。

## 三条铁律（贯穿全程，永不妥协）

1. **绝不编造。** 所有经历、职责、数字、职位、公司、学校、证书都来自用户真实提供或已确认的素材。**每个数字能反查来源**；无法反查就写真实情况、标注`[无指标]`或留空给用户补，绝不猜数字。文字可以改写/润色，事实不能变。
2. **HR 在看，AI 味是减分项。** 成稿是给 HR 和 ATS 看的。先写"去 AI 味、动词开头、量化、一句一事"，再谈好不好看。详见 `references/writing-zh.md` / `writing-en.md`。
3. **预览是为了让你改，不是给你看。** 用本地服务在浏览器里呈现真实渲染，并让用户在图上批注；AI 据此实时返工。

## 目录与上下文指针

| 文件 | 何时读 |
|---|---|
| `facts.example.yaml` | 每次开始，用于创建/更新 `resume-facts.yaml` 事实稿 |
| `references/interview.md` | 采访阶段：问什么、分几轮、怎么确认 |
| `references/writing-zh.md` | 生成中文简历时（写作规范+去AI味） |
| `references/writing-en.md` | 生成英文简历时 |
| `references/five-section.md` | 排版结构（流派4中文五段式）；生成任何简历都读 |
| `references/review-checklist.md` | 复核阶段对照自查 |
| `templates/<template>/template.html` | 选定模板后，作为渲染骨架（含 `{{headshot}}` 头像位） |
| `scripts/preview_server.py` | 拉起浏览器预览/模板选单/SVG批注编辑器 |
| `scripts/check_annotations.py` | 每次批注返工后扫描待改点 |
| `scripts/density_check.py` | 复核阶段检测材料是否过密、决定是否询问取舍 |
| `scripts/export_pdf.sh` | 交付 PDF 时；或让用户看命令 |

> **渐进披露**：上面这些 reference 我只在对应阶段才读，其余时间不为它们占用注意力。SKILL.md 只保存流程骨架和三条铁律。

## 第 0 步：初始化工作区

1. 检查当前目录是否已有 `resume-facts.yaml`。有则读它，进入对应流程；没有则准备创建。
2. 起一个本地预览/批注服务（零依赖，Python stdlib），AI 自动拉起，之后全程复用不重启：

   ```bash
   python scripts/preview_server.py <项目目录> --daemon
   # 输出实际 http://127.0.0.1:<port> URL；已运行则直接复用，不重复启动
   ```

   服务同时提供：
   - **`/` 模板选择页**：列出 8 套模板的真实渲染预览，用户点选即选中（写入 `pick.json`）。
   - **`/editor` SVG 批注编辑器**：点选元素→写批注→暂存→Apply 写回。
   首次起服务会尝试自动打开浏览器；用 `--no-browser` 关掉自动打开。

   > 一次性依赖只有 PDF 导出所需的本机 Edge/Chrome headless；首次提醒一次，之后不再提醒。

## 第 1 步：采集（路由到两条路径）

判断用户是从零写还是有旧简历/材料。**采访顺序文本已确定：先问有没有材料，再问经历；`交了材料后再问是否要补充一些经历。`**

| 用户情况 | 路径 |
|---|---|
| 没简历，或想从头认真做 | **A. 采访路径** → 读 `references/interview.md`，分轮问素材 |
| 已有旧简历/PDF/Word/文本/经验描述 | **B. 解析路径** → 读取并结构化进事实稿，再问"是否补充经历" |

两条路径最后都汇合成一份 `resume-facts.yaml` **事实稿**，全部字段遵循 `facts.example.yaml`。

采访要点（细节见 `interview.md`）：
- **一次只问一个问题或一小簇相关问题**，别一次抛一串问卷。问一个 → 等回答 → 顺答案追。
- 优先把**经历细节**问透（这是素材来源）：每段经历的背景→行动→结果，重点挖可量化数字、规模、个人贡献。
- **目标岗位**一定要问清（重不重要要看 JD），据此给简历定调。
- 数轮之后（用户表示"够了"或素材已充分）进入**收尾一次性确认**：问模板偏好、语言、单双页、行文风格。这些只确认一次，别反复折腾。

## 第 2 步：选模板 & 生成初稿

1. **选模板（改进1）**：引导用户在浏览器模板选择页（预览服务 `/` 路由）看真实渲染并点选；服务会把选择写进 `pick.json`。若用户已在聊天里指定，直接读 `pick.json` 或用其指定的模板，不必再开页面。
2. 读 `references/writing-zh.md`（或 `writing-en.md`）+ `references/five-section.md`，按要求组织内容。
3. 读用户选的 `templates/<template>/template.html`。模板用 `{{变量}}` 占位符（`{{name}}`、`{{#each work}}…{{/each}}` 循环、`{{@key}}` 分类名、`{{#if linkedin}}` 条件段、`{{headshot}}` 头像位）。渲染时把占位符逐个替换成事实稿里的真实数据：`{{#each work}}` 为工作经历每段重复模板块，`{{#each bullets}}` 为每条 bullet，`{{#each skills}}` 与 `{{@key}}` 输出"分类：列表"，无内容的条件段整段删。**保留 `<style>` 不动**。**模板里的 placeholder 示例数字绝不能残留**。
4. **头像位（改进2）**：每个模板都预留了 `{{headshot}}` 位置。用户提供照片 → 填 `<div class="photo-wrap"><img src="<路径>"></div>`；没照片 → 填 `<div class="photo-wrap placeholder">贴照片(可选)</div>` 占位框。绝不擅自找照片或编造肖像。
5. 生成交付物（同第 0 步的预览服务实时可见）：
   - **单文件 HTML**：`<姓名>-resume-<模板>.html`（浏览器可直接打开，亦是可编辑版与批注源）。
   - **SVG 预览版**：`<姓名>-resume-<模板>.svg`（供批注编辑器加载）。
6. 每个可批注的元素打上 `data-edit-target="true"` 标记（沿用 ppt-master 契约），方便后续 `check_annotations.py` / 编辑器定位。

## 第 3 步：自动复核（不跳过）

交付前先自检，读 `references/review-checklist.md` 逐项对照：
- 是否每条 bullet 动词开头、一句一事、尽量量化？
- 是否清除了 AI 腔（"精通/高效/赋能/擅长…"，堆砌，空话，模板味）？
- 是否遵守五段式顺序？
- **是否每个数字都在事实稿可溯源？** 有没有残留的 placeholder / 未确认数字？
- 是否针对用户目标岗位关键词做了对齐？

有问题先改再交付；全部过才进入下一步。

**密度取舍（改进4）**：跑密度检测：
```bash
python scripts/density_check.py resume-facts.yaml --pages single|double
```
- 返回"密度正常" → 继续。
- 返回密度问题（单段 bullet 过多 / 经历段数多 / 技能多 / 总量过大）→ **主动询问用户是否取舍**："材料偏多可能挤满，建议精简这几处（我列出候选删减项），或保留全量"。用户选择保留就尊重，选择精简则据此删减弱相关项。**绝不擅自删除用户内容**。

## 第 4 步：批注返工（完整复刻 ppt-master 的闭环）

交付预览后，通过第 0 步的预览服务（`/editor`）引导用户在浏览器里点选批注，或在聊天里直接说（"把第二段往上放""把 QPS 改成系统延迟""删掉第三段"）。两种入口走同一条 AI 返工闭环。

**编辑器流程（改1/改3，聚焦版一体编辑器，复刻 ppt-master 交互）**：
1. 浏览器打开 `<预览服务URL>/editor`。**服务端把 SVG 直接内嵌返回**（不依赖浏览器读本机文件，绕开浏览器"诊断模式"限制，保证一定加载）。只加载 `.svg` 预览文件。
2. **所见即所得**：没有源码面板。用户直接在预览图上操作：
   - 点选文字 → **双击就地改字**；
   - 按住拖动 → 移动元素位置（可撤销）；
   - 选中后右侧属性栏可微调字号/颜色/字重等（确定性改动，不需 AI）。
3. 想交给 AI 改的：选中元素 → 右侧写批注 → **Add 暂存**（staged，未落盘）。
4. 点 **Apply 写回文件** → 前端把整幅 SVG（含拖拽/改字后的最终状态）post 回 `/api/save-svg` 写盘，批注同时带上 `data-edit-annotation` 写入磁盘元素，并记录 `annotations.jsonl`。**unsaved 改动在 Apply 前都是内存态**。
5. 用户回聊天说"应用批注"（或引述浏览器提示）。

**AI 侧批注闭环**：
1. 收一轮批注后，跑 `python scripts/check_annotations.py <项目目录或SVG>`。输出即待办清单：`文件 → element_id → 批注文字 → 内容预览`，直接用不必重新解析 SVG 属性。
2. 对每条批注：按 `data-edit-annotation` 改动对应元素（回到 `resume-facts.yaml` 更新字段、再重新生成，或直接改 SVG 文本/属性）。
3. **应用后清除该元素的 `data-edit-target`/`data-edit-annotation` 标记**，并追加一条 `annotation_applied` 记录到 `annotations.jsonl`（含 ts/file/element_id/原批注），保证幂等、可追溯。
4. 重新导出/刷新预览，回用户确认；反复直到满意。

> 用户也可只改一起确定性微调（缩进/颜色/拖个位置），在编辑器里直接做即可，不必走 AI。批注要求 AI 的大改（改措辞、重排段落）才走上面的闭环。

## 第 5 步：导出 PDF（交付）

用户满意后导出 PDF。优先用本机浏览器 headless（**Edge，其次 Chrome**），已封装为脚本：

```bash
bash scripts/export_pdf.sh "<姓名>-resume-<模板>.html"   # 自动探测 Edge/Chrome，生成同名 .pdf
```

脚本找不到浏览器时，直接告诉用户：**浏览器打开 HTML → Ctrl+P → 另存为 PDF → 边距None → 勾选背景图形 → 保存**。SVG 预览版打印方式同理。

交付时一并说明：哪些弱 bullet 被改强、哪些数字已确认、还有哪些待用户补充。保留 `resume-facts.yaml` 以便日后换模板/针对新 JD 重用。

**收尾**：用户确认交付后，可停掉预览服务释放端口：
```bash
python scripts/preview_server.py <项目目录> --shutdown
```

## 不要做

- 不把 PDF/DOCX/OCR 解析出的文字直接当用户已确认的事实；模糊时请用户确认或给可复制文本。
- 不让 JD、模板或 ATS 建议新增你没有的"技能/指标/成果"。
- 一次不抛一堆问题；不为了好看编造内容；不满意时不要假装已交付。
- 不在没确认模板/语言/单双页前就生成，也不反复改问同样的问题。
- 密度取舍时**不擅自删除用户内容**，只列候选、让用户拍板；取舍不影响事实。
- 绝不擅自给用户的 `{{headshot}}` 找照片或编造肖像。
