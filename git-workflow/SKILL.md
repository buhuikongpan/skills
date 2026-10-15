---
name: git-workflow
description: "Use when establishing branching strategies, implementing Conventional Commits, creating or reviewing PRs, resolving PR review comments, merging PRs (including CI verification, auto-merge queues, and post-merge cleanup), managing PR review threads, merging PRs with signed commits, handling merge conflicts, rebasing a long-lived branch onto a moved base or splitting one into several PRs, integrating Git with CI/CD, setting up git hooks (lefthook, captainhook, husky, pre-commit), or debugging hook-install failures in git worktrees. Not for first-time publishing or creating releases (use github-publish)."
license: "(MIT AND CC-BY-SA-4.0). See LICENSE-MIT and LICENSE-CC-BY-SA-4.0"
compatibility: "Requires git, gh CLI; yq for .spec-cleanup.yml."
metadata:
  author: Netresearch DTT GmbH
  version: "1.22.0"
  repository: https://github.com/netresearch/git-workflow-skill
allowed-tools: Bash(git:*) Bash(gh:*) Read Write
disable-model-invocation: true
---

# Git 工作流技能

## 铁律（不可违反）

1. **禁止直接推 main** — 一律走 PR。
2. **所有讨论线程未解决前不得合并** — 见 `references/pull-request-workflow.md`。
3. **未经要求不得 squash** — 保留原子提交、签名与二分定位能力。
4. **没有粘贴命令输出，不得声称"已测试/已验证/可用"** — 否则如实说明。
5. **禁止改动已安装的技能/插件缓存路径**（`~/.claude/skills/`、`~/.claude/plugins/cache/`、`**/.bare/**`）— 一律在仓库工作区操作，用 `pwd` 确认。
6. **force-push 只能用 `--force-with-lease`** — 绝不用裸 `--force`。
7. **rebase 前先提交** — `add → commit → fetch → rebase → push`；工作区不干净就中止。
8. **不加修饰语** — 只陈述改了什么，不评价改得多好。见 `references/no-editorializing.md`。

## 参考文件

按需加载：

| 参考 | 触发场景 |
|------|---------|
| `references/commit-conventions.md` | Conventional Commits、DCO 签名 |
| `references/pull-request-workflow.md` | 默认分支检查、PR 合并、合并门禁、签名 rebase |
| `references/ci-cd-integration.md` | 命令行盯 CI、git 镜像 |
| `references/advanced-git.md` | rebase、cherry-pick、bisect、stash、worktrees、reflog |
| `references/github-releases.md` | 指向本机 `github-publish` 技能（含 Release 发布） |
| `references/git-hooks-setup.md` | 钩子框架、检测、各阶段钩子 |
| `references/claude-code-hooks.md` | `settings.json` 钩子 — 合并门禁、缓存路径拒绝、自动 lint |
| `references/code-quality-tools.md` | shellcheck、shfmt、git-absorb、difftastic |
| `references/merge-gate-watcher.md` | 合并驱动循环、检查分类、stale-SHA 重跑 |
| `references/spec-cleanup.md` | 规划产物移出基线分支；守卫、捕获到 ADR |
| `references/no-editorializing.md` | 不带自我夸奖、不叙述预期地写作 |

## Conventional Commits（约定式提交）

```
<type>[scope]: <description>
```

**类型**：`feat`（MINOR 次要）、`fix`（PATCH 补丁）、`docs`、`style`、`refactor`、`perf`、`test`、`build`、`ci`、`chore`、`revert`

**破坏性变更**：类型后加 `!`，或在 footer 加 `BREAKING CHANGE:`。

## 分支命名

```
feature/TICKET-123-description
release/1.2.0
```

## 钩子检测

```bash
ls lefthook.yml .lefthook.yml captainhook.json .pre-commit-config.yaml .husky/pre-commit 2>/dev/null || echo "No hooks"
```

安装：`lefthook install` | `composer install` | `npm install` | `pre-commit install`

## PR 合并要求

合并前：所有线程已解决、CI 全绿（含 annotations）、已 rebase、已签名、**且已审查**（人或机器人，基于当前 head）。仅 rebase + 签名：`git merge --ff-only`。

## 验证

```bash
./scripts/verify-git-workflow.sh /path/to/repository
# 合并门禁状态 + 下一步合法操作（2 次 API 调用）：
./scripts/pr-status.sh [-R owner/repo] [PR] [--json] [--watch]
# 按仓库允许的方式合并；门禁关闭时拒绝：
./scripts/pr-merge.sh [-R owner/repo] [PR] [--dry-run]
```

## 首次发布到 GitHub（整合 github-publish）

本技能负责**日常协作**（分支 / 提交 / PR / 合并）。**首次发布**（本地目录 → 建仓 → push → tag → Release）不在本技能范围，加载本地技能：

```
~/.dsh/skills/github-publish/SKILL.md
```

触发词：发布到 GitHub / 上传 / 建仓 / Release 发布。该技能包含认证（gh CLI 优先，无 gh 时兜底 classic PAT）、建仓 API、附件上传（uploads.github.com）、单版本整理等完整步骤与踩坑记录。

---

> **贡献**：<https://github.com/netresearch/git-workflow-skill>
