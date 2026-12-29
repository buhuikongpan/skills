# skills

`~/.agents/skills` 的备份仓库：pi coding agent 使用的技能集合。

## 安装

```bash
# 整体克隆（含子模块）
git clone --recursive https://github.com/buhuikongpan/skills.git ~/.agents/skills

# 已经 clone 过
git submodule update --init --recursive
```

只想要某个技能：把对应技能目录（含其 `SKILL.md`）复制到 `~/.agents/skills/` 即可。
**不要**把整个仓库当技能安装，也不要把本 README 放进技能目录（agent 会多读无用的 .md，浪费上下文）。

## 技能一览

| 技能 | 说明 |
|---|---|
| [chinese-academic-paper-writing](chinese-academic-paper-writing/SKILL.md) | 中文论文/研究报告/文献综述/课程报告/课程设计说明书/本科毕业论文写作规范（知网 MCP + GB/T 7714-2025 + 去 AI 味质检）。独立仓库，本仓以子模块引用 |
| [ppt-master](ppt-master/SKILL.md) | AI 驱动的可编辑 PPTX 生成 / 重建 / 模板填充 / 增强工作流（第三方，上游 [hugohe3/ppt-master](https://github.com/hugohe3/ppt-master)，MIT） |
| [office-docx](office-docx/SKILL.md) | 创建、读取、编辑、校验 Word（.docx）文档 |
| [office-pptx](office-pptx/SKILL.md) | 创建、读取、编辑、校验 PowerPoint（.pptx）演示文稿 |
| [office-xlsx](office-xlsx/SKILL.md) | 读取、创建、修改 Excel（.xlsx）工作簿，含公式与 pandas 分析 |
| [anysearch](anysearch/SKILL.md) | 实时搜索：网页 / 垂直领域 / 批量搜索 / URL 内容提取 |
| [cnki-utweb](cnki-utweb/SKILL.md) | 操作哈工程毕设系统 u.cnki.net/utWeb 界面：填表、传附件、存草稿、提交送审 |
| [debate-data-table](debate-data-table/SKILL.md) | 辩论数据表：检索权威数据，整理成固定三列表格 docx |
| [debate-first-speech](debate-first-speech/SKILL.md) | 中文辩论赛一辩稿：立论框架、仿写文风、时长压缩、去 AI 味复核 |
| [github-publish](github-publish/SKILL.md) | 发布到 GitHub 的标准流程：认证、建仓、推送、打 tag、发 Release |
| [git-workflow](git-workflow/SKILL.md) | 分支策略、Conventional Commits、PR / 冲突 / rebase / hooks 协作 |
| [grilling](grilling/SKILL.md) | 通过连续追问打磨计划、决策或想法 |
| [grill-me](grill-me/SKILL.md) | 用追问式访谈打磨方案与设计 |
| [humanizer-zh](humanizer-zh/SKILL.md) | 中文去 AI 味润色：剪掉空话、重复与模板腔，保留事实与作者声音（第三方，上游 [op7418/Humanizer-zh](https://github.com/op7418/Humanizer-zh)，MIT） |
| [makenew](makenew/SKILL.md) | 从 0 构建中文机械/工程类设计说明书（课程设计说明书等） |
| [renew-designbook](renew-designbook/SKILL.md) | 设计说明书旧稿重构：公式转 Word 原生、按校模板重排、图号重编、计算链复算 |
| [resume-writer](resume-writer/SKILL.md) | 简历制作/改写：事实稿 → 浏览器选模板批注 → 导出 PDF |
| [ui-ux-pro-max](ui-ux-pro-max/SKILL.md) | UI/UX 设计智能库：风格、配色、字体、UX 规范、图表、多技术栈 |
| [video-cut](video-cut/SKILL.md) | 按静音检测自动剪掉口播/视频里的长停顿（原 JyingCut） |
| [web-video-presentation](web-video-presentation/SKILL.md) | 把文章/口播稿做成点击驱动的 16:9 网页演示，可选合成口播音频 |
| [writing-for-agents](writing-for-agents/SKILL.md) | 写给 agent 读的文档：技能、AGENTS.md、CLAUDE.md 的写法 |
| `scripts/` | 辅助脚本（`check_office.py`） |
