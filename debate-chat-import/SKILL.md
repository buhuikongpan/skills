---
name: debate-chat-import
description: 把微信群聊等聊天记录（导出文件 / 粘贴文本 / 截图）里的权威数据抽出来，按 debate-data-table 的三列固定格式直接追加进 docx 数据表。用于"聊完了帮我把群里的数据整理进表"类任务。
disable-model-invocation: true
---

# 聊天记录 → 辩论数据表（追加版）

把「聊天记录里的证据」对齐到 `debate-data-table` 的格式：

| 用途 | 数据内容 | 链接 |
|---|---|---|
| 【标签】一句能入口的断言 | 出处（机构/报告名/年份/样本量）：**数字**。 | 原文 URL |

**落盘复用** `../debate-data-table/scripts/build_table.py`（路径：`C:/Users/Administrator/.agents/skills/debate-data-table/scripts/build_table.py`），不另写一份 docx 代码。样式、列宽、分页、自检全由它保证。

---

## 第 0 步：先问，别猜（强制）

调用 `ask_user_question` 一次问全，能拿到的信息绝不自己假设：

1. **聊天记录在哪** —— 已导出的 txt/csv/xlsx/html/docx 文件（给路径）／直接粘贴文本／截图或图片目录／还没导出（先看 `references/wechat_paths.md` 给指引）
2. **写进哪个 docx** —— 已有数据表（给路径，走 `--append`）／新建（默认 `数据表.docx`）
3. **标签与续号** —— 沿用已有标签续号（自动读 docx 最后一页最大编号）／本轮新给的论点标签／让我从内容归纳候选标签
4. **链接要不要验** —— 每条都打开核对／只核对高价值行／先不验，数据内容列标「（未验链）」

如果没有可问的（用户消息里已经明确给了）就不问；缺哪项只问哪项。

## 第 1 步：把聊天记录变成可读的清单

```bash
python scripts/parse_chat.py <文件或目录> --out chat_work
```

- 输出 `chat_work/messages.jsonl`（每条：时间 / 发言人 / type=text|image / 文本 / 图片路径）
- 输出 `chat_work/INDEX.md`（一行一条消息，按时间排）
- 输出 `chat_work/links.txt`（聊天里出现过的全部 URL，去重，带消息序号）
- 导出里拆出的图片落到 `chat_work/images/`
- 用户直接粘贴文本或截图：先写到 `chat_work/raw/` 再跑脚本
- 来源是「不知道在哪」：读 `references/wechat_paths.md`，把可行路径列给用户选

## 第 2 步：挑数据、抽字段

读 `chat_work/INDEX.md` 全文，逐条判定：

- **入表候选**：含 机构 / 报告名 / 年份 / 样本量 / 具体数字 / 原文 URL（任一组合）
- **图片消息**：用 `read` 工具看 `chat_work/images/xxx.png`，把图里的报告截图、表格、出处文字原样抄下来。当前模型看不了图时，别硬编，直接列出图片清单让用户贴文字
- **不入表**：闲聊、论点、框架、对策 —— 但若发现新论点，记下来在第 3 步问用户是否要新标签
- 同一个数字在聊天里被多人重复发：按「时间 + 出处」去重，只留一条
- 聊天里只有转述、没有 URL：数据内容列末尾写 `（群聊转述）`；有 URL 但没验的写 `（未验链）`

### 读链接（群聊里带 URL 的消息）

`chat_work/links.txt` 列了所有链接。每一条都要真的打开读，不能只看文案或链接标题：

1. 用 `fetch_content`（`mode=readable`）打开 URL；长页面用 `get_search_content` 的 `findText` 直接搜关键数字/样本量，别通读全页
2. 把读到的结果记到 `chat_work/link_notes.md`，一行一条：`[#消息号] URL → 机构 / 报告名 / 年份 / 样本量 / 关键数字 / 是否与聊天文案一致`
3. 数字口径**以打开后的原文为准**：原文与聊天文案不一致时，用原文数字，并在预览里单独提醒用户聊天里发错了
4. 链接打不开（登录墙 / 404 / PDF 乱码 / 需验证）→ 先换镜像或按补链规则搜原文；都不行第三列写 `待核`，数据内容列标 `（未验链）`
5. 链接指向图片 / 视频 / 网盘而非报告正文 → 当「无链接」处理，告知用户
6. URL 被群聊截断（缺尾、带省略号）→ 当「无链接」处理，走补链规则重新搜

字段规则与 `debate-data-table` 完全一致：

- `use`：`【类别·子类N】一句能直接入口的断言`，标签编号**接着 docx 最后一页最大编号往下排**
- `data`：`出处（机构/报告名/年份/样本量）：数字1，数字2。` —— 不写箭头、不写推论
- `link`：原文 URL，多个用 ` ；` 分隔；**拿不到链接不能留空，按下面「补链规则」处理**

### 补链规则（每条没链接的数据都要走）

聊天里没发 URL 的数据，先自己搜，不要直接往表里塞：

1. 从 `data` 抽出检索要素：**机构 + 报告名 + 年份 + 关键数字/样本量**
2. 用 `web_search` / `fetch_content` 搜原文，优先级：机构官网/报告原文/政府或法院/学术论文/平台透明度报告 > 权威媒体转述 > 其他
3. 打开候选 URL，`Ctrl+F`（或 `findText`）核对关键数字确实在同一页出现，标题、年份、口径对得上才算验链成功
4. **搜不到、打不开、或数字对不上**：第三列写 `待核`（只写这两个字，别把未证实的 URL 糊上去），数据内容列末尾保留 `（群聊转述）`/`（未验链）`
5. 同一行有多个来源时，已验的写 URL，缺的末尾补 ` ；待核`

## 第 3 步：读现有 docx，续号 + 去重

```bash
python "C:/Users/Administrator/.agents/skills/debate-data-table/scripts/build_table.py" <已有docx>
```

记下：已有页标题、最后一页最后一个标签编号、已用过的链接与数字（避免重复入表）。新页标题沿用既有命名：已有「第一页」「第二页」就接着叫「第三页」；没有就按 `debate-data-table` 的「背景和态调查，轮次1」式起名。

## 第 4 步：预览，等点头

把本轮候选行以纯文本三列表格贴给用户（含来源消息序号/发言人/时间作为备注，不进 docx），用 `ask_user_question` 收确认：全部写入 / 只写我选的行 / 改标签后再写。用户点头才落盘。

同时单独列一份**「待核清单」**：所有第三列是 `待核` 的行，写清「缺的是哪个报告/哪年的链接」，方便用户人工补链。

## 第 5 步：落盘 + 自检 + 收尾

```bash
python "C:/Users/Administrator/.agents/skills/debate-data-table/scripts/build_table.py" round.json --append
python "C:/Users/Administrator/.agents/skills/debate-data-table/scripts/build_table.py" <docx>
```

自检项与 `debate-data-table` 一致：无 `⚠ 溢出右边距`、无 `⚠ 三列宽度不等`、无 `⚠ 空白「用途」单元格`、行数一致、标签跨页不重号；另查 `link` 列**没有空白单元格**（要么是验过的 URL，要么是 `待核`）。交付时汇报本轮有多少行是 `待核`、分别是哪几条。

收尾：删掉 `round.json` 和本次临时文件；`chat_work/` 问用户留还是删（图片原件可能还要复用）。只留 docx。
