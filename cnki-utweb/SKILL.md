---
name: cnki-utweb
description: 操作哈尔滨工程大学本科生毕业设计（论文）管理系统 u.cnki.net/utWeb 的界面：登录、打开过程文档表单、把 Markdown 按字段填进开题报告/任务书、上传附件、保存草稿、提交送审、读审核节点。当需要在毕设系统里填表、交材料、查审核状态或改已填内容时使用。读操作走 utapi 直连（秒级），写操作走常驻浏览器（需 Chromium 内核）+ CDP 附着驱动；首次要人工登录一次。
disable-model-invocation: true   # 保持手动调用：只在 /skill:cnki-utweb 时加载
---

# 毕设系统（u.cnki.net/utWeb）界面操作

**读写分离**：读（列表/审核状态/草稿内容）直接打 utapi HTTP，秒级；写（填表/上传/保存/提交）通过 `scripts/utweb.py` 驱动一个**常驻浏览器**（CDP 附着）。登录 token 存在标签页的 `sessionStorage`，关窗即失效——窗口尽量别关。

驱动用系统默认浏览器；CDP 只支持 Chromium 内核，默认浏览器若是其它内核会自动回退 Chrome/Edge（`--serve` 首行会打印实际用的是哪个）。

```bash
U=~/.agents/skills/cnki-utweb/scripts/utweb.py
python $U status      # url / logged_in / form_items
```

## 登录（人工，探针自动确认）

```bash
python $U serve --wait-login &   # 后台开窗 + 探针（每 2s 查 token，登录即返回，默认 5 分钟超时）
```

- 未登录时：把 `serve --wait-login` 扔后台跑，然后**拉起一次询问**「去窗口扫码/输密码，好了回我」——探针会自动确认，不需要反复询问。用户答复后再 `status` 看一眼即可。
- 会话过期但浏览器还活着：让用户重新登录，`serve --wait-login` 探针会接住；然后 `python $U token-save` 存底。
- `token-save` 之后的 `serve --restore` / `restart --restore` 可跳过扫码恢复登录。

## 查状态（全 API，不碰浏览器页面）

```bash
python $U list          # 文档列表：题目 / isSubmit / hasSubmit / 指导教师
python $U audit         # 审核状态字典 + 当前文档状态
python $U draft-read    # 草稿逐字段：类型 / 字数 / 下限 / 开头摘要 / 附件
```

都支持 `--json` 拿原始结构。token 来源：CDP 实时读（浏览器活着时）→ `session.json`（浏览器关了时，可能过期）。

## 填一份开题报告

1. **写 md**：一个字段一节，标题用表单上的字段名（`## 1、背景说明` 这种），模板见 `assets/开题报告.template.md`。字段结构拿不准就 `python $U form`（自动兜底：CDP 死了会自动 `serve --restore`，没登录会提示去 wait-login）。
2. **校验 + 试填**：`python $U fill 开题报告.md`。默认 dry-run：填完回读比对，**不点任何按钮**。校验逐字段打 `[ok]/[SHORT]/[MISS]/[FMT]`——字数下限和日期格式都从表单自身的提示行里读，不要凭记忆判断（背景说明/主要内容 ≥200 字，工作方案 ≥100 字，起止时间要 `xxxx年xx月xx日至xxxx年xx月xx日（共xx周）`）。
3. **落盘**：`--save` 点「保存草稿」，`--submit` 点「提交」。
4. **看结果**：回读字数在 `--- 回读 ---` 里；成功路径不落盘快照，失败才存全套到 `~/.utweb/dumps/`。

`fill` 是幂等的：改完 md 重跑一遍就整体覆盖，不用先清空。

## 提交是不可逆的

`--submit` 和 `submit --yes` 会真的送审，老师那边就能看见。跑之前把回读的字数、md 内容给用户看一眼并拿到明确同意；用户没说要提交，就停在 `--save` 或不点按钮。

试填、覆盖草稿、上传附件都可逆；提交、送审、撤回、删除不可逆。保存/提交这类边界动作会留一份轻档快照在 `~/.utweb/dumps/after_*` 作证据。

## 页面卡住时

该路由整页 reload 会把 SPA 卡在四个点的 loading。`form`/`fill` 已经带了深兜底（CDP 死了自动 `serve --restore`），页面卡死（有响应但内容空）才用 `python $U restart --restore`——按端口 PID 重启并恢复登录，这是唯一恢复手段，会话过期才需要用户重新扫码。跳页面永远用 `python $U nav <route>`（只改 hash，SPA 内跳转）。

## 换个文档 / 换年度

表单路由、字段、字数限制都由服务端按 `documentType` 下发，不同文档（任务书 008_004_001_002 等）字段不同。`form` 打印的字段表就是当前文档的真实结构；填不上的字段说明 md 标题和它对不上。路由、DOM 细节、utapi 契约（含 TLS 指纹拦截的坑）见 `references/selectors.md`。

## 边界

- 只碰用户本人的数据：学号 2023072233 / subjectId 4107（环境变量 `UTWEB_SUBJECT_ID`/`UTWEB_STUDENT_ID`/`UTWEB_DOC_TYPE` 可换目标）。
- 这套系统是学校的生产环境，别探索性地点「提交/送审/删除/撤回」。
- 浏览器窗口别抢占、别关它，也别在窗口里手动点——会和脚本抢输入。
- 内容质量不归这个技能管：md 里写什么由 `/skill:chinese-academic-paper-writing` 之类负责，这里只负责把它搬到表单里。
