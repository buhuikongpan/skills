---
name: github-publish
description: "将本地项目发布到 GitHub 的标准流程：认证（一次性，之后自动记住）、git 初始化、建仓、推送、打 tag、创建 Release。触发词：发布到GitHub、上传GitHub、建仓库、push到github、release发布。不用于日常分支/PR/合并协作（用 git-workflow 技能）。"
metadata:
  author: buhuikongpan
  version: "1.1.0"
disable-model-invocation: true
---

# GitHub 发布技能（标准流程）

## 认证（一次性，之后自动记住）

按优先级检测：

1. **gh CLI 已登录**（`gh auth status` 通过）→ 直接用，全程无需 PAT。**gh 登录后 `git push`/`git clone` 也会自动复用 gh 凭据**，无需再输用户名+口令
2. **已设 `GITHUB_TOKEN` 环境变量** → 用它，不再问用户
3. **都没有 → 首次引导（纯兜底，仅当无 gh 时才走到）**：
   - 让用户在 https://github.com/settings/tokens 生成 **classic** PAT（`ghp_` 开头，勾 `repo` scope；fine-grained 建仓会 403）
   - push 时在系统凭据提示中输入「用户名 + PAT」，由系统凭据管理器记住（Windows Credential Manager / macOS Keychain / Linux libsecret）
   - **第二次起 push 自动用记住的凭据，不再需要 PAT**

> 不要把 PAT 写进 remote URL（会留在 .git/config 泄露）；收尾提醒用户可删除临时 PAT。

## 标准流程

```bash
# 1. 初始化（新项目）
git init && git add -A && git commit -m "初始提交"
git branch -M main

# 2. 建远程仓库 + 推送（gh 一条龙，最省事）
gh repo create <仓库名> --public --source=. --remote=origin --push

# 2' 无 gh 时：网页 https://github.com/new 建空仓，然后：
git remote add origin https://github.com/<用户名>/<仓库名>.git
git push -u origin main        # 首次会提示输入用户名 + PAT，凭据管理器自动记住

# 3. 发版本（默认必做；仅当用户明确说"不发 Release"才跳过）
git tag v<版本号> && git push origin --tags
gh release create v<版本号> --title "v<版本号>" --notes "版本说明"
```

**版本号**：用户指定 > 已有版本按 semver 递增（修复→patch、新功能→minor、破坏性→major）> 第一版 v1.0.0。

## 技能包纯净原则（发布技能/工具包时必须遵守）

- 打包内容**只含技能本体**：`SKILL.md` + 必需的 `scripts/`、`references/`（按 SKILL.md 实际引用）
- **不生成、不附带** README.md、ARCHITECTURE.md、LICENSE 等文档文件——文档放仓库根目录给人看，但**绝不放进技能目录或 Release 附件**
- 原因：agent 加载技能会扫描技能目录，多余的 .md 会被读进上下文，污染指令、浪费 token
- 附件形式：单个本体文件（如 `vision-tool.ts`），或 `vision-tool/` 目录 zip（只含技能文件，解压即装）
- 防呆：README 中写明"安装只复制技能本体文件，不要将整个仓库解压进技能目录"

## 常见场景

| 场景 | 操作 |
|---|---|
| 已有仓库只改代码 | `git add -A && git commit && git push`（凭据已记住，无需认证） |
| 发布新版本 | `git tag vX.Y.Z && git push origin --tags` + `gh release create vX.Y.Z --title ... --notes ...` |
| 首次发布 | 上面标准流程 1-3 |

## 踩坑速查

| 坑 | 解法 |
|---|---|
| fine-grained token（github_pat_）建仓 403 | 用 classic（ghp_）+ repo scope |
| Windows 下 Node 调 GitHub API 证书报错 | 加 `node --use-system-ca` |
| Release 附件 API 上传 404 | 用 uploads.github.com 域名 + 真实 release id（用 gh release create 则自动处理） |
| 删默认分支被 GitHub 拒绝 | 先改默认分支（PATCH default_branch）再删 |
